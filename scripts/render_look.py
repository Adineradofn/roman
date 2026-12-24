"""Subtitle and background renderer shared by the Preview page and automatic runs."""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

TARGET_WIDTH = 1080
TARGET_HEIGHT = 1920
DEFAULT_FONT_SIZE = 42
CAPTION_MARGIN_V = 680
MARGIN_MIN = 40
MARGIN_MAX = TARGET_HEIGHT - 40
RENDER_TIMEOUT = 900
READ_MIN_SECONDS = 1.2
READ_CHARS_PER_SECOND = 15.0
READ_MAX_CHARS = 42
READ_MAX_PAUSE = 0.8
READ_TAIL = 0.35
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0

BACKGROUND_NONE = "none"
BACKGROUND_KEEP = "keep"
BACKGROUND_BLUR = "blur"
BACKGROUNDS = (BACKGROUND_NONE, BACKGROUND_KEEP, BACKGROUND_BLUR)

ENCODER_FLAGS = {
    "libx264": ["-preset", "veryfast", "-crf", "23"],
    "h264_nvenc": ["-preset", "p4", "-rc", "vbr", "-cq", "23", "-b:v", "0"],
    "h264_qsv": ["-preset", "medium", "-global_quality", "23"],
    "h264_amf": ["-quality", "balanced", "-rc", "cqp", "-qp_i", "23", "-qp_p", "23"],
}


def resolve_background(background, layout=None):
    """Return a valid background, falling back to the older layout setting."""
    value = str(background or "").strip().lower()
    if value in BACKGROUNDS:
        return value
    return BACKGROUND_NONE if str(layout or "").strip().lower() == "center_crop" else BACKGROUND_BLUR


def target_dimensions(orientation):
    if str(orientation or "vertical").lower() == "horizontal":
        return TARGET_HEIGHT, TARGET_WIDTH
    return TARGET_WIDTH, TARGET_HEIGHT


def clamp_margin(margin_v):
    try:
        return max(MARGIN_MIN, min(MARGIN_MAX, int(margin_v)))
    except (TypeError, ValueError):
        return CAPTION_MARGIN_V


def format_ass_timestamp(seconds):
    centiseconds = max(0, int(round(float(seconds) * 100)))
    hours, remainder = divmod(centiseconds, 360_000)
    minutes, remainder = divmod(remainder, 6_000)
    secs, centis = divmod(remainder, 100)
    return f"{hours:d}:{minutes:02d}:{secs:02d}.{centis:02d}"


def is_noise(text):
    return not any(ch.isalnum() for ch in text)


def sanitize_subtitle_text(text):
    value = str(text or "").replace("\r", " ").replace("\n", " ").replace("\t", " ")
    value = re.sub(r"[^\S ]+", " ", value, flags=re.UNICODE)
    value = re.sub(r"\s+", " ", value).strip()
    return re.sub(r"[\x00-\x1f\x7f]", "", value)


def reading_time(text):
    return max(READ_MIN_SECONDS, len(text) / READ_CHARS_PER_SECOND)


def readable_bursts(bursts, duration=None):
    """Return captions that stay up long enough to read.

    Captions still start with the voice. Each one is held into the pause after
    it, and captions with no time to hold are joined with a neighbour.
    """
    cues = []
    for burst in sorted(bursts, key=lambda b: float(b["start"])):
        text = sanitize_subtitle_text(burst.get("text", ""))
        if text and not is_noise(text):
            cues.append({"start": float(burst["start"]), "end": float(burst["end"]), "text": text})
    if not cues:
        return []
    limit = float(duration) if duration else cues[-1]["end"] + READ_MIN_SECONDS

    def shortage(index):
        stop = cues[index + 1]["start"] if index + 1 < len(cues) else limit
        return reading_time(cues[index]["text"]) - (stop - cues[index]["start"])

    def can_join(index):
        if index < 0 or index + 1 >= len(cues):
            return False
        first, second = cues[index], cues[index + 1]
        return (
            second["start"] - first["end"] <= READ_MAX_PAUSE
            and len(first["text"]) + 1 + len(second["text"]) <= READ_MAX_CHARS
        )

    blocked = set()
    while True:
        short = [(shortage(i), i) for i in range(len(cues)) if cues[i]["start"] not in blocked]
        short = [item for item in short if item[0] > 0.01]
        if not short:
            break
        _, index = max(short)
        options = [i for i in (index - 1, index) if can_join(i)]
        if not options:
            blocked.add(cues[index]["start"])
            continue
        left = min(options, key=lambda i: (cues[i + 1]["start"] - cues[i]["end"], len(cues[i]["text"]) + len(cues[i + 1]["text"])))
        first, second = cues[left], cues.pop(left + 1)
        cues[left] = {
            "start": first["start"],
            "end": max(first["end"], second["end"]),
            "text": f"{first['text']} {second['text']}",
        }
        blocked.clear()

    result = []
    for index, cue in enumerate(cues):
        stop = cues[index + 1]["start"] if index + 1 < len(cues) else limit
        end = min(stop, max(cue["end"] + READ_TAIL, cue["start"] + reading_time(cue["text"])))
        if end > cue["start"]:
            result.append({"start": round(cue["start"], 3), "end": round(end, 3), "text": cue["text"]})
    return result


def build_ass(bursts, font_size, margin_v, width, height):
    """Build .ass captions. margin_v is always given for a 1920px tall frame."""
    margin = clamp_margin(margin_v)
    if height != TARGET_HEIGHT:
        margin = max(MARGIN_MIN, int(round(margin * height / TARGET_HEIGHT)))
    lines = [
        "[Script Info]",
        "Title: clip subtitles",
        "ScriptType: v4.00+",
        f"PlayResX: {width}",
        f"PlayResY: {height}",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, "
        "ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
        "MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,Arial,{int(font_size)},"
        "&H00FFFFFF,&H000000FF,&H00000000,&H00000000,"
        f"-1,0,0,0,100,100,0,0,1,2,0,2,20,20,{margin},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for burst in bursts:
        text = sanitize_subtitle_text(burst.get("text", ""))
        if not text or is_noise(text):
            continue
        start = format_ass_timestamp(burst["start"])
        end = format_ass_timestamp(burst["end"])
        lines.append(f"Dialogue: 0,{start},{end},Default,,0,0,0,,{text}")
    return "\n".join(lines) + "\n"


def build_filter(background, width, height, ass_name=None):
    """Return the filter graph that places the clip on the target frame."""
    fit = f"scale={width}:{height}:force_original_aspect_ratio=decrease:force_divisible_by=2"
    fill = f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}"
    if background == BACKGROUND_BLUR:
        small_w, small_h = width // 4, height // 4
        graph = (
            f"[0:v]split=2[a][b];"
            f"[a]scale={small_w}:{small_h}:force_original_aspect_ratio=increase,crop={small_w}:{small_h},"
            f"gblur=sigma=5,scale={width}:{height}:flags=bilinear,setsar=1[bg];"
            f"[b]{fit},setsar=1[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2"
        )
    elif background == BACKGROUND_NONE:
        graph = f"[0:v]{fill}"
    else:
        graph = f"[0:v]{fit},pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=black"
    if ass_name:
        graph += f",subtitles={ass_name}"
    return graph + ",setsar=1,format=yuv420p[v]"


def render_look(source, bursts, output, *, background, margin_v, font_size, orientation, encoder="libx264"):
    """Render source with subtitles and background. Returns (ok, error)."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return False, "ffmpeg not found on PATH"
    source = Path(source).resolve()
    output = Path(output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    width, height = target_dimensions(orientation)
    ass_path = output.parent / f"_roman_{os.getpid()}.ass"
    part_path = output.parent / f"_roman_{os.getpid()}.part"
    background = resolve_background(background)
    error = "no output"
    try:
        if bursts:
            ass_path.write_text(build_ass(bursts, font_size, margin_v, width, height), encoding="utf-8")
        graph = build_filter(background, width, height, ass_path.name if bursts else None)
        for name in dict.fromkeys((encoder, "libx264")):
            command = [
                ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                "-i", str(source), "-filter_complex", graph,
                "-map", "[v]", "-map", "0:a?",
                "-c:v", name, *ENCODER_FLAGS.get(name, ENCODER_FLAGS["libx264"]),
                "-c:a", "copy", "-movflags", "+faststart", "-f", "mp4", part_path.name,
            ]
            try:
                result = subprocess.run(
                    command, cwd=str(output.parent), capture_output=True, text=True,
                    encoding="utf-8", errors="replace", timeout=RENDER_TIMEOUT,
                    creationflags=CREATE_NO_WINDOW,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                error = str(exc)
                continue
            if result.returncode == 0 and part_path.exists() and part_path.stat().st_size > 0:
                os.replace(part_path, output)
                return True, ""
            detail = (result.stderr or "").strip().splitlines()
            error = " | ".join(detail[-3:]) if detail else "no output"
        return False, error
    except OSError as exc:
        return False, str(exc)
    finally:
        ass_path.unlink(missing_ok=True)
        part_path.unlink(missing_ok=True)


def cut_paths(cut_dir, clip_id):
    return Path(cut_dir) / f"{clip_id}.mp4", Path(cut_dir) / f"{clip_id}.json"


def read_cut(cut_dir, clip_id):
    """Return the saved cut data, or None unless both video and data exist."""
    video, data_path = cut_paths(cut_dir, clip_id)
    try:
        if not video.is_file() or video.stat().st_size == 0:
            return None
        data = json.loads(data_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("bursts"), list):
        return None
    return data
