#!/usr/bin/env python3
"""Make the finished videos: one from the Preview page, or several in a row.

Run directly with a text file of clip ids, it makes them all with the look in config.json.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    import posting
    import render_look as look
    from fetch import BASE_DIR, find_state_key, load_state, log, save_state
except ImportError:
    from scripts import posting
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

    def number(key, default):
        try:
            value = int(config.get(key, default))
        except (TypeError, ValueError):
            return default
        return value if 8 <= value <= 200 else default

    encoder = str(config.get("ffmpeg_encoder") or "").lower()
    return {
        "margin_v": look.clamp_margin(config.get("subtitle_margin_v", look.CAPTION_MARGIN_V)),
        "background": look.resolve_background(config.get("background"), config.get("layout")),
        "style": look.clean_style({key: config.get(name) for key, name in look.STYLE_KEYS.items()}),
        "font_size": number("subtitle_font_size", look.DEFAULT_FONT_SIZE),
        "hook_font_size": number("hook_font_size", look.HOOK_FONT_SIZE),
        "orientation": "horizontal" if str(config.get("video_orientation")).lower() == "horizontal" else "vertical",
        "encoder": encoder if encoder in look.ENCODER_FLAGS else "libx264",
    }


def made_by_preview(entry):
    """Return the final video that Preview made for this clip, if it still exists."""
    name = entry.get("final_file") if isinstance(entry, dict) else None
    path = BASE_DIR / name if isinstance(name, str) and name else None
    return path if path and path.is_file() and path.stat().st_size > 0 else None


def _output_for(clip_id, entry):
    """The video Preview made before, or a free name. Never a file Preview did not make."""
    own = made_by_preview(entry)
    if own:
        return own
    output, number = FINAL_DIR / f"{clip_id}.mp4", 2
    while output.exists():
        output = FINAL_DIR / f"{clip_id}_{number}.mp4"
        number += 1
    return output


def clip_state(clip_id, entry):
    """new, finished, changed (edited after it was finished) or silence (a choice is still open)."""
    final = made_by_preview(entry)
    data_path = look.cut_paths(CUT_DIR, clip_id)[1]
    if final:
        return "changed" if data_path.stat().st_mtime > final.stat().st_mtime else "finished"
    data = look.read_cut(CUT_DIR, clip_id)
    question = look.silence_question(data)
    return "silence" if question and (not question.get("answer") or look.silence_pending(data)) else "new"


def finish_clip(clip_id, settings):
    """Render one clip with its own subtitles and hook. Returns (output, hook)."""
    data = look.read_cut(CUT_DIR, clip_id)
    if data is None:
        raise ValueError(MISSING)
    processed = load_state().get("processed")
    processed = processed if isinstance(processed, dict) else {}
    output = _output_for(clip_id, processed.get(find_state_key(processed, clip_id) or ""))
    hook = look.clean_hook(data.get("hook"))
    ok, error = look.render_look(look.cut_paths(CUT_DIR, clip_id)[0], look.shown_captions(data), output, hook=hook, face=data.get("face"), **settings)
    if not ok:
        raise RuntimeError(error)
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
