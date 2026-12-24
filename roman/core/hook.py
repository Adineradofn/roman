from __future__ import annotations

import subprocess
from pathlib import Path

from ..config import log
from .binaries import require_binaries

TARGET_WIDTH = 1080
TARGET_HEIGHT = 1920
DEFAULT_HOOK_FONT_SIZE = 64
DEFAULT_HOOK_MARGIN_TOP = 320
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
ENCODER_FALLBACKS = ["libx264", "h264_nvenc", "h264_qsv", "h264_amf"]


def _is_emoji_cp(cp: int) -> bool:
    return (
        0x1F000 <= cp <= 0x1FAFF
        or 0x2600 <= cp <= 0x27BF
        or 0x2300 <= cp <= 0x23FF
        or 0x2B00 <= cp <= 0x2BFF
        or 0x1F1E6 <= cp <= 0x1F1FF
        or 0x1F3FB <= cp <= 0x1F3FF
        or cp in (0x200D, 0xFE0F, 0xFE0E, 0x20E3)
        or 0xE0020 <= cp <= 0xE007F
    )


def _is_emoji_base(cp: int) -> bool:
    return _is_emoji_cp(cp) and cp not in (0x200D, 0xFE0F, 0xFE0E, 0x20E3) and not (0x1F3FB <= cp <= 0x1F3FF)


def split_hook_segments(text: str) -> list[tuple[str, str]]:
    segments: list[tuple[str, str]] = []
    buf: list[str] = []
    buf_kind: str | None = None
    chars = list(text)
    i = 0
    while i < len(chars):
        ch = chars[i]
        cp = ord(ch)
        if _is_emoji_base(cp) or (buf_kind == "emoji" and (cp in (0x200D, 0xFE0F, 0xFE0E, 0x20E3) or 0x1F3FB <= cp <= 0x1F3FF)):
            if buf_kind != "emoji":
                if buf:
                    segments.append((buf_kind, "".join(buf)))
                buf = [ch]
                buf_kind = "emoji"
            else:
                buf.append(ch)
            i += 1
            while i < len(chars):
                ncp = ord(chars[i])
                if ncp in (0xFE0F, 0xFE0E, 0x20E3) or 0x1F3FB <= ncp <= 0x1F3FF:
                    buf.append(chars[i])
                    i += 1
                    continue
                if ncp == 0x200D:
                    buf.append(chars[i])
                    i += 1
                    if i < len(chars):
                        buf.append(chars[i])
                        i += 1
                        while i < len(chars) and (ord(chars[i]) in (0xFE0F, 0xFE0E, 0x20E3) or 0x1F3FB <= ord(chars[i]) <= 0x1F3FF):
                            buf.append(chars[i])
                            i += 1
                    continue
                break
            continue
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
    merged: list[tuple[str, str]] = []
    for kind, s in segments:
        if not s:
            continue
        if merged and merged[-1][0] == kind:
            merged[-1] = (kind, merged[-1][1] + s)
        else:
            merged.append((kind, s))
    return merged


def _load_font(candidates: list[str], size: int):
    from PIL import ImageFont

    for path in candidates:
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def render_hook_png(
    text: str,
    out_path: Path,
    *,
    font_size: int = DEFAULT_HOOK_FONT_SIZE,
    margin_top: int = DEFAULT_HOOK_MARGIN_TOP,
) -> Path:
    from PIL import Image, ImageDraw

    img = Image.new("RGBA", (TARGET_WIDTH, TARGET_HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    text_font = _load_font(TEXT_FONT_CANDIDATES, font_size)
    emoji_font = _load_font(EMOJI_FONT_CANDIDATES, font_size)
    segments = split_hook_segments(text) or [("text", text)]
    measurements = []
    total_width = 0
    max_h = 0
    for kind, seg in segments:
        font = emoji_font if kind == "emoji" else text_font
        bbox = draw.textbbox((0, 0), seg, font=font, embedded_color=(kind == "emoji"))
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        measurements.append((kind, seg, font, w, h))
        total_width += w
        max_h = max(max_h, h)
    safe_top = max(0, min(int(margin_top), TARGET_HEIGHT - max_h - 20))
    x = max(0, (TARGET_WIDTH - total_width) // 2)
    y = safe_top
    for kind, seg, font, w, _h in measurements:
        if kind == "text":
            for dx in range(-HOOK_OUTLINE, HOOK_OUTLINE + 1):
                for dy in range(-HOOK_OUTLINE, HOOK_OUTLINE + 1):
                    if dx * dx + dy * dy > HOOK_OUTLINE * HOOK_OUTLINE or (dx == 0 and dy == 0):
                        continue
                    draw.text((x + dx, y + dy), seg, font=font, fill=(0, 0, 0, 255))
            draw.text((x, y), seg, font=font, fill=(255, 255, 255, 255))
        else:
            shadow_off = max(1, HOOK_OUTLINE // 2)
            try:
                shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
                ImageDraw.Draw(shadow).text((x + shadow_off, y + shadow_off), seg, font=font, embedded_color=True)
                alpha = shadow.split()[3]
                black = Image.new("RGBA", img.size, (0, 0, 0, 160))
                img.paste(black, (0, 0), alpha)
            except Exception:
                pass
            draw.text((x, y), seg, font=font, embedded_color=True)
        x += w
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    return out_path


def build_command(ffmpeg: str, video_path: Path, overlay_path: Path, output_path: Path, encoder: str) -> list[str]:
    return [
        ffmpeg, "-y",
        "-i", str(video_path),
        "-i", str(overlay_path),
        "-filter_complex", "[0:v][1:v]overlay=0:0[v]",
        "-map", "[v]",
        "-map", "0:a?",
        "-c:v", encoder,
        "-preset", "veryfast",
        "-crf", "23",
        "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        "-movflags", "+faststart",
        str(output_path),
    ]


def resolve_output_path(output_path: Path, force: bool = False) -> Path:
    if force or not output_path.exists():
        return output_path
    n = 1
    while True:
        candidate = output_path.with_name(f"{output_path.stem}_{n}{output_path.suffix}")
        if not candidate.exists():
            return candidate
        n += 1


def apply_hook(
    video_path: Path,
    hook_text: str,
    output_path: Path,
    *,
    config: dict | None = None,
    force: bool = False,
) -> Path:
    ffmpeg, _ = require_binaries()
    text = (hook_text or "").strip()
    if not text:
        raise ValueError("Hook text is empty")
    video_path = Path(video_path)
    output_path = resolve_output_path(Path(output_path), force=force)
    overlay_path = output_path.with_suffix(".hook.png")
    options = config or {}
    configured = str(options.get("ffmpeg_encoder") or "libx264")
    encoders = [configured] + [e for e in ENCODER_FALLBACKS if e != configured]
    try:
        render_hook_png(
            text,
            overlay_path,
            font_size=int(options.get("hook_font_size", DEFAULT_HOOK_FONT_SIZE)),
            margin_top=int(options.get("hook_safe_zone_top", DEFAULT_HOOK_MARGIN_TOP)),
        )
        last_error = "unknown ffmpeg error"
        for encoder in encoders:
            log(f"Rendering hook with encoder={encoder}: {video_path.name}")
            result = subprocess.run(
                build_command(str(ffmpeg), video_path, overlay_path, output_path, encoder),
                capture_output=True,
                text=True,
                timeout=900,
            )
            if result.returncode == 0 and output_path.exists() and output_path.stat().st_size > 0:
                return output_path
            output_path.unlink(missing_ok=True)
            detail = (result.stderr or "").strip().splitlines()
            last_error = detail[-1] if detail else f"ffmpeg exited {result.returncode}"
            log(f"ERROR: hook render failed with {encoder}: {last_error}")
        raise RuntimeError(last_error)
    finally:
        overlay_path.unlink(missing_ok=True)
