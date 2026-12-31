import re
import shutil
from datetime import datetime
from pathlib import Path

try:
    import montages
    import posting
    from fetch import find_state_key
except ImportError:
    from scripts import montages, posting
    from scripts.fetch import find_state_key

CLIPS_DIR = "clips"
MONTAGES_DIR = "montages"
POSTED_DIR = "posted"
ARCHIVE_DIR = "archive"
INVALID_NAME = "Write a valid file name."
MOVED_OR_DELETED = "This video was moved or deleted."
_ILLEGAL_WIN = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_DATED_STEM = re.compile(r"^\d{4}-\d{2}-\d{2}_")


def slugify(text, max_len=48):
    value = str(text or "").encode("ascii", "ignore").decode("ascii").lower()
    value = re.sub(r"[^a-z0-9]+", "-", value).strip("-")
    if len(value) > max_len:
        value = value[:max_len].rstrip("-")
    return value


def date_prefix(timestamp=None):
    moment = datetime.now() if timestamp is None else datetime.fromtimestamp(timestamp)
    return moment.strftime("%Y-%m-%d")


def clip_stem(clip_id, record=None, timestamp=None):
    record = record if isinstance(record, dict) else {}
    source = record.get("source") if isinstance(record.get("source"), dict) else {}
    streamer = "" if source.get("local") else slugify(source.get("streamer") or "", 24)
    raw_title = record.get("title") or record.get("hook") or source.get("title") or clip_id
    title = slugify(raw_title, 48) or slugify(clip_id, 48) or "clip"
    date = date_prefix(timestamp)
    if streamer and not title.startswith(streamer + "-") and title != streamer:
        return f"{date}_{streamer}_{title}"
    return f"{date}_{title}"


def montage_stem(montage_id, recipe=None, timestamp=None):
    recipe = recipe if isinstance(recipe, dict) else {}
    title = slugify(recipe.get("title") or "", 56) or slugify(montage_id, 56) or "montage"
    return f"{date_prefix(timestamp)}_{title}"


def target_dir(final_dir, kind, posted=False):
    sub = MONTAGES_DIR if kind == "montage" else CLIPS_DIR
    return final_dir / POSTED_DIR / sub if posted else final_dir / sub


def unique_path(folder, stem, current=None, suffix=".mp4"):
    current_resolved = Path(current).resolve() if current else None
    candidate = folder / f"{stem}{suffix}"
    number = 2
    while candidate.exists():
        if current_resolved is not None and candidate.resolve() == current_resolved:
            return candidate
        candidate = folder / f"{stem}_{number}{suffix}"
        number += 1
    return candidate


def _is_under(path, root):
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def list_final_mp4(final_dir, include_archive=False):
    if not final_dir.exists():
        return []
    archive_root = (final_dir / ARCHIVE_DIR).resolve()
    found = []
    for path in final_dir.rglob("*.mp4"):
        if not path.is_file() or path.name.startswith("_roman_"):
            continue
        if not include_archive and _is_under(path, archive_root):
            continue
        found.append(path)
    return sorted(found, key=lambda x: x.stat().st_mtime, reverse=True)


def unorganized_mp4(final_dir):
    if not final_dir.exists():
        return []
    return sorted(
        [p for p in final_dir.glob("*.mp4") if p.is_file() and not p.name.startswith("_roman_")],
        key=lambda x: x.stat().st_mtime,
        reverse=True,
    )


def resolve_under_final(final_dir, rel_name, allowed_suffixes=(".mp4",)):
    raw = str(rel_name or "").replace("\\", "/").strip()
    if not raw or raw.startswith("/") or ".." in Path(raw).parts:
        return None
    root = final_dir.resolve()
    candidate = (final_dir / raw).resolve()
    if not _is_under(candidate, root):
        return None
    if candidate.is_file() and candidate.suffix.lower() in allowed_suffixes:
        return candidate
    if "/" not in raw:
        matches = [
            p for p in final_dir.rglob("*")
            if p.is_file() and p.name == raw and p.suffix.lower() in allowed_suffixes and not p.name.startswith("_roman_")
        ]
        if len(matches) == 1 and _is_under(matches[0], root):
            return matches[0]
    return None


def cover_path_for(video_path):
    video_path = Path(video_path)
    return video_path.with_name(f"{video_path.stem}_cover.jpg")


def _move_with_cover(src, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if src.resolve() == dest.resolve():
        return dest
    old_cover = cover_path_for(src)
    shutil.move(str(src), str(dest))
    if old_cover.is_file():
        new_cover = cover_path_for(dest)
        if old_cover.resolve() != new_cover.resolve():
            shutil.move(str(old_cover), str(new_cover))
    return dest


def _set_recorded_file(clip_id, rel_posix, load_state_fn, save_state_fn):
    if montages.is_montage(clip_id):
        montages.update(clip_id, {"final_file": rel_posix})
        return
    state = load_state_fn()
    processed = state.setdefault("processed", {})
    key = find_state_key(processed, clip_id) or clip_id
    entry = processed.setdefault(key, {})
    if rel_posix:
        entry["final_file"] = rel_posix
    else:
        entry.pop("final_file", None)
    save_state_fn(state)


def _get_recorded_path(clip_id, base_dir, state=None):
    if montages.is_montage(clip_id):
        try:
            recipe = montages.read(clip_id)
        except ValueError:
            return None
        rel = recipe.get("final_file")
    else:
        processed = (state or {}).get("processed")
        processed = processed if isinstance(processed, dict) else {}
        entry = processed.get(find_state_key(processed, clip_id) or "")
        rel = entry.get("final_file") if isinstance(entry, dict) else None
    if not isinstance(rel, str) or not rel:
        return None
    path = base_dir / rel
    return path if path.is_file() and path.stat().st_size > 0 else None


def _update_post_file_refs(clip_id, old_name, new_name):
    if not old_name or old_name == new_name:
        return
    try:
        record = posting.read_record(clip_id)
    except (OSError, ValueError):
        return
    if not any(post.get("file") == old_name for post in record.get("posts") or []):
        return

    def change(rec):
        for post in rec.get("posts") or []:
            if post.get("file") == old_name:
                post["file"] = new_name

    posting.update_record(clip_id, change)


def sync_posted_location(clip_id, is_posted, *, base_dir, final_dir, load_state_fn, save_state_fn):
    state = None if montages.is_montage(clip_id) else load_state_fn()
    src = _get_recorded_path(clip_id, base_dir, state=state)
    if src is None or not _is_under(src, final_dir):
        return None
    if _is_under(src, final_dir / ARCHIVE_DIR):
        return src
    kind = "montage" if montages.is_montage(clip_id) else "clip"
    dest_dir = target_dir(final_dir, kind, posted=is_posted)
    if src.parent.resolve() == dest_dir.resolve():
        return src
    old_name = src.name
    dest = unique_path(dest_dir, src.stem, current=src)
    _move_with_cover(src, dest)
    rel_posix = dest.relative_to(base_dir).as_posix()
    _set_recorded_file(clip_id, rel_posix, load_state_fn, save_state_fn)
    _update_post_file_refs(clip_id, old_name, dest.name)
    return dest


def _sanitize_filename_stem(new_name):
    stem = str(new_name or "").strip()
    if stem.lower().endswith(".mp4"):
        stem = stem[:-4]
    stem = _ILLEGAL_WIN.sub(" ", stem)
    stem = re.sub(r"\s+", " ", stem).strip(" .")
    if len(stem) > 100:
        stem = stem[:100].strip(" .")
    return stem


def rename_final_file(clip_id, rel_name, new_name, *, base_dir, final_dir, load_state_fn, save_state_fn):
    clean_stem = _sanitize_filename_stem(new_name)
    if not clean_stem:
        raise ValueError(INVALID_NAME)
    src = resolve_under_final(final_dir, rel_name)
    if src is None:
        raise ValueError(MOVED_OR_DELETED)
    old_name = src.name
    dest = unique_path(src.parent, clean_stem, current=src)
    if dest.resolve() == src.resolve():
        return src
    state = None if montages.is_montage(clip_id) else load_state_fn()
    recorded = _get_recorded_path(clip_id, base_dir, state=state)
    _move_with_cover(src, dest)
    if recorded is not None and recorded.resolve() == src.resolve():
        _set_recorded_file(clip_id, dest.relative_to(base_dir).as_posix(), load_state_fn, save_state_fn)
    _update_post_file_refs(clip_id, old_name, dest.name)
    return dest


def delete_final_file(clip_id, rel_name, *, base_dir, final_dir, load_state_fn, save_state_fn):
    src = resolve_under_final(final_dir, rel_name)
    if src is None:
        raise ValueError(MOVED_OR_DELETED)
    state = None if montages.is_montage(clip_id) else load_state_fn()
    recorded = _get_recorded_path(clip_id, base_dir, state=state)
    cover = cover_path_for(src)
    src.unlink(missing_ok=True)
    if cover.is_file():
        cover.unlink(missing_ok=True)
    if recorded is not None and recorded.resolve() == src.resolve():
        _set_recorded_file(clip_id, "", load_state_fn, save_state_fn)


def _safe_record(clip_id):
    try:
        return posting.read_record(clip_id)
    except (OSError, ValueError):
        return {}


def _is_test_artifact(stem):
    folded = stem.casefold()
    return "_test" in folded or folded.startswith("smoke_")


def organize_existing_finals(*, base_dir, final_dir, load_state_fn, save_state_fn):
    final_dir.mkdir(parents=True, exist_ok=True)
    state = load_state_fn()
    processed = state.get("processed")
    processed = processed if isinstance(processed, dict) else {}
    state_changed = False
    moved = 0
    archived = 0
    skipped = 0
    handled = set()
    montage_ids = montages.ids()
    has_final = set()

    for mid in montage_ids:
        try:
            recipe = montages.read(mid)
        except ValueError:
            continue
        src = _get_recorded_path(mid, base_dir)
        if src is None or not _is_under(src, final_dir):
            continue
        if _is_under(src, final_dir / ARCHIVE_DIR):
            continue
        has_final.add(mid)
        record = _safe_record(mid)
        is_posted = bool(record.get("posts"))
        dest_dir = target_dir(final_dir, "montage", posted=is_posted)
        needs_rename = not _DATED_STEM.match(src.stem)
        if src.parent.resolve() != dest_dir.resolve() or needs_rename:
            stem = montage_stem(mid, recipe, src.stat().st_mtime) if needs_rename else src.stem
            dest = unique_path(dest_dir, stem, current=src)
            old_name = src.name
            _move_with_cover(src, dest)
            montages.update(mid, {"final_file": dest.relative_to(base_dir).as_posix()})
            _update_post_file_refs(mid, old_name, dest.name)
            moved += 1
            handled.add(dest.resolve())
        else:
            skipped += 1
            handled.add(src.resolve())

    for key, entry in list(processed.items()):
        if not isinstance(entry, dict):
            continue
        src = _get_recorded_path(key, base_dir, state=state)
        if src is None or not _is_under(src, final_dir):
            continue
        if _is_under(src, final_dir / ARCHIVE_DIR):
            continue
        has_final.add(key)
        record = _safe_record(key)
        is_posted = bool(record.get("posts")) or bool(entry.get("youtube_video_id"))
        dest_dir = target_dir(final_dir, "clip", posted=is_posted)
        needs_rename = not _DATED_STEM.match(src.stem)
        if src.parent.resolve() != dest_dir.resolve() or needs_rename:
            stem = clip_stem(key, record, src.stat().st_mtime) if needs_rename else src.stem
            dest = unique_path(dest_dir, stem, current=src)
            old_name = src.name
            _move_with_cover(src, dest)
            entry["final_file"] = dest.relative_to(base_dir).as_posix()
            _update_post_file_refs(key, old_name, dest.name)
            state_changed = True
            moved += 1
            handled.add(dest.resolve())
        else:
            skipped += 1
            handled.add(src.resolve())

    raw_dir = base_dir / "videos" / "raw"
    cut_dir = base_dir / "videos" / "cut"
    known = {str(key) for key in processed} | set(montage_ids)
    if raw_dir.is_dir():
        known |= {p.stem for p in raw_dir.glob("*.mp4") if p.is_file()}
    if cut_dir.is_dir():
        known |= {p.stem for p in cut_dir.glob("*.mp4") if p.is_file()}

    archive_dir = final_dir / ARCHIVE_DIR
    for path in unorganized_mp4(final_dir):
        if path.resolve() in handled or not path.exists():
            continue
        cid = posting.clip_for_file(path.stem, known)
        if cid in known and cid not in has_final and not _is_test_artifact(path.stem):
            record = _safe_record(cid)
            is_mont = montages.is_montage(cid)
            if is_mont:
                try:
                    recipe = montages.read(cid)
                except ValueError:
                    recipe = {}
                is_posted = bool(record.get("posts"))
                stem = montage_stem(cid, recipe, path.stat().st_mtime)
            else:
                state_key = find_state_key(processed, cid) or cid
                entry = processed.setdefault(state_key, {})
                is_posted = bool(record.get("posts")) or bool(entry.get("youtube_video_id"))
                stem = clip_stem(cid, record, path.stat().st_mtime)
            dest_dir = target_dir(final_dir, "montage" if is_mont else "clip", posted=is_posted)
            dest = unique_path(dest_dir, stem, current=path)
            old_name = path.name
            _move_with_cover(path, dest)
            rel_posix = dest.relative_to(base_dir).as_posix()
            if is_mont:
                montages.update(cid, {"final_file": rel_posix})
            else:
                entry["final_file"] = rel_posix
                state_changed = True
            _update_post_file_refs(cid, old_name, dest.name)
            has_final.add(cid)
            moved += 1
        else:
            dest = unique_path(archive_dir, path.stem, current=path)
            _move_with_cover(path, dest)
            archived += 1

    if state_changed:
        save_state_fn(state)

    return {"moved": moved, "archived": archived, "skipped": skipped}
