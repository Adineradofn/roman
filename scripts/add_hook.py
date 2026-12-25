#!/usr/bin/env python3
r"""Burn a top hook caption onto a rendered 9:16 clip and save to videos/final/.

Usage:
    .venv\Scripts\python.exe scripts\add_hook.py ready\clip.mp4 "Your hook text"
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

try:
    from fetch import BASE_DIR, log
except ImportError:
    from scripts.fetch import BASE_DIR, log

try:
    from hook_image import HOOK_FONT_SIZE, draw_hook, image_pad
except ImportError:
    from scripts.hook_image import HOOK_FONT_SIZE, draw_hook, image_pad

VIDEOS_DIR = BASE_DIR / "videos"
READY_DIR = VIDEOS_DIR / "ready"
FINAL_DIR = VIDEOS_DIR / "final"
DEFAULT_ENCODER = "libx264"
ENCODER_FALLBACKS = ["libx264", "h264_nvenc", "h264_qsv", "h264_amf"]
TARGET_WIDTH = 1080
TARGET_HEIGHT = 1920
HOOK_MARGIN_TOP = 320


def render_hook_png(text, out_path):
    from PIL import Image

    canvas = Image.new("RGBA", (TARGET_WIDTH, TARGET_HEIGHT), (0, 0, 0, 0))
    hook = draw_hook(text, TARGET_WIDTH)
    if hook is not None:
        canvas.paste(hook, ((TARGET_WIDTH - hook.width) // 2, HOOK_MARGIN_TOP - image_pad(HOOK_FONT_SIZE)))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)
    return out_path

def get_duration(video_path):
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return None
    result = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(video_path),
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if result.returncode != 0:
        return None
    try:
        return float((result.stdout or "").strip())
    except ValueError:
        return None

def ffmpeg_path():
    path = shutil.which("ffmpeg")
    if not path:
        raise RuntimeError("ffmpeg not found on PATH")
    return path

def run_ffmpeg(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=600)

def build_command(ffmpeg, video_path, overlay_path, output_path, encoder):
    return [
        ffmpeg,
        "-y",
        "-i",
        str(video_path),
        "-i",
        str(overlay_path),
        "-filter_complex",
        "[0:v][1:v]overlay=0:0[v]",
        "-map",
        "[v]",
        "-map",
        "0:a?",
        "-c:v",
        encoder,
        "-preset",
        "veryfast",
        "-crf",
        "23",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "copy",
        "-movflags",
        "+faststart",
        str(output_path),
    ]

def pick_encoder(configured):
    encoders = [configured]
    for enc in ENCODER_FALLBACKS:
        if enc not in encoders:
            encoders.append(enc)
    return encoders

def render_hook(video_path, hook_text, output_path, configured_encoder=DEFAULT_ENCODER):
    ffmpeg = ffmpeg_path()
    overlay_path = output_path.with_suffix(".hook.png")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    last_error = "unknown ffmpeg error"
    try:
        render_hook_png(hook_text, overlay_path)
        for encoder in pick_encoder(configured_encoder):
            cmd = build_command(ffmpeg, video_path, overlay_path, output_path, encoder)
            log(f"Rendering hook with encoder={encoder}: {video_path.name}")
            result = run_ffmpeg(cmd)
            if result.returncode == 0 and output_path.exists() and output_path.stat().st_size > 0:
                if encoder != configured_encoder:
                    log(f"Encoder fallback succeeded: {encoder}")
                return output_path
            detail = (result.stderr or "").strip().splitlines()
            last_error = detail[-1] if detail else f"ffmpeg exited {result.returncode}"
            log(f"ERROR: hook render failed with {encoder}: {last_error}")
            if output_path.exists():
                output_path.unlink(missing_ok=True)
        raise RuntimeError(last_error)
    finally:
        if overlay_path.exists():
            overlay_path.unlink(missing_ok=True)

def parse_args():
    parser = argparse.ArgumentParser(description="Burn a hook caption onto a ready clip.")
    parser.add_argument("video", help="Path to rendered video (e.g. videos\\ready\\clip.mp4)")
    parser.add_argument("hook", nargs="?", help="Hook text to burn at top/upper-third")
    parser.add_argument("--encoder", default=DEFAULT_ENCODER, help="ffmpeg video encoder (default: libx264)")
    parser.add_argument("-o", "--output", help="Output path (default: videos\\final\\<name>_hook.mp4)")
    parser.add_argument("--force", action="store_true", help="Overwrite output if it already exists")
    parser.add_argument("--hook-file", help="Read hook text from a UTF-8 file (safer for special chars)")
    return parser.parse_args()

def resolve_output_path(output_path, force=False):
    output_path = Path(output_path)
    if force or not output_path.exists():
        return output_path
    stem = output_path.stem
    suffix = output_path.suffix
    parent = output_path.parent
    n = 1
    while True:
        candidate = parent / f"{stem}_{n}{suffix}"
        if not candidate.exists():
            return candidate
        n += 1

def main():
    args = parse_args()
    video_path = Path(args.video)
    if not video_path.is_absolute():
        video_path = (BASE_DIR / video_path).resolve()
    if not video_path.exists():
        print(f"Input not found: {video_path}", file=sys.stderr)
        return 1

    hook_text = (args.hook or "").strip()
    if args.hook_file:
        hook_path = Path(args.hook_file)
        if not hook_path.is_absolute():
            hook_path = (BASE_DIR / hook_path).resolve()
        if not hook_path.exists():
            print(f"Hook file not found: {hook_path}", file=sys.stderr)
            return 1
        hook_text = hook_path.read_text(encoding="utf-8-sig").strip()
    if not hook_text:
        print("Hook text is empty.", file=sys.stderr)
        return 1

    if args.output:
        output_path = Path(args.output)
        if not output_path.is_absolute():
            output_path = (BASE_DIR / output_path).resolve()
    else:
        FINAL_DIR.mkdir(parents=True, exist_ok=True)
        output_path = FINAL_DIR / f"{video_path.stem}_hook{video_path.suffix}"

    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists() and not args.force:
        safe_path = resolve_output_path(output_path, force=False)
        log(f"Output exists, using: {safe_path.name}")
        output_path = safe_path

    try:
        render_hook(video_path, hook_text, output_path, configured_encoder=args.encoder)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    log(f"OK: {video_path.name} -> {output_path}")
    print(f"OUTPUT={output_path}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
