from __future__ import annotations

import subprocess
from pathlib import Path

from .binaries import require_binaries
from .probe import probe


def make_preview(
    video_path: Path,
    output_path: Path,
    *,
    scale_height: int = 360,
    fps: int = 4,
    seek: float = 0.0,
) -> Path:
    """Render a low-res preview loop for quick review/discard."""
    ffmpeg, _ = require_binaries()
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    duration = probe(video_path)["duration"]
    seek = max(0.0, min(seek, max(0.0, duration - 0.1)))
    command = [
        str(ffmpeg), "-hide_banner", "-loglevel", "error", "-y",
        "-ss", f"{seek:.3f}",
        "-i", str(video_path),
        "-vf", f"scale=-2:{int(scale_height)}:flags=bicubic,fps={int(fps)}",
        "-an",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "28",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(output_path),
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=600)
    if result.returncode != 0 or not output_path.exists() or output_path.stat().st_size == 0:
        detail = (result.stderr or "").strip().splitlines()
        raise RuntimeError(detail[-1] if detail else "preview render failed")
    return output_path


def extract_frame(video_path: Path, output_path: Path, *, seek: float = 0.0) -> Path:
    ffmpeg, _ = require_binaries()
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    command = [
        str(ffmpeg), "-hide_banner", "-loglevel", "error", "-y",
        "-ss", f"{max(0.0, seek):.3f}",
        "-i", str(video_path),
        "-frames:v", "1",
        str(output_path),
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=120)
    if result.returncode != 0 or not output_path.exists():
        detail = (result.stderr or "").strip().splitlines()
        raise RuntimeError(detail[-1] if detail else "frame extraction failed")
    return output_path
