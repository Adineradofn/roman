"""Subtitle and background renderer shared by the Preview page and automatic runs."""

import difflib
import functools
import json
import math
import os
import re
import shutil
import subprocess
import threading
from pathlib import Path

try:
    import fonts
    import runtime
    from hook_image import HOOK_FONT_SIZE, draw_hook, image_pad
except ImportError:
    from scripts import fonts, runtime
    from scripts.hook_image import HOOK_FONT_SIZE, draw_hook, image_pad

TARGET_WIDTH = 1080
TARGET_HEIGHT = 1920
RESOLUTIONS = ("720p", "1080p", "1440p", "4k")
RESOLUTION_SHORT = {"720p": 720, "1080p": 1080, "1440p": 1440, "4k": 2160}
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
HOOK_TOP = 320
HOOK_TOP_MIN = 40
HOOK_TOP_MAX = 1700
HOOK_FADE = 0.5
HOOK_SECONDS_MIN = 0.5
HOOK_SECONDS_MAX = 600
HOOK_MAX_CHARS = 150
ARIAL_LINE = (1854 + 434) / 2048
FALL_SECONDS = {"none": 0, "fast": 0.15, "slow": 0.4}
FALL_SHARE = 0.25
FALL_DISTANCE = 60
STYLE_KEYS = {
    "font": "subtitle_font", "hook_font": "hook_font", "fall_in": "subtitle_fall_in", "fall_out": "subtitle_fall_out",
    "color": "subtitle_color", "outline": "subtitle_outline", "highlight": "subtitle_highlight",
    "hook_color": "hook_color", "caption_style": "subtitle_caption_style",
}
CAPTION_STYLES = ("classic", "pop", "box")
PROXY_DIR = Path(__file__).resolve().parent.parent / "data" / "proxies"
SIZES = {
    "size": {"key": "subtitle_font_size", "least": 24, "most": 120, "standard": DEFAULT_FONT_SIZE},
    "hook_size": {"key": "hook_font_size", "least": 32, "most": 160, "standard": HOOK_FONT_SIZE},
}
OUTLINES = {"thin": 2, "medium": 4, "thick": 7}
WHITE = "#ffffff"
FACE_MIN, FACE_MAX, FACE_BOX_MIN = 0.3, 0.45, 0.03
SPLIT_MIN = 0.25
TRIM_LEAST = 1.0
ZOOM_LEAST, ZOOM_MOST, ZOOM_STANDARD, ZOOM_SOFT = 1.1, 4.0, 1.5, 2.5
ZOOM_SECONDS_MIN, ZOOM_RAMP, ZOOM_LIMIT = 0.4, 0.35, 20
SOUND_FORMAT = "aresample=async=1:first_pts=0,aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo"
_cut_data_lock = threading.Lock()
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


@functools.lru_cache(maxsize=1)
def detect_gpu_encoder():
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return ""
    kwargs = {"capture_output": True, "text": True, "encoding": "utf-8", "errors": "replace", "timeout": 15}
    if os.name == "nt":
        kwargs["creationflags"] = CREATE_NO_WINDOW
    try:
        listed = subprocess.run([ffmpeg, "-hide_banner", "-encoders"], **kwargs).stdout or ""
    except (OSError, subprocess.TimeoutExpired):
        return ""
    for enc in ("h264_nvenc", "h264_qsv", "h264_amf"):
        if enc not in listed:
            continue
        try:
            probe = subprocess.run(
                [ffmpeg, "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=256x256:d=0.05", "-frames:v", "1", "-c:v", enc, "-f", "null", "-"],
                **kwargs,
            )
            if probe.returncode == 0:
                return enc
        except (OSError, subprocess.TimeoutExpired):
            continue
    return ""


def resolve_background(background, layout=None):
    """Return a valid background, falling back to the older layout setting."""
    value = str(background or "").strip().lower()
    if value in BACKGROUNDS:
        return value
    return BACKGROUND_NONE if str(layout or "").strip().lower() == "center_crop" else BACKGROUND_BLUR


def clean_resolution(resolution):
    val = str(resolution or "1080p").strip().lower()
    return val if val in RESOLUTION_SHORT else "1080p"


def target_dimensions(orientation, resolution="1080p"):
    short = RESOLUTION_SHORT[clean_resolution(resolution)]
    long_side = round(short * 16 / 9)
    long_side += long_side % 2
    if str(orientation or "vertical").lower() == "horizontal":
        return long_side, short
    return short, long_side


def clamp_margin(margin_v):
    try:
        return max(MARGIN_MIN, min(MARGIN_MAX, int(margin_v)))
    except (TypeError, ValueError):
        return CAPTION_MARGIN_V


def clean_hook(hook, top=HOOK_TOP, seconds=0):
    """Return a valid hook. seconds is how long it stays; 0 means until the end."""
    hook = hook if isinstance(hook, dict) else {}
    rows = [sanitize_subtitle_text(row) for row in str(hook.get("text") or "").replace("\r", "").split("\n")]
    try:
        top = int(hook.get("top", top))
    except (TypeError, ValueError):
        top = HOOK_TOP
    try:
        seconds = float(hook.get("seconds", seconds))
    except (TypeError, ValueError):
        seconds = 0
    if not 0 < seconds < float("inf"):
        seconds = 0
    try:
        rotate = float(hook.get("rotate", 0))
    except (TypeError, ValueError):
        rotate = 0.0
    if not math.isfinite(rotate):
        rotate = 0.0
    rotate = round(max(-180.0, min(180.0, rotate)), 1)
    result = {
        "text": "\n".join(row for row in rows if row)[:HOOK_MAX_CHARS].strip(),
        "top": max(HOOK_TOP_MIN, min(HOOK_TOP_MAX, top)),
        "seconds": round(max(HOOK_SECONDS_MIN, min(HOOK_SECONDS_MAX, seconds)), 2) if seconds else 0,
    }
    if abs(rotate) >= 0.1:
        result["rotate"] = rotate
    if hook.get("x") is not None:
        try:
            xv = float(hook["x"])
            if math.isfinite(xv):
                xv = round(max(0.05, min(0.95, xv)), 3)
                if abs(xv - 0.5) >= 0.005:
                    result["x"] = xv
        except (TypeError, ValueError):
            pass
    align = str(hook.get("align") or "center").lower()
    if align in ("left", "right"):
        result["align"] = align
    outline = str(hook.get("outline") or "medium").lower()
    if outline in ("none", "thin", "thick"):
        result["outline"] = outline
    if hook.get("bold") is False:
        result["bold"] = False
    if hook.get("start") is not None:
        try:
            sv = float(hook["start"])
            if math.isfinite(sv) and sv > 0.05:
                result["start"] = round(min(HOOK_SECONDS_MAX, sv), 2)
        except (TypeError, ValueError):
            pass
    if hook.get("box") is True:
        result["box"] = True
    return result


def clean_face(face, box=None, game=50, split=None):
    """Return a valid face cam choice. box is [x, y, width, height] as parts of the picture, or None.

    split is the part of the height that the face gets; None lets the shape of the box decide.
    """
    face = face if isinstance(face, dict) else {}
    if face.get("box"):
        split = face.get("split")
    try:
        x, y, w, h = (float(value) for value in (face.get("box") or box))
        x, y = max(0.0, x), max(0.0, y)
        w, h = min(w, 1 - x), min(h, 1 - y)
        box = [round(value, 4) for value in (x, y, w, h)] if min(w, h) >= FACE_BOX_MIN else None
    except (TypeError, ValueError):
        box = None
    try:
        game = round(max(0, min(100, float(face.get("game", game)))), 1)
        game = 50 if math.isnan(float(face.get("game", game))) else game
    except (TypeError, ValueError):
        game = 50
    try:
        split = round(max(SPLIT_MIN, min(1 - SPLIT_MIN, float(split))), 4) if 0 < float(split) < 1 else None
    except (TypeError, ValueError):
        split = None
    return {"on": bool(face.get("on")) and box is not None, "box": box, "game": game, "split": split}


def _crop(x, y, w, h, ratio, side=0.5):
    """The largest part of a rectangle with this shape, in even pixels. side moves it from left (0) to right (1)."""
    if w / h > ratio:
        x, w = x + (w - h * ratio) * side, h * ratio
    else:
        y, h = y + (h - w / ratio) / 2, w / ratio
    return [2 * math.floor(value / 2) for value in (x, y, w, h)]


def face_layout(face, source_width, source_height, width, height, frame_zoom=None):
    """Where the face and the game come from, and how tall the face is at the top of the video."""
    x, y, w, h = (part * side for part, side in zip(face["box"], (source_width, source_height) * 2))
    share = face.get("split")
    top = 2 * math.floor((share * height if share else max(FACE_MIN * height, min(FACE_MAX * height, width * h / w))) / 2)
    gx, gy, gw, gh = _crop(0, 0, source_width, source_height, width / (height - top), face["game"] / 100)
    fz = clean_frame_zoom(frame_zoom)
    if fz["scale"] > 1.005:
        zw = max(2, 2 * math.floor((gw / fz["scale"]) / 2))
        zh = max(2, 2 * math.floor((gh / fz["scale"]) / 2))
        zx = 2 * math.floor((gx + (gw - zw) * fz["x"]) / 2)
        zy = 2 * math.floor((gy + (gh - zh) * fz["y"]) / 2)
        game = [zx, zy, zw, zh]
    else:
        game = [gx, gy, gw, gh]
    return {
        "top": top,
        "face": _crop(x, y, w, h, width / top),
        "game": game,
    }


@functools.lru_cache(maxsize=512)
def _picture_size_cached(path_str, _mtime_ns, _size):
    ffprobe = shutil.which("ffprobe") or "ffprobe"
    result = subprocess.run(
        [ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path_str],
        capture_output=True, text=True, timeout=60, creationflags=CREATE_NO_WINDOW,
    )
    width, height = result.stdout.split()[0].split(",")[:2]
    return int(width), int(height)


def picture_size(source):
    path = Path(source)
    try:
        st = path.stat()
        return _picture_size_cached(str(path.resolve()), st.st_mtime_ns, st.st_size)
    except OSError:
        ffprobe = shutil.which("ffprobe") or "ffprobe"
        result = subprocess.run(
            [ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(source)],
            capture_output=True, text=True, timeout=60, creationflags=CREATE_NO_WINDOW,
        )
        width, height = result.stdout.split()[0].split(",")[:2]
        return int(width), int(height)


@functools.lru_cache(maxsize=512)
def _video_details_cached(path_str, _mtime_ns, _size):
    ffprobe = shutil.which("ffprobe") or "ffprobe"
    result = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "stream=codec_type,r_frame_rate:format=duration", "-of", "json", path_str],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, creationflags=CREATE_NO_WINDOW,
    )
    found = json.loads(result.stdout or "{}")
    streams = found.get("streams") or []
    rate = next((stream["r_frame_rate"] for stream in streams if stream.get("codec_type") == "video"), "30/1")
    return {
        "rate": rate, "duration": float((found.get("format") or {}).get("duration") or 0),
        "sound": any(stream.get("codec_type") == "audio" for stream in streams),
    }


def video_details(source):
    """Return the frame rate (as text), the length in seconds and whether there is sound."""
    path = Path(source)
    try:
        st = path.stat()
        return dict(_video_details_cached(str(path.resolve()), st.st_mtime_ns, st.st_size))
    except OSError:
        ffprobe = shutil.which("ffprobe") or "ffprobe"
        result = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "stream=codec_type,r_frame_rate:format=duration", "-of", "json", str(source)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, creationflags=CREATE_NO_WINDOW,
        )
        found = json.loads(result.stdout or "{}")
        streams = found.get("streams") or []
        rate = next((stream["r_frame_rate"] for stream in streams if stream.get("codec_type") == "video"), "30/1")
        return {
            "rate": rate, "duration": float((found.get("format") or {}).get("duration") or 0),
            "sound": any(stream.get("codec_type") == "audio" for stream in streams),
        }


def ensure_preview_proxy(source):
    """Build a lightweight 540p H.264 preview proxy for sources taller/wider than 1080p."""
    source = Path(source)
    if not source.is_file():
        return None
    try:
        width, height = picture_size(source)
        if min(width, height) <= 1080:
            return None
        st = source.stat()
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        return None
    PROXY_DIR.mkdir(parents=True, exist_ok=True)
    target = PROXY_DIR / f"{source.stem}_{st.st_mtime_ns}.mp4"
    if target.is_file() and target.stat().st_size > 0:
        return target
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return None
    part = target.with_name(f"_{target.name}.part")
    cmd = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(source), "-vf", "scale=-2:540",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "28",
        "-c:a", "copy", "-movflags", "+faststart", "-f", "mp4", str(part),
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=RENDER_TIMEOUT, creationflags=CREATE_NO_WINDOW)
        if result.returncode == 0 and part.is_file() and part.stat().st_size > 0:
            os.replace(part, target)
            return target
    except (OSError, subprocess.TimeoutExpired):
        pass
    finally:
        part.unlink(missing_ok=True)
    return None


def _number(value, least, most):
    """Return value as a number inside the limits, or None."""
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return max(least, min(most, value)) if math.isfinite(value) else None


def clean_trim(trim, duration):
    """Return the part of the clip to use as {start, end}, or None for the whole clip."""
    trim = trim if isinstance(trim, dict) else {}
    start, end = _number(trim.get("start", 0), 0, duration), _number(trim.get("end", duration), 0, duration)
    if start is None or end is None or end - start < min(TRIM_LEAST, duration):
        return None
    return None if start < 0.05 and end > duration - 0.05 else {"start": round(start, 2), "end": round(end, 2)}


def clean_cuts(cuts, duration, trim=None):
    """Return sorted, non-overlapping removed ranges inside trim."""
    start, end = (trim["start"], trim["end"]) if trim else (0.0, duration)
    found = []
    for item in cuts if isinstance(cuts, list) else []:
        if not isinstance(item, dict):
            continue
        left, right = _number(item.get("start"), start, end), _number(item.get("end"), start, end)
        if left is not None and right is not None and right - left >= 0.05:
            found.append([round(left, 2), round(right, 2)])
    merged = []
    for left, right in sorted(found):
        if merged and left <= merged[-1][1] + 0.01:
            merged[-1][1] = max(merged[-1][1], right)
        else:
            merged.append([left, right])
    kept = (end - start) - sum(right - left for left, right in merged)
    if kept < min(TRIM_LEAST, duration):
        return []
    return [{"start": left, "end": right} for left, right in merged]


def kept_ranges(start, end, cuts):
    """Return kept (start, end) intervals inside [start, end] after removing cuts."""
    result, cursor = [], float(start)
    for item in cuts or []:
        left, right = float(item["start"]), float(item["end"])
        if right <= cursor or left >= end:
            continue
        if left - cursor >= 0.05:
            result.append((round(cursor, 3), round(min(left, end), 3)))
        cursor = max(cursor, right)
    if end - cursor >= 0.05:
        result.append((round(cursor, 3), round(float(end), 3)))
    return result or [(round(float(start), 3), round(float(end), 3))]


def clean_zooms(zooms, duration):
    """Return valid zooms in order, without overlap. x and y are the middle, as parts of the picture."""
    clean = []
    for zoom in zooms if isinstance(zooms, list) else []:
        if not isinstance(zoom, dict):
            continue
        start, end = _number(zoom.get("start"), 0, duration), _number(zoom.get("end"), 0, duration)
        x, y = _number(zoom.get("x"), 0, 1), _number(zoom.get("y"), 0, 1)
        if None not in (start, end, x, y):
            amount = _number(zoom.get("amount", ZOOM_STANDARD), ZOOM_LEAST, ZOOM_MOST) or ZOOM_STANDARD
            entry = {"start": round(start, 2), "end": round(end, 2), "x": round(x, 4), "y": round(y, 4), "amount": round(amount, 2), "smooth": zoom.get("smooth") is not False}
            if zoom.get("kind") == "out":
                entry["kind"] = "out"
            clean.append(entry)
    result = []
    for zoom in sorted(clean, key=lambda item: item["start"]):
        if result:
            zoom["start"] = max(zoom["start"], result[-1]["end"])
        if zoom["end"] - zoom["start"] >= ZOOM_SECONDS_MIN:
            result.append(zoom)
    return result[:ZOOM_LIMIT]


def clean_voices(voices):
    """The choice to make music and game sound quieter. strength is how much of it goes away, in percent."""
    voices = voices if isinstance(voices, dict) else {}
    strength = _number(voices.get("strength", 80), 0, 100)
    return {"on": bool(voices.get("on")), "strength": round(80 if strength is None else strength)}


def played_part(data):
    """What is left of a cut after trimming and removing inner cuts, timed from the new start."""
    duration = float(data.get("duration") or 0)
    trim = clean_trim(data.get("trim"), duration)
    start, end = (trim["start"], trim["end"]) if trim else (0.0, duration)
    cuts = clean_cuts(data.get("cuts"), duration, trim)
    kept = kept_ranges(start, end, cuts)
    total = round(sum(stop - begin for begin, stop in kept), 3)

    def map_items(items, min_keep):
        if len(kept) == 1 and not trim:
            return items
        mapped = []
        for item in items:
            offset = 0.0
            for begin, stop in kept:
                part_len = stop - begin
                overlap_s, overlap_e = max(begin, item["start"]), min(stop, item["end"])
                if overlap_e - overlap_s >= min_keep:
                    moved = {**item, "start": round(offset + overlap_s - begin, 3), "end": round(offset + overlap_e - begin, 3)}
                    if item.get("words"):
                        moved["words"] = [round(offset + max(begin, at) - begin, 3) for at in item["words"]]
                    mapped.append(moved)
                offset += part_len
        return mapped

    captions = map_items(shown_captions(data), 0.1)
    zooms = map_items(clean_zooms(data.get("zooms"), duration), ZOOM_SECONDS_MIN)
    return {"start": start, "end": end, "trimmed": trim is not None, "cuts": cuts, "kept": kept, "duration": total, "captions": captions, "zooms": zooms}


def suggest_zooms(data, x, y):
    """Zooms for the longest stretches of speech, with calm parts between them."""
    duration = float(data.get("duration") or 0)
    speech = []
    for burst in sorted(data["bursts"], key=lambda item: item["start"]):
        if speech and burst["start"] - speech[-1][1] < 0.8:
            speech[-1][1] = max(speech[-1][1], float(burst["end"]))
        else:
            speech.append([float(burst["start"]), float(burst["end"])])
    chosen = []
    for start, end in sorted(speech, key=lambda part: part[0] - part[1]):
        end = min(end + 0.3, start + 5, duration)
        if end - start >= 1.2 and all(start - other["end"] >= 3 or other["start"] - end >= 3 for other in chosen):
            chosen.append({"start": start, "end": end, "x": x, "y": y, "amount": ZOOM_STANDARD, "smooth": True})
        if len(chosen) >= max(1, round(duration / 12)):
            break
    return clean_zooms(chosen, duration)


def clean_frame_zoom(frame_zoom):
    fz = frame_zoom if isinstance(frame_zoom, dict) else {}
    scale = _number(fz.get("scale", 1.0), 1.0, 3.0)
    x = _number(fz.get("x", 0.5), 0.0, 1.0)
    y = _number(fz.get("y", 0.5), 0.0, 1.0)
    return {"scale": round(1.0 if scale is None else scale, 2), "x": round(0.5 if x is None else x, 3), "y": round(0.5 if y is None else y, 3)}


def save_frame_zoom(cut_dir, clip_id, version, frame_zoom):
    return _update_cut(cut_dir, clip_id, version, lambda data: data.update(frame_zoom=clean_frame_zoom(frame_zoom)))


def zoom_filter(zooms, rate):
    """Return the filter that moves into the picture during each zoom, with exact positions so it never shakes."""
    top, _, bottom = str(rate).partition("/")
    size, middle = {"x": [], "y": []}, []
    for zoom in zooms:
        start, end = zoom["start"], zoom["end"]
        if zoom.get("kind") == "out":
            if zoom["smooth"]:
                span = max(0.05, end - start)
                middle.append(f"{zoom['amount'] - 1:.2f}*between(ld(0),{start:.2f},{end:.2f})*st(3,clip(({end:.2f}-ld(0))/{span:.3f},0,1))*ld(3)*(3-2*ld(3))")
            else:
                middle.append(f"{zoom['amount'] - 1:.2f}*between(ld(0),{start:.2f},{end:.2f})")
        else:
            ramp = min(ZOOM_RAMP, (end - start) / 3) if zoom["smooth"] else 0.001
            middle.append(f"{zoom['amount'] - 1:.2f}*st(3,clip(min(ld(0)-{start:.2f},{end:.2f}-ld(0))/{ramp:.3f},0,1))*ld(3)*(3-2*ld(3))")
        for axis in size:
            size[axis].append(f"{zoom[axis]:.4f}*between(ld(0),{start:.2f},{end:.2f})")
    begin = f"st(0,in*{bottom or 1}/{top});st(1,1+{'+'.join(middle)});"
    corner = {axis: f"{begin}st(2,{'+'.join(size[axis])});{'W' if axis == 'x' else 'H'}*(clip(ld(2)-0.5/ld(1),0,1-1/ld(1))" for axis in size}
    near = {axis: f"'{text})'" for axis, text in corner.items()}
    far = {axis: f"'{text}+1/ld(1))'" for axis, text in corner.items()}
    points = [(near, near), (far, near), (near, far), (far, far)]
    places = ":".join(f"x{index}={across['x']}:y{index}={down['y']}" for index, (across, down) in enumerate(points))
    return f"perspective={places}:interpolation=cubic:sense=source:eval=frame"


def sound_filter(details, seconds, voices=None, gain=0.0, input_label="[0:a:0]", voices_label=None):
    """Return the filter for the sound of one clip. voices is (input number, strength) of the voices-only sound."""
    if not details["sound"]:
        return f"anullsrc=r=48000:cl=stereo,atrim=end={seconds:.6f}[a]"
    ending = f"volume={gain:.2f}dB,alimiter=limit=0.95:level=0,apad,atrim=end={seconds:.6f}[a]"
    if not voices:
        return f"{input_label}{SOUND_FORMAT},{ending}"
    number, strength = voices
    only_label = voices_label or f"[{number}:a:0]"
    return (
        f"{input_label}{SOUND_FORMAT},volume={1 - strength / 100:.3f}[all];{only_label}{SOUND_FORMAT},volume={strength / 100:.3f}[only];"
        f"[all][only]amix=inputs=2:normalize=0:duration=first,{ending}"
    )


def clean_style(style=None):
    """Return a valid subtitle look. Empty, "none", "thin" and white are the standard look."""
    style = style if isinstance(style, dict) else {}
    path = {key: fonts.find(style.get(key)) for key in ("font", "hook_font")}
    fall = {key: str(style.get(key) or "none").lower() for key in ("fall_in", "fall_out")}
    result = {
        **{key: value.name if value else "" for key, value in path.items()},
        **{key: value if value in FALL_SECONDS else "none" for key, value in fall.items()},
        "color": _color(style.get("color")) or WHITE,
        "outline": style["outline"] if style.get("outline") in OUTLINES else "thin",
        "highlight": _color(style.get("highlight")),
        "hook_color": _color(style.get("hook_color")) or WHITE,
    }
    if style.get("caption_style") in CAPTION_STYLES and style.get("caption_style") != "classic":
        result["caption_style"] = style["caption_style"]
    return result


def clean_size(value, kind):
    """Return a valid text size for "size" (subtitles) or "hook_size"."""
    try:
        value = int(value)
    except (TypeError, ValueError):
        return SIZES[kind]["standard"]
    return value if 8 <= value <= 200 else SIZES[kind]["standard"]


def _color(value):
    """Return a color as #rrggbb, or an empty string."""
    value = str(value or "").strip().lower()
    return value if re.fullmatch(r"#[0-9a-f]{6}", value) else ""


def _ass_color(color):
    return f"&H{color[5:7]}{color[3:5]}{color[1:3]}&".upper()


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


def has_word_times(data):
    """False for clips cut before Roman saved when each word is spoken."""
    return any(burst.get("words") for burst in data["bursts"])


def _word_times(burst, text):
    times = burst.get("words")
    return [float(at) for at in times] if isinstance(times, list) and len(times) == len(text.split(" ")) else []


def move_word_times(caption, text):
    """When the words of an edited text are spoken: known words keep their time, others share the time between them."""
    times = caption.get("words") or []
    old, new = (value.lower().split(" ") for value in (caption["text"], text))
    if not times:
        return []
    known = {}
    for _, first, last, start, stop in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if last - first == stop - start:
            known.update(zip(range(start, stop), times[first:last]))
    known.setdefault(0, times[0])
    known[len(new)] = max(caption["end"], times[-1])
    marks = sorted(known)
    moved = []
    for first, last in zip(marks, marks[1:]):
        step = (known[last] - known[first]) / (last - first)
        moved += [round(known[first] + step * index, 3) for index in range(last - first)]
    return moved


def readable_bursts(bursts, duration=None):
    """Return captions that stay up long enough to read.

    Captions still start with the voice. Each one is held into the pause after
    it, and captions with no time to hold are joined with a neighbour.
    """
    cues = []
    for burst in sorted(bursts, key=lambda b: float(b["start"])):
        text = sanitize_subtitle_text(burst.get("text", ""))
        if text and not is_noise(text):
            cues.append({"start": float(burst["start"]), "end": float(burst["end"]), "text": text, "words": _word_times(burst, text)})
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
            "words": first["words"] + second["words"] if first["words"] and second["words"] else [],
        }
        blocked.clear()

    result = []
    for index, cue in enumerate(cues):
        stop = cues[index + 1]["start"] if index + 1 < len(cues) else limit
        end = min(stop, max(cue["end"] + READ_TAIL, cue["start"] + reading_time(cue["text"])))
        if end > cue["start"]:
            result.append({
                "start": round(cue["start"], 3), "end": round(end, 3), "text": cue["text"],
                **({"words": [round(at, 3) for at in cue["words"]]} if cue["words"] else {}),
            })
    return result


def all_captions(data):
    """Return every caption of a cut, including edited and hidden ones."""
    saved = data.get("captions")
    original = readable_bursts(data["bursts"], data.get("duration"))
    if not isinstance(saved, list):
        return original
    spoken = {caption["start"]: caption for caption in original if caption.get("words")}
    return [
        {**caption, "words": move_word_times(spoken[caption["start"]], caption["text"])} if caption["start"] in spoken else caption
        for caption in saved
    ]


def shown_captions(data):
    return [caption for caption in all_captions(data) if not caption.get("hidden")]


def caption_text(text):
    """Clean typed text and replace characters that .ass reads as commands."""
    return sanitize_subtitle_text(text).translate(str.maketrans("{}\\", "()/"))


def falling_parts(start, end, style, width, height, margin):
    """Split a caption into (start, end, .ass commands) parts that fall in and out.

    Each fall takes at most FALL_SHARE of the caption, so short ones stay readable.
    """
    limit = (end - start) * FALL_SHARE
    fall_in, fall_out = (round(1000 * min(FALL_SECONDS[style[key]], limit)) for key in ("fall_in", "fall_out"))
    x, y = f"{width / 2:g}", height - margin
    drop = round(FALL_DISTANCE * height / TARGET_HEIGHT)
    middle = round((start + end) / 2, 2)
    enter = f"{{\\move({x},{y - drop},{x},{y},0,{fall_in})\\fad({fall_in},0)}}"
    if not fall_out:
        return [(start, end, enter if fall_in else "")]
    begin = middle if fall_in else start
    length = round(1000 * (end - begin))
    leave = (begin, end, f"{{\\move({x},{y},{x},{y + drop},{length - fall_out},{length})\\fad(0,{fall_out})}}")
    return [(start, middle, enter), leave] if fall_in else [leave]


def highlighted_text(text, words, start, end, style):
    """Add .ass commands that color each word from the moment it is spoken until the next one."""
    parts = text.split(" ")
    if not style["highlight"] or len(words or []) != len(parts):
        return text
    normal, spoken = _ass_color(style["color"]), _ass_color(style["highlight"])
    pop = style.get("caption_style") == "pop"
    stops = [*words[1:], end + 1]
    colored = []
    for index, (part, begin, stop) in enumerate(zip(parts, words, stops)):
        active = (index == 0 or begin <= start) and stop > start
        commands = f"\\1c{spoken if active else normal}"
        if pop:
            commands += "\\fscx112\\fscy112" if active else "\\fscx100\\fscy100"
        for at, color in ((begin, spoken), (stop, normal)):
            if start < at < end and not (active and color == spoken):
                moment = max(1, round(1000 * (at - start)))
                extra = ("\\fscx112\\fscy112" if color == spoken else "\\fscx100\\fscy100") if pop else ""
                commands += f"\\t({moment},{moment},\\1c{color}{extra})"
        colored.append(f"{{{commands}}}{part}")
    return " ".join(colored)


def build_ass(bursts, font_size, margin_v, width, height, style=None):
    """Build .ass captions. margin_v is always given for a 1920px tall frame."""
    style = clean_style(style)
    font = fonts.find(style["font"])
    font_name, size, bold = "Arial", int(font_size), -1
    if font:
        font_name, bold = fonts.ASS_FONT_NAME, 0
        size = round(font_size / ARIAL_LINE * fonts.describe(font)["line"], 2)
    margin = clamp_margin(margin_v)
    if height != TARGET_HEIGHT:
        margin = max(MARGIN_MIN, int(round(margin * height / TARGET_HEIGHT)))
    res_scale = min(width, height) / TARGET_WIDTH
    outline_w = round(OUTLINES[style["outline"]] * res_scale, 2) if abs(res_scale - 1.0) > 0.01 else OUTLINES[style["outline"]]
    if abs(res_scale - 1.0) > 0.01:
        size = round(size * res_scale, 2)
    lines = [
        "[Script Info]",
        "Title: clip subtitles",
        "ScriptType: v4.00+",
        f"PlayResX: {width}",
        f"PlayResY: {height}",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "YCbCr Matrix: None",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, "
        "ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
        "MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,{font_name},{size},"
        f"&H00{_ass_color(style['color'])[2:-1]},&H000000FF,&H00000000,"
        f"{'&H66000000' if style.get('caption_style') == 'box' else '&H00000000'},"
        f"{bold},0,0,0,100,100,0,0,{'3' if style.get('caption_style') == 'box' else '1'},{outline_w},0,2,20,20,{margin},1",
        "",
        *(fonts.ass_section(font) if font else []),
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for burst in bursts:
        text = sanitize_subtitle_text(burst.get("text", ""))
        if not text or is_noise(text):
            continue
        for start, end, command in falling_parts(float(burst["start"]), float(burst["end"]), style, width, height, margin):
            lines.append(f"Dialogue: 0,{format_ass_timestamp(start)},{format_ass_timestamp(end)},Default,,0,0,0,,{command}{highlighted_text(text, burst.get('words'), start, end, style)}")
    return "\n".join(lines) + "\n"


def build_filter(background, width, height, ass_name=None, hook=None, layout=None, hook_pad=0, zoom="", ending="", video_input="[0:v]"):
    """Return the filter graph that places the clip on the target frame.

    zoom runs first, so subtitles and hook stay still; ending runs last.
    """
    fit = f"scale={width}:{height}:force_original_aspect_ratio=decrease:force_divisible_by=2"
    fill = f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}"
    first = f"{video_input}{zoom}," if zoom and not layout else video_input
    if layout:
        parts = [
            f"crop={w}:{h}:{x}:{y},scale={width}:{tall},setsar=1"
            for (x, y, w, h), tall in ((layout["face"], layout["top"]), (layout["game"], height - layout["top"]))
        ]
        game_part = f"{zoom},{parts[1]}" if zoom else parts[1]
        graph = f"{first}split=2[a][b];[a]{parts[0]}[face];[b]{game_part}[game];[face][game]vstack"
    elif background == BACKGROUND_BLUR:
        small_w, small_h = width // 4, height // 4
        graph = (
            f"{first}split=2[a][b];"
            f"[a]scale={small_w}:{small_h}:force_original_aspect_ratio=increase,crop={small_w}:{small_h},"
            f"gblur=sigma=5,scale={width}:{height}:flags=bilinear,setsar=1[bg];"
            f"[b]{fit},setsar=1[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2"
        )
    elif background == BACKGROUND_NONE:
        graph = f"{first}{fill}"
    else:
        graph = f"{first}{fit},pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=black"
    if ass_name:
        graph += f",subtitles={ass_name}"
    if not hook:
        return graph + f",setsar=1,format=yuv420p{ending}[v]"
    top = round(hook["top"] * height / TARGET_HEIGHT) - hook_pad
    x_pos = f"{round(float(hook['x']) * width)}-w/2" if hook.get("x") is not None else "(W-w)/2"
    h_start = float(hook.get("start") or 0)
    h_dur = float(hook.get("seconds") or 0)
    fade = f",fade=t=out:st={h_start + h_dur:.2f}:d={HOOK_FADE}:alpha=1" if h_dur else ""
    after = "pass" if h_dur else "repeat"
    enable = ""
    if h_start > 0.05 and h_dur:
        enable = f":enable='between(t,{h_start:.2f},{h_start + h_dur + HOOK_FADE:.2f})'"
    elif h_start > 0.05:
        enable = f":enable='gte(t,{h_start:.2f})'"
    return (
        f"{graph},setsar=1[look];[1:v]format=rgba{fade}[hook];"
        f"[look][hook]overlay={x_pos}:{top}:eof_action={after}{enable},setsar=1,format=yuv420p{ending}[v]"
    )


def render_look(source, bursts, output, *, background, margin_v, font_size, orientation, encoder="libx264", hook=None, hook_font_size=HOOK_FONT_SIZE, style=None, face=None,
                start=0.0, end=None, cuts=None, zooms=None, voices=None, gain=0.0, rate=None, images=None, resolution="1080p", frame_zoom=None):
    """Render source with subtitles, background or face cam, zooms, and hook. Returns (ok, error).

    start, end and cuts trim the source; bursts and zooms are timed from the new start.
    voices is (voices-only file, strength). With rate, the result is one part of
    a montage: that exact frame rate, and sound that is as long as the picture.
    """
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return False, runtime.ffmpeg_missing_message()
    source = Path(source).resolve()
    output = Path(output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    width, height = target_dimensions(orientation, resolution)
    res_scale = min(width, height) / TARGET_WIDTH
    scaled_hook_size = max(12, round(hook_font_size * res_scale)) if abs(res_scale - 1.0) > 0.01 else hook_font_size
    ass_path = output.parent / f"_roman_{os.getpid()}.ass"
    part_path = output.parent / f"_roman_{os.getpid()}.part"
    hook_path = output.parent / f"_roman_{os.getpid()}.png"
    background = resolve_background(background)
    style = clean_style(style)
    face = clean_face(face)
    error = "no output"
    try:
        layout = face_layout(face, *picture_size(source), width, height, frame_zoom=frame_zoom) if face["on"] and height > width else None
        if bursts:
            ass_path.write_text(build_ass(bursts, font_size, margin_v, width, height, style), encoding="utf-8")
        hook = clean_hook(hook)
        h_outline = hook.get("outline", "medium")
        hook_image = (
            draw_hook(
                hook["text"], width, scaled_hook_size, fonts.find(style["hook_font"]), style["hook_color"],
                align=hook.get("align", "center"), outline=h_outline, bold=hook.get("bold", True), box=hook.get("box", False),
            )
            if hook["text"] else None
        )
        hook_pad = image_pad(scaled_hook_size, h_outline)
        hook_input = []
        if hook_image is not None:
            rot = float(hook.get("rotate", 0) or 0)
            if abs(rot) > 0.01:
                from PIL import Image

                old_h = hook_image.height
                hook_image = hook_image.rotate(-rot, expand=True, resample=Image.BICUBIC)
                hook_pad += (hook_image.height - old_h) // 2
            hook_image.save(hook_path)
            if hook["seconds"]:
                hook_input = ["-loop", "1", "-framerate", "60", "-t", str(hook["seconds"] + HOOK_FADE)]
            hook_input += ["-i", hook_path.name]
        zooms = zooms or []
        trimmed = end is not None
        has_cuts = bool(cuts)
        details = video_details(source) if zooms or voices or trimmed or has_cuts or rate or gain else None
        ending, sound, cut, voices_input, prefix, video_input = "", "", [], [], "", "[0:v]"
        if details:
            full_end = end if trimmed else details["duration"]
            kept = kept_ranges(start, full_end, cuts) if has_cuts else [(start, full_end)]
            multi = len(kept) > 1
            seconds = sum(stop - begin for begin, stop in kept) if multi else (kept[0][1] - kept[0][0])
            if rate:
                frames = max(1, round(seconds * rate))
                seconds = frames / rate
                ending = f",fps={rate}:start_time=0,tpad=stop=8:stop_mode=clone,trim=end_frame={frames},setpts=PTS-STARTPTS"
            if multi:
                video_input = "[cutv]"
                v_parts = [f"[0:v]trim=start={begin:.3f}:end={stop:.3f},setpts=PTS-STARTPTS[cv{i}]" for i, (begin, stop) in enumerate(kept)]
                v_concat = "".join(f"[cv{i}]" for i in range(len(kept))) + f"concat=n={len(kept)}:v=1:a=0[cutv]"
                parts = [*v_parts, v_concat]
                audio_label = "[0:a:0]"
                voices_label = None
                number = 1 + (hook_image is not None)
                voices_input = ["-i", str(Path(voices[0]).resolve())] if voices and details["sound"] else []
                if details["sound"]:
                    a_parts = [f"[0:a:0]atrim=start={begin:.3f}:end={stop:.3f},asetpts=PTS-STARTPTS,{SOUND_FORMAT}[ca{i}]" for i, (begin, stop) in enumerate(kept)]
                    a_concat = "".join(f"[ca{i}]" for i in range(len(kept))) + f"concat=n={len(kept)}:v=0:a=1[cuta]"
                    parts += [*a_parts, a_concat]
                    audio_label = "[cuta]"
                    if voices_input:
                        o_parts = [f"[{number}:a:0]atrim=start={begin:.3f}:end={stop:.3f},asetpts=PTS-STARTPTS,{SOUND_FORMAT}[co{i}]" for i, (begin, stop) in enumerate(kept)]
                        o_concat = "".join(f"[co{i}]" for i in range(len(kept))) + f"concat=n={len(kept)}:v=0:a=1[cuto]"
                        parts += [*o_parts, o_concat]
                        voices_label = "[cuto]"
                prefix = ";".join(parts) + ";"
                if details["sound"] or rate:
                    sound = ";" + sound_filter(details, seconds, (number, voices[1]) if voices_input else None, gain, audio_label, voices_label)
            else:
                single_start, single_end = kept[0]
                is_cut = trimmed or has_cuts
                cut = ["-ss", f"{single_start:.3f}", "-t", f"{seconds + 0.1:.3f}"] if is_cut else []
                if is_cut and not rate:
                    ending = f",trim=end={seconds:.3f}"
                if voices or is_cut or rate or gain:
                    number = 1 + (hook_image is not None)
                    voices_input = [*cut, "-i", str(Path(voices[0]).resolve())] if voices and details["sound"] else []
                    if details["sound"] or rate:
                        sound = ";" + sound_filter(details, seconds, (number, voices[1]) if voices_input else None, gain)
        fz = clean_frame_zoom(frame_zoom)
        fz_filter = ""
        if fz["scale"] > 1.005 and not layout:
            fz_filter = f"crop=iw/{fz['scale']:.4f}:ih/{fz['scale']:.4f}:(iw-iw/{fz['scale']:.4f})*{fz['x']:.4f}:(ih-ih/{fz['scale']:.4f})*{fz['y']:.4f}"
        tz_filter = zoom_filter(zooms, details["rate"]) if zooms else ""
        combined_zoom = tz_filter if layout else ",".join(part for part in (fz_filter, tz_filter) if part)
        graph = prefix + build_filter(
            background, width, height, ass_path.name if bursts else None, hook if hook_image is not None else None, layout, hook_pad,
            combined_zoom, ending, video_input,
        )
        image_inputs = []
        valid_images = [item for item in (images or []) if isinstance(item, dict) and item.get("path") and Path(item["path"]).is_file()]
        if valid_images:
            base_idx = 1 + (hook_image is not None) + (1 if voices_input else 0)
            graph = graph[:-3] + "[vbase]"
            cur_label = "[vbase]"
            ov_parts = []
            for idx, item in enumerate(valid_images):
                in_idx = base_idx + idx
                image_inputs += ["-i", str(Path(item["path"]).resolve())]
                cl, cr, ct, cb = (float(item.get(k, 0) or 0) for k in ("crop_l", "crop_r", "crop_t", "crop_b"))
                w = max(2, round(float(item.get("scale", 0.35)) * width))
                sy = float(item.get("scale_y", 0) or 0)
                h_expr = str(max(2, round(sy * height))) if sy >= 0.05 else "-1"
                cw, ch = max(0.1, 1.0 - cl - cr), max(0.1, 1.0 - ct - cb)
                ov_lbl = f"[ov{idx}]"
                out_lbl = "[v]" if idx == len(valid_images) - 1 else f"[vim{idx}]"
                x_pos = f"{round(float(item.get('x', 0.5)) * width)}-w/2"
                y_pos = f"{round(float(item.get('y', 0.4)) * height)}-h/2"
                s_t, e_t = float(item.get("start", 0)), float(item.get("end", 4))
                rot = float(item.get("rotate", 0) or 0)
                rot_filter = ""
                if abs(rot) > 0.01:
                    rad = math.radians(rot)
                    rot_filter = f",rotate={rad:.5f}:c=none:ow=rotw({rad:.5f}):oh=roth({rad:.5f})"
                ov_parts.append(f"[{in_idx}:v]format=rgba,crop=iw*{cw:.4f}:ih*{ch:.4f}:iw*{cl:.4f}:ih*{ct:.4f},scale={w}:{h_expr}{rot_filter}{ov_lbl}")
                ov_parts.append(f"{cur_label}{ov_lbl}overlay={x_pos}:{y_pos}:enable='between(t,{s_t:.2f},{e_t:.2f})'{out_lbl}")
                cur_label = out_lbl
            graph += ";" + ";".join(ov_parts)
        graph += sound
        sound_out = ["-map", "0:a?", "-c:a", "copy"] if not sound else ["-map", "[a]", *(["-c:a", "pcm_s16le"] if rate else ["-c:a", "aac", "-b:a", "192k"])]
        container = ["-video_track_timescale", "60000", "-f", "mov"] if rate else ["-movflags", "+faststart", "-f", "mp4"]
        for name in dict.fromkeys((encoder, "libx264")):
            hwaccel = ["-hwaccel", "auto"] if name != "libx264" else []
            command = [
                ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                *hwaccel, *cut, "-i", str(source), *hook_input, *voices_input, *image_inputs, "-filter_complex", graph,
                "-map", "[v]", *sound_out,
                "-c:v", name, *ENCODER_FLAGS.get(name, ENCODER_FLAGS["libx264"]),
                *container, part_path.name,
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
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)
    finally:
        for path in (ass_path, part_path, hook_path):
            path.unlink(missing_ok=True)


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


def _update_cut(cut_dir, clip_id, version, change):
    """Apply change to the saved cut data. version is its created_at."""
    with _cut_data_lock:
        data = read_cut(cut_dir, clip_id)
        if data is None or data.get("created_at") != version:
            raise ValueError("This clip was cut again. Click Refresh, then edit it.")
        change(data)
        _, data_path = cut_paths(cut_dir, clip_id)
        part_path = data_path.with_name(f"_{clip_id}.edit.part")
        try:
            part_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            os.replace(part_path, data_path)
        finally:
            part_path.unlink(missing_ok=True)
        return data


def save_captions(cut_dir, clip_id, version, edits):
    """Store edited text and hidden flags beside the original transcription.

    edits follows the order of all_captions; None goes back to the original.
    """
    def change(data):
        if edits is None:
            data.pop("captions", None)
            return
        captions = all_captions(data)
        if not isinstance(edits, list) or len(edits) != len(captions):
            raise ValueError("The subtitle list changed. Click Refresh, then edit the subtitles.")
        saved = []
        for caption, edit in zip(captions, edits):
            text = caption_text(edit.get("text", ""))
            blank = not text or is_noise(text)
            item = {"start": caption["start"], "end": caption["end"], "text": caption["text"] if blank else text}
            if edit.get("hidden") or blank:
                item["hidden"] = True
            saved.append(item)
        data["captions"] = saved

    return _update_cut(cut_dir, clip_id, version, change)


def save_hook(cut_dir, clip_id, version, hook):
    return _update_cut(cut_dir, clip_id, version, lambda data: data.update(hook=clean_hook(hook)))


def save_face(cut_dir, clip_id, version, face):
    return _update_cut(cut_dir, clip_id, version, lambda data: data.update(face=clean_face(face)))


def save_trim(cut_dir, clip_id, version, trim):
    def change(data):
        clean = clean_trim(trim, float(data.get("duration") or 0))
        data.pop("trim", None)
        if clean:
            data["trim"] = clean

    return _update_cut(cut_dir, clip_id, version, change)


def save_cuts(cut_dir, clip_id, version, cuts):
    def change(data):
        duration = float(data.get("duration") or 0)
        trim = clean_trim(data.get("trim"), duration)
        clean = clean_cuts(cuts, duration, trim)
        data.pop("cuts", None)
        if clean:
            data["cuts"] = clean

    return _update_cut(cut_dir, clip_id, version, change)


def save_zooms(cut_dir, clip_id, version, zooms):
    return _update_cut(cut_dir, clip_id, version, lambda data: data.update(zooms=clean_zooms(zooms, float(data.get("duration") or 0))))


def save_voices(cut_dir, clip_id, version, voices):
    return _update_cut(cut_dir, clip_id, version, lambda data: data.update(voices=clean_voices(voices)))


def silence_question(data):
    """The choice about silent parts, or None when this clip has too little silence to ask."""
    silence = (data or {}).get("silence")
    return silence if isinstance(silence, dict) and data.get("cut_mode") != "interesting" else None


def silence_pending(data):
    """True when the user chose something else than what the saved cut shows."""
    silence = silence_question(data)
    return bool(silence and silence.get("answer")) and (silence["answer"] == "cut") != bool(silence.get("cut"))


def save_silence_answer(cut_dir, clip_id, version, answer):
    if answer not in ("cut", "keep"):
        raise ValueError("Roman doesn't know this choice. Close Roman and open it again.")

    def change(data):
        if not silence_question(data):
            raise ValueError("This clip has no silent parts to choose about.")
        data["silence"] = {**data["silence"], "answer": answer}

    return _update_cut(cut_dir, clip_id, version, change)
