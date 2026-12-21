#!/usr/bin/env python3
r"""Chat-based highlight detection for Twitch VODs (no ML).

Provides:
- load_chat_offsets(): parse chat JSON timestamps.
- score_chat_windows(): find 10‑second windows with chat spikes.
- audio_fallback(): deterministic RMS energy windows when no chat.
- generate_candidates(): orchestrates detection, returns ranked candidates.
"""

import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Dict, Any

import numpy as np

# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def ffmpeg_exe():
    """Return the ffmpeg executable from PATH or raise a clear error."""
    exe = shutil.which("ffmpeg") or shutil.which("ffmpeg.exe")
    if not exe:
        raise RuntimeError("ffmpeg not found on PATH; needed for audio fallback.")
    return exe


def parse_timestamp(ts: str) -> float:
    """Convert '00:12:34' or float seconds to float seconds."""
    if ts.isdigit():
        return float(ts)
    m = re.match(r"(\d+):(\d{2})(?::(\d+))?", ts)
    if not m:
        return 0.0
    h, m_, s = map(int, m.groups())
    return h * 3600 + m_ * 60 + (s if s else 0)


def load_chat_offsets(chat_json_path: Path) -> List[float]:
    """Load chat timestamps (seconds) from Twitch chat JSON."""
    try:
        with chat_json_path.open(encoding="utf-8") as f:
            data = json.load(f)
    except Exception as exc:
        raise RuntimeError(f"Failed to read chat JSON {chat_json_path}: {exc}")

    offsets = []
    for item in data.get("data", []):
        # Different chat formats – be tolerant
        ts_str = item.get("timestamp") or item.get("time") or item.get("created_at")
        if not ts_str:
            continue
        offsets.append(parse_timestamp(ts_str))
    return sorted(offsets)


def score_chat_windows(messages: List[Dict[str, Any]], duration: float) -> List[Dict[str, Any]]:
    """
    Bucket messages into 10‑second windows, detect spikes (>1.7× baseline, ≥10 msgs),
    score by unique chatters / total msgs, return ranked list.
    """
    WINDOW = 10.0
    hop = 10.0
    candidates = []

    # Pre‑group messages by window start
    window_msgs = {}
    for msg in messages:
        sec = msg["offset_seconds"]
        win_start = (sec // hop) * hop
        window_msgs.setdefault(win_start, []).append(msg)

    # Compute baseline (median of previous 5 windows)
    for win_start in sorted(window_msgs.keys()):
        msgs = window_msgs[win_start]
        if len(msgs) < 10:
            continue

        # baseline from previous 5 windows (median of counts)
        prev_counts = []
        offset = hop
        while offset < win_start:
            prev_counts.append(len(window_msgs.get(win_start - offset, [])))
            offset += hop
        prev_counts = prev_counts[-5:]
        if len(prev_counts) < 5:
            baseline = 0.0
        else:
            baseline = float(np.median(prev_counts))
        if baseline <= 0:
            continue

        if len(msgs) > 1.7 * baseline:
            # Score: unique chatters / total msgs (down‑weight repeats)
            unique_users = len({msg["username"] for msg in msgs})
            score = unique_users / len(msgs) if len(msgs) else 0.0
            candidates.append({
                "start": win_start,
                "end": win_start + WINDOW,
                "score": score,
                "reason": "chat spike"
            })

    # Sort descending by score
    candidates.sort(key=lambda x: x["score"], reverse=True)
    return candidates


def audio_fallback(video_path: Path, duration: float) -> List[Dict[str, Any]]:
    """
    Simple RMS‑based energy detection.
    Uses ffmpeg to extract audio and compute RMS per second.
    Returns ranked windows (start, end, score, reason).
    """
    # ffmpeg command: decode to raw PCM and compute per-second RMS in numpy.
    cmd = [
        ffmpeg_exe(), "-hide_banner", "-loglevel", "error",
        "-i", str(video_path),
        "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-",
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=False, timeout=300)
    except Exception as exc:
        raise RuntimeError(f"Audio fallback ffmpeg failed: {exc}")

    # Compute per-second RMS from decoded PCM.
    if proc.returncode != 0 or not proc.stdout:
        return []
    sample_rate = 16000
    samples_per_sec = sample_rate
    n_sec = int(math.ceil(samples.size / samples_per_sec))
    rms_per_sec = []
    for s in range(n_sec):
        seg = samples[s * samples_per_sec:(s + 1) * samples_per_sec]
        if seg.size == 0:
            rms_per_sec.append(-90.0)
            continue
        rms = np.sqrt(np.mean(seg.astype(np.float64) ** 2))
        rms_per_sec.append(20.0 * math.log10(rms) if rms > 0 else -90.0)

    # Fill missing seconds with 0 (silence)
    while len(rms_per_sec) < int(duration):
        rms_per_sec.append(0.0)

    # Compute rolling baseline (median of last 5 seconds)
    windows = []
    for i in range(5, int(duration)):
        baseline = np.median(rms_per_sec[i-5:i])
        if baseline == 0:
            continue
        if rms_per_sec[i] > 1.7 * baseline and rms_per_sec[i] > -60:  # ignore very quiet
            windows.append({
                "start": i,
                "end": i + 1,
                "score": rms_per_sec[i] / baseline,
                "reason": "audio energy"
            })

    windows.sort(key=lambda x: x["score"], reverse=True)
    return windows


def generate_candidates(source: str, chat_json: Path = None, video_path: Path = None, duration: float = None) -> List[Dict[str, Any]]:
    """
    Main entry: returns ranked list of candidate windows.
    source: Twitch VOD URL or local video file path.
    chat_json: Path to Twitch chat JSON (optional).
    video_path: Path to local video file (optional, used for audio fallback).
    duration: Expected duration in seconds (if not inferable from source).
    """
    candidates = []

    if chat_json and chat_json.exists():
        offsets = load_chat_offsets(chat_json)
        # Mock messages – we only need timestamps; actual usernames not needed for scoring
        messages = [{"offset_seconds": t, "username": "user"} for t in offsets]
        candidates.extend(score_chat_windows(messages, duration or 0))

    if not candidates and video_path and video_path.exists():
        candidates.extend(audio_fallback(video_path, duration or 0))

    # If still empty, create a single low‑score window covering whole duration
    if not candidates:
        candidates.append({
            "start": 0.0,
            "end": duration or 0.0,
            "score": 0.0,
            "reason": "no activity detected"
        })

    candidates.sort(key=lambda x: x["score"], reverse=True)
    return candidates


# ----------------------------------------------------------------------
# CLI entry (optional)
# ----------------------------------------------------------------------
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Generate highlight candidates.")
    parser.add_argument("source", help="Twitch VOD URL or local video file path.")
    parser.add_argument("--chat-json", type=Path, help="Path to Twitch chat JSON file.")
    parser.add_argument("--video", type=Path, help="Path to local video file (for audio fallback).")
    parser.add_argument("--duration", type=float, help="Duration in seconds (override auto‑detect).")
    args = parser.parse_args()
    duration = args.duration

    # Auto‑detect duration if not provided
    if duration is None:
        if args.video and args.video.stat().st_size > 0:
            # use ffprobe to get duration
            cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(args.video)]
            try:
                out = subprocess.check_output(cmd, text=True).strip()
                duration = float(out)
            except Exception:
                duration = 600.0
        else:
            duration = 600.0  # fallback

    candidates = generate_candidates(args.source, chat_json=args.chat_json, video_path=args.video, duration=duration)
    print(json.dumps(candidates, indent=2))