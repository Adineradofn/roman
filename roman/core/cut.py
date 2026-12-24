from __future__ import annotations

import argparse
from pathlib import Path

from .binaries import require_binaries
from .probe import probe


def cut_clip(
    input_path: Path,
    output_path: Path,
    start: float | None,
    duration: float | None,
    *,
    end: float | None = None,
) -> Path:
    """Cut a video without re-encoding when possible, falling back to re-encode."""
    ffmpeg, _ = require_binaries()
    input_path = Path(input_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    total = probe(input_path)["duration"]
    start = max(0.0, float(start or 0.0))
    if end is not None:
        target_end = min(total, max(start + 0.1, float(end)))
        duration = target_end - start
    if duration is not None:
        duration = max(0.1, min(float(duration), max(0.1, total - start)))
    common = [str(ffmpeg), "-hide_banner", "-loglevel", "error", "-y"]
    if start > 0:
        common += ["-ss", f"{start:.3f}"]
    if duration is not None:
        common += ["-t", f"{duration:.3f}"]
    common += ["-i", str(input_path)]

    for extra in (["-c", "copy"], ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-c:a", "aac", "-b:a", "160k"]):
        command = common + extra + ["-movflags", "+faststart", str(output_path)]
        result = __import__("subprocess").run(command, capture_output=True, text=True, timeout=900)
        if result.returncode == 0 and output_path.exists() and output_path.stat().st_size > 0:
            return output_path
        output_path.unlink(missing_ok=True)
    raise RuntimeError(f"ffmpeg could not cut {input_path.name}")


def resolve_manual_cut(start: float | None, end: float | None, duration: float | None, media_duration: float) -> tuple[float, float]:
    start = max(0.0, float(start or 0.0))
    if end is not None:
        end = min(media_duration, max(start + 0.1, float(end)))
        return start, end - start
    if duration is not None:
        return start, max(0.1, min(float(duration), max(0.1, media_duration - start)))
    return start, max(0.0, media_duration - start)


def main() -> int:
    parser = argparse.ArgumentParser(description="Cut a video to a manual in/out window.")
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--start", type=float, default=0.0)
    parser.add_argument("--end", type=float, default=None)
    parser.add_argument("--duration", type=float, default=None)
    args = parser.parse_args()
    start, duration = resolve_manual_cut(args.start, args.end, args.duration, probe(args.input)["duration"])
    cut_clip(args.input, args.output, start, duration)
    print(f"Saved: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
