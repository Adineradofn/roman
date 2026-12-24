from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from ..config import log
from .binaries import require_binaries
from .probe import probe

TARGET_WIDTH = 1080
TARGET_HEIGHT = 1920
DEFAULT_FONT_SIZE = 42
CAPTION_MARGIN_V = 680
MAX_WORD_GAP = 0.45
MAX_BURST_TAIL = 0.03
MIN_WORD_PROBABILITY = 0.10
MAX_WORD_DURATION = 0.35
TRANSCRIBE_TIMEOUT = 600
RENDER_TIMEOUT = 900

ENCODER_FLAGS = {
    "libx264": ["-preset", "veryfast", "-crf", "23"],
    "h264_nvenc": ["-preset", "p4", "-rc", "vbr", "-cq", "23", "-b:v", "0"],
    "h264_qsv": ["-preset", "medium", "-global_quality", "23"],
    "h264_amf": ["-quality", "balanced", "-rc", "cqp", "-qp_i", "23", "-qp_p", "23"],
}

ASS_STYLE = (
    "Style: Default,Arial,{size},"
    "&H00FFFFFF,&H000000FF,&H00000000,&H00000000,"
    "-1,0,0,0,100,100,0,0,"
    "1,2,0,2,20,20,{margin_v},1"
)


class QualityGateError(RuntimeError):
    pass


def format_ass_timestamp(seconds: float) -> str:
    centiseconds = max(0, int(round(seconds * 100)))
    hours, remainder = divmod(centiseconds, 360_000)
    minutes, remainder = divmod(remainder, 6_000)
    secs, centis = divmod(remainder, 100)
    return f"{hours:d}:{minutes:02d}:{secs:02d}.{centis:02d}"


def format_srt_timestamp(seconds: float) -> str:
    millis = max(0, int(round(seconds * 1000)))
    hours, remainder = divmod(millis, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, ms = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def _word_text(word) -> str:
    return str((word.get("word", "") if isinstance(word, dict) else getattr(word, "word", "")) or "")


def _word_start(word):
    value = word.get("start") if isinstance(word, dict) else getattr(word, "start", None)
    return None if value is None else float(value)


def _word_end(word):
    value = word.get("end") if isinstance(word, dict) else getattr(word, "end", None)
    return None if value is None else float(value)


def _word_probability(word):
    value = word.get("probability") if isinstance(word, dict) else getattr(word, "probability", None)
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _is_noise(text: str) -> bool:
    return not any(ch.isalnum() for ch in text)


def sanitize_subtitle_text(text) -> str:
    value = str(text or "").replace("\r", " ").replace("\n", " ").replace("\t", " ")
    value = re.sub(r"[^\S ]+", " ", value, flags=re.UNICODE)
    value = re.sub(r"\s+", " ", value).strip()
    return re.sub(r"[\x00-\x1f\x7f]", "", value)


def _normalize_words(words) -> list[dict]:
    normalized: list[dict] = []
    prev_end = 0.0
    for word in words:
        text = _word_text(word).strip()
        if not text or _is_noise(text):
            continue
        probability = _word_probability(word)
        if probability is not None and probability < MIN_WORD_PROBABILITY:
            continue
        start = _word_start(word)
        end = _word_end(word)
        if start is None:
            start = prev_end
        if end is None:
            end = start
        end = max(start, min(end, start + MAX_WORD_DURATION))
        normalized.append({"text": text, "start": start, "end": end})
        prev_end = end
    return normalized


def make_bursts(words, max_words: int = 3) -> list[dict]:
    max_words = max(1, min(6, int(max_words)))
    normalized = _normalize_words(words)
    bursts: list[dict] = []
    i = 0
    n = len(normalized)
    while i < n:
        remaining = n - i
        size = max_words if remaining > max_words + 1 else remaining
        count = 1
        while count < size:
            gap = normalized[i + count]["start"] - normalized[i + count - 1]["end"]
            if gap > MAX_WORD_GAP:
                break
            count += 1
        start = normalized[i]["start"]
        last_end = normalized[i + count - 1]["end"]
        next_start = normalized[i + count]["start"] if i + count < n else None
        end = last_end + MAX_BURST_TAIL
        if next_start is not None:
            end = min(end, next_start)
        end = max(start, end)
        text = " ".join(w["text"] for w in normalized[i:i + count])
        gap_before = i > 0 and normalized[i]["start"] - normalized[i - 1]["end"] > MAX_WORD_GAP
        if count == 1 and bursts and not gap_before and (last_end - start) <= 0.15:
            bursts[-1]["text"] = (bursts[-1]["text"] + " " + text).strip()
            bursts[-1]["end"] = max(bursts[-1]["start"], min(last_end + MAX_BURST_TAIL, end))
        elif text:
            bursts.append({"start": start, "end": end, "text": text})
        i += count
    return bursts


def fallback_bursts(text: str, start, end, max_words: int = 3) -> list[dict]:
    max_words = max(1, min(6, int(max_words)))
    words = [w for w in text.split() if w and not _is_noise(w)]
    n = len(words)
    if n == 0:
        return []
    start = 0.0 if start is None else float(start)
    end = start if end is None else float(end)
    available = max(0.0, end - start)
    speech = min(available, n * MAX_WORD_DURATION) or MAX_BURST_TAIL
    bursts: list[dict] = []
    i = 0
    while i < n:
        remaining = n - i
        size = max_words if remaining > max_words + 1 else remaining
        chunk = words[i:i + size]
        cue_start = start + speech * (i / n)
        cue_end = min(start + speech, start + speech * ((i + size) / n), end)
        if remaining == 1 and bursts:
            bursts[-1]["text"] = (bursts[-1]["text"] + " " + chunk[0]).strip()
            bursts[-1]["end"] = max(bursts[-1]["end"], cue_end)
        else:
            bursts.append({"start": cue_start, "end": max(cue_start, cue_end), "text": " ".join(chunk)})
        i += size
    return bursts


def clean_bursts(bursts: list[dict]) -> list[dict]:
    cleaned: list[dict] = []
    for burst in bursts:
        text = sanitize_subtitle_text(burst.get("text", ""))
        if not text or _is_noise(text):
            continue
        start = 0.0 if burst.get("start") is None else float(burst["start"])
        end = start if burst.get("end") is None else float(burst["end"])
        if end <= start:
            end = start + MAX_BURST_TAIL
        limit = max(1, len(text.split())) * MAX_WORD_DURATION + MAX_BURST_TAIL
        if end - start > limit:
            end = start + limit
        cleaned.append({"start": start, "end": end, "text": text})
    cleaned.sort(key=lambda b: b["start"])
    return cleaned


def segments_to_bursts(segments, max_words: int = 3) -> list[dict]:
    bursts: list[dict] = []
    for segment in segments:
        words = list(getattr(segment, "words", []) or [])
        if words:
            bursts.extend(make_bursts(words, max_words=max_words))
        else:
            text = (getattr(segment, "text", "") or "").strip()
            if text:
                bursts.extend(fallback_bursts(text, getattr(segment, "start", None), getattr(segment, "end", None), max_words=max_words))
    return clean_bursts(bursts)


def quality_gate(bursts: list[dict], min_words: int = 4, min_speech_seconds: float = 1.0) -> tuple[bool, str]:
    if not bursts:
        return False, "no_subtitle_bursts"
    words = sum(len(str(b.get("text", "")).split()) for b in bursts)
    speech = sum(max(0.0, float(b["end"]) - float(b["start"])) for b in bursts)
    if words < min_words:
        return False, f"too_little_speech_words:{words}"
    if speech < min_speech_seconds:
        return False, f"too_little_speech:{speech:.2f}s"
    return True, ""


def speech_trim_window(bursts: list[dict], media_duration: float, pad_start: float = 0.25, pad_end: float = 0.40, min_save: float = 0.40) -> tuple[float, float | None]:
    if not bursts or media_duration <= 0:
        return 0.0, None
    start = max(0.0, float(bursts[0]["start"]) - pad_start)
    end = min(float(media_duration), float(bursts[-1]["end"]) + pad_end)
    if start < min_save:
        start = 0.0
    if (float(media_duration) - end) < min_save:
        end = float(media_duration)
    if end <= start or (start <= 0.0 and end >= float(media_duration) - 0.05):
        return 0.0, None
    return start, end - start


def shift_bursts(bursts: list[dict], offset: float) -> list[dict]:
    shifted = []
    for burst in bursts:
        start = max(0.0, float(burst["start"]) - offset)
        end = max(0.0, float(burst["end"]) - offset)
        if end > start:
            shifted.append({"start": start, "end": end, "text": burst["text"]})
    return shifted


def decode_audio(video_path: Path):
    import numpy as np

    ffmpeg, _ = require_binaries()
    command = [
        str(ffmpeg), "-hide_banner", "-loglevel", "error",
        "-i", str(video_path), "-vn", "-ac", "1", "-ar", "16000",
        "-f", "s16le", "-",
    ]
    try:
        result = subprocess.run(command, capture_output=True, timeout=TRANSCRIBE_TIMEOUT)
    except (subprocess.TimeoutExpired, OSError) as exc:
        log(f"ERROR: audio decode failed ({exc})")
        return None
    if result.returncode != 0 or not result.stdout:
        detail = (result.stderr or b"").decode(errors="replace").strip().splitlines()
        log(f"ERROR: ffmpeg audio decode failed: {detail[-1] if detail else 'no output'}")
        return None
    return np.frombuffer(result.stdout, dtype=np.int16).astype(np.float32) / 32768.0


def load_model(options: dict):
    from faster_whisper import WhisperModel

    return WhisperModel(
        options["whisper_model"],
        device=options["whisper_device"],
        compute_type=options["whisper_compute_type"],
        download_root=options.get("model_dir", r"D:\data\whisper"),
    )


def transcribe(
    video_path: Path,
    options: dict,
    media_duration: float,
    *,
    model=None,
) -> tuple[list[dict], str | None, tuple[float, float | None]]:
    """Return (bursts, detected_language, (trim_start, trim_duration)).

    Uses configurable language and task ("transcribe" by default, no forced
    English translation). Audio is decoded via ffmpeg to 16 kHz mono PCM and
    passed as a numpy array to faster-whisper (avoids PyAV incompatibility).
    """
    from faster_whisper import WhisperModel

    audio = decode_audio(video_path)
    if audio is None:
        raise RuntimeError("could not decode audio with ffmpeg")
    loaded = model or load_model(options)
    language = options.get("language") or None
    task = options.get("task") or "transcribe"
    max_words = int(options.get("burst_words", 3))
    segments, info = loaded.transcribe(
        audio,
        language=language,
        task=task,
        vad_filter=bool(options.get("vad_filter", True)),
        beam_size=5,
        word_timestamps=True,
    )
    bursts = segments_to_bursts(segments, max_words=max_words)
    language_label = getattr(info, "language", None) or language or "auto"
    if not bursts:
        segments2, info2 = loaded.transcribe(
            audio,
            language=language,
            task=task,
            vad_filter=False,
            beam_size=5,
            word_timestamps=True,
        )
        bursts = segments_to_bursts(segments2, max_words=max_words)
        language_label = getattr(info2, "language", None) or language_label
        if bursts:
            log(f"Retry with softer VAD recovered {len(bursts)} burst(s).")
    ok, reason = quality_gate(bursts)
    if not ok:
        raise QualityGateError(reason)
    trim_start, trim_duration = speech_trim_window(bursts, media_duration)
    log(f"Transcribed {len(bursts)} burst(s), language={language_label}, task={task}.")
    return bursts, language_label, (trim_start, trim_duration)


def build_ass(
    bursts: list[dict],
    *,
    font_size: int = DEFAULT_FONT_SIZE,
    margin_v: int = CAPTION_MARGIN_V,
    width: int = TARGET_WIDTH,
    height: int = TARGET_HEIGHT,
) -> str:
    width = int(width)
    height = int(height)
    margin = int(margin_v)
    if height != TARGET_HEIGHT:
        margin = max(40, int(round(int(margin_v) * height / TARGET_HEIGHT)))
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
        ASS_STYLE.format(size=int(font_size), margin_v=margin),
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for burst in bursts:
        text = sanitize_subtitle_text(burst.get("text", ""))
        if not text or _is_noise(text):
            continue
        lines.append(f"Dialogue: 0,{format_ass_timestamp(burst['start'])},{format_ass_timestamp(burst['end'])},Default,,0,0,0,,{text}")
    return "\n".join(lines) + "\n"


def render_subs_overlay(
    input_path: Path,
    output_path: Path,
    bursts: list[dict],
    *,
    font_size: int = DEFAULT_FONT_SIZE,
    margin_v: int = CAPTION_MARGIN_V,
    width: int = TARGET_WIDTH,
    height: int = TARGET_HEIGHT,
    background: str = "keep",
    encoder: str = "libx264",
) -> Path:
    """Burn subtitles into a copy without re-transcribing; background=blur adds blurred fill."""
    ffmpeg, _ = require_binaries()
    input_path = Path(input_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temp_ass = output_path.with_name(f"_{output_path.stem}.ass")
    cleanup_ass = False
    try:
        temp_ass.write_text(
            build_ass(bursts, font_size=font_size, margin_v=margin_v, width=width, height=height),
            encoding="utf-8",
        )
        cleanup_ass = True
        opts = {"layout": "center_crop" if background == "keep" else "blurred_fill"}
        attempts = [encoder, "libx264"]
        for attempt in attempts:
            command = build_ffmpeg_command(
                str(ffmpeg),
                str(input_path),
                temp_ass.name,
                output_path.name,
                attempt,
                int(font_size),
                True,
                0.0,
                None,
                opts,
            )
            result = subprocess.run(command, cwd=str(output_path.parent), capture_output=True, text=True, timeout=RENDER_TIMEOUT)
            if result.returncode == 0 and output_path.exists() and output_path.stat().st_size > 0:
                return output_path
            output_path.unlink(missing_ok=True)
            detail = (result.stderr or result.stdout or "").strip().splitlines()
            log(f"ERROR: subtitle overlay render failed with {attempt}: {detail[-1] if detail else 'no output'}")
        raise RuntimeError("ffmpeg render failed with all encoders")
    finally:
        if cleanup_ass:
            temp_ass.unlink(missing_ok=True)


def write_ass_file(
    bursts: list[dict],
    ass_path: Path,
    font_size: int = DEFAULT_FONT_SIZE,
    margin_v: int = CAPTION_MARGIN_V,
    width: int = TARGET_WIDTH,
    height: int = TARGET_HEIGHT,
) -> None:
    ass_path.write_text(
        build_ass(bursts, font_size=font_size, margin_v=margin_v, width=width, height=height),
        encoding="utf-8",
    )


def write_srt_file(bursts: list[dict], srt_path: Path) -> None:
    lines: list[str] = []
    for index, burst in enumerate(bursts, start=1):
        text = sanitize_subtitle_text(burst.get("text", ""))
        if not text or _is_noise(text):
            continue
        lines.extend([
            str(index),
            f"{format_srt_timestamp(burst['start'])} --> {format_srt_timestamp(burst['end'])}",
            text,
            "",
        ])
    srt_path.write_text("\n".join(lines), encoding="utf-8")


def write_vtt_file(bursts: list[dict], vtt_path: Path) -> None:
    lines = ["WEBVTT", ""]
    for burst in bursts:
        text = sanitize_subtitle_text(burst.get("text", ""))
        if not text or _is_noise(text):
            continue
        lines.extend([
            f"{format_srt_timestamp(burst['start']).replace(',', '.')} --> {format_srt_timestamp(burst['end']).replace(',', '.')}",
            text,
            "",
        ])
    vtt_path.write_text("\n".join(lines), encoding="utf-8")


def build_ffmpeg_command(
    ffmpeg: str,
    input_rel: str,
    ass_rel: str,
    output_rel: str,
    encoder: str,
    font_size: int,
    with_subs: bool,
    trim_start: float = 0.0,
    trim_duration: float | None = None,
    config: dict | None = None,
) -> list[str]:
    options = config or {}
    layout = options.get("layout", "blurred_fill")
    command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
    if trim_start and trim_start > 0:
        command += ["-ss", f"{trim_start:.3f}"]
    if trim_duration is not None:
        command += ["-t", f"{max(0.1, float(trim_duration)):.3f}"]
    command += ["-i", input_rel]
    if layout == "center_crop":
        filters = [
            f"scale={TARGET_WIDTH}:{TARGET_HEIGHT}:force_original_aspect_ratio=cover:flags=bicubic",
            f"crop={TARGET_WIDTH}:{TARGET_HEIGHT}",
            "setsar=1",
        ]
        if with_subs:
            filters.append(f"subtitles={ass_rel}")
        command += ["-vf", ",".join(filters)]
    else:
        bg = (
            f"[0:v]scale={TARGET_WIDTH}:{TARGET_HEIGHT}:force_original_aspect_ratio=increase,"
            f"crop={TARGET_WIDTH}:{TARGET_HEIGHT},gblur=sigma=20[bg]"
        )
        fg = f"[0:v]scale={TARGET_WIDTH}:608:force_original_aspect_ratio=decrease[fg]"
        tail = f"subtitles={ass_rel},setsar=1[v]" if with_subs else "setsar=1[v]"
        command += ["-filter_complex", f"{bg};{fg};[bg][fg]overlay=(W-w)/2:(H-h)/2,{tail}", "-map", "[v]", "-map", "0:a?"]
    command += [
        *ENCODER_FLAGS.get(encoder, ENCODER_FLAGS["libx264"]),
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "160k",
        "-movflags", "+faststart",
        output_rel,
    ]
    return command


def render(
    input_path: Path,
    output_path: Path,
    options: dict,
    bursts: list[dict] | None = None,
    *,
    ass_path: Path | None = None,
    trim_start: float = 0.0,
    trim_duration: float | None = None,
    workdir: Path | None = None,
) -> Path:
    """Render 1080x1920 video; burn subtitles when bursts/ass are supplied."""
    ffmpeg, _ = require_binaries()
    input_path = Path(input_path)
    output_path = Path(output_path)
    base = Path(workdir or output_path.parent)
    base.mkdir(parents=True, exist_ok=True)
    temp_ass = ass_path
    cleanup_ass = False
    if bursts is not None and temp_ass is None:
        temp_ass = base / f"_{output_path.stem}.ass"
        write_ass_file(
            bursts,
            temp_ass,
            int(options.get("font_size", DEFAULT_FONT_SIZE)),
            int(options.get("margin_v", CAPTION_MARGIN_V)),
        )
        cleanup_ass = True
    with_subs = temp_ass is not None and temp_ass.exists()
    attempts = [options.get("encoder", "libx264")]
    if attempts[0] != "libx264":
        attempts.append("libx264")
    try:
        for encoder in attempts:
            command = build_ffmpeg_command(
                str(ffmpeg),
                str(input_path),
                temp_ass.name if temp_ass else "",
                output_path.name,
                encoder,
                int(options.get("font_size", DEFAULT_FONT_SIZE)),
                with_subs,
                trim_start,
                trim_duration,
                options,
            )
            result = subprocess.run(command, cwd=str(base), capture_output=True, text=True, timeout=RENDER_TIMEOUT)
            if result.returncode == 0 and output_path.exists() and output_path.stat().st_size > 0:
                return output_path
            output_path.unlink(missing_ok=True)
            detail = (result.stderr or result.stdout or "").strip().splitlines()
            log(f"ERROR: render failed with {encoder}: {detail[-1] if detail else 'no output'}")
        raise RuntimeError("ffmpeg render failed with all encoders")
    finally:
        if cleanup_ass and temp_ass is not None:
            temp_ass.unlink(missing_ok=True)


def export_sidecar(bursts: list[dict], target: Path, fmt: str) -> Path:
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    fmt = (fmt or "srt").lower()
    if fmt == "vtt":
        write_vtt_file(bursts, target)
    elif fmt == "srt":
        write_srt_file(bursts, target)
    else:
        raise ValueError(f"Unsupported subtitle format: {fmt}")
    return target
