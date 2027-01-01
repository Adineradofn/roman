#!/usr/bin/env python3
"""Make one long video from a montage.

Every clip is rendered on its own with the same size, frame rate, loudness and
sound format, so the parts can be joined without encoding the picture again.
Run directly with the id of a montage.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

try:
    import final_files
    import finish
    import images
    import montages
    import posting
    import render_look as look
    import runtime
    import sound
    from fetch import BASE_DIR, log
except ImportError:
    from scripts import final_files, finish, images, montages, posting, runtime, sound
    from scripts import render_look as look
    from scripts.fetch import BASE_DIR, log

BYTES_PER_SECOND = {30: 2.5e6, 60: 4e6}
SPARE_BYTES = 500 * 1024 * 1024
CHAPTER_SECONDS, CHAPTERS_LEAST = 10, 3
CACHE_DIR = BASE_DIR / "data" / "cache" / "segments"
CACHE_MAX_FILES = 24
CACHE_MAX_BYTES = 2 * 1024 ** 3
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
EMPTY = "Add at least one clip to the montage first."
CLIP_GONE = "A clip in this montage was moved or deleted. Remove it from the list, then try again."
NO_SPACE = "There is not enough free space on the drive for this montage. Free up some space, then try again."


@lru_cache(maxsize=500)
def _gain(path, _changed):
    return sound.even_gain(sound.loudness(path))


def clip_gain(clip_id):
    """How many decibels make this clip as loud as the others."""
    path = look.cut_paths(finish.CUT_DIR, clip_id)[0]
    return _gain(str(path), path.stat().st_mtime_ns)


def frame_rate(rates):
    """60 when any clip is smooth, otherwise 30."""
    def number(rate):
        top, _, bottom = str(rate).partition("/")
        return float(top) / float(bottom or 1) if float(bottom or 1) else 0

    return 60 if any(number(rate) > 45 for rate in rates) else 30


def chapters(parts):
    """YouTube chapters from (title, seconds) parts. Short clips join the one before, because YouTube wants 10 seconds."""
    found, at = [], 0.0
    for title, seconds in parts:
        if not found or int(at) - found[-1]["start"] >= CHAPTER_SECONDS:
            found.append({"start": int(at), "title": title})
        at += seconds
    if len(found) > 1 and int(at) - found[-1]["start"] < CHAPTER_SECONDS:
        found.pop()
    return found if len(found) >= CHAPTERS_LEAST else []


def _output_for(montage_id, recipe):
    try:
        record = posting.read_record(montage_id)
    except (OSError, ValueError):
        record = {}
    is_posted = bool(record.get("posts"))
    dest_dir = final_files.target_dir(finish.FINAL_DIR, "montage", posted=is_posted)
    dest_dir.mkdir(parents=True, exist_ok=True)
    own = montages.final_video(recipe)
    stem = final_files.montage_stem(montage_id, recipe)
    return final_files.unique_path(dest_dir, stem, current=own)


def _segment_cache_key(source, play, face, frame_zoom, hook, part_images, settings, rate, gain, voices, subtitles):
    try:
        st = source.stat()
        src_sig = [str(source.resolve()), st.st_mtime_ns, st.st_size]
    except OSError:
        src_sig = [str(source)]
    payload = {
        "src": src_sig, "play": play, "face": face, "frame_zoom": frame_zoom,
        "hook": hook, "images": [
            {k: (str(v) if k == "path" else v) for k, v in im.items()} for im in (part_images or [])
        ],
        "settings": settings, "rate": rate, "gain": gain,
        "voices": [str(voices[0]), voices[1]] if voices else None,
        "subtitles": bool(subtitles),
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:24]


def _prune_segment_cache(max_files=CACHE_MAX_FILES, max_bytes=CACHE_MAX_BYTES):
    if not CACHE_DIR.is_dir():
        return
    entries = []
    for path in CACHE_DIR.glob("*.mov"):
        try:
            st = path.stat()
            entries.append((st.st_mtime, st.st_size, path))
        except OSError:
            continue
    entries.sort(key=lambda item: item[0], reverse=True)
    total = 0
    for idx, (_mtime, size, path) in enumerate(entries):
        if idx >= max_files or total + size > max_bytes:
            path.unlink(missing_ok=True)
        else:
            total += size


def _join(files, listing, output):
    listing.write_text("".join(f"file '{path.resolve().as_posix()}'\n" for path in files), encoding="utf-8")
    result = subprocess.run(
        [shutil.which("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", listing.name, "-map", "0:v:0", "-map", "0:a:0", "-c", "copy", "-f", "mov", output.name],
        cwd=str(output.parent), capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=CREATE_NO_WINDOW,
    )
    if result.returncode or not output.is_file():
        raise RuntimeError(" | ".join((result.stderr or "no output").strip().splitlines()[-3:]))


def make(montage_id, step=lambda number, total: None):
    """Render a montage and return the finished file."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError(runtime.ffmpeg_missing_message())
    recipe = montages.read(montage_id)
    parts = montages.parts(montage_id, recipe)
    if not parts:
        raise ValueError(EMPTY)
    if any(part["data"] is None for part in parts):
        raise ValueError(CLIP_GONE)
    started = montages.now()
    settings = montages.settings(recipe)
    played = [look.played_part(part["data"]) for part in parts]
    sources = [look.cut_paths(finish.CUT_DIR, part["item"]["clip"])[0] for part in parts]
    rate = frame_rate(look.video_details(source)["rate"] for source in sources)
    finish.FINAL_DIR.mkdir(parents=True, exist_ok=True)
    total = sum(part["duration"] for part in played)
    if shutil.disk_usage(finish.FINAL_DIR).free < 2.2 * total * BYTES_PER_SECOND[rate] + SPARE_BYTES:
        raise ValueError(NO_SPACE)

    choices = sound.read(montage_id)
    montage_hook = look.clean_hook(recipe.get("hook"))
    montage_images = images.clean(recipe.get("images"))
    stem = f"_roman_{montage_id}_{os.getpid()}"
    listing, joined = finish.FINAL_DIR / f"{stem}.txt", finish.FINAL_DIR / f"{stem}_all.mov"
    files, temp_files, speech, lengths, at = [], [], [], [], 0.0
    try:
        for number, (part, play, source) in enumerate(zip(parts, played, sources), 1):
            step(number, len(parts) + 1)
            clip_id, data = part["item"]["clip"], part["data"]
            if montage_hook["text"]:
                if not montage_hook["seconds"]:
                    part_hook = montage_hook
                elif at < montage_hook["seconds"] + look.HOOK_FADE:
                    part_hook = {**montage_hook, "seconds": round(max(0.05, montage_hook["seconds"] - at), 2)}
                else:
                    part_hook = {"text": part["label"], "top": montages.LABEL_TOP, "seconds": montages.LABEL_SECONDS}
            else:
                part_hook = {"text": part["label"], "top": montages.LABEL_TOP, "seconds": montages.LABEL_SECONDS}
            part_end = at + play["duration"]
            part_images = [
                {**im, "start": round(max(0.0, im["start"] - at), 2), "end": round(min(play["duration"], im["end"] - at), 2), "path": images.file_path(im["file"])}
                for im in montage_images if im["end"] > at and im["start"] < part_end
            ]
            part_voices = finish.voices_of(clip_id, data)
            part_gain = clip_gain(clip_id)
            key = _segment_cache_key(source, play, data.get("face"), data.get("frame_zoom"), part_hook, part_images, settings, rate, part_gain, part_voices, recipe["subtitles"])
            cached = CACHE_DIR / f"{key}.mov"
            if cached.is_file() and cached.stat().st_size > 0:
                log(f"Reusing cached segment for {clip_id}...")
                files.append(cached)
            else:
                log(f"Rendering {clip_id}...")
                output = finish.FINAL_DIR / f"{stem}_{number:03d}.mov"
                temp_files.append(output)
                ok, error = look.render_look(
                    source, play["captions"] if recipe["subtitles"] else [], output, face=data.get("face"),
                    hook=part_hook,
                    start=play["start"], end=play["end"], cuts=play["cuts"], zooms=play["zooms"], voices=part_voices,
                    gain=part_gain, rate=rate, images=part_images, frame_zoom=data.get("frame_zoom"), **settings,
                )
                if not ok:
                    raise RuntimeError(error)
                try:
                    CACHE_DIR.mkdir(parents=True, exist_ok=True)
                    os.replace(output, cached)
                    files.append(cached)
                    _prune_segment_cache()
                except OSError:
                    files.append(output)
            speech += [(at + start, at + end) for start, end in sound.speech_parts(data)]
            lengths.append(max(1, round(play["duration"] * rate)) / rate)
            at += lengths[-1]
        step(len(parts) + 1, len(parts) + 1)
        log("Joining the clips...")
        _join(files, listing, joined)
        for path in temp_files:
            path.unlink(missing_ok=True)
        previous = montages.final_video(recipe)
        output = _output_for(montage_id, recipe)
        sound.mix(joined, output, choices, speech)
        if previous and previous.is_file() and previous.resolve() != output.resolve():
            old_cover = final_files.cover_path_for(previous)
            if old_cover.is_file():
                old_cover.replace(final_files.cover_path_for(output))
            previous.unlink(missing_ok=True)
    finally:
        for path in (*temp_files, listing, joined):
            path.unlink(missing_ok=True)

    names = [part["source"].get("title") or part["label"] or part["item"]["clip"] for part in parts]
    credit = list({
        part["source"].get("url") or part["item"]["clip"]: {key: part["source"].get(key) or "" for key in ("streamer", "title", "url", "game")}
        for part in parts if not part["source"].get("local") and (part["source"].get("streamer") or part["source"].get("url"))
    }.values())
    posting.update_record(montage_id, lambda record: record.update(
        montage={"title": recipe["title"], "credits": credit, "chapters": chapters(zip(names, lengths))}, hook=montage_hook["text"],
    ))
    montages.update(montage_id, {"final_file": output.relative_to(BASE_DIR).as_posix(), "finished_at": started})
    return output


def main(argv=None):
    montage_id = (argv or sys.argv[1:])[0]
    try:
        output = make(montage_id, lambda number, total: print(f"ROMAN_STEP {number} {total}", flush=True))
        log(f"Finished: {output.name}")
        result = {"name": montage_id, "status": "finished", "detail": output.name}
    except Exception as exc:
        log(f"ERROR: could not make the montage: {exc}")
        result = {"name": montage_id, "status": "unfinished", "detail": str(exc)}
    print("ROMAN_RESULT " + json.dumps(result, ensure_ascii=False), flush=True)
    return 0 if result["status"] == "finished" else 1


if __name__ == "__main__":
    sys.exit(main())
