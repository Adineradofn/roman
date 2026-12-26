"""What takes space, and which files can go. Nothing is deleted that a montage or a video still needs."""

import time

try:
    import finish
    import montages
    import render_look as look
    import runtime
    import sound
    from fetch import RAW_DIR, READY_DIR, find_state_key, load_state
except ImportError:
    from scripts import finish, montages, runtime, sound
    from scripts import render_look as look
    from scripts.fetch import RAW_DIR, READY_DIR, find_state_key, load_state

SOUND_KEEP_SECONDS = 3600


def _size(folder):
    try:
        return sum(path.stat().st_size for path in folder.rglob("*") if path.is_file())
    except OSError:
        return 0


def _clip_files(clip_id):
    video, data = look.cut_paths(finish.CUT_DIR, clip_id)
    return [path for path in (video, data, video.with_name(f"{clip_id}.voices.wav")) if path.is_file()]


def removable():
    """Files that can go: {id: (kind, clip or name, files)}."""
    processed = load_state().get("processed")
    processed = processed if isinstance(processed, dict) else {}
    needed = montages.used_clips()
    found = {}
    cuts = {path.stem for path in finish.CUT_DIR.glob("*.mp4") if look.read_cut(finish.CUT_DIR, path.stem)} if finish.CUT_DIR.is_dir() else set()
    for path in sorted(RAW_DIR.glob("*.mp4")) if RAW_DIR.is_dir() else []:
        data = look.read_cut(finish.CUT_DIR, path.stem) if path.stem in cuts else None
        if data and not look.silence_pending(data):
            found[f"source/{path.stem}"] = ("source", path.stem, [path])
    for clip_id in sorted(cuts - needed):
        if finish.made_by_preview(processed.get(find_state_key(processed, clip_id) or "")):
            found[f"cut/{clip_id}"] = ("cut", clip_id, _clip_files(clip_id))
    used = sound.used_files()
    for path in sorted(sound.FILES_DIR.glob("*")) if sound.FILES_DIR.is_dir() else []:
        if path.is_file() and path.name not in used and time.time() - path.stat().st_mtime > SOUND_KEEP_SECONDS:
            found[f"sound/{path.name}"] = ("sound", path.name, [path])
    return found


def overview():
    return {
        "folders": {
            "source": _size(RAW_DIR), "cut": _size(finish.CUT_DIR), "ready": _size(READY_DIR), "final": _size(finish.FINAL_DIR),
            "sound": _size(sound.FILES_DIR), "tools": _size(runtime.whisper_home()),
        },
        "items": [
            {"id": key, "kind": kind, "name": name, "size": sum(path.stat().st_size for path in files)}
            for key, (kind, name, files) in removable().items()
        ],
    }


def delete(chosen):
    """Delete the chosen items that are still allowed to go. Returns (bytes freed, items that stayed)."""
    allowed, freed, stayed = removable(), 0, 0
    for key in dict.fromkeys(map(str, chosen or [])):
        if key not in allowed:
            stayed += 1
            continue
        for path in allowed[key][2]:
            try:
                size = path.stat().st_size
                path.unlink()
                freed += size
            except OSError:
                stayed += 1
                break
    return freed, stayed
