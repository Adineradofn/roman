"""Montages: a list of clips in order, kept as a small recipe in data/montages/<id>.json.

The clips themselves are never changed. An item may have its own trim and zooms;
without them it follows what was chosen for the clip in Preview.
"""

import json
import os
import re
import threading
import uuid
from datetime import datetime, timezone

try:
    import finish
    import posting
    import render_look as look
    from fetch import BASE_DIR
except ImportError:
    from scripts import finish, posting
    from scripts import render_look as look
    from scripts.fetch import BASE_DIR

MONTAGE_DIR = BASE_DIR / "data" / "montages"
BACKUP_DIR = MONTAGE_DIR / "_backups"
MAX_BACKUPS = 5
PREFIX = "montage-"
MOST_CLIPS = 100
LABEL_SECONDS = 3
LABEL_TOP = 90
WIDE_MARGIN = 160
GONE = "This montage was deleted. Choose another one."
_lock = threading.Lock()


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _path(montage_id):
    if not re.fullmatch(r"montage-[A-Za-z0-9-]+", str(montage_id or "")):
        raise ValueError(GONE)
    return MONTAGE_DIR / f"{montage_id}.json"


def is_montage(target):
    return str(target or "").startswith(PREFIX)


def _text(value, most):
    return " ".join(str(value or "").split())[:most]


def clean(data):
    """Return a valid recipe. Trims and zooms are checked against the clip when they are used."""
    items = []
    for item in (data.get("items") or [])[:MOST_CLIPS]:
        if not isinstance(item, dict) or not re.fullmatch(r"[A-Za-z0-9_-]+", str(item.get("clip") or "")):
            continue
        kept = {"key": str(item.get("key") or uuid.uuid4().hex[:8]), "clip": item["clip"]}
        if isinstance(item.get("label"), str):
            kept["label"] = _text(item["label"], look.HOOK_MAX_CHARS)
        if isinstance(item.get("trim"), dict):
            kept["trim"] = item["trim"]
        if isinstance(item.get("cuts"), list):
            kept["cuts"] = item["cuts"]
        if isinstance(item.get("zooms"), list):
            kept["zooms"] = item["zooms"]
        if ("trim" in kept or "cuts" in kept or "zooms" in kept) and item.get("length") is not None:
            kept["length"] = item["length"]
        items.append(kept)
    margin = data.get("margin_v")
    return {
        "title": _text(data.get("title"), 100),
        "orientation": "vertical" if data.get("orientation") == "vertical" else "horizontal",
        "labels": bool(data.get("labels")), "subtitles": data.get("subtitles") is not False,
        "margin_v": look.clamp_margin(margin) if margin is not None else None,
        "hook": look.clean_hook(data.get("hook")),
        "images": data.get("images") if isinstance(data.get("images"), list) else [],
        "items": items,
        **({"resolution": look.clean_resolution(data.get("resolution"))} if data.get("resolution") else {}),
        **{key: data[key] for key in ("created_at", "changed_at", "finished_at", "final_file") if data.get(key)},
    }


def read(montage_id):
    try:
        data = json.loads(_path(montage_id).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(GONE) from exc
    if not isinstance(data, dict):
        raise ValueError(GONE)
    return clean(data)


def _save_backup(montage_id, source_path):
    if not source_path.is_file():
        return
    try:
        previous = source_path.read_text(encoding="utf-8")
        folder = BACKUP_DIR / montage_id
        folder.mkdir(parents=True, exist_ok=True)
        existing = sorted(folder.glob("*.json"), key=lambda p: p.name, reverse=True)
        if existing and existing[0].read_text(encoding="utf-8") == previous:
            return
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        target = folder / f"{stamp}.json"
        if target.exists():
            target = folder / f"{stamp}-{uuid.uuid4().hex[:4]}.json"
        target.write_text(previous, encoding="utf-8")
        for old in sorted(folder.glob("*.json"), key=lambda p: p.name, reverse=True)[MAX_BACKUPS:]:
            old.unlink(missing_ok=True)
    except OSError:
        pass


def list_backups(montage_id):
    _path(montage_id)
    folder = BACKUP_DIR / montage_id
    if not folder.is_dir():
        return []
    found = []
    for path in sorted(folder.glob("*.json"), key=lambda p: p.name, reverse=True)[:MAX_BACKUPS]:
        stem = path.stem
        label = f"{stem[0:4]}-{stem[4:6]}-{stem[6:8]} {stem[9:11]}:{stem[11:13]}:{stem[13:15]}" if len(stem) >= 15 and stem[8] == "-" else stem
        found.append({"id": path.name, "label": label})
    return found


def restore_backup(montage_id, backup_id):
    _path(montage_id)
    if not isinstance(backup_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+\.json", backup_id):
        raise ValueError(GONE)
    target = (BACKUP_DIR / montage_id / backup_id).resolve()
    if target.parent != (BACKUP_DIR / montage_id).resolve() or not target.is_file():
        raise ValueError(GONE)
    data = clean(json.loads(target.read_text(encoding="utf-8")))
    with _lock:
        _write(montage_id, {**data, "changed_at": now()})
    return data


def _write(montage_id, data):
    path = _path(montage_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    _save_backup(montage_id, path)
    part = path.with_suffix(".json.part")
    try:
        part.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(part, path)
    finally:
        part.unlink(missing_ok=True)


def update(montage_id, changes):
    with _lock:
        data = clean({**read(montage_id), **changes})
        _write(montage_id, data)
        return data


def save(montage_id, recipe):
    """Save what the user changed on the Montage page."""
    chosen = {key: recipe[key] for key in ("title", "orientation", "resolution", "labels", "subtitles", "margin_v", "hook", "images", "items") if key in recipe}
    return update(montage_id, {**chosen, "changed_at": now()})


def create(title, clips):
    with _lock:
        base = f"{PREFIX}{datetime.now():%Y%m%d-%H%M%S}"
        montage_id, number = base, 2
        while _path(montage_id).exists():
            montage_id, number = f"{base}-{number}", number + 1
        _write(montage_id, clean({"title": title, "items": [{"clip": clip} for clip in clips], "created_at": now(), "changed_at": now()}))
        return montage_id


def delete(montage_id):
    """Forget the recipe. The clips and a finished video stay."""
    _path(montage_id).unlink(missing_ok=True)


def ids():
    paths = [path for path in MONTAGE_DIR.glob(f"{PREFIX}*.json")] if MONTAGE_DIR.is_dir() else []
    return [path.stem for path in sorted(paths, key=lambda path: path.stat().st_mtime, reverse=True)]


def used_clips():
    """Every clip that some montage needs."""
    used = set()
    for montage_id in ids():
        try:
            used.update(item["clip"] for item in read(montage_id)["items"])
        except ValueError:
            continue
    return used


def final_video(recipe):
    path = BASE_DIR / recipe["final_file"] if recipe.get("final_file") else None
    return path if path and path.is_file() and path.stat().st_size else None


def settings(recipe):
    """The look of a montage: the one from Preview, with its own shape and subtitle height."""
    saved = finish.saved_look()
    wide = recipe["orientation"] == "horizontal"
    margin = recipe["margin_v"] if recipe["margin_v"] is not None else WIDE_MARGIN if wide else saved["margin_v"]
    return {**saved, "orientation": recipe["orientation"], "resolution": look.clean_resolution(recipe.get("resolution") or saved.get("resolution")), "margin_v": margin}


def merged(item, data):
    """The cut data of one item, with the trim, cuts and zooms chosen in the montage."""
    duration = float(data.get("duration") or 0)
    same = item.get("length") is None or abs(float(item["length"]) - duration) < 0.05
    return {**data, **({key: item[key] for key in ("trim", "cuts", "zooms") if key in item} if same else {})}


def _source(clip_id):
    try:
        source = posting.read_record(clip_id).get("source")
    except (OSError, ValueError):
        source = None
    return source if isinstance(source, dict) else {}


def label_of(recipe, item, source=None):
    """The text at the start of a clip: typed for this clip, or else the name of the streamer."""
    if "label" in item:
        return item["label"]
    return str((_source(item["clip"]) if source is None else source).get("streamer") or "") if recipe["labels"] else ""


def parts(montage_id, recipe=None):
    """Every clip of the montage with its cut data (None when it is gone) and label."""
    recipe = recipe or read(montage_id)
    result = []
    for item in recipe["items"]:
        source = _source(item["clip"])
        data = look.read_cut(finish.CUT_DIR, item["clip"])
        result.append({
            "item": item, "source": source, "label": label_of(recipe, item, source),
            "data": merged(item, data) if data else None,
        })
    return result
