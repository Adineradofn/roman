#!/usr/bin/env python3
r"""Find high-energy moments in a VOD/video and optionally cut them into raw/.

Usage:
    .venv\Scripts\python.exe scripts\find_moments.py <url-or-file> [options]

Default is --dry-run: prints top candidate (start_sec, end_sec) windows only.
Pass --cut to download/save those windows into raw/ via yt-dlp --download-sections.
"""

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

try:
    from fetch import BASE_DIR, RAW_DIR, READY_DIR, log
except ImportError:
    from scripts.fetch import BASE_DIR, RAW_DIR, READY_DIR, log

SAMPLE_RATE = 16000
HOP_SECONDS = 0.5
DEFAULT_WINDOW = 20.0
DEFAULT_TOP = 5
DEFAULT_MERGE_GAP = 2.0
DEFAULT_MIN_GAP = 10.0
DEFAULT_CHAT_BIN = 2.0
DOWNLOAD_TIMEOUT = 600
PROBE_TIMEOUT = 120
CUT_TIMEOUT = 300


def is_url(value):
    return re.match(r"^https?://", value, re.IGNORECASE) is not None


def run(cmd, timeout=PROBE_TIMEOUT, capture=True, check=False):
    return subprocess.run(
        cmd,
        capture_output=capture,
        text=True,
        timeout=timeout,
        check=check,
    )


def run_stream(cmd, timeout=PROBE_TIMEOUT):
    """Run a command with live console output (no capture) so long cuts show progress."""
    proc = subprocess.Popen(cmd)
    try:
        returncode = proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        try:
            proc.wait(timeout=10)
        except Exception:
            pass
        raise
    return subprocess.CompletedProcess(cmd, returncode)


def ffmpeg_cmd():
    path = shutil.which("ffmpeg")
    if not path:
        raise RuntimeError("ffmpeg not found on PATH")
    return path


def ffprobe_cmd():
    path = shutil.which("ffprobe")
    if not path:
        raise RuntimeError("ffprobe not found on PATH")
    return path


def yt_dlp_base():
    exe = shutil.which("yt-dlp")
    if exe:
        return [exe]
    return [sys.executable, "-m", "yt_dlp"]


def safe_name(value):
    value = re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("._")
    return value[:120] or "clip"


def probe_duration_local(path):
    cmd = [
        ffprobe_cmd(),
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    res = run(cmd, timeout=PROBE_TIMEOUT)
    if res.returncode != 0:
        return None
    try:
        value = float((res.stdout or "").strip())
        return value if value > 0 else None
    except ValueError:
        return None


def probe_duration_source(source):
    """Try ffprobe on a URL/stream; return duration seconds or None."""
    cmd = [
        ffprobe_cmd(),
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        source,
    ]
    try:
        res = run(cmd, timeout=PROBE_TIMEOUT)
    except Exception:
        return None
    if res.returncode != 0:
        return None
    try:
        value = float((res.stdout or "").strip())
        return value if math.isfinite(value) and value > 0 else None
    except ValueError:
        return None


def yt_dlp_info(url):
    """Return dict with id/title/duration/audio_url for a remote URL."""
    base = yt_dlp_base()
    meta_cmd = base + [
        "--no-playlist",
        "--no-warnings",
        "--print", "%(id)s\t%(title)s\t%(duration)s",
        url,
    ]
    res = run(meta_cmd, timeout=PROBE_TIMEOUT)
    if res.returncode != 0:
        detail = (res.stderr or res.stdout or "").strip().splitlines()
        raise RuntimeError("yt-dlp metadata failed: " + (detail[-1] if detail else "unknown error"))

    line = ""
    for raw in (res.stdout or "").splitlines():
        raw = raw.strip()
        if raw:
            line = raw
    parts = line.split("\t")
    vid = parts[0].strip() if len(parts) > 0 and parts[0].strip() else "vod"
    title = parts[1].strip() if len(parts) > 1 and parts[1].strip() else vid
    duration = None
    if len(parts) > 2:
        try:
            duration = float(parts[2])
            if not math.isfinite(duration) or duration <= 0:
                duration = None
        except ValueError:
            duration = None

    # Prefer audio-only stream so we don't pull high-res video while scanning.
    audio_cmd = base + [
        "--no-playlist",
        "--no-warnings",
        "-f", "ba/bestaudio/best[height<=360]/worst",
        "-g",
        url,
    ]
    res2 = run(audio_cmd, timeout=PROBE_TIMEOUT)
    audio_url = None
    if res2.returncode == 0:
        for raw in (res2.stdout or "").splitlines():
            raw = raw.strip()
            if raw.startswith("http"):
                audio_url = raw
                break
    if not audio_url:
        # Fall back to ffmpeg reading the original URL via yt-dlp is not possible;
        # let ffmpeg try the page URL only if it looks direct (rare). Otherwise fail clearly.
        raise RuntimeError("could not resolve a remote audio stream URL via yt-dlp")

    return {"id": vid, "title": title, "duration": duration, "audio_url": audio_url}


def resolve_source(source):
    """Return (scan_input, duration, label, source_url_or_none)."""
    if is_url(source):
        log(f"Resolving remote URL via yt-dlp: {source}")
        info = yt_dlp_info(source)
        scan_input = info["audio_url"]
        duration = info["duration"] or probe_duration_source(scan_input)
        label = safe_name(info["id"] or info["title"])
        log(f"Remote source: id={info['id']} duration={duration or 'unknown'}s (audio-only stream)")
        return scan_input, duration, label, source
    path = Path(source)
    if not path.exists():
        raise FileNotFoundError(f"input not found: {source}")
    duration = probe_duration_local(path)
    return str(path), duration, safe_name(path.stem), None


def read_audio_rms_series(scan_input, hop_seconds=HOP_SECONDS):
    """Decode audio via ffmpeg and return per-hop RMS values."""
    cmd = [
        ffmpeg_cmd(),
        "-hide_banner",
        "-loglevel", "error",
        "-i", scan_input,
        "-vn",
        "-ac", "1",
        "-ar", str(SAMPLE_RATE),
        "-f", "s16le",
        "-",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    hop_samples = max(1, int(SAMPLE_RATE * hop_seconds))
    rms_values = []
    carry = np.empty(0, dtype=np.int16)

    try:
        assert proc.stdout is not None
        while True:
            chunk = proc.stdout.read(hop_samples * 2 * 8)
            if not chunk:
                break
            data = np.frombuffer(chunk, dtype=np.int16)
            if carry.size:
                data = np.concatenate([carry, data])
            full = (data.size // hop_samples) * hop_samples
            if full > 0:
                blocks = data[:full].reshape(-1, hop_samples).astype(np.float32) / 32768.0
                rms = np.sqrt(np.mean(blocks * blocks, axis=1))
                rms_values.extend(float(v) for v in rms)
            carry = data[full:]
        if carry.size:
            block = carry.astype(np.float32) / 32768.0
            rms_values.append(float(np.sqrt(np.mean(block * block))))
    finally:
        if proc.stdout:
            proc.stdout.close()
        stderr = b""
        if proc.stderr:
            stderr = proc.stderr.read()
            proc.stderr.close()
        code = proc.wait(timeout=DOWNLOAD_TIMEOUT)

    if code != 0:
        detail = stderr.decode(errors="replace").strip().splitlines()
        raise RuntimeError("ffmpeg audio scan failed: " + (detail[-1] if detail else f"exit {code}"))
    if not rms_values:
        raise RuntimeError("no audio samples decoded")
    return np.array(rms_values, dtype=np.float32), hop_seconds


def smooth(values, radius=2):
    if radius <= 0 or values.size == 0:
        return values
    kernel = np.ones(radius * 2 + 1, dtype=np.float32)
    kernel /= kernel.sum()
    padded = np.pad(values, (radius, radius), mode="edge")
    return np.convolve(padded, kernel, mode="valid")


def decay_envelope(values, attack_hops=1, release_hops=24):
    """Fast attack, slow release so peaks taper off gradually."""
    if values.size == 0:
        return values
    out = np.array(values, dtype=np.float32, copy=True)
    attack = 1.0 / max(1, int(attack_hops))
    release = 1.0 / max(1, int(release_hops))
    for i in range(1, len(out)):
        prev = out[i - 1]
        cur = out[i]
        alpha = attack if cur >= prev else release
        out[i] = prev + alpha * (cur - prev)
    return out


def score_audio_peaks(rms_values, hop_seconds, window_seconds):
    """Return list of (center_sec, score) for windowed loudness peaks."""
    if rms_values.size == 0:
        return []
    # Convert to dB-like scale for stability, then normalize.
    db = 20.0 * np.log10(np.maximum(rms_values, 1e-6))
    db = smooth(db, radius=3)
    baseline = float(np.median(db))
    prominence = db - baseline
    prominence = np.maximum(prominence, 0.0)
    if float(np.max(prominence)) <= 0:
        prominence = db - float(np.min(db))

    # Fast rise, slow fall so loudness peaks taper off gradually.
    release_hops = max(20, int(round(14.0 / max(hop_seconds, 1e-6))))
    prominence = decay_envelope(prominence, attack_hops=1, release_hops=release_hops)

    win_hops = max(1, int(round(window_seconds / hop_seconds)))
    half = max(1, win_hops // 2)
    scores = []
    n = prominence.size
    for i in range(n):
        lo = max(0, i - half)
        hi = min(n, i + half)
        # Favor sustained loud windows, with a small peak bonus.
        window_mean = float(np.mean(prominence[lo:hi]))
        peak_bonus = float(prominence[i]) * 0.35
        scores.append(window_mean + peak_bonus)

    scores = np.array(scores, dtype=np.float32)
    max_score = float(np.max(scores)) if scores.size else 0.0
    if max_score > 0:
        scores = scores / max_score

    candidates = []
    for i, score in enumerate(scores):
        left = scores[i - 1] if i > 0 else -1.0
        right = scores[i + 1] if i + 1 < n else -1.0
        if score >= left and score >= right:
            center = (i + 0.5) * hop_seconds
            candidates.append((center, float(score)))
    candidates.sort(key=lambda x: x[1], reverse=True)
    return candidates


def _extract_offset_seconds(item):
    if not isinstance(item, dict):
        return None
    for key in ("content_offset_seconds", "offset_seconds", "offset", "time", "seconds", "ts"):
        if key in item:
            try:
                value = float(item[key])
                if math.isfinite(value) and value >= 0:
                    return value
            except (TypeError, ValueError):
                pass
    # Twitch chat dump shapes
    if isinstance(item.get("content_offset_seconds"), (int, float)):
        return float(item["content_offset_seconds"])
    return None


def load_chat_offsets(chat_json_path):
    path = Path(chat_json_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    items = []
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        for key in ("comments", "messages", "chat", "data"):
            value = data.get(key)
            if isinstance(value, list):
                items = value
                break
        if not items and all(isinstance(v, list) for v in data.values()):
            # Pick the largest list as a fallback.
            items = max((v for v in data.values() if isinstance(v, list)), key=len, default=[])
    offsets = []
    for item in items:
        sec = _extract_offset_seconds(item)
        if sec is not None:
            offsets.append(sec)
    return offsets


def score_chat_peaks(offsets, duration, hop_seconds, window_seconds):
    if not offsets:
        return []
    if duration is None or duration <= 0:
        duration = max(offsets) + window_seconds
    bins = max(1, int(math.ceil(duration / hop_seconds)))
    counts = np.zeros(bins, dtype=np.float32)
    for sec in offsets:
        idx = int(sec / hop_seconds)
        if 0 <= idx < bins:
            counts[idx] += 1.0
    counts = smooth(counts, radius=3)
    baseline = float(np.median(counts))
    prominence = np.maximum(counts - baseline, 0.0)
    release_hops = max(20, int(round(14.0 / max(hop_seconds, 1e-6))))
    prominence = decay_envelope(prominence, attack_hops=1, release_hops=release_hops)
    win_hops = max(1, int(round(window_seconds / hop_seconds)))
    half = max(1, win_hops // 2)
    scores = []
    for i in range(bins):
        lo = max(0, i - half)
        hi = min(bins, i + half)
        window_mean = float(np.mean(prominence[lo:hi]))
        peak_bonus = float(prominence[i]) * 0.35
        scores.append(window_mean + peak_bonus)
    scores = np.array(scores, dtype=np.float32)
    max_score = float(np.max(scores)) if scores.size else 0.0
    if max_score > 0:
        scores = scores / max_score
    candidates = []
    for i, score in enumerate(scores):
        left = scores[i - 1] if i > 0 else -1.0
        right = scores[i + 1] if i + 1 < len(scores) else -1.0
        if score >= left and score >= right and score > 0:
            candidates.append(((i + 0.5) * hop_seconds, float(score)))
    candidates.sort(key=lambda x: x[1], reverse=True)
    return candidates


def merge_peak_sources(audio_peaks, chat_peaks, audio_weight=0.7, chat_weight=0.3):
    merged = {}
    def add(peaks, weight):
        for center, score in peaks:
            key = round(center / HOP_SECONDS) * HOP_SECONDS
            merged[key] = merged.get(key, 0.0) + score * weight
    add(audio_peaks, audio_weight if chat_peaks else 1.0)
    add(chat_peaks, chat_weight if audio_peaks else 1.0)
    items = [(center, score) for center, score in merged.items()]
    items.sort(key=lambda x: x[1], reverse=True)
    return items


def select_windows(peaks, duration, window_seconds, top_n, min_gap):
    selected = []
    for center, score in peaks:
        start = max(0.0, center - window_seconds / 2.0)
        end = start + window_seconds
        if duration is not None and duration > 0:
            if end > duration:
                end = duration
                start = max(0.0, end - window_seconds)
        # Enforce spacing between window centers.
        too_close = False
        for s in selected:
            if abs(((start + end) / 2.0) - ((s["start"] + s["end"]) / 2.0)) < min_gap:
                too_close = True
                break
        if too_close:
            continue
        selected.append({"start": start, "end": end, "score": score})
        if len(selected) >= top_n:
            break
    selected.sort(key=lambda x: x["start"])
    return selected


def format_ts(seconds):
    seconds = max(0.0, float(seconds))
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds - (h * 3600 + m * 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:06.3f}"
    return f"{m:02d}:{s:06.3f}"


def window_stamp(start, end):
    return f"{int(round(start))}-{int(round(end))}"


def find_existing_cut(base_label, start, end):
    """Return an existing raw/ready cut for this source window, if any."""
    stamp = window_stamp(start, end)
    patterns = [f"{base_label}_moment_{stamp}.*", f"{base_label}_moment_{stamp}_*.*"]
    for folder in (RAW_DIR, READY_DIR):
        if not folder.exists():
            continue
        for pattern in patterns:
            for candidate in sorted(folder.glob(pattern)):
                if candidate.is_file() and candidate.suffix.lower() in (".mp4", ".mkv", ".webm", ".mov") and candidate.stat().st_size > 0:
                    return candidate
    return None


def unique_output_path(base_label, start, end, ext=".mp4"):
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    stamp = window_stamp(start, end)
    name = f"{base_label}_moment_{stamp}{ext}"
    path = RAW_DIR / name
    n = 2
    while path.exists():
        path = RAW_DIR / f"{base_label}_moment_{stamp}_{n}{ext}"
        n += 1
    return path


def _find_cut_output(out_path):
    if out_path.exists() and out_path.stat().st_size > 0:
        return out_path
    candidates = sorted(out_path.parent.glob(out_path.stem + ".*"))
    for c in candidates:
        if c.is_file() and c.suffix.lower() in (".mp4", ".mkv", ".webm", ".mov") and c.stat().st_size > 0:
            return c
    return None


def _run_cut(cmd, out_path, timeout, label):
    log(label)
    try:
        res = run_stream(cmd, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"yt-dlp cut timed out after {timeout}s") from exc
    produced = _find_cut_output(out_path)
    if res.returncode == 0 and produced:
        return produced
    if produced:
        # Some ffmpeg postprocess exits nonzero but a usable file exists.
        log(f"WARN: yt-dlp exited {res.returncode} but output exists; using {produced.name}")
        return produced
    raise RuntimeError(f"yt-dlp cut failed (exit {res.returncode})")


def cut_window(source_url, start, end, out_path, timeout=CUT_TIMEOUT):
    # yt-dlp download-sections expects times; use seconds for precision.
    section = f"*{start:.3f}-{end:.3f}"
    base = yt_dlp_base() + [
        "--no-playlist",
        "--no-warnings",
        "--download-sections", section,
        "-N", "4",
        "--merge-output-format", "mp4",
        "-o", str(out_path),
        source_url,
    ]
    label = f"Cutting {format_ts(start)} -> {format_ts(end)}"
    # First attempt: fast keyframe cut. Second: precise re-encode cut (slower but
    # avoids HLS/keyframe seek stalls on long VODs).
    attempts = [
        (base + ["--force-keyframes-at-cuts"], f"{label} (keyframe cut)"),
        (base, f"{label} (retry without force-keyframes)"),
    ]
    last_error = None
    for cmd, attempt_label in attempts:
        # Clean partial outputs before retry.
        for p in out_path.parent.glob(out_path.stem + ".*"):
            if p.is_file():
                try:
                    p.unlink()
                except OSError:
                    pass
        try:
            return _run_cut(cmd, out_path, timeout, attempt_label)
        except Exception as exc:
            last_error = exc
            log(f"WARN: cut attempt failed: {exc}")
    raise RuntimeError(str(last_error) if last_error else "yt-dlp cut failed")


def print_candidates(windows, duration, source_label):
    print("")
    print(f"Top {len(windows)} candidate(s) for {source_label}:")
    if duration:
        print(f"Source duration: {duration:.2f}s")
    for i, item in enumerate(windows, start=1):
        start = item["start"]
        end = item["end"]
        score = item["score"]
        print(f"{i:2d}. start={start:8.2f}s  end={end:8.2f}s  dur={end-start:6.2f}s  score={score:.3f}  [{format_ts(start)} -> {format_ts(end)}]")
    print("")


def main():
    parser = argparse.ArgumentParser(description="Find high-energy moments in a VOD/video.")
    parser.add_argument("source", help="VOD URL or local audio/video file path")
    parser.add_argument("--chat-json", help="Optional Twitch chat replay JSON for burst scoring")
    parser.add_argument("--top", type=int, default=DEFAULT_TOP, help="Number of candidate windows to return (default: 5)")
    parser.add_argument("--window", type=float, default=DEFAULT_WINDOW, help="Window length in seconds (default: 20)")
    parser.add_argument("--min-gap", type=float, default=DEFAULT_MIN_GAP, help="Minimum center spacing between picks in seconds (default: 10)")
    parser.add_argument("--hop", type=float, default=HOP_SECONDS, help="Analysis hop size in seconds (default: 0.5)")
    parser.add_argument("--dry-run", action="store_true", default=True, help="Print candidates only (default)")
    parser.add_argument("--cut", action="store_true", help="Download/save selected windows into raw/ using yt-dlp --download-sections")
    parser.add_argument("--cut-timeout", type=float, default=CUT_TIMEOUT, help="Per-window cut timeout in seconds (default: 300)")
    args = parser.parse_args()

    if args.window <= 0:
        raise SystemExit("--window must be > 0")
    if args.top <= 0:
        raise SystemExit("--top must be > 0")
    if args.hop <= 0:
        raise SystemExit("--hop must be > 0")
    if args.cut_timeout <= 0:
        raise SystemExit("--cut-timeout must be > 0")

    dry_run = args.dry_run and not args.cut
    scan_input, duration, label, source_url = resolve_source(args.source)

    log("Scanning audio loudness (no full high-res VOD download)...")
    rms_values, hop = read_audio_rms_series(scan_input, hop_seconds=args.hop)
    audio_peaks = score_audio_peaks(rms_values, hop, args.window)
    log(f"Audio analysis: {len(rms_values)} hops, {len(audio_peaks)} local peaks")

    chat_peaks = []
    if args.chat_json:
        offsets = load_chat_offsets(args.chat_json)
        chat_peaks = score_chat_peaks(offsets, duration, hop, args.window)
        log(f"Chat analysis: {len(offsets)} messages, {len(chat_peaks)} local peaks")

    peaks = merge_peak_sources(audio_peaks, chat_peaks)
    if not peaks:
        raise SystemExit("No candidate moments found.")

    windows = select_windows(peaks, duration, args.window, args.top, args.min_gap)
    if not windows:
        raise SystemExit("No candidate windows selected.")

    print_candidates(windows, duration, label)

    if dry_run:
        print("Dry run only. Re-run with --cut to save these windows into raw/.")
        return 0

    if not source_url:
        raise SystemExit("--cut supports remote VOD URLs. For local files, use ffmpeg manually with the printed timestamps.")

    saved = []
    skipped = 0
    failed = 0
    for idx, item in enumerate(windows, start=1):
        existing = find_existing_cut(label, item["start"], item["end"])
        if existing:
            skipped += 1
            try:
                rel = existing.relative_to(BASE_DIR).as_posix()
            except ValueError:
                rel = str(existing)
            log(f"SKIP window {idx}/{len(windows)} already exists: {rel}")
            continue
        out_path = unique_output_path(label, item["start"], item["end"], ext=".mp4")
        try:
            produced = cut_window(source_url, item["start"], item["end"], out_path, timeout=args.cut_timeout)
        except Exception as exc:
            failed += 1
            log(f"ERROR: window {idx}/{len(windows)} failed ({format_ts(item['start'])} -> {format_ts(item['end'])}): {exc}")
            continue
        size_mb = produced.stat().st_size / 1024 / 1024
        log(f"Saved {produced.relative_to(BASE_DIR).as_posix()} ({size_mb:.1f} MB)")
        saved.append(produced)

    log(f"Done. Saved {len(saved)}/{len(windows)} window(s) to raw/ ({skipped} skipped, {failed} failed).")
    if not saved:
        raise SystemExit("All cuts failed.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        raise SystemExit(130)
    except SystemExit:
        raise
    except BaseException:
        import traceback
        traceback.print_exc()
        raise SystemExit(1)
