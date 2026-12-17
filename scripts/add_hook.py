#!/usr/bin/env python3
r"""Burn a top hook caption onto a rendered 9:16 clip and save to final/.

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

READY_DIR = BASE_DIR / "ready"
FINAL_DIR = BASE_DIR / "final"
DEFAULT_ENCODER = "libx264"
ENCODER_FALLBACKS = ["libx264", "h264_nvenc", "h264_qsv", "h264_amf"]
TARGET_WIDTH = 1080
TARGET_HEIGHT = 1920
HOOK_FONT_SIZE = 64
HOOK_MARGIN_TOP = 320
HOOK_OUTLINE = 3
TEXT_FONT_CANDIDATES = [
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\segoeui.ttf",
]
EMOJI_FONT_CANDIDATES = [
    r"C:\Windows\Fonts\seguiemj.ttf",
    r"C:\Windows\Fonts\seguisym.ttf",
]


def _is_emoji_cp(cp):
    # Covers common emoji ranges + symbols rendered as emoji; includes modifiers/selectors.
    return (
        0x1F000 <= cp <= 0x1FAFF  # pictographs, symbols, supplemental
        or 0x2600 <= cp <= 0x27BF  # misc symbols / dingbats
        or 0x2300 <= cp <= 0x23FF  # misc technical (some emoji)
        or 0x2B00 <= cp <= 0x2BFF  # arrows/symbols
        or 0x1F1E6 <= cp <= 0x1F1FF  # flags
        or 0x1F3FB <= cp <= 0x1F3FF  # skin tones
        or cp in (0x200D, 0xFE0F, 0xFE0E, 0x20E3)  # joiner/selectors/keycap
        or 0xE0020 <= cp <= 0xE007F  # tag sequences
    )


def _is_emoji_base(cp):
    return _is_emoji_cp(cp) and cp not in (0x200D, 0xFE0F, 0xFE0E, 0x20E3) and not (0x1F3FB <= cp <= 0x1F3FF)


def split_hook_segments(text):
    """Split text into [('text', str), ('emoji', str)] preserving order."""
    segments = []
    buf = []
    buf_kind = None
    chars = list(text)
    i = 0
    while i < len(chars):
        ch = chars[i]
        cp = ord(ch)
        if _is_emoji_base(cp) or (buf_kind == "emoji" and cp in (0x200D, 0xFE0F, 0xFE0E, 0x20E3) or (0x1F3FB <= cp <= 0x1F3FF)):
            # Start/continue emoji cluster.
            if buf_kind != "emoji":
                if buf:
                    segments.append((buf_kind, "".join(buf)))
                buf = [ch]
                buf_kind = "emoji"
            else:
                buf.append(ch)
            # Consume continuation of an emoji sequence (ZWJ chains, skin tones, variation selectors, keycap combining).
            i += 1
            while i < len(chars):
                ncp = ord(chars[i])
                if ncp in (0xFE0F, 0xFE0E, 0x20E3) or (0x1F3FB <= ncp <= 0x1F3FF):
                    buf.append(chars[i])
                    i += 1
                    continue
                if ncp == 0x200D:
                    # ZWJ: include joiner and next emoji char(s) if present.
                    buf.append(chars[i])
                    i += 1
                    if i < len(chars):
                        # consume next base emoji + its modifiers
                        buf.append(chars[i])
                        i += 1
                        while i < len(chars) and (ord(chars[i]) in (0xFE0F, 0xFE0E, 0x20E3) or (0x1F3FB <= ord(chars[i]) <= 0x1F3FF)):
                            buf.append(chars[i])
                            i += 1
                    continue
                break
            continue
        else:
            if buf_kind != "text":
                if buf:
                    segments.append((buf_kind, "".join(buf)))
                buf = [ch]
                buf_kind = "text"
            else:
                buf.append(ch)
            i += 1
    if buf:
        segments.append((buf_kind, "".join(buf)))
    # Merge adjacent same-kind segments (defensive)
    merged = []
    for kind, s in segments:
        if not s:
            continue
        if merged and merged[-1][0] == kind:
            merged[-1] = (kind, merged[-1][1] + s)
        else:
            merged.append((kind, s))
    return merged


def _load_font(candidates, size):
    from PIL import ImageFont

    for path in candidates:
        try:
            return ImageFont.truetype(path, size=size)
        except Exception:
            continue
    return ImageFont.load_default()


def _measure_text(draw, text, font):
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1], bbox


def render_hook_png(text, out_path):
    from PIL import Image, ImageDraw

    img = Image.new("RGBA", (TARGET_WIDTH, TARGET_HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    text_font = _load_font(TEXT_FONT_CANDIDATES, HOOK_FONT_SIZE)
    emoji_font = _load_font(EMOJI_FONT_CANDIDATES, HOOK_FONT_SIZE)

    segments = split_hook_segments(text)
    if not segments:
        segments = [("text", text)]

    # Measure total width and max height.
    total_width = 0
    max_h = 0
    measurements = []
    for kind, seg in segments:
        font = emoji_font if kind == "emoji" else text_font
        # For emoji, embedded_color measurement can be quirky; use textbbox.
        bbox = draw.textbbox((0, 0), seg, font=font, embedded_color=(kind == "emoji"))
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        measurements.append((kind, seg, font, w, h, bbox))
        total_width += w
        if h > max_h:
            max_h = h

    x = max(0, (TARGET_WIDTH - total_width) // 2)
    y = HOOK_MARGIN_TOP

    # Draw text segments with outline; emoji segments in native color.
    # First pass: outlines for text only.
    for kind, seg, font, w, h, bbox in measurements:
        if kind == "text":
            # Draw outline by offsetting.
            for dx in range(-HOOK_OUTLINE, HOOK_OUTLINE + 1):
                for dy in range(-HOOK_OUTLINE, HOOK_OUTLINE + 1):
                    if dx * dx + dy * dy > HOOK_OUTLINE * HOOK_OUTLINE:
                        continue
                    if dx == 0 and dy == 0:
                        continue
                    draw.text((x + dx, y + dy), seg, font=font, fill=(0, 0, 0, 255))
            draw.text((x, y), seg, font=font, fill=(255, 255, 255, 255))
        else:
            # Emoji: draw with embedded color. Add a subtle dark shadow for readability.
            shadow_off = max(1, HOOK_OUTLINE // 2)
            # Shadow: render emoji as mask-like by drawing black behind with slight offset.
            # Pillow embedded_color ignores fill; shadow is approximated by drawing again offset on a temp layer.
            try:
                shadow = Image.new("RGBA", (TARGET_WIDTH, TARGET_HEIGHT), (0, 0, 0, 0))
                sdraw = ImageDraw.Draw(shadow)
                sdraw.text((x + shadow_off, y + shadow_off), seg, font=font, embedded_color=True)
                # tint shadow to black semi-transparent
                alpha = shadow.split()[3]
                black = Image.new("RGBA", shadow.size, (0, 0, 0, 160))
                img.paste(black, (0, 0), alpha)
            except Exception:
                pass
            draw.text((x, y), seg, font=font, embedded_color=True)
        x += w

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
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
    # Overlay full-frame transparent PNG (text + full-color emoji) onto video.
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
    parser.add_argument("video", help="Path to rendered video (e.g. ready\\clip.mp4)")
    parser.add_argument("hook", nargs="?", help="Hook text to burn at top/upper-third")
    parser.add_argument("--encoder", default=DEFAULT_ENCODER, help="ffmpeg video encoder (default: libx264)")
    parser.add_argument("-o", "--output", help="Output path (default: final\\<name>_hook.mp4)")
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
