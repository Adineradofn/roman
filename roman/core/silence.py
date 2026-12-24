from __future__ import annotations

import subprocess
from pathlib import Path

from .binaries import require_binaries
from .probe import probe


def detect_silence(video_path: Path, noise_db: float = -35.0, min_duration: float = 0.4) -> list[dict]:
    """Return silent intervals [{'start','end','duration'}] via ffmpeg silencedetect."""
    ffmpeg, _ = require_binaries()
    command = [
        str(ffmpeg),
        "-hide_banner",
        "-nostats",
        "-i", str(video_path),
        "-af", f"silencedetect=noise={noise_db}dB:d={min_duration}",
        "-f", "null", "-",
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=900)
    text = result.stderr or ""
    intervals: list[dict] = []
    start: float | None = None
    for line in text.splitlines():
        if "silence_start:" in line:
            try:
                start = float(line.split("silence_start:", 1)[1].strip().split()[0])
            except (IndexError, ValueError):
                start = None
        elif "silence_end:" in line and start is not None:
            try:
                parts = line.split("silence_end:", 1)[1].strip().split()
                end = float(parts[0])
                duration = float(parts[2].lstrip("|")) if len(parts) > 2 and parts[1] == "|" and parts[2].startswith("duration:") else end - start
                intervals.append({"start": start, "end": end, "duration": max(0.0, duration)})
            except (IndexError, ValueError):
                pass
            start = None
    return intervals


def silence_cut_candidates(
    video_path: Path,
    *,
    noise_db: float = -35.0,
    min_duration: float = 0.4,
    min_keep: float = 2.0,
    pad: float = 0.15,
) -> list[dict]:
    """Rank non-silent segments as cut candidates (longest first)."""
    duration = probe(video_path)["duration"]
    silences = detect_silence(video_path, noise_db=noise_db, min_duration=min_duration)
    cursor = 0.0
    segments: list[dict] = []
    for silent in silences:
        seg_start = cursor
        seg_end = max(cursor, silent["start"])
        if seg_end - seg_start >= min_keep:
            segments.append({
                "start": max(0.0, seg_start - pad),
                "end": min(duration, seg_end + pad),
                "score": round(seg_end - seg_start, 2),
                "reason": "silence_boundary",
            })
        cursor = max(cursor, silent["end"])
    if duration - cursor >= min_keep:
        segments.append({
            "start": max(0.0, cursor - pad),
            "end": duration,
            "score": round(duration - cursor, 2),
            "reason": "silence_boundary",
        })
    segments.sort(key=lambda item: item["score"], reverse=True)
    return segments
