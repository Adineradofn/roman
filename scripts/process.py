#!/usr/bin/env python3
r"""Step 2 - turn downloaded clips into vertical 1080x1920 videos with subtitles.

Run with:
    .venv\Scripts\python.exe scripts\process.py

Flow:
  1. Scan videos/raw/*.mp4 for clips that still need work.
  2. Cut: pick the parts to keep (cut_mode) and transcribe them with faster-whisper,
     translating non-English speech to English in punchy 2-4 word bursts.
  3. Save a clean cut video plus its subtitle text in videos/cut/<clip_id>.mp4/.json.
  4. Render subtitles and background into videos/ready/<clip_id>.mp4 using the saved
     Preview settings. With --cut-only this step is left to the Preview page.
  5. Save state.json after each clip so an interrupted run resumes cleanly.

A failure on one clip is logged and skipped; the run continues.

Optional config.json keys (all have sane defaults):
    whisper_model        "small"         # base / small / medium ...
    whisper_device       "cpu"           # cpu or cuda
    whisper_compute_type "int8"          # int8, int8_float16, float16 ...
    ffmpeg_encoder       "libx264"       # or h264_nvenc / h264_qsv / h264_amf
    subtitle_font_size   44
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import traceback
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

try:
    import runtime
except ImportError:
    from scripts import runtime

WHISPER_HOME = str(runtime.whisper_home())
os.environ.setdefault("HF_HOME", WHISPER_HOME)
os.environ.setdefault("HUGGINGFACE_HUB_CACHE", os.path.join(WHISPER_HOME, "hub"))

import numpy as np
from faster_whisper import WhisperModel

try:
    from fetch import BASE_DIR, STATE_FILE, load_state, log, save_state
except ImportError:
    from scripts.fetch import BASE_DIR, STATE_FILE, load_state, log, save_state

try:
    import render_look as look
except ImportError:
    from scripts import render_look as look

try:
    import speech_model
except ImportError:
    from scripts import speech_model

VIDEOS_DIR = BASE_DIR / "videos"
RAW_DIR = VIDEOS_DIR / "raw"
CUT_DIR = VIDEOS_DIR / "cut"
READY_DIR = VIDEOS_DIR / "ready"
CONFIG_FILE = BASE_DIR / "config" / "config.json"

DEFAULT_MODEL_SIZE = "small"
DEFAULT_MODEL_DIR = WHISPER_HOME
DEFAULT_DEVICE = "cpu"
DEFAULT_COMPUTE_TYPE = "int8"
DEFAULT_ENCODER = "libx264"
SOUND_FROM_START = "aresample=async=1:first_pts=0"
HDR_TRANSFERS = ("smpte2084", "arib-std-b67")
HDR_TO_NORMAL = (
    "zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:param=0.7:desat=0,"
    "zscale=t=bt709:m=bt709:r=tv,"
)
DEINTERLACE = "bwdif=mode=send_frame,"
DEFAULT_FONT_SIZE = look.DEFAULT_FONT_SIZE

CAPTION_MARGIN_V = look.CAPTION_MARGIN_V

CUT_MODE_NONE = "none"
CUT_MODE_SILENCE = "silence"
CUT_MODE_INTERESTING = "interesting"
CUT_MODES = (CUT_MODE_NONE, CUT_MODE_SILENCE, CUT_MODE_INTERESTING)

INTERESTING_METHOD_ANALYSIS = "analysis"
INTERESTING_METHOD_AUDIO = "audio"
INTERESTING_METHODS = (INTERESTING_METHOD_ANALYSIS, INTERESTING_METHOD_AUDIO)

DEFAULT_INTERESTING_DURATION = 30.0
KEEP_WHOLE_SECONDS = 90.0
SUBTITLE_LANGUAGES = ("english", "spoken")
SUBTITLE_PRESETS = ("none", "fps", "valorant")
VALORANT_PROMPT = (
    "FPS and gaming comms and callouts: clutch, ace, eco, thrifty, mid, main, flank, push, rotate, defuse, plant, spike, bomb, "
    "headshot, one-tap, diff, whiff, lit, crack, knock, revive, shield, ult, GG, NT, heaven, hell, catwalk, hookah, "
    "Jett, Reyna, Clove, Omen, Sova, Cypher, Killjoy, Viper, Raze, Neon, Iso, Vyse, Tejo, Vandal, Phantom, Operator, Sheriff, "
    "Ascent, Bind, Haven, Split, Lotus, Sunset, Abyss, Mirage, Inferno, Dust2, Nuke, Wraith, Octane, Lifeline, Warzone."
)
VALORANT_FIXES = (
    (r"\bvan\s+doll\b", "Vandal"),
    (r"\bvan\s+dell\b", "Vandal"),
    (r"\bwon\s+tap\b", "one-tap"),
    (r"\bone\s+tab\b", "one-tap"),
    (r"\brain\s+a\b", "Reyna"),
    (r"\bsofa\b", "Sova"),
    (r"\bcipher\b", "Cypher"),
    (r"\bcloves\b", "Clove"),
    (r"\bthrifts\b", "thrifty"),
    (r"\bhooker\b", "Hookah"),
)
WHISPER_MODELS = ("small", "medium", "large-v3-turbo")
SILENCE_NOISE_DB = -35.0
SILENCE_MIN_DURATION = 0.4
SILENCE_PAD = 0.15
SILENCE_MIN_KEEP = 0.8
QUIET_SHARE = 0.25
AUDIO_WINDOW_SECONDS = 1.0

MAX_WORD_GAP = 0.45
MAX_BURST_TAIL = 0.03

MIN_WORD_PROBABILITY = 0.10

MAX_WORD_DURATION = 0.35

TRANSCRIBE_TIMEOUT = 600
RENDER_TIMEOUT = 900
CUT_BATCH = 40
CUT_SETTINGS = ("cut_mode", "subtitles_in", "interesting_method", "interesting_duration")

class QualityGateError(RuntimeError):
    pass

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
        if not text or look.is_noise(text):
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
        if end - start > MAX_WORD_DURATION:
            end = start + MAX_WORD_DURATION
        if normalized and text[0] == "-" and not _word_text(word)[0].isspace():
            normalized[-1]["text"] += text
            normalized[-1]["end"] = prev_end = max(prev_end, end)
            continue
        normalized.append({"text": text, "start": start, "end": end})
        prev_end = end
    return normalized

def _word_starts(words):
    """The start of every word in the joined text; a token with several words shares its time."""
    starts = []
    for word in words:
        parts = word["text"].split()
        step = (word["end"] - word["start"]) / len(parts)
        starts += [word["start"] + step * index for index in range(len(parts))]
    return starts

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

        gap_before = (i > 0 and
                      normalized[i]["start"] - normalized[i - 1]["end"] > MAX_WORD_GAP)
        merge_lone = (
            count == 1 and bursts and not gap_before
            and (last_end - start) <= 0.15
        )
        if merge_lone:
            bursts[-1]["text"] = (bursts[-1]["text"] + " " + text).strip()
            bursts[-1]["end"] = min(last_end + MAX_BURST_TAIL, end)
            bursts[-1]["end"] = max(bursts[-1]["start"], bursts[-1]["end"])
            bursts[-1]["words"] += _word_starts(normalized[i:i + count])
        elif text:
            bursts.append({"start": start, "end": end, "text": text, "words": _word_starts(normalized[i:i + count])})

        i += count
    return bursts

def fallback_bursts(text, start, end):
    """Split segment text into 2-4 word bursts with capped proportional timing.

    Used when a segment has no word-level timestamps. Noise-only tokens are
    dropped, each word is assumed to occupy at most MAX_WORD_DURATION, and the
    speech window is capped to word-count * MAX_WORD_DURATION so cues never
    stretch across a long silent tail or the segment's full (padded) end.
    """
    words = [w for w in text.split() if w and not look.is_noise(w)]
    n = len(words)
    if n == 0:
        return []
    start = 0.0 if start is None else float(start)
    end = start if end is None else float(end)
    if end < start:
        end = start

    available = end - start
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
            bursts[-1]["words"].append(cue_start)
        else:
            bursts.append({
                "start": cue_start,
                "end": max(cue_start, cue_end),
                "text": " ".join(chunk),
                "words": [start + speech * ((i + index) / n) for index in range(len(chunk))],
            })
        i += size
    return bursts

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

    def pick_float(key, default=None):
        value = data.get(key)
        if value is None or value == "":
            return default
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    encoder = pick_str("ffmpeg_encoder", DEFAULT_ENCODER)
    if encoder not in look.ENCODER_FLAGS:
        log(f"WARNING: unknown ffmpeg_encoder '{encoder}'; using {DEFAULT_ENCODER}.")
        encoder = DEFAULT_ENCODER

    cut_mode = pick_str("cut_mode", CUT_MODE_NONE).lower()
    if cut_mode not in CUT_MODES:
        log(f"WARNING: unknown cut_mode '{cut_mode}'; using {CUT_MODE_NONE}.")
        cut_mode = CUT_MODE_NONE

    interesting_method = pick_str("interesting_method", INTERESTING_METHOD_ANALYSIS).lower()
    if interesting_method not in INTERESTING_METHODS:
        interesting_method = INTERESTING_METHOD_ANALYSIS

    background = look.resolve_background(pick_str("background", ""), pick_str("layout", ""))

    orientation = pick_str("video_orientation", "vertical").lower()
    if orientation not in ("vertical", "horizontal"):
        orientation = "vertical"

    interesting_duration = pick_float("interesting_duration", DEFAULT_INTERESTING_DURATION)
    if interesting_duration is None or interesting_duration < 3.0:
        interesting_duration = DEFAULT_INTERESTING_DURATION

    subtitles_in = pick_str("subtitles_in", SUBTITLE_LANGUAGES[0]).lower()
    if subtitles_in not in SUBTITLE_LANGUAGES:
        subtitles_in = SUBTITLE_LANGUAGES[0]

    subtitle_preset = pick_str("subtitle_preset", SUBTITLE_PRESETS[0]).lower()
    if subtitle_preset not in SUBTITLE_PRESETS:
        subtitle_preset = SUBTITLE_PRESETS[0]

    subtitle_custom_words = pick_str("subtitle_custom_words", "").strip()[:300]
    isolate_voice_subs = pick_str("isolate_voice_subs", "off").lower() in ("on", "true", "1", "yes")

    return {
        "subtitles_in": subtitles_in,
        "subtitle_preset": subtitle_preset,
        "subtitle_custom_words": subtitle_custom_words,
        "isolate_voice_subs": isolate_voice_subs,
        "model_size": pick_str("whisper_model", DEFAULT_MODEL_SIZE),
        "device": pick_str("whisper_device", DEFAULT_DEVICE),
        "compute_type": pick_str("whisper_compute_type", DEFAULT_COMPUTE_TYPE),
        "encoder": encoder,
        "font_size": max(8, pick_int("subtitle_font_size", DEFAULT_FONT_SIZE)),
        "margin_v": max(40, pick_int("subtitle_margin_v", CAPTION_MARGIN_V)),
        "orientation": orientation,
        "background": background,
        "style": look.clean_style({key: pick_str(name, "") for key, name in look.STYLE_KEYS.items()}),
        "cut_mode": cut_mode,
        "interesting_method": interesting_method,
        "interesting_duration": interesting_duration,
        "trim_start": pick_float("trim_start", None),
        "trim_duration": pick_float("trim_duration", None),
        "trim_start_offset": pick_float("trim_start_offset", 0.0) or 0.0,
        "trim_end_offset": pick_float("trim_end_offset", 0.0) or 0.0,
    }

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
        "-map", "0:a:0",
        "-af", SOUND_FROM_START,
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
        text = look.sanitize_subtitle_text(burst.get("text", ""))
        if not text or look.is_noise(text):
            continue
        start = burst.get("start")
        end = burst.get("end")
        start = 0.0 if start is None else float(start)
        end = start if end is None else float(end)
        if end <= start:
            end = start + MAX_BURST_TAIL
        word_count = len(text.split())
        limit = max(1, word_count) * MAX_WORD_DURATION + MAX_BURST_TAIL
        if end - start > limit:
            end = start + limit
        times = burst.get("words") or []
        cleaned.append({"start": start, "end": end, "text": text, **({"words": times} if len(times) == word_count else {})})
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


def _coerce_float(value):
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def resolve_trim_window(auto_start, auto_duration, media_duration, args=None, options=None):
    """Resolve final trim window: auto trim -> offsets -> absolute overrides -> clamp."""
    args = args or argparse.Namespace()
    options = options or {}
    start = max(0.0, float(auto_start or 0.0))
    media = float(media_duration) if media_duration and media_duration > 0 else None
    end = (start + float(auto_duration)) if auto_duration else media

    start_offset = _coerce_float(getattr(args, "trim_start_offset", None))
    if start_offset is None:
        start_offset = float(options.get("trim_start_offset") or 0.0)
    end_offset = _coerce_float(getattr(args, "trim_end_offset", None))
    if end_offset is None:
        end_offset = float(options.get("trim_end_offset") or 0.0)

    start += start_offset
    if end is not None:
        end += end_offset

    abs_start = _coerce_float(getattr(args, "trim_start", None))
    if abs_start is None:
        abs_start = _coerce_float(options.get("trim_start"))
    abs_duration = _coerce_float(getattr(args, "trim_duration", None))
    if abs_duration is None:
        abs_duration = _coerce_float(options.get("trim_duration"))

    if abs_start is not None:
        start = abs_start
    if abs_duration is not None:
        end = start + abs_duration

    if media is not None:
        start = min(max(0.0, start), max(0.0, media - 0.1))
        if end is None:
            end = media
        end = min(max(start + 0.1, end), media)
    else:
        start = max(0.0, start)
        if end is not None and end <= start:
            end = start + 0.1

    if end is None:
        return start, None
    duration = end - start
    if media is not None and start <= 0.0 and end >= media - 0.05 and abs_start is None and abs_duration is None and start_offset == 0.0 and end_offset == 0.0:
        return 0.0, None
    return start, duration

def fit_bursts(bursts, start, duration):
    """Move bursts onto the trimmed timeline and drop anything outside it."""
    fitted = []
    for burst in bursts:
        begin = max(0.0, float(burst["start"]) - start)
        end = min(duration, float(burst["end"]) - start)
        if end > begin:
            words = [round(max(begin, float(at) - start), 3) for at in burst.get("words") or []]
            fitted.append({"start": round(begin, 3), "end": round(end, 3), "text": burst["text"], **({"words": words} if words else {})})
    return fitted


def _run_silencedetect(ffmpeg, video_path):
    command = [
        ffmpeg, "-hide_banner", "-nostats", "-i", str(video_path), "-map", "0:a:0",
        "-af", f"{SOUND_FROM_START},silencedetect=noise={SILENCE_NOISE_DB}dB:d={SILENCE_MIN_DURATION}",
        "-f", "null", "-",
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=900)
    except (subprocess.TimeoutExpired, OSError) as exc:
        log(f"WARNING: silencedetect failed ({exc}).")
        return []
    text = result.stderr or ""
    intervals = []
    start = None
    for line in text.splitlines():
        if "silence_start:" in line:
            try:
                start = float(line.split("silence_start:", 1)[1].strip().split()[0])
            except (IndexError, ValueError):
                start = None
        elif "silence_end:" in line and start is not None:
            try:
                end = float(line.split("silence_end:", 1)[1].strip().split()[0])
                if end > start:
                    intervals.append({"start": start, "end": end})
            except (IndexError, ValueError):
                pass
            start = None
    if start is not None:
        intervals.append({"start": start, "end": float("inf")})
    return intervals


def quiet_edges(silences, media_duration):
    """How many seconds are silent at the very start and at the very end."""
    if not silences:
        return 0.0, 0.0
    first, last = silences[0], silences[-1]
    lead = min(first["end"], media_duration) if first["start"] <= 0.1 else 0.0
    tail = max(0.0, media_duration - last["start"]) if last["end"] >= media_duration - 0.1 else 0.0
    return lead, tail


def segments_between(silences, media_duration):
    """The parts with sound, or nothing when there is no silence or only silence."""
    if not silences:
        return []
    segments = []
    cursor = 0.0
    for silent in silences:
        seg_start = cursor
        seg_end = max(cursor, silent["start"])
        if seg_end - seg_start >= SILENCE_MIN_KEEP:
            segments.append((
                max(0.0, seg_start - SILENCE_PAD),
                min(media_duration, seg_end + SILENCE_PAD),
            ))
        cursor = max(cursor, silent["end"])
    if media_duration - cursor >= SILENCE_MIN_KEEP:
        segments.append((max(0.0, cursor - SILENCE_PAD), media_duration))
    return segments


def speech_segments_from_silence(ffmpeg, video_path, media_duration):
    return segments_between(_run_silencedetect(ffmpeg, video_path), media_duration)


def get_frame_rate(ffprobe, video_path):
    """Return the video frame rate as a Fraction, limited to 60 fps."""
    result = subprocess.run(
        [ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", str(video_path)],
        capture_output=True, text=True,
    )
    try:
        rate = Fraction((result.stdout or "").strip().strip(","))
    except (ValueError, ZeroDivisionError):
        return Fraction(30)
    return min(rate, Fraction(60)) if rate >= 1 else Fraction(30)


def picture_fixes(ffmpeg, ffprobe, video_path):
    """Filters that turn HDR into normal colors and interlaced video into whole frames."""
    result = subprocess.run(
        [ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_transfer,field_order", "-of", "json", str(video_path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    try:
        stream = json.loads(result.stdout or "{}")["streams"][0]
    except (ValueError, KeyError, IndexError):
        return ""
    fixes = DEINTERLACE if stream.get("field_order") in ("tt", "bb", "tb", "bt") else ""
    if stream.get("color_transfer") in HDR_TRANSFERS:
        filters = subprocess.run([ffmpeg, "-hide_banner", "-filters"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout or ""
        if " zscale " in filters and " tonemap " in filters:
            fixes += HDR_TO_NORMAL
        else:
            log("WARNING: this ffmpeg can't convert HDR colors, so the video may look pale.")
    return fixes


def snap_segments(segments, rate, media_duration):
    """Align segments to whole frames so cut points never drift from the audio."""
    fps = float(rate)
    last = int(media_duration * fps + 0.001)
    snapped = []
    for start, end in segments:
        first_frame = max(0, int(round(start * fps)))
        end_frame = min(last, int(round(end * fps)))
        if end_frame - first_frame >= 3:
            snapped.append((first_frame / fps, end_frame / fps))
    return snapped


def total_duration(segments):
    return sum(end - start for start, end in segments)


def slice_audio(audio, segments, sample_rate=16000):
    parts = [audio[int(round(start * sample_rate)):int(round(end * sample_rate))] for start, end in segments]
    return np.concatenate(parts) if parts else audio[:0]


def trim_segments(segments, start, duration):
    """Keep only the part of the joined segments inside [start, start + duration]."""
    stop = start + duration
    kept = []
    offset = 0.0
    for seg_start, seg_end in segments:
        length = seg_end - seg_start
        begin = max(0.0, start - offset)
        finish = min(length, stop - offset)
        if finish > begin:
            kept.append((seg_start + begin, seg_start + finish))
        offset += length
    return kept


def _run_cut(command, output_path):
    try:
        result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=RENDER_TIMEOUT)
    except (subprocess.TimeoutExpired, OSError) as exc:
        log(f"ERROR: cut failed ({exc}).")
        return False
    if result.returncode != 0 or not output_path.exists() or output_path.stat().st_size == 0:
        detail = (result.stderr or "").strip().splitlines()
        log(f"ERROR: cut failed: {' | '.join(detail[-4:]) if detail else 'no output'}")
        return False
    return True


def _join_segments(ffmpeg, video_path, segments, rate, with_audio, output_path, audio_flags, container, fixes=""):
    inputs = []
    graph = []
    labels = []
    fps = float(rate)
    for idx, (start, end) in enumerate(segments):
        duration = end - start
        frames = max(1, int(round(duration * fps)))
        inputs.extend(["-ss", f"{start:.6f}", "-t", f"{duration + 0.1:.6f}", "-i", str(video_path)])
        graph.append(
            f"[{idx}:v]{fixes}scale=trunc(iw/2)*2:trunc(ih/2)*2,setsar=1,fps=fps={rate}:start_time=0,format=yuv420p,"
            f"tpad=stop=8:stop_mode=clone,trim=end_frame={frames},setpts=PTS-STARTPTS[v{idx}]"
        )
        labels.append(f"[v{idx}]")
        if with_audio:
            graph.append(
                f"[{idx}:a]{SOUND_FROM_START},aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
                f"apad,atrim=end={frames / fps:.6f},asetpts=PTS-STARTPTS[a{idx}]"
            )
            labels.append(f"[a{idx}]")
    graph.append("".join(labels) + f"concat=n={len(segments)}:v=1:a={int(with_audio)}[v]" + ("[a]" if with_audio else ""))
    return _run_cut([
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y", *inputs,
        "-filter_complex", ";".join(graph), "-map", "[v]",
        *(["-map", "[a]", *audio_flags] if with_audio else []),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
        *container, str(output_path),
    ], output_path)


def write_cut_video(ffmpeg, video_path, segments, rate, with_audio, output_path):
    """Join the selected segments into one clean clip at the source size.

    Many segments are cut in batches, because Windows limits the length of a
    command. The batches are then joined without encoding the video again.
    """
    final_audio = ["-c:a", "aac", "-b:a", "160k"]
    final_container = ["-movflags", "+faststart", "-f", "mp4"]
    fixes = picture_fixes(ffmpeg, find_ffmpeg()[1] or "ffprobe", video_path)
    if len(segments) <= CUT_BATCH:
        return _join_segments(ffmpeg, video_path, segments, rate, with_audio, output_path, final_audio, final_container, fixes)
    with tempfile.TemporaryDirectory(prefix="_cut_", dir=output_path.parent, ignore_cleanup_errors=True) as folder:
        batches = [segments[i:i + CUT_BATCH] for i in range(0, len(segments), CUT_BATCH)]
        for number, batch in enumerate(batches):
            log(f"Cutting part {number + 1} of {len(batches)}...")
            part = Path(folder) / f"{number}.mov"
            if not _join_segments(ffmpeg, video_path, batch, rate, with_audio, part, ["-c:a", "pcm_s16le"], ["-f", "mov"], fixes):
                return False
        listing = Path(folder) / "list.txt"
        listing.write_text("".join(f"file {number}.mov\n" for number in range(len(batches))), encoding="ascii")
        return _run_cut([
            ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-i", str(listing),
            "-map", "0:v", *(["-map", "0:a", *final_audio] if with_audio else []),
            "-c:v", "copy", *final_container, str(output_path),
        ], output_path)


def _audio_energy_windows(audio, sample_rate=16000, window_seconds=AUDIO_WINDOW_SECONDS):
    window = max(1, int(sample_rate * window_seconds))
    if audio is None or audio.size < window:
        return []
    usable = (audio.size // window) * window
    frames = audio[:usable].reshape(-1, window)
    rms = np.sqrt(np.mean(frames ** 2, axis=1))
    return [float(v) for v in rms]


def pick_audio_activity_window(audio, media_duration, target_duration):
    energies = _audio_energy_windows(audio)
    if not energies:
        return None
    span = min(len(energies), max(1, int(round(target_duration / AUDIO_WINDOW_SECONDS))))
    prefix = np.concatenate(([0.0], np.cumsum(energies)))
    totals = prefix[span:] - prefix[:-span]
    best = int(np.argmax(totals))
    start = best * AUDIO_WINDOW_SECONDS
    end = min(media_duration, start + span * AUDIO_WINDOW_SECONDS)
    if end <= start:
        return None
    return {"start": start, "end": end, "reason": "audio_activity"}


def _chat_activity_window(state, clip_id, media_duration, target_duration):
    entry = None
    processed = state.get("processed") if isinstance(state, dict) else None
    if isinstance(processed, dict):
        key = find_state_key(processed, clip_id)
        if key:
            entry = processed.get(key)
    messages = (entry or {}).get("chat_messages") if isinstance(entry, dict) else None
    if not isinstance(messages, list) or not messages:
        return None
    try:
        sys.path.insert(0, str(BASE_DIR / "scripts"))
        import highlights
        candidates = highlights.score_chat_windows(messages, media_duration)
    except Exception as exc:
        log(f"WARNING: chat activity analysis unavailable ({exc}).")
        return None
    if not candidates:
        return None
    top = max(candidates, key=lambda c: float(c.get("score") or 0.0))
    middle = (float(top["start"]) + float(top["end"])) / 2.0
    half = target_duration / 2.0
    start = max(0.0, min(middle - half, media_duration - target_duration))
    end = min(media_duration, start + target_duration)
    if end <= start:
        return None
    return {"start": start, "end": end, "reason": "chat_activity"}


def _heatmap_activity_window(state, clip_id, media_duration, target_duration):
    entry = None
    processed = state.get("processed") if isinstance(state, dict) else None
    if isinstance(processed, dict):
        key = find_state_key(processed, clip_id)
        if key:
            entry = processed.get(key)
    heatmap = (entry or {}).get("most_replayed") if isinstance(entry, dict) else None
    if not isinstance(heatmap, list) or not heatmap:
        return None
    points = []
    for item in heatmap:
        if not isinstance(item, dict):
            continue
        try:
            points.append((float(item.get("start") or 0.0), float(item.get("weight") or 0.0)))
        except (TypeError, ValueError):
            continue
    if not points:
        return None
    best_start, _ = max(points, key=lambda p: p[1])
    start = max(0.0, min(best_start, media_duration - target_duration))
    end = min(media_duration, start + target_duration)
    if end <= start:
        return None
    return {"start": start, "end": end, "reason": "most_replayed"}


def pick_interesting_window(ffmpeg, video_path, clip_id, state, options, audio=None):
    _, ffprobe = find_ffmpeg()
    media_duration = get_media_duration(ffprobe, video_path)
    if media_duration <= 0:
        return None
    target_duration = float(options.get("interesting_duration") or DEFAULT_INTERESTING_DURATION)
    if media_duration <= max(target_duration, KEEP_WHOLE_SECONDS + 1):
        return {"start": 0.0, "end": media_duration, "reason": "short_clip"}
    method = str(options.get("interesting_method") or INTERESTING_METHOD_ANALYSIS).lower()
    if method == INTERESTING_METHOD_ANALYSIS:
        url = ""
        processed = state.get("processed") if isinstance(state, dict) else None
        if isinstance(processed, dict):
            key = find_state_key(processed, clip_id)
            entry = processed.get(key) if key else None
            if isinstance(entry, dict):
                url = str(entry.get("url") or "")
        window = None
        if "twitch.tv" in url.lower():
            window = _chat_activity_window(state, clip_id, media_duration, target_duration)
        elif "youtube.com" in url.lower() or "youtu.be" in url.lower():
            window = _heatmap_activity_window(state, clip_id, media_duration, target_duration)
        if window:
            return window
        log("Analysis data unavailable; falling back to audio activity.")
    if audio is None:
        audio = decode_audio(video_path)
    window = pick_audio_activity_window(audio, media_duration, target_duration)
    if window is None:
        window = _audio_energy_windows_from_ffmpeg(ffmpeg, video_path, media_duration, target_duration)
    return window


def _audio_energy_windows_from_ffmpeg(ffmpeg, video_path, media_duration, target_duration):
    command = [
        ffmpeg, "-hide_banner", "-loglevel", "error",
        "-i", str(video_path), "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-",
    ]
    try:
        result = subprocess.run(command, capture_output=True, timeout=TRANSCRIBE_TIMEOUT)
    except (subprocess.TimeoutExpired, OSError):
        return None
    if result.returncode != 0 or not result.stdout:
        return None
    audio = np.frombuffer(result.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    return pick_audio_activity_window(audio, media_duration, target_duration)


def select_segments(ffmpeg, video_path, clip_id, state, options, audio, media_duration, segments=None):
    """Choose which parts of the clip to keep. Returns (segments, cut_info)."""
    mode = str(options.get("cut_mode") or CUT_MODE_NONE).lower()
    info = {"cut_mode": mode, "cut_applied": False}
    whole = [(0.0, media_duration)]
    if mode == CUT_MODE_SILENCE:
        if segments is None:
            segments = speech_segments_from_silence(ffmpeg, video_path, media_duration)
        if not segments or total_duration(segments) > media_duration - SILENCE_MIN_DURATION:
            log(f"Silence cut: no removable silence in {clip_id}; keeping the whole clip.")
            return whole, info
        log(f"Silence cut: kept {len(segments)} speech segment(s).")
        return segments, {**info, "cut_applied": True}
    if mode == CUT_MODE_INTERESTING:
        window = pick_interesting_window(ffmpeg, video_path, clip_id, state, options, audio)
        if not window:
            log("WARNING: interesting-part detection failed; keeping the whole clip.")
            return whole, info
        start = max(0.0, float(window["start"]))
        end = float(window["end"])
        if start < 0.5 and end >= media_duration - 0.5:
            log("Interesting-part cut: full clip selected; keeping the whole clip.")
            return whole, info
        log(f"Interesting cut: {start:.2f}s-{end:.2f}s ({window['reason']}).")
        return [(start, end)], {**info, "cut_applied": True, "cut_reason": window["reason"]}
    return whole, info


def _is_fps_preset(options):
    return str(options.get("subtitle_preset") or "none").lower() in ("fps", "valorant")


def _subtitle_prompt(options):
    parts = []
    if _is_fps_preset(options):
        parts.append(VALORANT_PROMPT)
    custom = str(options.get("subtitle_custom_words") or "").strip()
    if custom:
        parts.append(custom)
    return " ".join(parts).strip()


def _apply_valorant_fixes(bursts):
    for burst in bursts:
        text = str(burst.get("text") or "")
        for pattern, replacement in VALORANT_FIXES:
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
        burst["text"] = text
    return bursts


def _decode_clean_speech(video_path, use_filter=False, isolate=False):
    ffmpeg = find_ffmpeg()[0] if use_filter or isolate else None
    source = Path(video_path)
    if isolate:
        try:
            try:
                import voices_only
            except ImportError:
                from scripts import voices_only
            vfile = voices_only.voices_file(source.stem, source.parent)
            if not (vfile.is_file() and vfile.stat().st_size > 0) and voices_only.installed():
                log(f"Isolating voices for {source.stem} before subtitles...")
                voices_only.make(source.stem, cut_dir=source.parent) if "cut_dir" in voices_only.make.__code__.co_varnames else None
            if vfile.is_file() and vfile.stat().st_size > 0:
                source = vfile
        except Exception:
            pass
    if not use_filter:
        return decode_audio(source)
    cmd = [
        ffmpeg, "-hide_banner", "-loglevel", "error",
        "-i", str(source), "-vn", "-af", "highpass=f=100,lowpass=f=7500,afftdn=nf=-25",
        "-ac", "1", "-ar", "16000", "-f", "s16le", "-",
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, timeout=TRANSCRIBE_TIMEOUT)
        if result.returncode == 0 and result.stdout:
            return np.frombuffer(result.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    except (OSError, subprocess.TimeoutExpired):
        pass
    return decode_audio(source)


def transcribe(model, audio, options, media_duration, args=None, edges=None):
    """Transcribe audio into burst captions. Returns (bursts, trim_start, trim_duration).

    edges is the silent time at the start and end; nothing louder is trimmed there.

    Subtitles are English (task="translate") unless subtitles_in is "spoken",
    which keeps the language of the video. Speech is chunked into punchy
    2-4 word bursts with tight timing so captions close promptly.

    Audio is decoded by ffmpeg to 16 kHz mono PCM and passed to faster-whisper
    as a numpy array. This bypasses faster-whisper's PyAV path entirely, so it
    works regardless of the installed `av` version.

    Retry policy when the first pass yields 0 bursts:
      1. Retry with vad_filter=False + task="transcribe".
      2. Retry with a larger model (small, then medium) if available.
    Every attempt logs whether it recovered bursts.
    """
    if isinstance(audio, np.ndarray) and audio.size:
        peak = float(np.max(np.abs(audio)))
        if 0.001 < peak < 0.7:
            audio = np.clip(audio * (0.85 / peak), -1.0, 1.0)
    spoken = options.get("subtitles_in") == "spoken"
    task = "transcribe" if spoken else "translate"
    if not spoken and callable(getattr(model, "detect_language", None)):
        try:
            lang, prob, _ = model.detect_language(audio)
            if lang == "en" and prob >= 0.7:
                task = "transcribe"
        except Exception:
            pass
    is_fps = _is_fps_preset(options)
    prompt = _subtitle_prompt(options)
    vad_params = (
        {"threshold": 0.25, "min_speech_duration_ms": 150, "min_silence_duration_ms": 250, "speech_pad_ms": 400}
        if is_fps
        else {"threshold": 0.35, "min_silence_duration_ms": 300, "speech_pad_ms": 300}
    )
    extra_kw = {}
    if prompt:
        extra_kw["initial_prompt"] = prompt
    if is_fps:
        extra_kw["hallucination_silence_threshold"] = 0.5
        extra_kw["no_speech_threshold"] = 0.45
    segments, info = model.transcribe(
        audio,
        task=task,
        vad_filter=True,
        vad_parameters=vad_params,
        condition_on_previous_text=False,
        beam_size=5,
        word_timestamps=True,
        **extra_kw,
    )
    log(
        f"Detected language: {info.language} "
        f"(p={info.language_probability:.2f}) -> {'subtitles in that language' if spoken else 'English subtitles'}"
    )
    bursts = _segments_to_bursts(segments)
    if is_fps and bursts:
        _apply_valorant_fixes(bursts)
    retry_note = ""

    if not bursts:
        log("WARNING: transcription produced no speech bursts on first pass; "
            "retrying with vad_filter=False and task=transcribe.")
        segments2, info2 = model.transcribe(
            audio,
            task="transcribe",
            vad_filter=False,
            condition_on_previous_text=False,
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
                    local_files_only=True,
                )
                segments3, _ = bigger.transcribe(
                    audio,
                    task=task,
                    vad_filter=True,
                    beam_size=5,
                    word_timestamps=True,
                )
            except Exception:  # only used when it is already on this PC
                log(f"Larger model '{size}' is not installed; skipping it.")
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

    auto_start, auto_duration = speech_trim_window(bursts, media_duration)
    if edges is not None:
        auto_end = media_duration if auto_duration is None else auto_start + auto_duration
        auto_start = min(auto_start, edges[0])
        auto_duration = max(auto_end, media_duration - edges[1]) - auto_start
        if auto_start <= 0 and auto_duration >= media_duration - 0.05:
            auto_start, auto_duration = 0.0, None
    trim_start, trim_duration = resolve_trim_window(auto_start, auto_duration, media_duration, args=args, options=options)
    if trim_duration is not None and options.get("cut_mode") == CUT_MODE_INTERESTING:
        trim_start, trim_end = snap_to_sentence_pause(bursts, trim_start, trim_start + trim_duration, media_duration)
        trim_duration = max(0.5, trim_end - trim_start)
    if trim_start > 0 or trim_duration is not None:
        if auto_start != trim_start or auto_duration != trim_duration:
            log(
                f"Trim window: start={trim_start:.2f}s "
                f"duration={float(trim_duration):.2f}s (auto start={auto_start:.2f}s)."
            )
        elif trim_start > 0:
            log(
                f"Trimmed dead air: start={trim_start:.2f}s "
                f"duration={float(trim_duration):.2f}s (kept speech padding)."
            )

    word_count = sum(len(burst["text"].split()) for burst in bursts)
    log(f"Found {len(bursts)} subtitle burst(s) / {word_count} words.{retry_note}")
    return bursts, trim_start, trim_duration


def check_subtitle_position(options):
    ffmpeg, _ = find_ffmpeg()
    if not ffmpeg:
        log("ERROR: ffmpeg not found on PATH; cannot check subtitles.")
        return False
    sample = [
        {"start": 0.2, "end": 1.6, "text": "BRO IS RAGEPROMPTING"},
        {"start": 1.7, "end": 2.8, "text": "THIS IS A TEST"},
    ]
    ass_path = READY_DIR / "_subtitle_check.ass"
    out_path = READY_DIR / "_subtitle_check.mp4"
    frame_path = READY_DIR / "_subtitle_check.png"
    READY_DIR.mkdir(parents=True, exist_ok=True)
    width, height = look.target_dimensions(options.get("orientation"))
    ass_path.write_text(
        look.build_ass(sample, options.get("font_size", DEFAULT_FONT_SIZE), options.get("margin_v", CAPTION_MARGIN_V), width, height),
        encoding="utf-8",
    )
    command = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", f"color=c=black:s={width}x{height}:r=30:d=3",
        "-vf", f"subtitles={ass_path.name}",
        "-frames:v", "60", "-c:v", "libx264", "-pix_fmt", "yuv420p", out_path.name,
    ]
    frame_cmd = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-ss", "1.0", "-i", out_path.name,
        "-frames:v", "1", frame_path.name,
    ]
    try:
        result = subprocess.run(command, cwd=str(READY_DIR), capture_output=True, text=True)
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "").strip().splitlines()
            log("ERROR: subtitle check render failed: " + (" | ".join(detail[-3:]) if detail else "no output"))
            return False
        fr = subprocess.run(frame_cmd, cwd=str(READY_DIR), capture_output=True, text=True)
        if fr.returncode != 0 or not frame_path.exists():
            detail = (fr.stderr or fr.stdout or "").strip().splitlines()
            log("ERROR: could not extract subtitle check frame: " + (" | ".join(detail[-3:]) if detail else "no output"))
            return False
        try:
            from PIL import Image
        except Exception as exc:
            log(f"ERROR: Pillow not available for subtitle check ({exc}).")
            return False
        img = Image.open(frame_path).convert("L")
        pixels = img.load()
        width, height = img.size
        bright_rows = [y for y in range(height) if any(pixels[x, y] > 20 for x in range(width))]
        top = min(bright_rows) if bright_rows else None
        bottom = max(bright_rows) if bright_rows else None
        bottom_clean = not any(y > 1264 for y in bright_rows)
        log(f"Subtitle check: bright_rows={len(bright_rows)} top={top} bottom={bottom} clean_bottom_bar={bottom_clean} margin_v={options.get('margin_v', CAPTION_MARGIN_V)} font_size={options.get('font_size', DEFAULT_FONT_SIZE)}")
        return True
    finally:
        for path in (ass_path, out_path, frame_path):
            try:
                if path.exists():
                    path.unlink()
            except OSError:
                pass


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
    """True when videos/ready/<clip_id>.mp4 exists on disk with a non-zero size."""
    output_path = READY_DIR / f"{clip_id}.mp4"
    return output_path.exists() and output_path.stat().st_size > 0

def is_already_rendered(entry, clip_id):
    """A clip counts as done only when its ready or final output exists on disk.

    state.json alone is not enough: fetch.py writes a fresh download entry with
    no render fields, and an interrupted run may record a ready_file that was
    later deleted. Requiring the on-disk file prevents skipping pending clips.
    """
    if has_ready_output(clip_id):
        return True
    if not isinstance(entry, dict):
        return False
    for key in ("ready_file", "final_file"):
        name = entry.get(key)
        path = BASE_DIR / name if isinstance(name, str) and name else None
        if path and path.is_file() and path.stat().st_size > 0:
            return True
    return False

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

def update_entry(state, clip_id, entry, values):
    """Merge values into the clip's state entry and clear any earlier failure."""
    processed = state.setdefault("processed", {})
    key = find_state_key(processed, clip_id) or clip_id
    if not isinstance(processed.get(key), dict):
        processed[key] = entry if isinstance(entry, dict) else {}
    processed[key].update(values)
    for name in ("status", "error", "failed_at"):
        processed[key].pop(name, None)
    save_state(state)


def utc_stamp():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def relative(path):
    return str(path.relative_to(BASE_DIR)).replace("\\", "/")


def cut_settings(options):
    settings = {"cut_mode": options["cut_mode"], "subtitles_in": options["subtitles_in"]}
    if options["cut_mode"] == CUT_MODE_INTERESTING:
        settings["interesting_method"] = options["interesting_method"]
        settings["interesting_duration"] = options["interesting_duration"]
    return settings


def model_loader(options):
    """Return a function that loads the whisper model once, on first use."""
    loaded = []

    def get():
        if not loaded:
            log(
                f"Loading faster-whisper model '{options['model_size']}' "
                f"({options['device']}, {options['compute_type']})..."
            )
            folder = speech_model.find(options["model_size"], DEFAULT_MODEL_DIR)
            if folder is None:
                log("The speech model is not on this PC yet; downloading it (only the first time).")
                print("ROMAN_STAGE speech", flush=True)
                folder = speech_model.download(
                    options["model_size"], DEFAULT_MODEL_DIR, lambda percent: print(f"ROMAN_PROGRESS {percent}", flush=True),
                )
                print("ROMAN_STAGE", flush=True)
            loaded.append(WhisperModel(
                folder,
                device=options["device"],
                compute_type=options["compute_type"],
            ))
        return loaded[0]

    return get


def cut_clip(get_model, clip_path, entry, state, options, args=None):
    """Cut and transcribe one clip into videos/cut/. Returns True on success."""
    clip_id = clip_path.stem
    log(f"Processing {clip_path.name} ({clip_path.stat().st_size / 1024 / 1024:.1f} MB)")
    ffmpeg, ffprobe = find_ffmpeg()
    media_duration = get_media_duration(ffprobe, clip_path)
    if media_duration <= 0:
        log(f"ERROR: could not read the duration of {clip_path.name}.")
        return False
    rate = get_frame_rate(ffprobe, clip_path)
    with_audio = has_audio(ffprobe, clip_path)
    use_filter = _is_fps_preset(options) or bool(options.get("isolate_voice_subs"))
    audio = _decode_clean_speech(clip_path, use_filter=use_filter, isolate=bool(options.get("isolate_voice_subs"))) if with_audio else None

    previous = look.read_cut(CUT_DIR, clip_id) or {}
    silence = previous.get("silence") if isinstance(previous.get("silence"), dict) else None
    chosen, sounds, edges = options, None, None
    if audio is not None and options["cut_mode"] != CUT_MODE_INTERESTING:
        silences = _run_silencedetect(ffmpeg, clip_path)
        sounds = segments_between(silences, media_duration)
        share = 1 - total_duration(sounds) / media_duration if sounds else 0.0
        answer = (silence or {}).get("answer") or ""
        silence = None
        if share >= QUIET_SHARE and (answer or getattr(args, "cut_only", False)):
            chosen = {**options, "cut_mode": CUT_MODE_SILENCE if answer == "cut" else CUT_MODE_NONE}
            silence = {"share": round(share, 2), "answer": answer, "cut": answer == "cut"}
            log(f"{share:.0%} of this clip is silent; " + (f"your choice: {answer}." if answer else "keeping it whole. Preview asks what to do."))
        whole = silence is not None or chosen["cut_mode"] == CUT_MODE_SILENCE
        edges = (0.0, 0.0) if whole else quiet_edges(silences, media_duration)

    segments, cut_info = select_segments(ffmpeg, clip_path, clip_id, state, chosen, audio, media_duration, sounds)
    segments = snap_segments(segments, rate, media_duration)
    duration = total_duration(segments)
    bursts = []
    no_speech = False
    if audio is None:
        log("WARNING: no usable audio; saving the clip without subtitles.")
    else:
        try:
            bursts, trim_start, trim_duration = transcribe(get_model(), slice_audio(audio, segments), options, duration, args=args, edges=edges)
            stop = duration if trim_duration is None else trim_start + trim_duration
            window = snap_segments([(trim_start, stop)], rate, duration)
            if window:
                trim_start, stop = window[0]
                segments = trim_segments(segments, trim_start, stop - trim_start)
                duration = total_duration(segments)
                bursts = fit_bursts(bursts, trim_start, duration)
        except QualityGateError:
            no_speech = True
            log("Little or no speech found, saved without subtitles.")
        except speech_model.SpeechModelError:
            raise
        except Exception as exc:
            log(f"ERROR: transcription failed ({exc}); saving the clip without subtitles.")
            bursts = []

    CUT_DIR.mkdir(parents=True, exist_ok=True)
    video_path, data_path = look.cut_paths(CUT_DIR, clip_id)
    had_edits = "captions" in previous
    part_video = CUT_DIR / f"_{clip_id}.part"
    part_data = CUT_DIR / f"_{clip_id}.json.part"
    old_data = CUT_DIR / f"_{clip_id}.old.json"
    data = {
        "clip_id": clip_id,
        "duration": round(duration, 3),
        "bursts": bursts,
        **cut_settings(options),
        "segments": [[round(start, 3), round(end, 3)] for start, end in segments],
        "created_at": utc_stamp(),
    }
    if silence:
        data["silence"] = silence
    if no_speech:
        data["no_speech"] = True
    data.update((key, previous[key]) for key in ("hook", "face", "voices") if isinstance(previous.get(key), dict))
    if previous.get("segments") == data["segments"]:
        data.update((key, previous[key]) for key in ("trim", "zooms") if previous.get(key))
    try:
        log("Writing the cut video...")
        if not write_cut_video(ffmpeg, clip_path, segments, rate, with_audio, part_video):
            return False
        actual = get_media_duration(ffprobe, part_video)
        if abs(actual - duration) > 0.5:
            log(f"ERROR: cut video is {actual:.1f}s but should be {duration:.1f}s; discarded.")
            return False
        part_data.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if data_path.exists():
            os.replace(data_path, old_data)
        try:
            os.replace(part_video, video_path)
        except OSError:
            if old_data.exists():
                os.replace(old_data, data_path)
            raise
        os.replace(part_data, data_path)
    except OSError as exc:
        log(f"ERROR: could not save the cut for {clip_id} ({exc}). The clip was not changed. If it is open in another program, close it and try again.")
        return False
    finally:
        part_video.unlink(missing_ok=True)
        part_data.unlink(missing_ok=True)
        if data_path.exists():
            old_data.unlink(missing_ok=True)

    update_entry(state, clip_id, entry, {
        "cut_file": relative(video_path),
        "subtitle_file": relative(data_path),
        "cut_at": data["created_at"],
        "cut_segments": data["segments"],
        **cut_info,
    })
    log(f"Saved cut: {video_path.name} ({duration:.1f}s, {len(bursts)} subtitle burst(s)).")
    if had_edits:
        log("NOTE: the clip was cut again, so its edited subtitles were replaced by the new transcription.")
    return True


def render_clip(clip_id, entry, state, options):
    """Render the saved cut into videos/ready/ with the saved Preview settings."""
    data = look.read_cut(CUT_DIR, clip_id)
    if data is None:
        log(f"ERROR: no saved cut for {clip_id}.")
        return False
    video_path, _ = look.cut_paths(CUT_DIR, clip_id)
    output_path = READY_DIR / f"{clip_id}.mp4"
    log(f"Rendering with {options['encoder']} (background: {options['background']})...")
    ok, error = look.render_look(
        video_path, look.shown_captions(data), output_path,
        background=options["background"], margin_v=options["margin_v"], font_size=options["font_size"],
        orientation=options["orientation"], encoder=options["encoder"], style=options["style"],
    )
    if not ok:
        log(f"ERROR: render failed: {error}")
        return False
    log(f"Saved {output_path.name} ({output_path.stat().st_size / 1024 / 1024:.1f} MB)")
    update_entry(state, clip_id, entry, {
        "ready_file": relative(output_path),
        "processed_at": utc_stamp(),
        "background": options["background"],
        "orientation": options["orientation"],
    })
    return True


def cut_changed(data, options):
    """True when the saved cut was made with other settings. Older cuts have English subtitles."""
    saved = {"subtitles_in": SUBTITLE_LANGUAGES[0], **data}
    return any(saved.get(key) != value for key, value in cut_settings(options).items())


def needs_cut(clip_id, options, args):
    """True when there is no saved cut, or a changed cut setting was asked for."""
    data = look.read_cut(CUT_DIR, clip_id)
    if data is None or look.silence_pending(data):
        return True
    if args.again and args.file:
        return True
    if any(getattr(args, name) is not None for name in ("trim_start", "trim_duration", "trim_start_offset", "trim_end_offset")):
        return True
    explicit = args.cut_mode is not None or (args.cut_only and args.file)
    return bool(explicit) and cut_changed(data, options)


def snap_to_sentence_pause(bursts, start, end, duration, window=2.5):
    if not bursts:
        return start, end
    s_candidates = [float(b["start"]) for b in bursts if start - window <= float(b["start"]) <= start + 0.5]
    e_candidates = [float(b["end"]) for b in bursts if end - 0.5 <= float(b["end"]) <= end + window]
    new_s = max(0.0, min(s_candidates)) if s_candidates else start
    new_e = min(duration, max(e_candidates)) if e_candidates else end
    return (new_s, new_e) if new_e > new_s + 0.5 else (start, end)


def redetect_clip(get_model, clip_id, options):
    video_path, data_path = look.cut_paths(CUT_DIR, clip_id)
    data = look.read_cut(CUT_DIR, clip_id)
    if data is None or not video_path.is_file():
        log(f"ERROR: no saved cut for {clip_id}.")
        return False
    use_filter = _is_fps_preset(options) or bool(options.get("isolate_voice_subs"))
    audio = _decode_clean_speech(video_path, use_filter=use_filter, isolate=bool(options.get("isolate_voice_subs")))
    if audio is None:
        log(f"ERROR: could not decode audio for {clip_id}.")
        return False
    duration = float(data.get("duration") or 0)
    no_speech = False
    try:
        bursts, _, _ = transcribe(get_model(), audio, options, duration)
    except QualityGateError:
        bursts = []
        no_speech = True
    data["bursts"] = bursts
    data["subtitles_in"] = options["subtitles_in"]
    data.pop("captions", None)
    if no_speech:
        data["no_speech"] = True
    else:
        data.pop("no_speech", None)
    data["created_at"] = utc_stamp()
    part_data = data_path.with_suffix(".json.part")
    try:
        part_data.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(part_data, data_path)
    finally:
        part_data.unlink(missing_ok=True)
    log(f"Re-detected subtitles for {clip_id}: {len(bursts)} burst(s).")
    return True


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Process raw clips into videos/ready/ vertical videos.")
    parser.add_argument("--file", action="append", help="Process only this raw clip (path or filename). Can be repeated.")
    parser.add_argument("--again", action="store_true", help="Process the --file clips again with the settings they were cut with.")
    parser.add_argument("--redetect", default=None, help="Re-transcribe existing cut clip by clip id without re-cutting the video.")
    parser.add_argument("--trim-start", type=float, default=None, help="Absolute trim start in seconds (overrides auto).")
    parser.add_argument("--trim-duration", type=float, default=None, help="Absolute trim duration in seconds (overrides auto).")
    parser.add_argument("--trim-start-offset", type=float, default=None, help="Seconds added to auto start (negative starts earlier).")
    parser.add_argument("--trim-end-offset", type=float, default=None, help="Seconds added to auto end (negative ends earlier).")
    parser.add_argument("--check-subs", action="store_true", help="Render a sample ASS to a black canvas and print bright-pixel band.")
    parser.add_argument("--cut-mode", choices=CUT_MODES, default=None, help="Override cut_mode from config.")
    parser.add_argument("--interesting-method", choices=INTERESTING_METHODS, default=None, help="Override interesting_method from config.")
    parser.add_argument("--background", choices=look.BACKGROUNDS, default=None, help="Override background from config.")
    parser.add_argument("--cut-only", action="store_true", help="Stop after saving the cut; Preview adds subtitles and background.")
    return parser.parse_args(argv)

def resolve_target_clip(file_arg):
    raw = Path(file_arg)
    candidates = []
    if raw.is_file():
        candidates.append(raw.resolve())
    candidates.append((RAW_DIR / str(file_arg)).resolve())
    candidates.append((RAW_DIR / raw.name).resolve())
    for candidate in candidates:
        try:
            if candidate.exists() and candidate.is_file() and candidate.suffix.lower() == ".mp4":
                return candidate
        except OSError:
            continue
    return None

def main(argv=None):
    args = parse_args(argv)
    ffmpeg, _ = find_ffmpeg()
    if not ffmpeg:
        log(f"ERROR: {runtime.ffmpeg_missing_message()}")
        return 1

    if not RAW_DIR.exists():
        log("videos/raw/ does not exist; nothing to process.")
        log("No video processed.")
        return 0

    options = load_options()
    if args.cut_mode is not None:
        options["cut_mode"] = args.cut_mode
    if args.interesting_method is not None:
        options["interesting_method"] = args.interesting_method
    if args.background is not None:
        options["background"] = args.background
    if args.check_subs:
        return 0 if check_subtitle_position(options) else 1

    if args.redetect:
        get_model = model_loader(options)
        try:
            ok = redetect_clip(get_model, args.redetect, options)
        except speech_model.SpeechModelError as exc:
            log(f"ERROR: the speech model could not be downloaded (reason: {exc}).")
            print("ROMAN_RESULT " + json.dumps({"name": "speech", "status": "speech_tool", "reason": str(exc), "detail": ""}), flush=True)
            return 1
        return 0 if ok else 1

    if args.file:
        clips = []
        for name in args.file:
            target = resolve_target_clip(name)
            if target is None:
                log(f"ERROR: raw clip not found for --file: {name}")
                return 1
            clips.append(target)
    else:
        clips = sorted(path for path in RAW_DIR.glob("*.mp4") if path.is_file())
    if not clips:
        log("No .mp4 files in videos/raw/; nothing to process.")
        log("No video processed.")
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
        rendered = is_already_rendered(entry, clip_id)
        cut_needed = needs_cut(clip_id, options, args)
        if args.cut_only:
            skip = not cut_needed or (rendered and not args.file)
        else:
            skip = rendered
        if not skip:
            pending.append((clip_path, entry, cut_needed))

    log(
        f"{len(clips)} clip(s) in videos/raw/, {len(pending)} need processing "
        f"({len(clips) - len(pending)} already {'cut' if args.cut_only else 'rendered'})."
    )
    if not pending:
        if args.file:
            log(f"No video processed (selected clip already {'cut with these settings' if args.cut_only else 'ready'}).")
        else:
            log("No video processed.")
        return 0

    get_model = model_loader(options)
    ready_count = 0
    failed_count = 0
    for number, (clip_path, entry, cut_needed) in enumerate(pending, 1):
        if args.cut_only:
            print(f"ROMAN_STEP {number} {len(pending)}", flush=True)
        try:
            saved = look.read_cut(CUT_DIR, clip_path.stem) if args.again else None
            chosen = {**options, "subtitles_in": SUBTITLE_LANGUAGES[0], **{key: saved[key] for key in CUT_SETTINGS if key in saved}} if saved else options
            done = not cut_needed or cut_clip(get_model, clip_path, entry, state, chosen, args=args)
            if done and not args.cut_only:
                done = render_clip(clip_path.stem, entry, state, options)
            if done:
                ready_count += 1
            else:
                failed_count += 1
        except speech_model.SpeechModelError as exc:
            log(f"ERROR: the speech model could not be downloaded (reason: {exc}). The clips stay unprocessed; run this again later.")
            print("ROMAN_RESULT " + json.dumps({"name": "speech", "status": "speech_tool", "reason": str(exc), "detail": ""}), flush=True)
            return 1
        except Exception:
            log(f"ERROR: unexpected failure on {clip_path.name}:")
            traceback.print_exc()
            failed_count += 1

    log(f"Done. {ready_count} clip(s) {'cut' if args.cut_only else 'ready'}, {failed_count} failed.")
    if ready_count == 0 and failed_count == 0:
        log("No video processed.")
    return 0 if failed_count == 0 else 1

if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except BaseException:
        traceback.print_exc()
        raise SystemExit(1)
