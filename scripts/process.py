#!/usr/bin/env python3
r"""Step 2 - turn downloaded clips into vertical 1080x1920 videos with subtitles.

Run with:
    .venv\Scripts\python.exe scripts\process.py

Flow:
  1. Scan raw/*.mp4. A clip needs processing unless ready/<clip_id>.mp4 exists
     on disk AND state.json records it as completed.
  2. Transcribe the audio with faster-whisper (default: base, int8, CPU),
     translating any non-English speech to English, and chunk speech into
     punchy 2-4 word bursts with word-level timestamps.
  3. Generate a temporary .ass file in ready/ from those bursts and burn it in
     with ffmpeg: scale/pad to 9:16 1080x1920, encode H.264 + AAC into
     ready/<clip_id>.mp4. The temp .ass is deleted after render.
  4. Save state.json after each clip so an interrupted run resumes cleanly.

A failure on one clip is logged and skipped; the run continues.

Optional config.json keys (all have sane defaults):
    whisper_model        "small"         # base / small / medium ...
    whisper_device       "cpu"           # cpu or cuda
    whisper_compute_type "int8"          # int8, int8_float16, float16 ...
    ffmpeg_encoder       "libx264"       # or h264_nvenc / h264_qsv / h264_amf
    subtitle_font_size   44
"""

import json
import os
import shutil
import subprocess
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

# Keep Hugging Face / faster-whisper model downloads off the C: drive. These
# must be set BEFORE faster_whisper/huggingface_hub import so their cache paths
# resolve to D:\data\whisper even when the script runs outside scripts\run.bat.
WHISPER_HOME = r"D:\data\whisper"
os.environ.setdefault("HF_HOME", WHISPER_HOME)
os.environ.setdefault("HUGGINGFACE_HUB_CACHE", os.path.join(WHISPER_HOME, "hub"))

import numpy as np
from faster_whisper import WhisperModel

# Reuse path, logging and state helpers from fetch.py so both steps agree on
# state.json's shape and trimming rules.
try:
    from fetch import BASE_DIR, STATE_FILE, load_state, log, save_state
except ImportError:
    from scripts.fetch import BASE_DIR, STATE_FILE, load_state, log, save_state

RAW_DIR = BASE_DIR / "raw"
READY_DIR = BASE_DIR / "ready"
CONFIG_FILE = BASE_DIR / "config" / "config.json"

DEFAULT_MODEL_SIZE = "small"
DEFAULT_MODEL_DIR = WHISPER_HOME
DEFAULT_DEVICE = "cpu"
DEFAULT_COMPUTE_TYPE = "int8"
DEFAULT_ENCODER = "libx264"
DEFAULT_FONT_SIZE = 42

TARGET_WIDTH = 1080
TARGET_HEIGHT = 1920

# Captions sit inside the lower part of the padded 1080x608 gameplay frame
# (the 16:9 video is vertically centered in the 1080x1920 canvas), not in the
# black bar below it. Alignment 2 = bottom-center; MarginV pushes the baseline
# up from the bottom edge of the frame.
CAPTION_MARGIN_V = 680

# Burst timing limits: never bridge a pause longer than this, and let a cue
# linger at most this long past the last word's actual end. A short gap and
# tiny tail keep captions locked to real speech so they never jump ahead of the
# voice or stay up after it stops.
MAX_WORD_GAP = 0.45
MAX_BURST_TAIL = 0.03

# Words below this confidence are clearly broken/hallucinated; only these are
# dropped. Moderate-probability words in a real phrase are kept so captions do
# not lose valid speech over a few uncertain tokens.
MIN_WORD_PROBABILITY = 0.10

# Upper bound on how long one word may occupy the screen. Whisper sometimes
# assigns a single word a multi-second span that swallows a pause; clamping it
# keeps captions tied to the spoken onset instead of lingering.
MAX_WORD_DURATION = 0.35

# ffmpeg timeout for a single render and for the audio decode pass.
TRANSCRIBE_TIMEOUT = 600
RENDER_TIMEOUT = 900

ENCODER_FLAGS = {
    "libx264": ["-preset", "veryfast", "-crf", "23"],
    "h264_nvenc": ["-preset", "p4", "-rc", "vbr", "-cq", "23", "-b:v", "0"],
    "h264_qsv": ["-preset", "medium", "-global_quality", "23"],
    "h264_amf": ["-quality", "balanced", "-rc", "cqp", "-qp_i", "23", "-qp_p", "23"],
}

# ASS style: Arial, bold, 42pt, white text, 2px outline, no shadow, bottom
# margin 680 so captions sit just above the bottom of the gameplay frame.
ASS_STYLE = (
    "Style: Default,Arial,{size},"
    "&H00FFFFFF,&H000000FF,&H00000000,&H00000000,"
    "-1,0,0,0,100,100,0,0,"
    "1,2,0,2,20,20," + str(CAPTION_MARGIN_V) + ",1"
)


class QualityGateError(RuntimeError):
    pass


# --- Caption bursting -------------------------------------------------------

def format_ass_timestamp(seconds):
    """Convert seconds to ASS's H:MM:SS.cc format."""
    centiseconds = max(0, int(round(seconds * 100)))
    hours, remainder = divmod(centiseconds, 360_000)
    minutes, remainder = divmod(remainder, 6_000)
    secs, centis = divmod(remainder, 100)
    return f"{hours:d}:{minutes:02d}:{secs:02d}.{centis:02d}"


def _word_text(word):
    """Read a word token from a faster-whisper Word object or a dict."""
    if isinstance(word, dict):
        return str(word.get("word", "") or "")
    return str(getattr(word, "word", "") or "")


def _word_start(word):
    """Read a word start time, tolerating None / missing / non-numeric values."""
    value = word.get("start") if isinstance(word, dict) else getattr(word, "start", None)
    return None if value is None else float(value)


def _word_end(word):
    """Read a word end time, tolerating None / missing / non-numeric values."""
    value = word.get("end") if isinstance(word, dict) else getattr(word, "end", None)
    return None if value is None else float(value)


def _word_probability(word):
    """Read a word's confidence, or None when the model did not provide one."""
    value = word.get("probability") if isinstance(word, dict) else getattr(word, "probability", None)
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _is_noise(text):
    """True when a caption token has no letters/digits (e.g. '...', '-', '♪')."""
    return not any(ch.isalnum() for ch in text)


def _normalize_words(words):
    """Turn raw Word objects/dicts into clean {text,start,end} dicts.

    Only clearly broken tokens are dropped: empty text, punctuation-only
    tokens, and words whose probability is below MIN_WORD_PROBABILITY (0.10).
    Moderate-confidence words inside a real phrase are kept so a single shaky
    token does not drop otherwise valid speech. Missing times are forward-filled
    and inverted spans are repaired so later timing math never sees None or
    negatives.
    """
    normalized = []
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
        if end < start:
            end = start
        # Clamp a single word to MAX_WORD_DURATION; whisper sometimes stretches
        # one word across a pause, which would otherwise hold a cue on screen
        # long after the voice stopped.
        if end - start > MAX_WORD_DURATION:
            end = start + MAX_WORD_DURATION
        normalized.append({"text": text, "start": start, "end": end})
        prev_end = end
    return normalized


def make_bursts(words):
    """Group word timestamps into 2-4 word bursts with gap-aware timing.

    - Each cue starts exactly on its first word's start (no pre-roll, so it
      never jumps ahead of the voice) and ends on its last word's end plus at
      most MAX_BURST_TAIL, clamped before the next word.
    - A burst never bridges a pause longer than MAX_WORD_GAP.
    - Empty / punct-only / low-confidence tokens are dropped by
      _normalize_words.
    """
    normalized = _normalize_words(words)
    bursts = []
    i = 0
    n = len(normalized)
    while i < n:
        remaining = n - i
        size = 3 if remaining > 4 else remaining

        # Grow the chunk up to `size` words, but stop at a long silent gap.
        count = 1
        while count < size:
            gap = normalized[i + count]["start"] - normalized[i + count - 1]["end"]
            if gap > MAX_WORD_GAP:
                break
            count += 1

        start = normalized[i]["start"]
        last_end = normalized[i + count - 1]["end"]
        next_start = normalized[i + count]["start"] if i + count < n else None

        # Anchor the start to the first word and let the cue linger only a hair
        # past the last word, never across the silence that follows it.
        end = last_end + MAX_BURST_TAIL
        if next_start is not None:
            end = min(end, next_start)
        end = max(start, end)

        text = " ".join(w["text"] for w in normalized[i:i + count])

        gap_before = (i > 0 and
                      normalized[i]["start"] - normalized[i - 1]["end"] > MAX_WORD_GAP)
        # Only fold a lone word into the previous burst when it is a near-instant
        # token; a real single word (e.g. "close") gets its own short cue so it
        # is never discarded or swallowed.
        merge_lone = (
            count == 1 and bursts and not gap_before
            and (last_end - start) <= 0.15
        )
        if merge_lone:
            bursts[-1]["text"] = (bursts[-1]["text"] + " " + text).strip()
            bursts[-1]["end"] = min(last_end + MAX_BURST_TAIL, end)
            bursts[-1]["end"] = max(bursts[-1]["start"], bursts[-1]["end"])
        elif text:
            bursts.append({"start": start, "end": end, "text": text})

        i += count
    return bursts


def fallback_bursts(text, start, end):
    """Split segment text into 2-4 word bursts with capped proportional timing.

    Used when a segment has no word-level timestamps. Noise-only tokens are
    dropped, each word is assumed to occupy at most MAX_WORD_DURATION, and the
    speech window is capped to word-count * MAX_WORD_DURATION so cues never
    stretch across a long silent tail or the segment's full (padded) end.
    """
    words = [w for w in text.split() if w and not _is_noise(w)]
    n = len(words)
    if n == 0:
        return []
    start = 0.0 if start is None else float(start)
    end = start if end is None else float(end)
    if end < start:
        end = start

    available = end - start
    # Speech is normally shorter than the segment; cap by a per-word rate so we
    # stop before any silent tail instead of filling to `end`.
    speech = min(available, n * MAX_WORD_DURATION)
    if speech <= 0:
        speech = MAX_BURST_TAIL

    bursts = []
    i = 0
    while i < n:
        remaining = n - i
        size = 3 if remaining > 4 else remaining
        chunk = words[i:i + size]

        cue_start = start + speech * (i / n)
        cue_end = start + speech * ((i + size) / n)
        cue_end = min(cue_end, start + speech, end)

        if remaining == 1 and bursts:
            bursts[-1]["text"] = (bursts[-1]["text"] + " " + chunk[0]).strip()
            bursts[-1]["end"] = max(bursts[-1]["end"], cue_end)
        else:
            bursts.append({
                "start": cue_start,
                "end": max(cue_start, cue_end),
                "text": " ".join(chunk),
            })
        i += size
    return bursts


def write_ass_file(bursts, ass_path, font_size=DEFAULT_FONT_SIZE):
    """Write bursts to a temporary .ass caption file."""
    header = [
        "[Script Info]",
        "Title: clip subtitles",
        "ScriptType: v4.00+",
        f"PlayResX: {TARGET_WIDTH}",
        f"PlayResY: {TARGET_HEIGHT}",
        "WrapStyle: 0",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, "
        "ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
        "MarginL, MarginR, MarginV, Encoding",
        ASS_STYLE.format(size=font_size),
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, "
        "Effect, Text",
    ]

    lines = list(header)
    for burst in bursts:
        text = (burst.get("text") or "").strip()
        if not text or _is_noise(text):
            continue
        start = format_ass_timestamp(burst["start"])
        end = format_ass_timestamp(burst["end"])
        lines.append(
            f"Dialogue: 0,{start},{end},Default,,0,0,0,,{text}"
        )

    ass_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# --- Config -----------------------------------------------------------------

def load_options():
    """Read optional render/transcription overrides from config.json."""
    data = {}
    try:
        if CONFIG_FILE.exists():
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        log(f"WARNING: could not read config.json ({exc}); using defaults.")
        data = {}

    if not isinstance(data, dict):
        data = {}

    def pick_str(key, default):
        value = data.get(key)
        return value.strip() if isinstance(value, str) and value.strip() else default

    def pick_int(key, default):
        value = data.get(key)
        try:
            return int(value)
        except (TypeError, ValueError):
            return default

    encoder = pick_str("ffmpeg_encoder", DEFAULT_ENCODER)
    if encoder not in ENCODER_FLAGS:
        log(f"WARNING: unknown ffmpeg_encoder '{encoder}'; using {DEFAULT_ENCODER}.")
        encoder = DEFAULT_ENCODER

    return {
        "model_size": pick_str("whisper_model", DEFAULT_MODEL_SIZE),
        "device": pick_str("whisper_device", DEFAULT_DEVICE),
        "compute_type": pick_str("whisper_compute_type", DEFAULT_COMPUTE_TYPE),
        "encoder": encoder,
        "font_size": max(8, pick_int("subtitle_font_size", DEFAULT_FONT_SIZE)),
    }


# --- External tools ---------------------------------------------------------

def find_ffmpeg():
    """Locate ffmpeg/ffprobe on PATH (or next to the venv's Scripts dir)."""
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if ffmpeg and ffprobe:
        return ffmpeg, ffprobe
    return None, None


def has_audio(ffprobe, video_path):
    """Return True when the file has at least one audio stream."""
    try:
        result = subprocess.run(
            [
                ffprobe,
                "-v", "error",
                "-select_streams", "a",
                "-show_entries", "stream=codec_type",
                "-of", "csv=p=0",
                str(video_path),
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        log(f"WARNING: ffprobe failed ({exc}); assuming audio is present.")
        return True
    return result.returncode == 0 and bool(result.stdout.strip())


# --- Transcription ----------------------------------------------------------

def decode_audio(video_path):
    """Decode a clip's audio to 16 kHz mono float32 samples via ffmpeg.

    Returns a numpy float32 array in [-1, 1], or None if decoding fails.
    """
    ffmpeg, _ = find_ffmpeg()
    if not ffmpeg:
        return None

    command = [
        ffmpeg,
        "-hide_banner",
        "-loglevel", "error",
        "-i", str(video_path),
        "-vn",
        "-ac", "1",
        "-ar", "16000",
        "-f", "s16le",
        "-",
    ]
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            timeout=TRANSCRIBE_TIMEOUT or None,
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        log(f"ERROR: audio decode failed ({exc})")
        return None

    if result.returncode != 0 or not result.stdout:
        detail = (result.stderr or b"").decode(errors="replace").strip().splitlines()
        log(f"ERROR: ffmpeg audio decode failed: {detail[-1] if detail else 'no output'}")
        return None

    return np.frombuffer(result.stdout, dtype=np.int16).astype(np.float32) / 32768.0


def clean_bursts(bursts):
    """Final safety net: drop empty/noise cues, repair timing, enforce limits.

    - Text with no alphanumerics is discarded.
    - Missing/inverted timing is repaired.
    - A cue longer than MAX_WORD_DURATION * 4 (or spanning a gap the splitter
      would have broken) is trimmed so it cannot linger over silence or bridge
      a long pause regardless of how it was built.
    """
    cleaned = []
    for burst in bursts:
        text = (burst.get("text") or "").strip()
        if not text or _is_noise(text):
            continue
        start = burst.get("start")
        end = burst.get("end")
        start = 0.0 if start is None else float(start)
        end = start if end is None else float(end)
        if end <= start:
            end = start + MAX_BURST_TAIL
        # Never hold a caption longer than the words it contains could plausibly
        # take (2-4 words at the per-word cap) — this catches frame-wide spans
        # produced by mis-timed words upstream.
        word_count = len(text.split())
        limit = max(1, word_count) * MAX_WORD_DURATION + MAX_BURST_TAIL
        if end - start > limit:
            end = start + limit
        cleaned.append({"start": start, "end": end, "text": text})
    cleaned.sort(key=lambda b: b["start"])
    return cleaned


def quality_gate(bursts, min_words=4, min_speech_seconds=1.0, min_bursts=1):
    """Reject clips with too little/empty speech so bad renders are not marked ready."""
    if len(bursts) < min_bursts:
        return False, "no_subtitle_bursts"
    words = sum(len(str(b.get("text", "")).split()) for b in bursts)
    speech = sum(max(0.0, float(b["end"]) - float(b["start"])) for b in bursts)
    if words < min_words:
        return False, f"too_little_speech_words:{words}"
    if speech < min_speech_seconds:
        return False, f"too_little_speech:{speech:.2f}s"
    return True, ""


def _segments_to_bursts(segments):
    """Collect bursts from faster-whisper segments (word-level when present)."""
    bursts = []
    for segment in segments:
        words = list(getattr(segment, "words", []) or [])
        if words:
            bursts.extend(make_bursts(words))
        else:
            start = getattr(segment, "start", None)
            end = getattr(segment, "end", None)
            text = (getattr(segment, "text", "") or "").strip()
            if text:
                bursts.extend(fallback_bursts(text, start, end))

    return clean_bursts(bursts)


def speech_trim_window(bursts, media_duration, pad_start=0.25, pad_end=0.40, min_save=0.40):
    """Trim dead air using burst (word) timestamps; keep a small safety pad."""
    if not bursts or media_duration <= 0:
        return 0.0, None
    start = max(0.0, float(bursts[0]["start"]) - pad_start)
    end = min(float(media_duration), float(bursts[-1]["end"]) + pad_end)
    if start < min_save:
        start = 0.0
    if (float(media_duration) - end) < min_save:
        end = float(media_duration)
    if end <= start:
        return 0.0, None
    duration = end - start
    if (start <= 0.0) and (end >= float(media_duration) - 0.05):
        return 0.0, None
    return start, duration


def shift_bursts(bursts, offset):
    shifted = []
    for burst in bursts:
        start = max(0.0, float(burst["start"]) - offset)
        end = max(0.0, float(burst["end"]) - offset)
        if end > start:
            shifted.append({"start": start, "end": end, "text": burst["text"]})
    return shifted


def transcribe(model, video_path, ass_path, options, media_duration):
    """Transcribe video_path into burst captions in ass_path.

    Uses task="translate" so non-English speech is rendered as English
    subtitles; English passes through unchanged. Speech is chunked into punchy
    2-4 word bursts with tight timing so captions close promptly.

    Audio is decoded by ffmpeg to 16 kHz mono PCM and passed to faster-whisper
    as a numpy array. This bypasses faster-whisper's PyAV path entirely, so it
    works regardless of the installed `av` version.

    Retry policy when the first pass yields 0 bursts:
      1. Retry with vad_filter=False + task="transcribe".
      2. Retry with a larger model (small, then medium) if available.
    Every attempt logs whether it recovered bursts.
    """
    audio = decode_audio(video_path)
    if audio is None:
        raise RuntimeError("could not decode audio with ffmpeg")

    segments, info = model.transcribe(
        audio,
        task="translate",     # always produce English captions
        vad_filter=True,      # skip silence so short clips do not get junk
        beam_size=5,
        word_timestamps=True,  # needed for burst chunking
    )
    log(
        f"Detected language: {info.language} "
        f"(p={info.language_probability:.2f}) -> English subtitles"
    )
    bursts = _segments_to_bursts(segments)
    retry_note = ""

    if not bursts:
        log("WARNING: transcription produced no speech bursts on first pass; "
            "retrying with vad_filter=False and task=transcribe.")
        segments2, info2 = model.transcribe(
            audio,
            task="transcribe",
            vad_filter=False,
            beam_size=5,
            word_timestamps=True,
        )
        log(
            f"Retry language: {info2.language} "
            f"(p={info2.language_probability:.2f})"
        )
        bursts = _segments_to_bursts(segments2)
        if bursts:
            retry_note = " (recovered on softer-VAD retry)"
            log(f"Retry recovered {len(bursts)} burst(s) with softer VAD.")
        else:
            log("WARNING: softer-VAD retry still produced no bursts; "
                "trying a larger model.")

    if not bursts:
        configured = options.get("model_size") or DEFAULT_MODEL_SIZE
        candidates = [size for size in ("small", "medium") if size != configured]
        for size in candidates:
            try:
                log(f"Loading larger faster-whisper model '{size}' for retry...")
                bigger = WhisperModel(
                    size,
                    device=options["device"],
                    compute_type=options["compute_type"],
                    download_root=DEFAULT_MODEL_DIR,
                )
                segments3, _ = bigger.transcribe(
                    audio,
                    task="translate",
                    vad_filter=True,
                    beam_size=5,
                    word_timestamps=True,
                )
            except Exception as exc:  # model may not be downloadable/available
                log(f"WARNING: larger model '{size}' unavailable ({exc}).")
                continue
            bursts = _segments_to_bursts(segments3)
            if bursts:
                retry_note = f" (recovered with model '{size}')"
                log(f"Retry recovered {len(bursts)} burst(s) with model '{size}'.")
                break
            log(f"WARNING: model '{size}' also produced no bursts.")

    ok, reason = quality_gate(bursts)
    if not ok:
        raise QualityGateError(reason)

    trim_start, trim_duration = speech_trim_window(bursts, media_duration)
    render_bursts = shift_bursts(bursts, trim_start) if trim_start > 0 else bursts
    if trim_start > 0:
        log(
            f"Trimmed dead air: start={trim_start:.2f}s "
            f"duration={float(trim_duration):.2f}s (kept speech padding)."
        )

    write_ass_file(render_bursts, ass_path, options["font_size"])
    count = len(render_bursts)
    log(f"Wrote {count} subtitle burst cue(s) to {ass_path.name}{retry_note}")
    return trim_start, trim_duration


# --- Rendering --------------------------------------------------------------

def build_ffmpeg_command(ffmpeg, input_rel, ass_rel, output_rel, encoder, font_size, with_subs, trim_start=0.0, trim_duration=None):
    """Assemble the ffmpeg arguments for the vertical render.

    Paths are relative to READY_DIR (the subprocess cwd) so Windows drive
    colons never appear inside the subtitles filter argument. Styling already
    lives in the generated .ass file, so no force_style is needed here.
    """
    filters = [
        # Clean 9:16: fit source inside 1080x1920, then pad to canvas (no zoom-crop).
        f"scale={TARGET_WIDTH}:{TARGET_HEIGHT}:force_original_aspect_ratio=decrease:flags=bicubic",
        f"pad={TARGET_WIDTH}:{TARGET_HEIGHT}:(ow-iw)/2:(oh-ih)/2:color=black",
        "setsar=1",
    ]
    if with_subs:
        filters.append(f"subtitles={ass_rel}")

    command = [
        ffmpeg,
        "-hide_banner",
        "-loglevel", "error",
        "-y",
    ]
    if trim_start and trim_start > 0:
        command.extend(["-ss", f"{trim_start:.3f}"])
    if trim_duration is not None:
        command.extend(["-t", f"{max(0.1, float(trim_duration)):.3f}"])
    command.extend([
        "-i", input_rel,
        "-vf", ",".join(filters),
        *ENCODER_FLAGS.get(encoder, ENCODER_FLAGS["libx264"]),
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "160k",
        "-movflags", "+faststart",
        output_rel,
    ])
    return command


def run_ffmpeg(command):
    """Run ffmpeg from READY_DIR. Returns (ok, error_tail)."""
    try:
        result = subprocess.run(
            command,
            cwd=str(READY_DIR),
            capture_output=True,
            text=True,
            timeout=RENDER_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return False, "render timed out"
    except OSError as exc:
        return False, f"could not run ffmpeg ({exc})"

    if result.returncode == 0:
        return True, ""
    detail = (result.stderr or result.stdout or "").strip().splitlines()
    return False, " | ".join(detail[-4:]) if detail else "no output"


def render(input_path, ass_path, output_path, options, with_subs, trim_start=0.0, trim_duration=None):
    """Render the vertical video using a temporary .ass file.

    The .ass file is written just before this call; it is deleted (via finally)
    after render regardless of success/failure so ready/ never keeps a stray
    caption file.
    """
    ffmpeg, _ = find_ffmpeg()
    if not ffmpeg:
        log("ERROR: ffmpeg not found on PATH; cannot render.")
        return False

    # Input lives in raw/, which is a sibling of ready/.
    input_rel = f"../raw/{input_path.name}"
    ass_rel = ass_path.name
    output_rel = output_path.name

    attempts = [options["encoder"]]
    if options["encoder"] != "libx264":
        attempts.append("libx264")

    try:
        for encoder in attempts:
            command = build_ffmpeg_command(
                ffmpeg, input_rel, ass_rel, output_rel, encoder,
                options["font_size"], with_subs, trim_start, trim_duration,
            )
            log(f"Rendering with {encoder}...")
            ok, error = run_ffmpeg(command)
            if ok and output_path.exists() and output_path.stat().st_size > 0:
                return True

            # Remove partial output so a retry starts clean.
            output_path.unlink(missing_ok=True)
            log(f"ERROR: ffmpeg ({encoder}) failed: {error}")
            if encoder != attempts[-1]:
                log("Falling back to libx264.")

        return False
    finally:
        ass_path.unlink(missing_ok=True)


# --- Per-clip pipeline ------------------------------------------------------

def find_state_key(processed, clip_id):
    """Return the existing state key for clip_id, comparing case-insensitively."""
    if clip_id in processed:
        return clip_id
    folded = clip_id.casefold()
    for key in processed:
        if isinstance(key, str) and key.casefold() == folded:
            return key
    return None


def has_ready_output(clip_id):
    """True when ready/<clip_id>.mp4 exists on disk with a non-zero size."""
    output_path = READY_DIR / f"{clip_id}.mp4"
    return output_path.exists() and output_path.stat().st_size > 0


def is_already_rendered(entry, clip_id):
    """A clip counts as done only when its ready output exists on disk.

    state.json alone is not enough: fetch.py writes a fresh download entry with
    no render fields, and an interrupted run may record a ready_file that was
    later deleted. Requiring the on-disk file prevents skipping pending clips.
    """
    if has_ready_output(clip_id):
        return True
    if not isinstance(entry, dict):
        return False
    ready_file = entry.get("ready_file")
    if not ready_file:
        return False
    return (BASE_DIR / ready_file).exists()


def get_media_duration(ffprobe, video_path):
    """Return media duration in seconds, or 0.0 when unavailable."""
    if not ffprobe or not video_path.exists():
        return 0.0
    result = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(video_path)],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        return 0.0
    try:
        return max(0.0, float((result.stdout or "").strip()))
    except ValueError:
        return 0.0


def process_clip(model, clip_path, entry, state, options):
    """Transcribe + render one clip. Returns True when state was updated."""
    clip_id = clip_path.stem
    output_path = READY_DIR / f"{clip_id}.mp4"
    ass_path = READY_DIR / f"{clip_id}.ass"

    if output_path.exists() and output_path.stat().st_size > 0:
        log(f"Ready file already on disk, recording it: {output_path.name}")
        record_success(state, clip_id, entry, output_path, ass_path, with_subs=False)
        save_state(state)
        return True

    log(f"Processing {clip_path.name} ({clip_path.stat().st_size / 1024 / 1024:.1f} MB)")

    ffmpeg, ffprobe = find_ffmpeg()
    if not ffmpeg:
        log("ERROR: ffmpeg/ffprobe not found on PATH. Install ffmpeg and retry.")
        return False

    with_subs = True
    trim_start = 0.0
    trim_duration = None
    media_duration = get_media_duration(ffprobe, clip_path)
    if not has_audio(ffprobe, clip_path):
        log("WARNING: no audio stream; rendering without subtitles.")
        with_subs = False
    else:
        try:
            trim_start, trim_duration = transcribe(model, clip_path, ass_path, options, media_duration)
            with_subs = True
        except QualityGateError as exc:
            log(f"SKIP quality gate: {clip_id} ({exc})")
            ass_path.unlink(missing_ok=True)
            processed = state.setdefault("processed", {})
            key = find_state_key(processed, clip_id) or clip_id
            current = processed.get(key) if isinstance(processed.get(key), dict) else (entry if isinstance(entry, dict) else {})
            processed[key] = {**current, "status": "failed", "error": f"quality_gate:{exc}", "failed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
            save_state(state)
            return False
        except Exception as exc:  # a bad clip must not stop the batch
            log(f"ERROR: transcription failed ({exc}); rendering without subtitles.")
            with_subs = False
            ass_path.unlink(missing_ok=True)

    if not with_subs:
        ass_path.unlink(missing_ok=True)

    if not render(clip_path, ass_path, output_path, options, with_subs, trim_start, trim_duration):
        return False

    size_mb = output_path.stat().st_size / 1024 / 1024
    log(f"Saved {output_path.name} ({size_mb:.1f} MB)")
    record_success(state, clip_id, entry, output_path, ass_path, with_subs)
    # Save after every completed clip so a crash keeps finished work.
    save_state(state)
    return True


def record_success(state, clip_id, entry, output_path, ass_path, with_subs):
    """Store the render result inside the clip's existing state entry."""
    processed = state.setdefault("processed", {})
    if not isinstance(processed.get(clip_id), dict):
        processed[clip_id] = entry if isinstance(entry, dict) else {}

    processed[clip_id].update(
        {
            "ready_file": str(output_path.relative_to(BASE_DIR)).replace("\\", "/"),
            "subtitle_file": (
                str(ass_path.relative_to(BASE_DIR)).replace("\\", "/")
                if with_subs and ass_path.exists()
                else None
            ),
            "processed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
    )
    # A successful render clears any prior failure markers.
    processed[clip_id].pop("status", None)
    processed[clip_id].pop("error", None)
    processed[clip_id].pop("failed_at", None)


# --- Main -------------------------------------------------------------------

def main():
    ffmpeg, _ = find_ffmpeg()
    if not ffmpeg:
        log("ERROR: ffmpeg/ffprobe not found on PATH. Install ffmpeg and retry.")
        return 1

    if not RAW_DIR.exists():
        log("raw/ does not exist; nothing to process.")
        return 0

    clips = sorted(path for path in RAW_DIR.glob("*.mp4") if path.is_file())
    if not clips:
        log("No .mp4 files in raw/; nothing to process.")
        return 0

    state = load_state()
    processed = state.setdefault("processed", {})
    if not isinstance(processed, dict):
        processed = {}
        state["processed"] = processed

    pending = []
    for clip_path in clips:
        clip_id = clip_path.stem
        state_key = find_state_key(processed, clip_id)
        entry = processed.get(state_key) if state_key else None
        if is_already_rendered(entry, clip_id):
            continue
        pending.append((clip_path, entry))

    log(
        f"{len(clips)} clip(s) in raw/, {len(pending)} need processing "
        f"({len(clips) - len(pending)} already rendered)."
    )
    if not pending:
        return 0

    options = load_options()
    log(
        f"Loading faster-whisper model '{options['model_size']}' "
        f"({options['device']}, {options['compute_type']})..."
    )
    model = WhisperModel(
        options["model_size"],
        device=options["device"],
        compute_type=options["compute_type"],
        download_root=DEFAULT_MODEL_DIR,
    )

    ready_count = 0
    failed_count = 0
    for clip_path, entry in pending:
        try:
            if process_clip(model, clip_path, entry, state, options):
                ready_count += 1
            else:
                failed_count += 1
        except BaseException:  # noqa: BLE001 - one bad clip must not stop the batch
            log(f"ERROR: unexpected failure on {clip_path.name}:")
            traceback.print_exc()
            failed_count += 1

    log(f"Done. {ready_count} clip(s) ready, {failed_count} failed.")
    return 0 if failed_count == 0 else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except BaseException:
        traceback.print_exc()
        raise SystemExit(1)
