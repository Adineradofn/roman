#!/usr/bin/env python3
r"""Change 2 - chat-based highlight detection for Twitch VODs (no ML).

Usage:
    .venv\Scripts\python.exe scripts\highlights.py <vod-url-or-file> [--transcribe-json <path>]

Flow:
  1. Fetch chat messages for a Twitch VOD via TwitchDownloaderCLI (external binary),
     or parse a local chat JSON / IRC log.
  2. Bucket messages into 10-second windows; compute a rolling median baseline.
  3. Flag a window as a spike when it exceeds ~1.7x baseline AND has >= 10 messages.
  4. Score each spike window by unique chatters and reaction-message proportion,
     downweighting repeated poll-like messages.
  5. Center candidate clips on the peak window, snap boundaries to sentence
     boundaries from the transcription (never start/end mid-sentence).
  6. Target 20-55s clips; reject windows with leading/trailing silence > 1.5s.
  7. If no chat data is available, fall back to a deterministic ffmpeg RMS dB
     audio-energy score per second.
  8. Write ranked candidates to data/highlights/candidates.json
     as [{start, end, score, reason}].

A failure on one step is logged and skipped; never silently produce zero candidates.
"""

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
from collections import Counter, deque
from datetime import datetime
from pathlib import Path

import numpy as np

try:  # package-style import when run from scripts/ or root
    from fetch import BASE_DIR, log
except ImportError:  # pragma: no cover - fallback for direct execution
    from scripts.fetch import BASE_DIR, log

# --------------------------------------------------------------------------- #
# Constants
# --------------------------------------------------------------------------- #

CHAT_BIN_SECONDS = 10.0          # bucket size for chat messages
BASELINE_WINDOWS = 6             # rolling baseline over last N windows (60s)
SPIKE_MULTIPLIER = 1.7           # flag when count > 1.7x baseline
MIN_MESSAGES_PER_WINDOW = 10     # ignore low-volume windows
CLIP_MIN_SECONDS = 20.0
CLIP_MAX_SECONDS = 55.0
SILENCE_DB_THRESHOLD = -60.0     # windows below this are treated as silence
MIN_LEAD_TRAIL_SILENCE = 1.5     # reject if leading/trailing silence > 1.5s
CANDIDATES_FILE = BASE_DIR / "data" / "candidates.json"
TWITCHDOWNLOADER_NAME = "TwitchDownloaderCLI"

# Common Twitch reactions / emotes (lowercase, substring match).
REACTION_TOKENS = (
    "lol", "lul", "omegalul", "kekw", "pog", "poggers", "wow", "nice",
    "insane", "clutch", "ez", "gg", "hype", "lets go", "let's go", "ezclap",
    "omegalul", "monkaS", "pepega", "hopinh", "snore", "bruh",
)

# Poll-like / repeated low-value message bodies.
POLL_TOKENS = ("1", "2", "3", "4", "5", "a", "b", "c", "d", "yes", "no", "true", "false")


def _now():
    return datetime.now().strftime("%H:%M:%S")


def _is_url(source):
    return str(source or "").startswith(("http://", "https://"))


def _resolve_url_media(url):
    """Resolve duration and a direct audio stream URL via yt-dlp (no download)."""
    try:
        import yt_dlp
    except Exception:
        log("WARNING: yt-dlp not available; cannot resolve VOD audio for fallback.")
        return 0.0, None
    ydl_opts = {"quiet": True, "no_warnings": True, "skip_download": True}
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as exc:
        log(f"WARNING: could not resolve VOD metadata ({exc})")
        return 0.0, None
    duration = float(info.get("duration") or 0.0)
    audio_url = None
    for fmt in info.get("formats") or []:
        if fmt.get("vcodec") == "none" and fmt.get("acodec") != "none" and fmt.get("url"):
            audio_url = fmt["url"]
            break
    if not audio_url:
        audio_url = info.get("url")
    return duration, audio_url


# --------------------------------------------------------------------------- #
# Chat acquisition
# --------------------------------------------------------------------------- #

def twitch_downloader_available():
    """Return True if TwitchDownloaderCLI is on PATH."""
    return shutil.which(TWITCHDOWNLOADER_NAME) is not None


def fetch_chat_via_twitchdownloader(vod_url, out_path):
    """Download chat replay JSON for a Twitch VOD using TwitchDownloaderCLI.

    Returns the raw JSON text on success, or None if unavailable/failed.
    """
    if not twitch_downloader_available():
        log(f"{TWITCHDOWNLOADER_NAME} not on PATH; skipping chat fetch.")
        return None
    cmd = [
        TWITCHDOWNLOADER_NAME, "chatdownload",
        "--url", vod_url,
        "--output", str(out_path),
        "--format", "json",
    ]
    log(f"Fetching chat via {TWITCHDOWNLOADER_NAME} ...")
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=300,
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        log(f"WARNING: {TWITCHDOWNLOADER_NAME} failed to run ({exc}).")
        return None
    if result.returncode != 0 or not out_path.exists():
        detail = (result.stderr or result.stdout or "").strip().splitlines()
        log(f"WARNING: chat download failed ({detail[-1] if detail else 'no output'}).")
        return None
    try:
        return out_path.read_text(encoding="utf-8")
    except OSError as exc:
        log(f"WARNING: could not read chat output ({exc}).")
        return None


# --------------------------------------------------------------------------- #
# Chat parsing
# --------------------------------------------------------------------------- #

_MESSAGE_TS_KEYS = ("timestamp", "time", "created_at", "timestamp_seconds",
                    "timestampStr", "date")
_USERNAME_KEYS = ("user_name", "username", "author", "author.name",
                  "commenter.name", "commenter", "display_name",
                  "from.name", "from")
_MESSAGE_KEYS = ("message", "body", "text", "content", "message.body",
                 "comments.message.body")


def _parse_timestamp(value):
    """Parse a chat timestamp into seconds (float). Accepts numeric seconds or H:M:S."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text:
        return None
    # Numeric seconds (possibly with decimals)
    try:
        return float(text)
    except ValueError:
        pass
    # H:M:S or M:S
    parts = text.split(":")
    try:
        parts = [float(p) for p in parts]
    except ValueError:
        return None
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    if len(parts) == 1:
        return parts[0]
    return None


def _first_key(d, keys, default=None):
    for k in keys:
        if k in d and d[k] is not None:
            return d[k]
    return default


def _normalize_message(item):
    """Normalize one chat item into {offset_seconds, username, message} or None."""
    if not isinstance(item, dict):
        return None
    ts = _first_key(item, _MESSAGE_TS_KEYS)
    offset = _parse_timestamp(ts)
    if offset is None:
        return None
    user = _first_key(item, _USERNAME_KEYS, "unknown")
    if isinstance(user, dict):
        user = user.get("name") or user.get("display_name") or "unknown"
    user = str(user).strip() or "unknown"
    msg = _first_key(item, _MESSAGE_KEYS, "")
    if isinstance(msg, list):  # fragments list (TwitchDownloader)
        parts = []
        for frag in msg:
            if isinstance(frag, dict):
                parts.append(str(frag.get("text", "")))
            else:
                parts.append(str(frag))
        msg = "".join(parts)
    msg = str(msg).strip()
    return {"offset_seconds": float(offset), "username": str(user), "message": msg}


def _extract_messages(obj):
    """Walk parsed JSON and collect message dicts."""
    messages = []
    if isinstance(obj, list):
        items = obj
    elif isinstance(obj, dict):
        for key in ("data", "comments", "messages", "chat", "items"):
            if isinstance(obj.get(key), list):
                items = obj[key]
                break
        else:
            items = [obj]
    else:
        return messages
    for item in items:
        norm = _normalize_message(item)
        if norm is not None:
            messages.append(norm)
    return messages


def fetch_chat_messages(source):
    """Fetch/parse chat messages for a Twitch VOD URL or local chat file.

    Returns (messages, source_label) where messages is a list of
    {offset_seconds, username, message}.
    """
    path = Path(source)
    if path.is_file():
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            log(f"WARNING: could not read local chat file ({exc}).")
            return [], source
        try:
            obj = json.loads(text)
        except json.JSONDecodeError:
            # Treat as IRC-style log: one message per line.
            messages = []
            ts_re = re.compile(r"^([\d:.]+)\s+(.+?):\s(.*)$")
            for line in text.splitlines():
                m = ts_re.match(line.strip())
                if not m:
                    continue
                off = _parse_timestamp(m.group(1))
                if off is None:
                    continue
                messages.append({
                    "offset_seconds": off,
                    "username": m.group(2).strip(),
                    "message": m.group(3).strip(),
                })
            return messages, source
        return _extract_messages(obj), source

    # Otherwise assume a Twitch VOD URL -> fetch via TwitchDownloaderCLI.
    tmp = BASE_DIR / "data" / "highlights" / "chat_tmp.json"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    text = fetch_chat_via_twitchdownloader(source, tmp)
    if text is None:
        return [], source
    try:
        obj = json.loads(text)
    except json.JSONDecodeError as exc:
        log(f"WARNING: chat JSON unreadable ({exc}).")
        return [], source
    messages = _extract_messages(obj)
    try:
        tmp.unlink(missing_ok=True)
    except OSError:
        pass
    return messages, source


# --------------------------------------------------------------------------- #
# Chat scoring
# --------------------------------------------------------------------------- #

def _is_reaction(message):
    low = message.lower()
    return any(tok in low for tok in REACTION_TOKENS)


def _is_poll_like(message):
    low = message.lower().strip()
    return low in POLL_TOKENS or len(low) <= 2


def score_chat_windows(messages, duration):
    """Return ranked list of {start, end, score, reason} from chat spikes."""
    if not messages:
        return []

    # Bucket into 10s windows.
    n_buckets = int(math.ceil(duration / CHAT_BIN_SECONDS)) if duration > 0 else 1
    buckets = [{"count": 0, "users": set(), "reactions": 0, "msgs": []}
               for _ in range(n_buckets)]
    for m in messages:
        idx = int(m["offset_seconds"] // CHAT_BIN_SECONDS)
        if idx < 0:
            idx = 0
        if idx >= n_buckets:
            idx = n_buckets - 1
        b = buckets[idx]
        b["count"] += 1
        b["users"].add(m["username"])
        b["msgs"].append(m["message"])
        if _is_reaction(m["message"]):
            b["reactions"] += 1

    # Rolling baseline: median of last N windows (shifted by one so we don't
    # include the current window).
    counts = [b["count"] for b in buckets]
    spikes = []
    for i in range(n_buckets):
        window = counts[max(0, i - BASELINE_WINDOWS):i]
        baseline = float(np.median(window)) if window else 0.0
        count = counts[i]
        if baseline <= 0:
            threshold = MIN_MESSAGES_PER_WINDOW
        else:
            threshold = max(MIN_MESSAGES_PER_WINDOW, baseline * SPIKE_MULTIPLIER)
        if count > threshold and count >= MIN_MESSAGES_PER_WINDOW:
            start = i * CHAT_BIN_SECONDS
            end = min((i + 1) * CHAT_BIN_SECONDS, duration)
            b = buckets[i]
            unique_users = len(b["users"])
            reaction_ratio = (b["reactions"] / count) if count else 0.0
            # Downweight poll-like repetition.
            msg_counter = Counter(b["msgs"])
            repeat_ratio = (max(msg_counter.values()) / count) if count else 0.0
            poll_ratio = sum(1 for m in b["msgs"] if _is_poll_like(m)) / count if count else 0.0
            score = (0.4 * min(unique_users, 50) / 50.0
                     + 0.4 * reaction_ratio
                     - 0.2 * repeat_ratio
                     - 0.2 * poll_ratio)
            score = max(0.0, min(1.0, score))
            spikes.append({
                "start": float(start),
                "end": float(end),
                "score": round(score, 4),
                "reason": f"chat spike: {count} msgs, {unique_users} users, "
                          f"{reaction_ratio:.0%} reactions",
            })
    spikes.sort(key=lambda c: c["score"], reverse=True)
    return spikes


# --------------------------------------------------------------------------- #
# Audio fallback (deterministic RMS dB per second)
# --------------------------------------------------------------------------- #

def read_rms_per_second(video_path, duration=None, max_seconds=None):
    """Return list of RMS dB values, one per second, via ffmpeg (local path or URL)."""
    ffmpeg, _ = _find_ffmpeg()
    if not ffmpeg:
        return []
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "error"]
    if max_seconds:
        cmd += ["-t", str(float(max_seconds))]
    cmd += ["-i", str(video_path), "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]
    try:
        result = subprocess.run(cmd, capture_output=True, timeout=300)
    except (subprocess.TimeoutExpired, OSError):
        return []
    if result.returncode != 0 or not result.stdout:
        return []
    samples = np.frombuffer(result.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    if samples.size == 0:
        return []
    sample_rate = 16000
    samples_per_sec = sample_rate
    n_sec = int(math.ceil(samples.size / samples_per_sec))
    rms_db = []
    for s in range(n_sec):
        seg = samples[s * samples_per_sec:(s + 1) * samples_per_sec]
        if seg.size == 0:
            rms_db.append(-120.0)
            continue
        rms = float(np.sqrt(np.mean(seg ** 2)))
        rms_db.append(20.0 * math.log10(max(rms, 1e-9)))
    if duration and len(rms_db) > int(math.ceil(float(duration))):
        rms_db = rms_db[: int(math.ceil(float(duration)))]
    return rms_db


def score_audio_windows(rms_db, duration=None):
    """Return ranked audio-energy candidate windows (fallback when no chat).
    Accepts either (rms_db_list, duration) or legacy (video_path, duration).
    """
    if isinstance(rms_db, (str, Path)):
        rms_db = read_rms_per_second(rms_db)
    if not rms_db:
        return []
    n = len(rms_db)
    if duration is None:
        duration = float(n)
    baseline = float(np.median(rms_db))
    scores = []
    for i in range(n):
        cur = rms_db[i]
        if cur < SILENCE_DB_THRESHOLD:
            continue
        delta = cur - baseline
        if delta > 0:
            scores.append((i, delta, cur))
    scores.sort(key=lambda x: x[1], reverse=True)

    candidates = []
    used = [False] * n
    window = 35.0
    half = window / 2.0
    for i, delta, cur in scores:
        if used[i]:
            continue
        start = max(0.0, i - half)
        end = min(float(duration), start + window)
        start = max(0.0, end - window)
        if end - start < CLIP_MIN_SECONDS:
            continue
        lo = int(max(0, math.floor(start)))
        hi = int(min(n, math.ceil(end)))
        if any(used[j] for j in range(lo, hi)):
            continue
        for j in range(lo, hi):
            used[j] = True
        seg_scores = [max(0.0, rms_db[j] - baseline) for j in range(lo, hi) if j < n]
        score = float(np.mean(seg_scores)) if seg_scores else float(delta)
        candidates.append({
            "start": round(start, 3),
            "end": round(end, 3),
            "score": round(score, 4),
            "reason": f"audio energy: peak {cur:.1f} dB (baseline {baseline:.1f} dB)",
        })
        if len(candidates) >= 5:
            break
    candidates.sort(key=lambda c: c["score"], reverse=True)
    return candidates


def _find_ffmpeg():
    try:
        from fetch import find_ffmpeg
        return find_ffmpeg()
    except Exception:
        pass
    ffmpeg = shutil.which("ffmpeg")
    return (ffmpeg, None) if ffmpeg else (None, None)


# --------------------------------------------------------------------------- #
# Sentence-boundary snapping
# --------------------------------------------------------------------------- #

def _sentence_boundaries(segments):
    """Collect sentence start/end boundaries from transcription segments."""
    starts, ends = [], []
    for seg in segments:
        s = seg.get("start")
        e = seg.get("end")
        if s is not None:
            starts.append(float(s))
        if e is not None:
            ends.append(float(e))
    return sorted(starts), sorted(ends)


def _closest_at_or_before(values, target):
    best = None
    for v in values:
        if v <= target and (best is None or v > best):
            best = v
    return best


def _closest_at_or_after(values, target):
    best = None
    for v in values:
        if v >= target and (best is None or v < best):
            best = v
    return best


def snap_to_sentences(start, end, segments, min_clip=CLIP_MIN_SECONDS,
                      max_clip=CLIP_MAX_SECONDS):
    """Snap clip start/end to sentence boundaries (never mid-sentence).

    - Start snaps to the last sentence start <= original start.
    - End snaps to the first sentence end >= original end.
    - If the snapped duration exceeds max_clip, trim from the centre
      (prefer real sentence edges nearest the trims when they fit).
    - If the snapped duration is below min_clip, expand around the
      centre to min_clip (sentence edges preferred when they fit).
    """
    seg_starts, seg_ends = _sentence_boundaries(segments)
    if not seg_starts:
        return float(start), float(end)

    # Prefer real sentence edges near the original window.
    new_start = _closest_at_or_before(seg_starts, start)
    if new_start is None:
        new_start = start
    new_end = _closest_at_or_after(seg_ends, end)
    if new_end is None:
        new_end = end
    if new_end <= new_start:
        new_end = new_start + min_clip

    dur = new_end - new_start

    # Too long: shrink to max_clip.
    if dur > max_clip:
        center = (new_start + new_end) / 2.0
        target_start = max(0.0, center - max_clip / 2.0)
        target_end = target_start + max_clip
        # Prefer real sentence edges nearest the trimmed bounds if they
        # keep the window within max_clip.
        snapped_start = _closest_at_or_before(seg_starts, target_start)
        if (snapped_start is not None
                and target_start - snapped_start < max_clip / 2.0):
            target_start = snapped_start
        snapped_end = _closest_at_or_after(seg_ends, target_end)
        if (snapped_end is not None
                and snapped_end - target_end < max_clip / 2.0):
            target_end = snapped_end
        dur = target_end - target_start
        if dur > max_clip:
            target_end = target_start + max_clip
        elif dur < min_clip:
            target_end = target_start + min_clip
        new_start, new_end = target_start, target_end

    # Too short: expand to min_clip around the centre.
    elif dur < min_clip:
        center = (new_start + new_end) / 2.0
        target_start = max(0.0, center - min_clip / 2.0)
        target_end = target_start + min_clip
        # Prefer real sentence edges nearest the expanded bounds if they
        # keep the window within [min_clip, max_clip].
        snapped_start = _closest_at_or_before(seg_starts, target_start)
        if (snapped_start is not None
                and target_start - snapped_start <= min_clip / 2.0):
            target_start = snapped_start
        snapped_end = _closest_at_or_after(seg_ends, target_end)
        if (snapped_end is not None
                and snapped_end - target_end <= min_clip / 2.0):
            target_end = snapped_end
        dur = target_end - target_start
        if dur > max_clip:
            target_end = target_start + max_clip
        elif dur < min_clip:
            # Last resort: expand around the original centre.
            center = (start + end) / 2.0
            target_start = max(0.0, center - min_clip / 2.0)
            target_end = target_start + min_clip
        new_start, new_end = target_start, target_end

    return float(new_start), float(new_end)


# --------------------------------------------------------------------------- #
# Silence rejection (needs audio decode)
# --------------------------------------------------------------------------- #

def _segment_has_edge_silence(video_path, start, end, rms_db):
    """Return True if leading or trailing silence > MIN_LEAD_TRAIL_SILENCE."""
    if not rms_db:
        return False
    sample_rate = 16000
    lead_sec = int(math.floor(start))
    trail_sec = int(math.floor(end))
    lead_silent = sum(1 for i in range(min(lead_sec, len(rms_db)))
                      if rms_db[i] < SILENCE_DB_THRESHOLD)
    trail_silent = 0
    for i in range(max(trail_sec - 1, 0), len(rms_db)):
        if rms_db[i] < SILENCE_DB_THRESHOLD:
            trail_silent += 1
        else:
            break
    return (lead_silent > MIN_LEAD_TRAIL_SILENCE or
            trail_silent > MIN_LEAD_TRAIL_SILENCE)


# --------------------------------------------------------------------------- #
# Main entry point
# --------------------------------------------------------------------------- #

def find_candidates(source, segments=None, duration=None, video_path=None):
    """Return ranked candidate clip windows and persist to data/candidates.json."""
    candidates = []
    source_label = source

    messages, source_label = fetch_chat_messages(source)
    if messages:
        chat_candidates = score_chat_windows(messages, duration or 0)
        candidates.extend(chat_candidates)
        log(f"Chat detection: {len(messages)} message(s), {len(chat_candidates)} spike candidate(s).")

    if not candidates:
        rms_db = []
        if video_path and Path(video_path).is_file():
            log("No chat candidates; falling back to local audio-energy detection.")
            if not duration:
                ffprobe = shutil.which("ffprobe")
                if ffprobe:
                    try:
                        r = subprocess.run(
                            [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(video_path)],
                            capture_output=True, text=True, timeout=30,
                        )
                        duration = float((r.stdout or "0").strip() or 0)
                    except Exception:
                        duration = 0.0
            rms_db = read_rms_per_second(video_path)
        elif _is_url(source):
            log("No chat candidates; falling back to URL audio-energy detection (no full VOD download).")
            url_duration, audio_url = _resolve_url_media(source)
            if not duration:
                duration = url_duration
            probe_seconds = min(float(duration or 0), 900.0) if duration else 900.0
            if audio_url:
                rms_db = read_rms_per_second(audio_url, duration=probe_seconds, max_seconds=probe_seconds)
                if not duration:
                    duration = probe_seconds
            else:
                log("WARNING: could not resolve audio stream for URL fallback.")
        if rms_db:
            candidates.extend(score_audio_windows(rms_db))
            log(f"Audio fallback: {len(candidates)} candidate(s).")
        elif not messages:
            log("WARNING: no chat data and no audio samples available for highlight detection.")

    snapped = []
    for c in candidates:
        s, e = snap_to_sentences(c["start"], c["end"], segments or [])
        if e - s < CLIP_MIN_SECONDS:
            s = max(0.0, c["start"] - 5)
            e = min((duration or (s + CLIP_MIN_SECONDS)), s + CLIP_MIN_SECONDS)
            if e - s < CLIP_MIN_SECONDS:
                continue
        if duration and e > duration:
            e = float(duration)
        rms_db = read_rms_per_second(video_path) if (video_path and Path(video_path).is_file()) else []
        if rms_db and _segment_has_edge_silence(video_path, s, e, rms_db):
            log(f"Skipping candidate ({s:.1f}-{e:.1f}s): edge silence > {MIN_LEAD_TRAIL_SILENCE}s.")
            continue
        snapped.append({
            "start": round(s, 2),
            "end": round(e, 2),
            "score": round(float(c["score"]), 3),
            "reason": c.get("reason", ""),
        })
    snapped.sort(key=lambda c: c["score"], reverse=True)

    if not snapped:
        log(f"WARNING: no highlight candidates found for {source_label}.")

    CANDIDATES_FILE.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "source": str(source_label),
        "generated_at": datetime.now().isoformat(),
        "count": len(snapped),
        "candidates": snapped,
    }
    try:
        CANDIDATES_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        log(f"Wrote {len(snapped)} candidate(s) to {CANDIDATES_FILE}.")
    except OSError as exc:
        log(f"WARNING: could not write candidates.json ({exc}).")
    return snapped


def main(argv=None):
    parser = argparse.ArgumentParser(description="Detect highlight candidates from chat/audio.")
    parser.add_argument("source", help="Twitch VOD URL or local chat JSON/IRC log.")
    parser.add_argument("--transcribe-json", help="Path to transcription segments JSON for sentence snapping.")
    parser.add_argument("--duration", type=float, default=None, help="VOD duration in seconds.")
    parser.add_argument("--video", help="Local video path for audio fallback / silence check.")
    args = parser.parse_args(argv)

    segments = []
    if args.transcribe_json:
        p = Path(args.transcribe_json)
        if p.is_file():
            try:
                segments = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                log(f"WARNING: could not read transcribe json ({exc}).")

    find_candidates(args.source, segments=segments, duration=args.duration,
                    video_path=args.video)
    return 0


if __name__ == "__main__":
    sys.exit(main())
