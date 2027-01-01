#!/usr/bin/env python3
"""Make the finished videos: one from the Preview page, or several in a row.

Run directly with a text file of clip ids, it makes them all with the look in config.json.
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    import final_files
    import images
    import posting
    import render_look as look
    import sound
    import voices_only
    from fetch import BASE_DIR, find_state_key, load_state, log, save_state
except ImportError:
    from scripts import final_files, images, posting, sound, voices_only
    from scripts import render_look as look
    from scripts.fetch import BASE_DIR, find_state_key, load_state, log, save_state

CONFIG_FILE = BASE_DIR / "config" / "config.json"
CUT_DIR = BASE_DIR / "videos" / "cut"
FINAL_DIR = BASE_DIR / "videos" / "final"
MISSING = "This video can't be edited. Process it first, then open it in Preview."


def saved_look():
    """The settings used for every video, as render_look expects them."""
    try:
        config = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        config = {}
    config = config if isinstance(config, dict) else {}

    encoder = str(config.get("ffmpeg_encoder") or "").lower()
    return {
        "margin_v": look.clamp_margin(config.get("subtitle_margin_v", look.CAPTION_MARGIN_V)),
        "background": look.resolve_background(config.get("background"), config.get("layout")),
        "style": look.clean_style({key: config.get(name) for key, name in look.STYLE_KEYS.items()}),
        "font_size": look.clean_size(config.get("subtitle_font_size"), "size"),
        "hook_font_size": look.clean_size(config.get("hook_font_size"), "hook_size"),
        "orientation": "horizontal" if str(config.get("video_orientation")).lower() == "horizontal" else "vertical",
        "resolution": look.clean_resolution(config.get("video_resolution")),
        "encoder": encoder if encoder in look.ENCODER_FLAGS else "libx264",
    }


def made_by_preview(entry):
    """Return the final video that Preview made for this clip, if it still exists."""
    name = entry.get("final_file") if isinstance(entry, dict) else None
    path = BASE_DIR / name if isinstance(name, str) and name else None
    return path if path and path.is_file() and path.stat().st_size > 0 else None


def _output_for(clip_id, entry):
    """The video Preview made before, or a clean dated name in clips/. Never a file Preview did not make."""
    try:
        record = posting.read_record(clip_id)
    except (OSError, ValueError):
        record = {}
    is_posted = bool(record.get("posts")) or bool((entry or {}).get("youtube_video_id"))
    dest_dir = final_files.target_dir(FINAL_DIR, "clip", posted=is_posted)
    dest_dir.mkdir(parents=True, exist_ok=True)
    own = made_by_preview(entry)
    stem = final_files.clip_stem(clip_id, record)
    return final_files.unique_path(dest_dir, stem, current=own)


def clip_state(clip_id, entry):
    """new, finished, changed (edited after it was finished) or silence (a choice is still open)."""
    final = made_by_preview(entry)
    data_path = look.cut_paths(CUT_DIR, clip_id)[1]
    if final:
        return "changed" if max(data_path.stat().st_mtime, sound.changed_at(clip_id)) > final.stat().st_mtime else "finished"
    data = look.read_cut(CUT_DIR, clip_id)
    question = look.silence_question(data)
    return "silence" if question and (not question.get("answer") or look.silence_pending(data)) else "new"


def voices_of(clip_id, data):
    """The voices-only sound of this clip and how strongly to use it, or None. Makes it again when the clip was cut again."""
    choice = look.clean_voices(data.get("voices"))
    if not choice["on"]:
        return None
    if not voices_only.ready(clip_id, CUT_DIR):
        if not voices_only.installed():
            raise ValueError("Turn on Keep mostly voices again. Its sound is missing.")
        voices_only.make(clip_id, voices_only.load(), CUT_DIR)
    return voices_only.voices_file(clip_id, CUT_DIR), choice["strength"]


def finish_clip(clip_id, settings):
    """Render one clip with its own subtitles and hook. Returns (output, hook)."""
    data = look.read_cut(CUT_DIR, clip_id)
    if data is None:
        raise ValueError(MISSING)
    processed = load_state().get("processed")
    processed = processed if isinstance(processed, dict) else {}
    existing = processed.get(find_state_key(processed, clip_id) or "")
    previous = made_by_preview(existing)
    output = _output_for(clip_id, existing)
    hook = look.clean_hook(data.get("hook"))
    part = look.played_part(data)
    choices = sound.read(clip_id)
    mixed = sound.needed(choices)
    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    picture = FINAL_DIR / f"_roman_{clip_id}_{os.getpid()}.mp4" if mixed else output
    try:
        clip_images = [{**item, "path": images.file_path(item["file"])} for item in images.clean(data.get("images"), part["duration"])]
        ok, error = look.render_look(
            look.cut_paths(CUT_DIR, clip_id)[0], part["captions"], picture, hook=hook, face=data.get("face"),
            start=part["start"], end=part["end"] if (part["trimmed"] or part["cuts"]) else None, cuts=part["cuts"], zooms=part["zooms"], voices=voices_of(clip_id, data), images=clip_images, frame_zoom=data.get("frame_zoom"), **settings,
        )
        if not ok:
            raise RuntimeError(error)
        if mixed:
            sound.mix(picture, output, choices, sound.speech_parts(data))
    finally:
        if mixed:
            picture.unlink(missing_ok=True)
    if previous and previous.is_file() and previous.resolve() != output.resolve():
        old_cover = final_files.cover_path_for(previous)
        if old_cover.is_file():
            old_cover.replace(final_files.cover_path_for(output))
        previous.unlink(missing_ok=True)
    state = load_state()
    processed = state.setdefault("processed", {})
    entry = processed.setdefault(find_state_key(processed, clip_id) or clip_id, {})
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    entry.update({
        "final_file": str(output.relative_to(BASE_DIR)).replace("\\", "/"),
        "processed_at": now,
        "preview_applied_at": now,
        "subtitle_margin_v": settings["margin_v"],
        "background": settings["background"],
        "orientation": settings["orientation"],
        "resolution": settings["resolution"],
    })
    save_state(state)
    posting.update_record(clip_id, lambda record: record.update(hook=hook["text"]))
    return output, hook


def main(argv=None):
    listing = Path((argv or sys.argv[1:])[0])
    clip_ids = [line.strip() for line in listing.read_text(encoding="utf-8").splitlines() if line.strip()]
    settings = saved_look()
    failed = 0
    for number, clip_id in enumerate(clip_ids, 1):
        print(f"ROMAN_STEP {number} {len(clip_ids)}", flush=True)
        try:
            output, _ = finish_clip(clip_id, settings)
            log(f"Finished: {output.name}")
            result = {"name": clip_id, "status": "finished", "detail": output.name}
        except Exception as exc:
            failed += 1
            log(f"ERROR: could not finish {clip_id}: {exc}")
            result = {"name": clip_id, "status": "unfinished", "detail": str(exc)}
        print("ROMAN_RESULT " + json.dumps(result, ensure_ascii=False), flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
