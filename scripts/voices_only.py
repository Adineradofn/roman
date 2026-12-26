"""Make the music and game sound of a clip quieter and keep the voices, with Deezer's Spleeter model.

Run directly with clip ids, it writes videos/cut/<clip>.voices.wav: only the
voices. The mix decides how much of the original sound is added back.
"""

import json
import os
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

try:
    import runtime
    import speech_model
    from fetch import BASE_DIR, log
except ImportError:
    from scripts import runtime, speech_model
    from scripts.fetch import BASE_DIR, log

CUT_DIR = BASE_DIR / "videos" / "cut"
FOLDER = "roman-voices-only"
RATE = 44100
WINDOW, STEP, BANDS, FRAMES = 4096, 1024, 1024, 512
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_SOURCE = "https://huggingface.co/csukuangfj/sherpa-onnx-spleeter-2stems-fp16/resolve/93ba771920ade509f8cbd6825b1a90856c797e08"
FILES = [
    {"name": "vocals.onnx", "url": f"{_SOURCE}/vocals.fp16.onnx", "size": 19681017, "sha256": "24cef84aedcd1fe87c0b743ef3370ad34dc1fabf6c9014d6128a75a538c7b668"},
    {"name": "accompaniment.onnx", "url": f"{_SOURCE}/accompaniment.fp16.onnx", "size": 19681024, "sha256": "d14cea55793cc531a5875f5f4da08207d1c5ab9292e8e0099a104eecb014fcc0"},
]


def folder():
    return runtime.whisper_home() / FOLDER


def installed():
    return (folder() / "vocals.onnx").is_file()


def voices_file(clip_id, cut_dir=None):
    return Path(cut_dir or CUT_DIR) / f"{clip_id}.voices.wav"


def ready(clip_id, cut_dir=None):
    """True when the voices were made from the cut that is there now."""
    voices, cut = voices_file(clip_id, cut_dir), Path(cut_dir or CUT_DIR) / f"{clip_id}.mp4"
    return voices.is_file() and cut.is_file() and voices.stat().st_mtime >= cut.stat().st_mtime


def separate(samples, run):
    """Return only the voices of stereo samples (2 x n). run gives the loudness masks for both parts."""
    count = samples.shape[1]
    shape = np.hanning(WINDOW + 1)[:-1].astype(np.float32)
    frames = int(np.ceil((count + WINDOW) / STEP)) + 1
    padded = np.zeros((2, WINDOW + (frames - 1) * STEP), np.float32)
    padded[:, WINDOW // 2:WINDOW // 2 + count] = samples
    voices = np.zeros_like(padded)
    weight = np.zeros(padded.shape[1], np.float32)
    for first in range(0, frames, FRAMES):
        starts = range(first * STEP, min(frames, first + FRAMES) * STEP, STEP)
        spectrum = np.fft.rfft(np.stack([padded[:, at:at + WINDOW] for at in starts], axis=1) * shape, axis=2)
        loud = np.zeros((2, FRAMES, BANDS), np.float32)
        loud[:, :len(starts)] = np.abs(spectrum[:, :, :BANDS])
        voice, rest = (part[:, :len(starts)] ** 2 for part in run(loud))
        mask = np.zeros(spectrum.shape, np.float32)
        mask[:, :, :BANDS] = (voice + 1e-10) / (voice + rest + 2e-10)
        mask[:, :, BANDS:] = mask[:, :, BANDS - 32:BANDS].mean(axis=2, keepdims=True)
        sound = np.fft.irfft(spectrum * mask, n=WINDOW, axis=2) * shape
        for index, at in enumerate(starts):
            voices[:, at:at + WINDOW] += sound[:, index]
            weight[at:at + WINDOW] += shape ** 2
    return (voices / np.maximum(weight, 1e-4))[:, WINDOW // 2:WINDOW // 2 + count]


def load():
    """Load the model and return the function that separate needs."""
    import onnxruntime

    sessions = [onnxruntime.InferenceSession(str(folder() / name), providers=["CPUExecutionProvider"]) for name in ("vocals.onnx", "accompaniment.onnx")]
    kind = np.float16 if "float16" in sessions[0].get_inputs()[0].type else np.float32

    def run(loud):
        return [session.run(None, {session.get_inputs()[0].name: loud[:, None].astype(kind)})[0][:, 0].astype(np.float32) for session in sessions]

    return run


def make(clip_id, run, cut_dir=None):
    source = Path(cut_dir or CUT_DIR) / f"{clip_id}.mp4"
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError(runtime.ffmpeg_missing_message())
    result = subprocess.run(
        [ffmpeg, "-v", "error", "-i", str(source), "-map", "0:a:0", "-af", "aresample=async=1:first_pts=0", "-ac", "2", "-ar", str(RATE), "-f", "f32le", "-"],
        capture_output=True, creationflags=CREATE_NO_WINDOW,
    )
    samples = np.frombuffer(result.stdout, np.float32).reshape(-1, 2).T
    if result.returncode or not samples.size:
        raise RuntimeError("This clip has no sound.")
    voices = separate(samples, run)
    output = voices_file(clip_id, cut_dir)
    part = output.with_name(f"_{output.name}.part")
    try:
        with wave.open(str(part), "wb") as handle:
            handle.setnchannels(2)
            handle.setsampwidth(2)
            handle.setframerate(RATE)
            handle.writeframes((np.clip(voices.T, -1, 1) * 32767).astype("<i2").tobytes())
        os.replace(part, output)
    finally:
        part.unlink(missing_ok=True)
    return output


def main(argv=None):
    clip_ids = argv or sys.argv[1:]
    status = {"status": "separated", "reason": "", "detail": ""}
    try:
        if not installed():
            log("Downloading the tool that finds voices (about 40 MB, only once)...")
            print("ROMAN_STAGE voice", flush=True)
            speech_model.download_files(FILES, folder(), lambda percent: print(f"ROMAN_PROGRESS {percent}", flush=True))
            print("ROMAN_STAGE", flush=True)
        run = load()
        for number, clip_id in enumerate(clip_ids, 1):
            print(f"ROMAN_STEP {number} {len(clip_ids)}", flush=True)
            if not ready(clip_id):
                log(f"Finding the voices in {clip_id}...")
                make(clip_id, run)
    except speech_model.SpeechModelError as exc:
        log(f"ERROR: the voice tool could not be downloaded ({exc})")
        status = {"status": "sound_tool", "reason": str(exc), "detail": ""}
    except Exception as exc:
        log(f"ERROR: could not find the voices: {exc}")
        status = {"status": "unseparated", "reason": "", "detail": str(exc)}
    print("ROMAN_RESULT " + json.dumps({"name": " ".join(clip_ids), **status}, ensure_ascii=False), flush=True)
    return 0 if status["status"] == "separated" else 1


if __name__ == "__main__":
    sys.exit(main())
