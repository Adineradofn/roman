from __future__ import annotations

import subprocess
from pathlib import Path

from .binaries import require_binaries


def probe(video_path: Path) -> dict:
    """Return basic media metadata via ffprobe."""
    _, ffprobe = require_binaries()
    result = subprocess.run(
        [
            str(ffprobe),
            "-v", "error",
            "-show_entries", "format=duration,size:stream=index,codec_type,codec_name,width,height",
            "-of", "json",
            str(video_path),
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "ffprobe failed")
    import json

    data = json.loads(result.stdout or "{}")
    fmt = data.get("format") or {}
    streams = data.get("streams") or []
    try:
        duration = float(fmt.get("duration") or 0.0)
    except (TypeError, ValueError):
        duration = 0.0
    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    return {
        "duration": max(0.0, duration),
        "size": int(fmt.get("size") or 0),
        "has_audio": any(s.get("codec_type") == "audio" for s in streams),
        "width": int(video_stream.get("width") or 0) if video_stream else 0,
        "height": int(video_stream.get("height") or 0) if video_stream else 0,
        "streams": streams,
    }


def has_audio(video_path: Path) -> bool:
    return bool(probe(video_path).get("has_audio"))
