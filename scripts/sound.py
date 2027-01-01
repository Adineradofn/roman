"""Music and voice-over for one clip or a montage.

The choices are kept in data/sound/<target>.json. Preview plays the same files
with the same loudness (quieter_at here is quieterAt in gui/player.js), and mix
writes them into the finished video without encoding the picture again.
"""

import json
import math
import os
import re
import shutil
import subprocess
import threading
import time
import uuid
import wave
from pathlib import Path

import numpy as np

try:
    import render_look as look
    import runtime
    from fetch import BASE_DIR
except ImportError:
    from scripts import render_look as look
    from scripts import runtime
    from scripts.fetch import BASE_DIR

SOUND_DIR = BASE_DIR / "data" / "sound"
FILES_DIR = SOUND_DIR / "files"
LIBRARY_FILE = SOUND_DIR / "library.json"
SOUND_EXTENSIONS = (".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".wma", ".webm", ".mp4", ".mkv", ".mov")
TARGET_LOUDNESS = -16.0
CLIP_GAIN_MOST = 12.0
QUIET = 0.35
QUIET_IN, QUIET_OUT, QUIET_JOIN = 0.25, 0.6, 0.8
ENVELOPE_RATE = 1000
MOST_ITEMS = 40
MIX_TIMEOUT = 1800
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
BAD_FILE = "This file has no sound that Roman can use. Choose another one."
TRIAL_GONE = "This voice is gone. Click Listen to make it again."
MUSIC_DOWNLOAD_FAILED = "Could not download music from this link. Check the URL or update yt-dlp in Settings."
_lock = threading.Lock()


def _ffmpeg():
    path = shutil.which("ffmpeg")
    if not path:
        raise RuntimeError(runtime.ffmpeg_missing_message())
    return path


def _number(value, least, most, standard):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return standard
    return round(max(least, min(most, value)), 2) if math.isfinite(value) else standard


def _path(target):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", str(target or "")):
        raise ValueError("This video was moved or deleted.")
    return SOUND_DIR / f"{target}.json"


def file_path(name):
    """The sound file with this name, or None. Names never leave the folder."""
    name = str(name or "")
    path = FILES_DIR / name
    return path if name and Path(name).name == name and path.is_file() else None


def clean(sound):
    """Return valid sound choices. Items whose file is gone are left out."""
    sound = sound if isinstance(sound, dict) else {}
    result = {"clip_volume": _number(sound.get("clip_volume", 100), 0, 100, 100), "quieter": sound.get("quieter") is not False, "music": [], "voices": []}
    for kind in ("music", "voices"):
        for item in (sound.get(kind) or [])[:MOST_ITEMS] if isinstance(sound.get(kind), list) else []:
            if not isinstance(item, dict) or not file_path(item.get("file")):
                continue
            common = {
                "file": item["file"], "name": str(item.get("name") or item["file"])[:120], "seconds": _number(item.get("seconds"), 0, 86400, 0),
                "at": _number(item.get("at"), 0, 86400, 0), "volume": _number(item.get("volume", 25 if kind == "music" else 100), 0, 100, 25 if kind == "music" else 100),
            }
            if kind == "music":
                common.update(
                    start=_number(item.get("start"), 0, max(0, common["seconds"] - 1), 0),
                    duration=_number(item.get("duration"), 0, 86400, 0),
                    loop=item.get("loop") is not False,
                    fade_in=_number(item.get("fade_in", 1), 0, 20, 1), fade_out=_number(item.get("fade_out", 2), 0, 20, 2),
                )
            else:
                v_start = _number(item.get("start"), 0, max(0, common["seconds"] - 0.1), 0)
                v_dur = _number(item.get("duration"), 0, 86400, 0)
                if v_start > 0:
                    common["start"] = v_start
                if v_dur > 0:
                    common["duration"] = v_dur
                if item.get("text"):
                    common.update(text=str(item["text"])[:2000], voice=str(item.get("voice") or ""), speed=_number(item.get("speed", 1), 0.7, 1.4, 1))
            result[kind].append(common)
    return result


def read(target):
    try:
        return clean(json.loads(_path(target).read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return clean(None)


def save(target, sound):
    path, sound = _path(target), clean(sound)
    with _lock:
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".json.part")
        try:
            part.write_text(json.dumps(sound, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            os.replace(part, path)
        finally:
            part.unlink(missing_ok=True)
    return sound


def delete(target):
    _path(target).unlink(missing_ok=True)


def needed(sound):
    return bool(sound["music"] or sound["voices"] or sound["clip_volume"] != 100)


def changed_at(target):
    try:
        return _path(target).stat().st_mtime
    except (OSError, ValueError):
        return 0


def used_files():
    """Every sound file that some video still uses."""
    used = set()
    for path in SOUND_DIR.glob("*.json"):
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
            used.update(str(item.get("file")) for kind in ("music", "voices") for item in saved.get(kind) or [])
        except (OSError, ValueError, AttributeError):
            continue
    return used


def loudness(path, start=0.0, end=None):
    """How loud a file is for a listener, in LUFS, or None when it is silent."""
    cut = ["-ss", f"{start:.3f}", *(["-t", f"{end - start:.3f}"] if end is not None else [])]
    result = subprocess.run(
        [_ffmpeg(), "-hide_banner", "-nostats", *cut, "-i", str(path), "-map", "0:a:0?", "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=CREATE_NO_WINDOW, timeout=300,
    )
    found = re.findall(r"\bI:\s+(-?[\d.]+) LUFS", result.stderr or "")
    value = float(found[-1]) if found else -70.0
    return value if value > -60 else None


def even_gain(level):
    """How many decibels bring this loudness to the same level as the other clips."""
    return round(max(-CLIP_GAIN_MOST, min(CLIP_GAIN_MOST, TARGET_LOUDNESS - level)), 2) if level is not None else 0.0


def add_file(source, kind, name=""):
    """Bring a music file or recording into data/sound/files/, at the same loudness as everything else."""
    source = Path(source)
    level = loudness(source)
    if level is None:
        raise ValueError(BAD_FILE)
    FILES_DIR.mkdir(parents=True, exist_ok=True)
    gain = TARGET_LOUDNESS - level
    target = FILES_DIR / f"{kind}-{uuid.uuid4().hex[:12]}.{'m4a' if kind == 'music' else 'wav'}"
    part = target.with_name(f"_{target.name}.part")
    codec = ["-c:a", "aac", "-b:a", "192k", "-f", "ipod"] if kind == "music" else ["-c:a", "pcm_s16le", "-f", "wav"]
    try:
        result = subprocess.run(
            [_ffmpeg(), "-v", "error", "-y", "-i", str(source), "-map", "0:a:0", "-vn", "-af",
             f"{look.SOUND_FORMAT},volume={max(-30, min(30, gain)):.2f}dB,alimiter=limit=0.95:level=0", *codec, str(part)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=CREATE_NO_WINDOW, timeout=600,
        )
        if result.returncode or not part.is_file():
            raise ValueError(BAD_FILE)
        os.replace(part, target)
    finally:
        part.unlink(missing_ok=True)
    item = {"file": target.name, "name": str(name or source.stem)[:120], "seconds": round(look.video_details(target)["duration"], 2)}
    if kind == "music":
        record_music(item)
    return item


def record_music(item):
    with _lock:
        current = music_library()
        entry = {"file": item["file"], "name": str(item.get("name") or item["file"])[:120], "seconds": float(item.get("seconds") or 0)}
        updated = [entry, *[row for row in current if row.get("file") != entry["file"]]][:MOST_ITEMS]
        LIBRARY_FILE.parent.mkdir(parents=True, exist_ok=True)
        part = LIBRARY_FILE.with_suffix(".json.part")
        try:
            part.write_text(json.dumps(updated, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            os.replace(part, LIBRARY_FILE)
        finally:
            part.unlink(missing_ok=True)
    return updated


def music_library():
    try:
        raw = json.loads(LIBRARY_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(raw, list):
        return []
    return [row for row in raw if isinstance(row, dict) and file_path(row.get("file"))]


def download_music(url):
    import tempfile

    try:
        from fetch import yt_dlp_command
    except ImportError:
        from scripts.fetch import yt_dlp_command

    url = str(url or "").strip()
    if not url.startswith(("http://", "https://")):
        raise ValueError(MUSIC_DOWNLOAD_FAILED)
    cmd = yt_dlp_command()
    if not cmd:
        raise ValueError(MUSIC_DOWNLOAD_FAILED)
    with tempfile.TemporaryDirectory(prefix="roman_music_") as tmp:
        out_tpl = str(Path(tmp) / "%(title).80s.%(ext)s")
        kwargs = {"capture_output": True, "text": True, "encoding": "utf-8", "errors": "replace", "timeout": 240}
        if os.name == "nt":
            kwargs["creationflags"] = CREATE_NO_WINDOW
        try:
            res = subprocess.run([*cmd, "-f", "bestaudio/best", "--no-playlist", "--no-warnings", "-o", out_tpl, url], **kwargs)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise ValueError(MUSIC_DOWNLOAD_FAILED) from exc
        if res.returncode != 0:
            raise ValueError(MUSIC_DOWNLOAD_FAILED)
        files = [p for p in Path(tmp).iterdir() if p.is_file() and p.stat().st_size > 0]
        if not files:
            raise ValueError(MUSIC_DOWNLOAD_FAILED)
        picked = max(files, key=lambda p: p.stat().st_size)
        return add_file(picked, "music", name=picked.stem)


def keep_trial(name):
    """Turn a voice the user listened to into one that stays."""
    path = file_path(name)
    if not path or not path.name.startswith("trial-"):
        raise ValueError(TRIAL_GONE)
    kept = path.with_name(path.name.replace("trial-", "voice-", 1))
    os.replace(path, kept)
    return kept.name


def discard(name):
    """Delete a voice that no video uses."""
    path = file_path(name)
    if path and path.name.startswith(("trial-", "voice-")) and path.name not in used_files():
        path.unlink(missing_ok=True)


def clear_trials():
    for path in FILES_DIR.glob("trial-*"):
        try:
            path.unlink()
        except OSError:
            continue


def joined(parts):
    """Join (start, end) parts with only a short pause between them."""
    result = []
    for start, end in sorted((float(start), float(end)) for start, end in parts):
        if result and start - result[-1][1] < QUIET_JOIN:
            result[-1][1] = max(result[-1][1], end)
        else:
            result.append([start, end])
    return result


def quieter_at(times, parts):
    """How loud something is at each time while parts are spoken: 1 is normal, QUIET is during speech."""
    amount = np.zeros(len(times))
    for start, end in joined(parts):
        first, last = np.searchsorted(times, (start - QUIET_IN, end + QUIET_OUT))
        part = times[first:last]
        ramp = np.minimum((part - start + QUIET_IN) / QUIET_IN, (end + QUIET_OUT - part) / QUIET_OUT)
        amount[first:last] = np.maximum(amount[first:last], np.clip(ramp, 0, 1))
    return 1 - (1 - QUIET) * amount


def _write_envelope(path, seconds, parts):
    values = quieter_at(np.arange(int(seconds * ENVELOPE_RATE) + 1) / ENVELOPE_RATE, parts)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(ENVELOPE_RATE * 8)
        handle.writeframes((np.repeat(values, 8) * 32767).astype("<i2").tobytes())


def mix(video, output, sound, speech, container="mp4"):
    """Copy the picture of video and write its sound mixed with music and voice-over.

    speech lists the (start, end) times when someone talks in the video.
    """
    video, output, sound = Path(video), Path(output), clean(sound)
    details = look.video_details(video)
    seconds = details["duration"]
    spoken = [
        (item["at"], item["at"] + (item["duration"] if item.get("duration", 0) > 0 else max(0, item["seconds"] - item.get("start", 0))))
        for item in sound["voices"]
    ]
    files, inputs, graph, mixed = [], ["-i", str(video)], [], []
    stem = f"_roman_{os.getpid()}_{uuid.uuid4().hex[:6]}"
    part = output.with_name(f"{stem}.part")

    def add_input(*arguments):
        inputs.extend(arguments)
        return sum(1 for item in inputs if item == "-i") - 1

    def envelope(parts):
        path = output.with_name(f"{stem}_{len(files)}.wav")
        files.append(path)
        _write_envelope(path, seconds, parts)
        number = add_input("-i", str(path))
        return f"[{number}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo"

    try:
        if details["sound"]:
            graph.append(f"[0:a:0]{look.SOUND_FORMAT},volume={sound['clip_volume'] / 100:.3f}[clip0]")
            if sound["quieter"] and spoken:
                graph += [f"{envelope(spoken)}[low0]", "[clip0][low0]amultiply[clip]"]
            mixed.append("[clip]" if sound["quieter"] and spoken else "[clip0]")
        music = []
        for item in sound["music"]:
            length = seconds - item["at"]
            if item.get("duration", 0) > 0:
                length = min(length, item["duration"])
            elif not item["loop"]:
                length = min(length, item["seconds"] - item["start"])
            if length <= 0.05:
                continue
            number = add_input(*(["-stream_loop", "-1"] if item["loop"] else []), "-i", str(file_path(item["file"])))
            fade_in, fade_out = min(item["fade_in"], length / 2), min(item["fade_out"], length / 2)
            fades = (f",afade=t=in:d={fade_in:.2f}" if fade_in else "") + (f",afade=t=out:st={length - fade_out:.3f}:d={fade_out:.2f}" if fade_out else "")
            label = f"[music{len(music)}]"
            graph.append(
                f"[{number}:a:0]{look.SOUND_FORMAT},atrim=start={item['start']:.3f}:end={item['start'] + length:.3f},asetpts=PTS-STARTPTS"
                f"{fades},volume={item['volume'] / 100:.3f},adelay={round(item['at'] * 1000)}:all=1{label}"
            )
            music.append(label)
        if music:
            graph.append(f"{''.join(music)}amix=inputs={len(music)}:normalize=0:duration=longest,apad,atrim=end={seconds:.3f}[songs]")
            if sound["quieter"] and (speech or spoken):
                graph += [f"{envelope([*speech, *spoken])}[low1]", "[songs][low1]amultiply[quiet]"]
            mixed.append("[quiet]" if sound["quieter"] and (speech or spoken) else "[songs]")
        for index, item in enumerate(sound["voices"]):
            v_start = float(item.get("start", 0) or 0)
            v_len = float(item["duration"]) if item.get("duration", 0) > 0 else max(0.0, float(item["seconds"]) - v_start)
            if item["at"] >= seconds or v_len <= 0.05:
                continue
            number = add_input("-i", str(file_path(item["file"])))
            trim_f = f"atrim=start={v_start:.3f}:end={v_start + v_len:.3f},asetpts=PTS-STARTPTS," if v_start > 0 or item.get("duration", 0) > 0 else ""
            graph.append(f"[{number}:a:0]{look.SOUND_FORMAT},{trim_f}volume={item['volume'] / 100:.3f},adelay={round(item['at'] * 1000)}:all=1[voice{index}]")
            mixed.append(f"[voice{index}]")
        if mixed:
            graph.append(f"{''.join(mixed)}amix=inputs={len(mixed)}:normalize=0:duration=longest,alimiter=limit=0.95:level=0,apad,atrim=end={seconds:.3f}[a]")
        result = subprocess.run(
            [_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", *inputs, *(["-filter_complex", ";".join(graph)] if mixed else []),
             "-map", "0:v:0", *(["-map", "[a]", "-c:a", "aac", "-b:a", "192k"] if mixed else []), "-c:v", "copy", "-movflags", "+faststart", "-f", container, str(part)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=CREATE_NO_WINDOW, timeout=MIX_TIMEOUT,
        )
        if result.returncode or not part.is_file() or not part.stat().st_size:
            raise RuntimeError(" | ".join((result.stderr or "no output").strip().splitlines()[-3:]))
        for attempt in range(10):
            try:
                os.replace(part, output)
                break
            except PermissionError:
                if attempt == 9:
                    raise
                time.sleep(0.2)
    finally:
        for path in (part, *files):
            path.unlink(missing_ok=True)
    return output


def speech_parts(data):
    """When someone talks in the trimmed clip."""
    part = look.played_part({**data, "captions": None})
    return [(caption["start"], caption["end"]) for caption in part["captions"]]
