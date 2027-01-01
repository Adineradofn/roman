#!/usr/bin/env python3
"""Roman desktop GUI (pywebview + local HTML/JS/Tailwind frontend)."""

import base64
import importlib.metadata
import io
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

if os.name == "nt":
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Roman.ClipPipeline")
    except Exception:
        pass

try:
    from fetch import BASE_DIR, READY_DIR, RAW_DIR, VIDEOS_DIR, STATE_FILE, find_state_key, load_state, save_state, stop_process
except Exception:
    from scripts.fetch import BASE_DIR, READY_DIR, RAW_DIR, VIDEOS_DIR, STATE_FILE, find_state_key, load_state, save_state, stop_process

try:
    import render_look as look
except Exception:
    from scripts import render_look as look

try:
    import runtime
except Exception:
    from scripts import runtime

try:
    import posting
except Exception:
    from scripts import posting

try:
    import add_video
    import faces
    import final_files
    import find_clips
    import finish
    import fonts
    import images
    import montages
    import sound
    import speak
    import speech_model
    import stitch
    import storage
    import updates
    import voices_only
except ImportError:
    from scripts import add_video, faces, final_files, find_clips, finish, fonts, images, montages, sound, speak, speech_model, stitch, storage, updates, voices_only

SCRIPTS_DIR = BASE_DIR / "scripts"
CONFIG_FILE = BASE_DIR / "config" / "config.json"
MANUAL_URLS_FILE = BASE_DIR / "config" / "manual_urls.txt"
PY = BASE_DIR / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
PIPELINE_LOG = BASE_DIR / "logs" / "pipeline.log"
APP_LOG_FILE = BASE_DIR / "logs" / "roman_app.log"
FINAL_DIR = VIDEOS_DIR / "final"
CUT_DIR = VIDEOS_DIR / "cut"
WHISPER_CACHE = runtime.whisper_home()
GUI_DIR = BASE_DIR / "gui"
ICON_ICO = (BASE_DIR / "assets" / "roman.ico").resolve()
ICON_PNG = (BASE_DIR / "assets" / "roman.png").resolve()
ICON_STAGE = Path(tempfile.gettempdir()) / "roman_app_icon.ico"
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
BUSY = "Roman is still working on something. Wait until it is done, or click Stop."
NOT_EDITABLE = "This video can't be edited. Process it first, then open it in Preview."
UNKNOWN_CHOICE = "Roman doesn't know this choice. Close Roman and open it again."
PARTS_MISSING = "Some parts of Roman are missing. Run setup.bat, then open Roman again."
PARTS_MISSING_INSTALLED = "Some parts of Roman are missing. Close Roman and open it again."
UPDATE_DOWNLOADER = "Update downloader"
BAD_MUSIC_LINK = "Paste a music link first."
PRESETS_FILE = BASE_DIR / "data" / "look_presets.json"
BUILTIN_PRESETS = [
    {"id": "builtin-gaming", "name": "Gaming Short", "builtin": True, "margin_v": 680, "background": "blur", "style": {"font": "", "hook_font": "", "size": 52, "hook_size": 72, "color": "#ffffff", "highlight": "#fcee0a", "outline": "thick", "hook_color": "#fcee0a", "fall_in": "fast", "fall_out": "none"}},
    {"id": "builtin-podcast", "name": "Clean Podcast", "builtin": True, "margin_v": 520, "background": "blur", "style": {"font": "", "hook_font": "", "size": 42, "hook_size": 60, "color": "#ffffff", "highlight": "#00d9e8", "outline": "thin", "hook_color": "#ffffff", "fall_in": "none", "fall_out": "none"}},
]

ALLOWED_OPEN_KEYS = {
    "raw": RAW_DIR,
    "cut": CUT_DIR,
    "ready": READY_DIR,
    "final": FINAL_DIR,
    "logs": BASE_DIR / "logs",
    "config": CONFIG_FILE.parent,
    "state": STATE_FILE,
    "pipeline_log": PIPELINE_LOG,
    "app_log": APP_LOG_FILE,
    "base": BASE_DIR,
    "videos": VIDEOS_DIR,
}


def _processed_entries():
    try:
        processed = load_state().get("processed", {})
        return processed if isinstance(processed, dict) else {}
    except Exception:
        return {}


def _counts():
    state_err = _read_json_file(STATE_FILE)["error"]
    processed = _processed_entries()
    done = {str(key).casefold() for key, entry in processed.items() if finish.made_by_preview(entry)}
    raw = _list_mp4(RAW_DIR)
    cuts = {p.stem.casefold() for p in _list_cuts()}
    ready = {p.stem.casefold() for p in _list_mp4(READY_DIR)}
    posted = sum(1 for clip in _post_clips(processed) if clip["posts"])
    return {
        "raw": len(raw),
        "cut": len(cuts),
        "to_finish": len(cuts - done),
        "ready": len(ready),
        "final": len(final_files.list_final_mp4(FINAL_DIR)),
        "posted": posted,
        "pending": len([p for p in raw if p.stem.casefold() not in ready | cuts | done]),
        "state_error": state_err,
    }


def _source_detail(clip_id, key):
    try:
        return str((posting.read_record(clip_id).get("source") or {}).get(key) or "")
    except (OSError, ValueError):
        return ""


def _clip_title(clip_id):
    return _source_detail(clip_id, "title")


def _streamer(clip_id):
    """Who made the video. Moments of one Twitch stream have no name, but share the number of the stream."""
    moment = re.match(r"(v\d+)_", clip_id)
    return _source_detail(clip_id, "streamer") or (moment.group(1) if moment else "")


def _clock(seconds):
    minutes, rest = divmod(int(seconds), 60)
    return f"{minutes // 60}:{minutes % 60:02d}:{rest:02d}" if minutes >= 60 else f"{minutes}:{rest:02d}"


def _clip_label(clip_id):
    """A name people can read: the title, with the time for a moment from a long video."""
    if montages.is_montage(clip_id):
        try:
            return montages.read(clip_id)["title"] or clip_id
        except ValueError:
            return clip_id
    title = _clip_title(clip_id)
    moment = re.fullmatch(r"v(?:od_)?.+_(\d+)-(\d+)", clip_id)
    if title and moment:
        return f"{title} ({_clock(moment.group(1))} – {_clock(moment.group(2))})"
    if title or moment or not re.match(r"[A-Z][a-z]+[A-Z]", clip_id):
        return title or clip_id
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", clip_id.split("-")[0])


def _problem(entry):
    """Why a clip did not work, as a short key that the page turns into a sentence."""
    if not isinstance(entry, dict) or entry.get("status") != "failed":
        return ""
    error = str(entry.get("error") or "").lower()
    if error.startswith("quality_gate"):
        return "no_speech"
    if "no longer available" in error or "404" in error:
        return "gone"
    if any(text in error for text in ("403", "timed out", "unable to download", "urlopen", "connection", "getaddrinfo")):
        return "internet"
    return "other"


def _recent_activity(limit=12):
    """The latest things that happened to the user's videos, newest first."""
    events = []

    def add(kind, clip_id, at, **details):
        if at:
            events.append({"kind": kind, "title": _clip_label(clip_id), "at": at, **details})

    for clip_id, entry in _processed_entries().items():
        if not isinstance(entry, dict):
            continue
        add("saved", clip_id, entry.get("downloaded_at"))
        add("cut", clip_id, entry.get("cut_at"))
        if entry.get("preview_applied_at"):
            add("finished", clip_id, entry["preview_applied_at"])
        if entry.get("processed_at") != entry.get("preview_applied_at"):
            add("ready", clip_id, entry.get("processed_at"))
        if _problem(entry):
            add("failed", clip_id, entry.get("failed_at"), problem=_problem(entry))
    for montage_id in montages.ids():
        add("finished", montage_id, montages.read(montage_id).get("finished_at"))
    for clip in _post_clips():
        for post in clip["posts"]:
            add("posted", clip["clip_id"], post.get("at"), platform=post.get("platform") or "Other")
    return sorted(events, key=lambda event: str(event["at"]), reverse=True)[:limit]


def _raw_rows():
    """One row per video in videos/raw/, with its title and how far it is."""
    raw = _list_mp4(RAW_DIR)
    ready_names = {p.name for p in _list_mp4(READY_DIR)}
    cut_names = {p.name for p in _list_cuts()}
    processed = _processed_entries()
    rows = []
    for p in raw:
        entry = processed.get(find_state_key(processed, p.stem) or "")
        status = "DONE" if finish.made_by_preview(entry) else "READY" if p.name in ready_names else "CUT" if p.name in cut_names else "FAILED" if _problem(entry) else "PENDING"
        rows.append({
            "name": p.name,
            "label": _clip_label(p.stem),
            "title": _clip_title(p.stem),
            "size": _file_size(p),
            "mtime": _fmt_mtime(p),
            "status": status,
            "problem": _problem(entry) if status == "FAILED" else "",
        })
    return rows


def _downloader_version():
    try:
        return importlib.metadata.version("yt-dlp")
    except importlib.metadata.PackageNotFoundError:
        return None


def _load_look_presets():
    custom = []
    try:
        raw = json.loads(PRESETS_FILE.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            custom = [p for p in raw if isinstance(p, dict) and p.get("id") and p.get("name")]
    except (OSError, ValueError):
        custom = []
    return [*BUILTIN_PRESETS, *custom]


def _save_custom_presets(presets):
    PRESETS_FILE.parent.mkdir(parents=True, exist_ok=True)
    part = PRESETS_FILE.with_suffix(".json.part")
    try:
        part.write_text(json.dumps(presets[:20], indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(part, PRESETS_FILE)
    finally:
        part.unlink(missing_ok=True)


def _clear_unfinished(started):
    """Delete the temporary files of a job that was stopped, but nothing older than the job."""
    leftovers = [add_video.moments.SCAN_DIR, *(BASE_DIR / "data").glob("part_*")]
    leftovers += [path for pattern in ("_*.part", "_*.details", "*.part", "*.ytdl", "*.part-Frag*") for path in RAW_DIR.glob(pattern)]
    leftovers += [path for pattern in ("_*.part", "_cut_*") for path in CUT_DIR.glob(pattern)]
    leftovers += [*FINAL_DIR.glob("_roman_*"), *sound.FILES_DIR.glob("_*.part")]
    for path in dict.fromkeys(leftovers):
        for _ in range(20):
            try:
                if path.stat().st_mtime < started - 1:
                    break
                if path.is_dir():
                    shutil.rmtree(path, ignore_errors=True)
                else:
                    path.unlink(missing_ok=True)
                break
            except FileNotFoundError:
                break
            except OSError:
                time.sleep(0.1)


def _found_moments():
    """Long videos whose moments the user can still choose from, newest first."""
    found = []
    paths = add_video.MOMENTS_DIR.glob("*.json") if add_video.MOMENTS_DIR.is_dir() else []
    for path in sorted(paths, key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            data = add_video.read_moments(path.stem)
            saved = []
            for clip in RAW_DIR.glob(f"{path.stem}_*-*.mp4"):
                start, _, end = clip.stem[len(path.stem) + 1:].partition("-")
                if start.isdigit() and end.isdigit():
                    saved.append([int(start), int(end)])
            found.append({**data, "id": path.stem, "saved": saved})
        except (OSError, ValueError):
            continue
    return found


def _post_clips(processed=None):
    """One item per clip or montage in videos/final/, newest first, with its posting details."""
    processed = _processed_entries() if processed is None else processed
    montage_ids = set(montages.ids())
    known = {str(key) for key in processed} | {p.stem for p in _list_mp4(RAW_DIR)} | {p.stem for p in _list_mp4(CUT_DIR)} | montage_ids
    by_file = {}
    for key, entry in processed.items():
        if isinstance(entry, dict) and isinstance(entry.get("final_file"), str) and entry["final_file"]:
            by_file[(BASE_DIR / entry["final_file"]).resolve()] = str(key)
    montage_recipes = {}
    for mid in montage_ids:
        try:
            recipe = montages.read(mid)
            montage_recipes[mid] = recipe
            if recipe.get("final_file"):
                by_file[(BASE_DIR / recipe["final_file"]).resolve()] = mid
        except ValueError:
            continue
    clips = {}
    for path in final_files.list_final_mp4(FINAL_DIR):
        clip_id = by_file.get(path.resolve()) or posting.clip_for_file(path.stem, known)
        if clip_id not in clips:
            is_mont = montages.is_montage(clip_id)
            entry = processed.get(find_state_key(processed, clip_id) or "") or {}
            recipe = montage_recipes.get(clip_id)
            try:
                record = posting.read_record(clip_id)
                error = ""
            except (OSError, ValueError) as exc:
                record, error = {}, str(exc)
            title, description = posting.suggested_text(record)
            current_title = record.get("title") or title
            current_desc = record.get("description") or description
            url = str(entry.get("url") or "")
            posts = [dict(post) for post in record.get("posts") or []]
            if entry.get("youtube_video_id"):
                posts.append({"platform": "YouTube", "url": f"https://youtu.be/{entry['youtube_video_id']}", "at": entry.get("uploaded_at"), "automatic": True})
            duration = 0.0
            orientation = ""
            can_edit = False
            if is_mont:
                if recipe:
                    orientation = recipe["orientation"]
                    can_edit = True
                    try:
                        duration = round(sum(look.played_part(part["data"])["duration"] for part in montages.parts(clip_id, recipe) if part["data"]), 2)
                    except (OSError, ValueError):
                        duration = 0.0
            else:
                orientation = str(entry.get("orientation") or "")
                data = look.read_cut(CUT_DIR, clip_id)
                if data is not None:
                    can_edit = True
                    duration = round(float(look.played_part(data)["duration"]), 2)
            clips[clip_id] = {
                "clip_id": clip_id,
                "kind": "montage" if is_mont else "clip",
                "can_edit": can_edit,
                "orientation": orientation,
                "duration": duration,
                "files": [],
                "suggested_title": title,
                "suggested_description": description,
                "title": current_title,
                "description": current_desc,
                "social_caption": posting.social_caption(current_title, current_desc),
                "streamer": (record.get("source") or {}).get("streamer") or "",
                "missing_details": not record.get("source") and url.startswith("https://") and "twitch.tv" in url,
                "posts": posts,
                "error": error,
            }
        rel = path.relative_to(FINAL_DIR).as_posix()
        rel_parts = Path(rel).parts
        folder = "" if len(rel_parts) == 1 else "/".join(rel_parts[:-1])
        cover = final_files.cover_path_for(path)
        clips[clip_id]["files"].append({
            "rel": rel,
            "name": path.name,
            "folder": folder,
            "in_posted": bool(rel_parts and rel_parts[0] == final_files.POSTED_DIR),
            "size": _file_size(path),
            "mtime": _fmt_mtime(path),
            "url": f"{path.resolve().as_uri()}?v={path.stat().st_mtime_ns}",
            "cover": cover.relative_to(FINAL_DIR).as_posix() if cover.is_file() else "",
        })
    return list(clips.values())


def _fmt_mtime(p: Path):
    try:
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(p.stat().st_mtime))
    except Exception:
        return "-"


def _file_size(p: Path):
    try:
        b = p.stat().st_size
        for u in ("B", "KB", "MB", "GB"):
            if b < 1024 or u == "GB":
                return f"{b:.0f} {u}" if u == "B" else f"{b:.1f} {u}"
            b /= 1024
    except Exception:
        return "-"
    return "-"


def _read_last_lines(path: Path, n=300):
    if not path.exists():
        return f"(no log yet: {path})"
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        return "\n".join(lines[-n:]) if lines else "(log kosong)"
    except Exception as e:
        return f"(could not read the log: {e})"


def _list_mp4(folder: Path):
    if not folder.exists():
        return []
    return sorted([p for p in folder.glob("*.mp4") if p.is_file()], key=lambda x: x.stat().st_mtime, reverse=True)


def _list_cuts():
    return [p for p in _list_mp4(CUT_DIR) if look.read_cut(CUT_DIR, p.stem) is not None]


def _read_json_file(path: Path):
    if not path.exists():
        return {"exists": False, "data": None, "error": None}
    try:
        return {"exists": True, "data": json.loads(path.read_text(encoding="utf-8")), "error": None}
    except Exception as e:
        return {"exists": True, "data": None, "error": str(e)}


def _load_config_value(key, default, allowed=None):
    try:
        if CONFIG_FILE.exists():
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                value = str(data.get(key, default)).lower()
                if allowed is None or value in allowed:
                    return value
    except Exception:
        pass
    return default


def _save_config_value(key, value):
    data = {}
    try:
        if CONFIG_FILE.exists():
            loaded = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
    except Exception:
        data = {}
    data[key] = value
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return data[key]


def _load_int_config_value(key, default, minimum=0, maximum=None):
    try:
        if CONFIG_FILE.exists():
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                value = int(data.get(key, default))
                if value >= minimum and (maximum is None or value <= maximum):
                    return value
    except (OSError, TypeError, ValueError, json.JSONDecodeError):
        pass
    return default


def _copy_to_clipboard(text):
    if sys.platform == "darwin":
        subprocess.run(["pbcopy"], input=str(text).encode("utf-8"), check=True)
        return
    if os.name != "nt":
        for cmd in (["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]):
            if shutil.which(cmd[0]):
                subprocess.run(cmd, input=str(text).encode("utf-8"), check=True)
                return
        raise OSError("No clipboard tool found.")
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GlobalAlloc.restype = kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalLock.argtypes = kernel32.GlobalUnlock.argtypes = kernel32.GlobalFree.argtypes = [ctypes.c_void_p]
    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.SetClipboardData.argtypes = [wintypes.UINT, ctypes.c_void_p]
    user32.SetClipboardData.restype = ctypes.c_void_p
    data = text.replace("\r", "").replace("\n", "\r\n").encode("utf-16-le") + b"\0\0"
    for attempt in range(10):
        if user32.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        handle = kernel32.GlobalAlloc(0x0002, len(data))
        target = kernel32.GlobalLock(handle) if handle else None
        if not target:
            raise ctypes.WinError(ctypes.get_last_error())
        ctypes.memmove(target, data, len(data))
        kernel32.GlobalUnlock(handle)
        user32.EmptyClipboard()
        if not user32.SetClipboardData(13, handle):
            error = ctypes.WinError(ctypes.get_last_error())
            kernel32.GlobalFree(handle)
            raise error
    finally:
        user32.CloseClipboard()


PREVIEW_FOLDERS = {"cut": CUT_DIR, "ready": READY_DIR, "final": FINAL_DIR}


def _preview_clips():
    clips = [{"id": f"cut/{p.name}", "name": p.name, "label": _clip_label(p.stem), "folder": "cut", "editable": True} for p in _list_cuts()]
    clips += [{"id": f"ready/{p.name}", "name": p.name, "folder": "ready", "editable": False} for p in _list_mp4(READY_DIR)]
    for p in final_files.list_final_mp4(FINAL_DIR):
        rel = p.relative_to(FINAL_DIR).as_posix()
        clips.append({"id": f"final/{rel}", "name": rel, "label": p.name, "folder": "final", "editable": False})
    return clips


def _file_url(path):
    return f"{path.resolve().as_uri()}?v={path.stat().st_mtime_ns}"


def _known_face(clip_id, data):
    """The face cam of this clip, or the one remembered for its streamer."""
    return look.clean_face(data.get("face"), **(faces.remembered(_streamer(clip_id)) or {}))


def _voices(clip_id, data):
    """The choice to keep mostly voices, with the file to listen to when it is ready."""
    ready = voices_only.ready(clip_id, CUT_DIR)
    return {**look.clean_voices(data.get("voices")), "url": _file_url(voices_only.voices_file(clip_id, CUT_DIR)) if ready else None}


def _preview_url(source):
    if _load_config_value("preview_proxies", "off", ("on", "off")) == "on":
        proxy = look.ensure_preview_proxy(source)
        if proxy is not None:
            return _file_url(proxy)
    return _file_url(source)


def _timeline_item(key, clip_id, data, hook, **details):
    duration = float(data.get("duration") or 0)
    part = look.played_part(data)
    return {
        "key": key, "clip": clip_id, "name": _clip_label(clip_id), "streamer": _streamer(clip_id), "duration": duration,
        "url": _preview_url(look.cut_paths(CUT_DIR, clip_id)[0]), "start": part["start"], "end": part["end"],
        "cuts": part["cuts"], "kept": part["kept"], "kept_duration": part["duration"],
        "captions": look.shown_captions(data), "all_captions": look.all_captions(data),
        "version": data.get("created_at"), "edited": "captions" in data,
        "word_times": look.has_word_times(data), "silence": look.silence_question(data), "no_speech": bool(data.get("no_speech")),
        "zooms": look.clean_zooms(data.get("zooms"), duration), "frame_zoom": look.clean_frame_zoom(data.get("frame_zoom")), "speech": sound.speech_parts(data),
        "hook": hook, "face": _known_face(clip_id, data), "voices": _voices(clip_id, data), "gain": 0, **details,
    }


def _timeline(target):
    """Everything the window needs to play a montage or one clip as it will be rendered."""
    if montages.is_montage(target):
        recipe = montages.read(target)
        settings, items = montages.settings(recipe), []
        for part in montages.parts(target, recipe):
            item, data = part["item"], part["data"]
            own = {"label": part["label"], "own_label": "label" in item, "own_trim": "trim" in item, "own_cuts": "cuts" in item, "own_zooms": "zooms" in item}
            if data is None:
                items.append({"key": item["key"], "clip": item["clip"], "name": _clip_label(item["clip"]), "missing": True, **own})
                continue
            hook = look.clean_hook({"text": part["label"], "top": montages.LABEL_TOP, "seconds": montages.LABEL_SECONDS})
            shown = _timeline_item(item["key"], item["clip"], data, hook, **own)
            items.append(shown if recipe["subtitles"] else {**shown, "captions": []})
        montage_hook = look.clean_hook(recipe.get("hook"))
        extra = {"montage_hook": montage_hook, "subtitles_on": recipe["subtitles"], "labels_on": recipe["labels"], "images": images.clean(recipe.get("images"))}
    else:
        data = look.read_cut(CUT_DIR, target)
        if data is None:
            raise ValueError(NOT_EDITABLE)
        settings, items = finish.saved_look(), [_timeline_item("clip", target, data, look.clean_hook(data.get("hook")))]
        extra = {"montage_hook": None, "subtitles_on": True, "labels_on": False, "images": images.clean(data.get("images"), float(data.get("duration") or 0))}
    width, height = look.target_dimensions(settings["orientation"])
    return {
        "target": target, "items": items, "width": width, "height": height, "orientation": settings["orientation"], "resolution": settings["resolution"],
        "margin_v": settings["margin_v"], "background": settings["background"],
        "image_files": images.IMAGES_DIR.resolve().as_uri(),
        "style": {**settings["style"], "size": settings["font_size"], "hook_size": settings["hook_font_size"]},
        **extra, **_drawing(),
    }


def _drawing():
    """The numbers gui/draw.js needs to draw like the renderer."""
    return {
        "fonts": fonts.list_fonts(), "outlines": look.OUTLINES, "hook_fade": look.HOOK_FADE,
        "fall": {"seconds": look.FALL_SECONDS, "share": look.FALL_SHARE, "distance": look.FALL_DISTANCE},
        "face_limits": [look.FACE_MIN, look.FACE_MAX, look.FACE_BOX_MIN, look.SPLIT_MIN],
        "zoom_limits": {"least": look.ZOOM_LEAST, "most": look.ZOOM_MOST, "standard": look.ZOOM_STANDARD, "soft": look.ZOOM_SOFT, "seconds": look.ZOOM_SECONDS_MIN, "ramp": look.ZOOM_RAMP, "count": look.ZOOM_LIMIT},
        "trim_least": look.TRIM_LEAST,
    }


def _sound_playing():
    """What gui/player.js needs to play the sound like sound.mix writes it."""
    return {
        "sound_files": sound.FILES_DIR.resolve().as_uri(),
        "ducking": {"quiet": sound.QUIET, "before": sound.QUIET_IN, "after": sound.QUIET_OUT, "join": sound.QUIET_JOIN},
    }


def _montage_state(montage_id, recipe):
    """new, finished or changed (something changed after it was finished)."""
    final = montages.final_video(recipe)
    if not final or not recipe.get("finished_at"):
        return "new"
    if str(recipe.get("changed_at") or "") > recipe["finished_at"]:
        return "changed"
    files = [look.cut_paths(CUT_DIR, item["clip"])[1] for item in recipe["items"]]
    changed = max([sound.changed_at(montage_id), *(path.stat().st_mtime for path in files if path.is_file())])
    return "changed" if changed > final.stat().st_mtime else "finished"


def _load_theme_pref():
    return _load_config_value("ui_theme", "dark", ("dark", "light"))


def _save_theme_pref(theme):
    return _save_config_value("ui_theme", "light" if str(theme).lower() == "light" else "dark")


class Api:
    def __init__(self):
        self.log_q = queue.Queue()
        self.proc = None
        self.busy = False
        self.job_name = None
        self.job_lines = []
        self.job_results = []
        self.job_progress = None
        self.job_step = None
        self.job_stage = ""
        self.job_phase = 1
        self.job_exit_code = None
        self.stopping = False
        self.process_args = None
        self.release = None
        self._lock = threading.Lock()
        threading.Thread(target=storage.cleanup_temp, daemon=True).start()

    def _snapshot_job(self):
        with self._lock:
            return {
                "busy": self.busy,
                "job_name": self.job_name,
                "exit_code": self.job_exit_code,
                "lines_tail": self.job_lines[-200:],
                "results": list(self.job_results),
                "progress": self.job_progress,
                "step": self.job_step,
                "phase": self.job_phase,
                "stage": self.job_stage,
                "can_stop": self.proc is not None and not self.stopping and self.job_name != UPDATE_DOWNLOADER,
            }

    def _push_line(self, line):
        if line.startswith(add_video.RESULT_PREFIX):
            with self._lock:
                self.job_results.append(json.loads(line[len(add_video.RESULT_PREFIX):]))
                self.job_progress = None
            return
        if line.startswith(add_video.PROGRESS_PREFIX):
            with self._lock:
                self.job_progress = int(line[len(add_video.PROGRESS_PREFIX):])
            return
        if line.startswith(add_video.STAGE_PREFIX):
            with self._lock:
                self.job_stage = line[len(add_video.STAGE_PREFIX):].strip()
                self.job_progress = None
            return
        if line.startswith(add_video.STEP_PREFIX):
            with self._lock:
                self.job_step = [int(number) for number in line[len(add_video.STEP_PREFIX):].split()]
                self.job_progress = None
            return
        with self._lock:
            self.job_lines.append(line)
            if len(self.job_lines) > 2000:
                self.job_lines = self.job_lines[-2000:]
            try:
                PIPELINE_LOG.parent.mkdir(parents=True, exist_ok=True)
                if PIPELINE_LOG.is_file() and PIPELINE_LOG.stat().st_size > 2 * 1024 * 1024:
                    tail = PIPELINE_LOG.read_bytes()[-1_000_000:]
                    nl = tail.find(b"\n")
                    PIPELINE_LOG.write_bytes(tail[nl + 1:] if nl >= 0 else tail)
                with PIPELINE_LOG.open("a", encoding="utf-8") as log_file:
                    log_file.write(f"{line}\n")
            except OSError:
                pass
        self.log_q.put(("line", line))

    def poll_job(self):
        events = []
        try:
            while True:
                events.append(self.log_q.get_nowait())
        except queue.Empty:
            pass
        snap = self._snapshot_job()
        snap["events"] = events
        return snap

    def get_bootstrap(self):
        return {
            "version": updates.VERSION,
            "theme": _load_theme_pref(),
            "language": _load_config_value("ui_language", "en", ("en", "id")),
            "video_orientation": _load_config_value("video_orientation", "vertical", ("vertical", "horizontal")),
            "whisper_model": _load_config_value("whisper_model", "small", ("small", "medium", "large-v3-turbo")),
            "tutorial_seen": _load_config_value("tutorial_seen", "no") == "yes",
            "base_dir": str(BASE_DIR),
            "paths": {k: str(v) for k, v in ALLOWED_OPEN_KEYS.items()},
            "config_exists": CONFIG_FILE.exists(),
            "manual_urls_exists": MANUAL_URLS_FILE.exists(),
            "python_exists": PY.exists(),
            "ffmpeg_cache": str(WHISPER_CACHE),
            "nav": [
                {"key": "dashboard", "label": "Dashboard"},
                {"key": "fetch", "label": "Add video"},
                {"key": "edit", "label": "Edit"},
                {"key": "post", "label": "Ready to post"},
                {"key": "logs", "label": "Logs & Status"},
                {"key": "settings", "label": "Settings / Paths"},
            ],
        }

    def set_theme(self, theme):
        saved = _save_theme_pref(theme)
        _set_window_theme(getattr(self, "_window", None), saved == "dark")
        return {"theme": saved}

    def set_language(self, language):
        value = str(language or "en").lower()
        if value not in ("en", "id"):
            return {"ok": False, "error": UNKNOWN_CHOICE}
        return {"ok": True, "language": _save_config_value("ui_language", value)}

    def set_video_orientation(self, orientation):
        value = str(orientation or "vertical").lower()
        if value not in ("vertical", "horizontal"):
            return {"ok": False, "error": UNKNOWN_CHOICE}
        return {"ok": True, "video_orientation": _save_config_value("video_orientation", value)}

    def set_cut_option(self, key, value):
        rules = {
            "cut_mode": ("none", "silence", "interesting"),
            "interesting_method": ("analysis", "audio"),
            "subtitles_in": ("english", "spoken"),
            "subtitle_preset": ("none", "fps", "valorant"),
            "isolate_voice_subs": ("on", "off"),
            "whisper_model": ("small", "medium", "large-v3-turbo"),
            "clip_length": ("short", "medium", "long"),
        }
        if key not in rules:
            return {"ok": False, "error": UNKNOWN_CHOICE}
        val = str(value or "").lower()
        if val not in rules[key]:
            return {"ok": False, "error": UNKNOWN_CHOICE}
        saved = _save_config_value(key, val)
        return {"ok": True, key: saved}

    def set_subtitle_custom_words(self, text):
        cleaned = str(text or "").strip()[:300]
        saved = _save_config_value("subtitle_custom_words", cleaned)
        return {"ok": True, "subtitle_custom_words": saved}

    def get_dashboard(self):
        c = _counts()
        posts = [post for clip in _post_clips() for post in clip["posts"]]
        ffmpeg_ready = bool(shutil.which("ffmpeg") and shutil.which("ffprobe")) or runtime.add_ffmpeg_to_path()
        if not ffmpeg_ready:
            runtime.ask_for_setup()
        return {
            "counts": c,
            "recent": _recent_activity(),
            "ffmpeg_ready": ffmpeg_ready,
            "installed": runtime.installed(),
            "welcome": c["final"] == 0 and _load_config_value("welcome_closed", "no") != "yes",
            "speech_ready": speech_model.installed(),
            "last_posted_at": max((post.get("at") or "" for post in posts), default="") or None,
            "job": self._snapshot_job(),
        }

    def set_tutorial_seen(self):
        _save_config_value("tutorial_seen", "yes")
        return {"ok": True}

    def close_welcome(self):
        _save_config_value("welcome_closed", "yes")
        return {"ok": True}

    def get_fetch_data(self):
        manual = ""
        if MANUAL_URLS_FILE.exists():
            try:
                manual = MANUAL_URLS_FILE.read_text(encoding="utf-8")
            except Exception:
                manual = ""
        raw = _raw_rows()
        return {
            "manual_urls": manual,
            "manual_urls_path": str(MANUAL_URLS_FILE),
            "video_orientation": _load_config_value("video_orientation", "vertical", ("vertical", "horizontal")),
            "raw_files": raw[:100],
            "raw_count": len(raw),
            "found": _found_moments(),
            "streamers": find_clips.read_streamers(),
            "counts": _counts(),
            "cut_mode": _load_config_value("cut_mode", "none", ("none", "silence", "interesting")),
            "interesting_method": _load_config_value("interesting_method", "analysis", ("analysis", "audio")),
            "subtitles_in": _load_config_value("subtitles_in", "english", ("english", "spoken")),
            "subtitle_preset": _load_config_value("subtitle_preset", "none", ("none", "fps", "valorant")),
            "subtitle_custom_words": str(_read_json_file(CONFIG_FILE)["data"].get("subtitle_custom_words") or "") if isinstance(_read_json_file(CONFIG_FILE).get("data"), dict) else "",
            "isolate_voice_subs": _load_config_value("isolate_voice_subs", "off", ("on", "off")),
            "whisper_model": _load_config_value("whisper_model", "small", ("small", "medium", "large-v3-turbo")),
            "clip_length": _load_config_value("clip_length", "medium", ("short", "medium", "long")),
            "job": self._snapshot_job(),
        }

    def save_manual_urls(self, text):
        MANUAL_URLS_FILE.parent.mkdir(parents=True, exist_ok=True)
        content = (text or "").replace("\r\n", "\n").strip()
        MANUAL_URLS_FILE.write_text((content + "\n") if content else "", encoding="utf-8")
        return {"ok": True, "path": str(MANUAL_URLS_FILE), "count": len([l for l in content.splitlines() if l.strip() and not l.strip().startswith("#")])}

    def load_manual_urls(self):
        if not MANUAL_URLS_FILE.exists():
            return {"ok": False, "text": "", "error": "There are no saved links yet."}
        return {"ok": True, "text": MANUAL_URLS_FILE.read_text(encoding="utf-8"), "error": None}

    def get_process_data(self):
        rows = _raw_rows()
        c = _counts()
        return {
            "rows": rows,
            "counts": c,
            "cut_mode": _load_config_value("cut_mode", "none", ("none", "silence", "interesting")),
            "interesting_method": _load_config_value("interesting_method", "analysis", ("analysis", "audio")),
            "subtitles_in": _load_config_value("subtitles_in", "english", ("english", "spoken")),
            "subtitle_preset": _load_config_value("subtitle_preset", "none", ("none", "fps", "valorant")),
            "subtitle_custom_words": str(_read_json_file(CONFIG_FILE)["data"].get("subtitle_custom_words") or "") if isinstance(_read_json_file(CONFIG_FILE).get("data"), dict) else "",
            "isolate_voice_subs": _load_config_value("isolate_voice_subs", "off", ("on", "off")),
            "whisper_model": _load_config_value("whisper_model", "small", ("small", "medium", "large-v3-turbo")),
            "clip_length": _load_config_value("clip_length", "medium", ("short", "medium", "long")),
            "job": self._snapshot_job(),
        }

    def get_preview_data(self, target_name=None):
        clips = _preview_clips()
        if not clips:
            return {"ok": True, "clips": [], "target": None, "job": self._snapshot_job()}
        wanted = str(target_name or "").strip()
        clip = next((c for c in clips if c["id"] == wanted), clips[0])
        if clip["folder"] == "final":
            path = final_files.resolve_under_final(FINAL_DIR, clip["name"]) or (FINAL_DIR / clip["name"])
        else:
            path = PREVIEW_FOLDERS[clip["folder"]] / clip["name"]
        data = look.read_cut(CUT_DIR, path.stem) if clip["editable"] else None
        orientation = _load_config_value("video_orientation", "vertical", ("vertical", "horizontal"))
        width, height = look.target_dimensions(orientation)
        return {
            "ok": True,
            "clips": clips,
            "target": clip["id"],
            "editable": clip["editable"],
            "video_url": f"{path.resolve().as_uri()}?v={path.stat().st_mtime_ns}",
            "captions": look.all_captions(data) if data else [],
            "edited": bool(data) and "captions" in data,
            "version": data.get("created_at") if data else None,
            "word_times": bool(data) and look.has_word_times(data),
            **_drawing(),
            "trim": look.clean_trim(data.get("trim"), float(data.get("duration") or 0)) if data else None,
            "cuts": look.clean_cuts(data.get("cuts"), float(data.get("duration") or 0), look.clean_trim(data.get("trim"), float(data.get("duration") or 0))) if data else [],
            "zooms": look.clean_zooms(data.get("zooms"), float(data.get("duration") or 0)) if data else [],
            "voices": _voices(path.stem, data) if data else None,
            "duration": float(data.get("duration") or 0) if data else 0,
            "silence": look.silence_question(data),
            "no_speech": bool(data) and bool(data.get("no_speech")),
            "hook": look.clean_hook(
                data.get("hook") if data else None,
                _load_int_config_value("hook_safe_zone_top", look.HOOK_TOP, look.HOOK_TOP_MIN, look.HOOK_TOP_MAX),
                _load_config_value("hook_seconds", "0"),
            ),
            "face": _known_face(path.stem, data) if data else look.clean_face(None),
            "streamer": _streamer(path.stem),
            "hook_top_min": look.HOOK_TOP_MIN,
            "hook_top_max": look.HOOK_TOP_MAX,
            "margin_v": look.clamp_margin(_load_int_config_value("subtitle_margin_v", look.CAPTION_MARGIN_V)),
            "margin_min": look.MARGIN_MIN,
            "margin_max": look.MARGIN_MAX,
            "sizes": look.SIZES,
            "background": look.resolve_background(_load_config_value("background", ""), _load_config_value("layout", "")),
            "style": {
                **look.clean_style({key: _load_config_value(name, "") for key, name in look.STYLE_KEYS.items()}),
                **{kind: look.clean_size(_load_config_value(size["key"], ""), kind) for kind, size in look.SIZES.items()},
            },
            "width": width,
            "height": height,
            "job": self._snapshot_job(),
        }

    def save_captions(self, target_name, version, edits):
        folder, _, name = str(target_name or "").partition("/")
        if folder != "cut" or Path(name).name != name:
            return {"ok": False, "error": NOT_EDITABLE}
        try:
            data = look.save_captions(CUT_DIR, Path(name).stem, version, edits)
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True, "captions": look.all_captions(data), "edited": "captions" in data}

    def save_hook(self, target_name, version, hook):
        folder, _, name = str(target_name or "").partition("/")
        if folder != "cut" or Path(name).name != name:
            return {"ok": False, "error": NOT_EDITABLE}
        try:
            data = look.save_hook(CUT_DIR, Path(name).stem, version, hook)
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True, "hook": data["hook"]}

    def save_face(self, target_name, version, face):
        """Save the face cam of a clip, and remember it for other clips of the same streamer."""
        folder, _, name = str(target_name or "").partition("/")
        if folder != "cut" or Path(name).name != name:
            return {"ok": False, "error": NOT_EDITABLE}
        try:
            saved = look.save_face(CUT_DIR, Path(name).stem, version, face)["face"]
            if saved["on"]:
                faces.remember(_streamer(Path(name).stem), saved)
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True, "face": saved}

    def _save_edit(self, target_name, save):
        folder, _, name = str(target_name or "").partition("/")
        if folder != "cut" or Path(name).name != name:
            return {"ok": False, "error": NOT_EDITABLE}
        try:
            return {"ok": True, "data": save(Path(name).stem)}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def save_trim(self, target_name, version, trim):
        return self._save_edit(target_name, lambda clip_id: look.save_trim(CUT_DIR, clip_id, version, trim).get("trim"))

    def save_cuts(self, target_name, version, cuts):
        return self._save_edit(target_name, lambda clip_id: look.save_cuts(CUT_DIR, clip_id, version, cuts).get("cuts") or [])

    def save_frame_zoom(self, target_name, version, frame_zoom):
        return self._save_edit(target_name, lambda clip_id: look.save_frame_zoom(CUT_DIR, clip_id, version, frame_zoom)["frame_zoom"])

    def save_zooms(self, target_name, version, zooms):
        return self._save_edit(target_name, lambda clip_id: look.save_zooms(CUT_DIR, clip_id, version, zooms)["zooms"])

    def save_voices(self, target_name, version, voices):
        """Save the choice to keep mostly voices, and find the voices when that was not done yet."""
        saved = self._save_edit(target_name, lambda clip_id: look.save_voices(CUT_DIR, clip_id, version, voices)["voices"])
        clip_id = Path(str(target_name)).stem
        if not saved["ok"] or not saved["data"]["on"] or voices_only.ready(clip_id, CUT_DIR):
            return saved
        job = self._start_job([str(SCRIPTS_DIR / "voices_only.py"), clip_id], "Find voices")
        if not job["ok"]:
            look.save_voices(CUT_DIR, clip_id, version, {**saved["data"], "on": False})
        return {**saved, **job, "started": job["ok"]}

    def suggest_zooms(self, clip_id, x, y):
        """Zooms on one spot, where there is speech."""
        data = look.read_cut(CUT_DIR, str(clip_id))
        if data is None:
            return {"ok": False, "error": NOT_EDITABLE}
        return {"ok": True, "zooms": look.suggest_zooms(data, x, y)}

    def remember_face(self, clip_id, box):
        """Remember where the face is for every clip of this streamer."""
        face = look.clean_face({"on": True, "box": box})
        known = faces.remembered(_streamer(str(clip_id))) or {}
        if face["box"]:
            faces.remember(_streamer(str(clip_id)), {**face, **{key: known[key] for key in ("game", "split") if key in known}})
        return {"ok": True, "face": face}

    def answer_silence(self, target_name, version, answer):
        """Remember whether to cut the silent parts of a clip, and cut it again if that changes it."""
        folder, _, name = str(target_name or "").partition("/")
        if folder != "cut" or Path(name).name != name:
            return {"ok": False, "error": NOT_EDITABLE}
        if self._snapshot_job()["busy"]:
            return {"ok": False, "error": BUSY}
        source = RAW_DIR / name
        try:
            if not source.is_file():
                raise ValueError("The original video was moved or deleted, so it can't be cut again.")
            data = look.save_silence_answer(CUT_DIR, Path(name).stem, version, answer)
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        if not look.silence_pending(data):
            return {"ok": True, "silence": data["silence"], "started": False}
        job = self._start_job([str(SCRIPTS_DIR / "process.py"), "--cut-only", "--file", str(source)], f"Process {name}")
        return {**job, "started": job["ok"]}

    def process_again(self, target_name):
        """Process a clip again with the same settings, so Roman knows when each word is spoken."""
        folder, _, name = str(target_name or "").partition("/")
        if folder != "cut" or Path(name).name != name:
            return {"ok": False, "error": NOT_EDITABLE}
        source = RAW_DIR / name
        if not source.is_file():
            return {"ok": False, "error": "The original video was moved or deleted, so it can't be cut again."}
        return self._start_job([str(SCRIPTS_DIR / "process.py"), "--cut-only", "--again", "--file", str(source)], f"Process {name}")

    def add_font(self):
        """Let the user pick a font file and copy it into data/fonts/."""
        import webview

        indonesian = _load_config_value("ui_language", "en", ("en", "id")) == "id"
        pattern = ";".join(f"*{ext}" for ext in fonts.FONT_EXTENSIONS)
        picked = webview.windows[0].create_file_dialog(webview.OPEN_DIALOG, file_types=(f"{'File font' if indonesian else 'Font files'} ({pattern})",))
        if not picked:
            return {"ok": True, "cancelled": True}
        try:
            return {"ok": True, "id": fonts.add(picked[0]), "fonts": fonts.list_fonts()}
        except fonts.FontError as exc:
            return {"ok": False, "reason": str(exc)}
        except OSError as exc:
            return {"ok": False, "error": str(exc)}

    def font_data(self, font_id):
        """Return an added font, so Preview can draw with it."""
        path = fonts.find(font_id)
        if not path:
            return {"ok": False, "error": "This font was moved or deleted. Choose another one, or add it again."}
        return {"ok": True, "data": base64.b64encode(path.read_bytes()).decode("ascii")}

    def draw_hook(self, text, font_id="", size=None, color="", orientation="", align="center", outline="medium", bold=True, box=False):
        """Return the hook exactly as the renderer draws it."""
        try:
            width, _ = look.target_dimensions(orientation or _load_config_value("video_orientation", "vertical", ("vertical", "horizontal")))
            size = look.clean_size(size, "hook_size")
            cleaned = look.clean_hook({"text": text, "align": align, "outline": outline, "bold": bold, "box": box})
            h_outline = cleaned.get("outline", "medium")
            image = look.draw_hook(
                cleaned["text"], width, size, fonts.find(font_id), look.clean_style({"hook_color": color})["hook_color"],
                align=cleaned.get("align", "center"), outline=h_outline, bold=cleaned.get("bold", True), box=cleaned.get("box", False),
            )
            if image is None:
                return {"ok": True, "image": None}
            buffer = io.BytesIO()
            image.save(buffer, format="PNG")
            return {
                "ok": True,
                "image": "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii"),
                "pad": look.image_pad(size, h_outline),
            }
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def _look(self, margin_v, background, style):
        """The look chosen in Preview, with the settings that are the same for every video."""
        style = style if isinstance(style, dict) else {}
        return {
            **finish.saved_look(), "margin_v": look.clamp_margin(margin_v),
            "background": look.resolve_background(background), "style": look.clean_style(style),
            "font_size": look.clean_size(style.get("size"), "size"), "hook_font_size": look.clean_size(style.get("hook_size"), "hook_size"),
        }

    def _save_look(self, settings):
        _save_config_value("subtitle_margin_v", settings["margin_v"])
        _save_config_value("background", settings["background"])
        _save_config_value("subtitle_font_size", settings["font_size"])
        _save_config_value("hook_font_size", settings["hook_font_size"])
        for key, name in look.STYLE_KEYS.items():
            _save_config_value(name, settings["style"][key])

    def get_finish_list(self):
        """Every clip that can be finished, and whether that was already done."""
        processed = _processed_entries()
        return {"ok": True, "clips": [
            {
                "id": path.stem, "label": _clip_label(path.stem),
                "state": finish.clip_state(path.stem, processed.get(find_state_key(processed, path.stem) or "")),
                "face": look.clean_face(data.get("face"))["on"],
                "no_words": bool(data["bursts"]) and not look.has_word_times(data),
            }
            for path in _list_cuts() for data in [look.read_cut(CUT_DIR, path.stem)] if data
        ]}

    def finish_videos(self, clip_ids, margin_v, background, style):
        """Make several finished videos in a row with the same look."""
        if self._snapshot_job()["busy"]:
            return {"ok": False, "error": BUSY}
        known = [path.stem for path in _list_cuts()]
        chosen = [clip_id for clip_id in known if clip_id in set(map(str, clip_ids or []))]
        if not chosen:
            return {"ok": False, "error": "Choose at least one video."}
        self._save_look(self._look(margin_v, background, style))
        listing = Path(tempfile.gettempdir()) / "roman_finish.txt"
        listing.write_text("\n".join(chosen) + "\n", encoding="utf-8")
        return self._start_job([str(SCRIPTS_DIR / "finish.py"), str(listing)], "Make videos")

    def apply_preview(self, target_name, margin_v=look.CAPTION_MARGIN_V, background="blur", style=None, resolution=None):
        folder, _, name = str(target_name or "").partition("/")
        clip_id = Path(name).stem
        data = look.read_cut(CUT_DIR, clip_id) if folder == "cut" and Path(name).name == name else None
        if data is None:
            return {"ok": False, "error": NOT_EDITABLE}
        with self._lock:
            if self.busy:
                return {"ok": False, "error": BUSY}
            self.busy = True
            self.job_name = f"Apply {name}"
            self.job_lines = []
            self.job_results = []
            self.job_progress = None
            self.job_step = None
            self.job_phase = 1
            self.job_exit_code = None
            self.stopping = False
        code = 1
        try:
            settings = self._look(margin_v, background, style)
            if resolution is not None:
                settings["resolution"] = look.clean_resolution(resolution)
                _save_config_value("video_resolution", settings["resolution"])
            output, hook = finish.finish_clip(clip_id, settings)
            if hook["text"]:
                _save_config_value("hook_safe_zone_top", hook["top"])
                _save_config_value("hook_seconds", hook["seconds"])
            self._save_look(settings)
            code = 0
            return {"ok": True, "output": f"final/{output.relative_to(FINAL_DIR).as_posix()}", "margin_v": settings["margin_v"], "background": settings["background"]}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        finally:
            with self._lock:
                self.busy = False
                self.job_exit_code = code
            self.log_q.put(("done", {"name": f"Apply {name}", "exit_code": code}))

    def get_edit_data(self, target=None):
        """Everything needed by the unified Edit page (montages, clips, text/hook, subtitles, style, audio)."""
        listed = []
        for montage_id in montages.ids():
            recipe = montages.read(montage_id)
            listed.append({"id": montage_id, "title": recipe["title"], "count": len(recipe["items"]), "state": _montage_state(montage_id, recipe)})
        processed = _processed_entries()
        clips = []
        for path in _list_cuts():
            data = look.read_cut(CUT_DIR, path.stem) or {}
            clips.append({
                "id": path.stem, "label": _clip_label(path.stem), "streamer": _source_detail(path.stem, "streamer"),
                "seconds": float(data.get("duration") or 0),
                "state": finish.clip_state(path.stem, processed.get(find_state_key(processed, path.stem) or "")),
            })
        all_ids = {item["id"] for item in listed} | {item["id"] for item in clips}
        if target in all_ids:
            chosen = target
        elif listed:
            chosen = listed[0]["id"]
        elif clips:
            chosen = clips[0]["id"]
        else:
            chosen = None
        is_mont = bool(chosen and montages.is_montage(chosen))
        return {
            "ok": True,
            "montages": listed,
            "clips": clips,
            "target": chosen,
            "kind": "montage" if is_mont else ("clip" if chosen else None),
            "recipe": montages.read(chosen) if is_mont else None,
            "timeline": _timeline(chosen) if chosen else None,
            "sound": sound.read(chosen) if chosen else None,
            **_sound_playing(),
            "voices": [{"id": key, "name": name, "accent": "british" if key[0] == "b" else "american", "kind": "female" if key[1] == "f" else "male"} for key, name in speak.VOICES.items()],
            "standard_voice": speak.STANDARD_VOICE, "voice_ready": speak.installed(), "speeds": [speak.SPEED_MIN, speak.SPEED_MAX], "text_limit": speak.MAX_TEXT,
            "say_words": speak.read_sounds(),
            "margin_limits": [look.MARGIN_MIN, look.MARGIN_MAX],
            "hook_top_min": look.HOOK_TOP_MIN, "hook_top_max": look.HOOK_TOP_MAX,
            "sizes": look.SIZES,
            "music_library": sound.music_library(),
            "look_presets": _load_look_presets(),
            "subtitle_preset": _load_config_value("subtitle_preset", "none", ("none", "fps", "valorant")),
            "subtitle_custom_words": str(_read_json_file(CONFIG_FILE)["data"].get("subtitle_custom_words") or "") if isinstance(_read_json_file(CONFIG_FILE).get("data"), dict) else "",
            "isolate_voice_subs": _load_config_value("isolate_voice_subs", "off", ("on", "off")),
            "job": self._snapshot_job(),
        }

    def save_look(self, margin_v, background, style, orientation=None, resolution=None):
        settings = self._look(margin_v, background, style)
        self._save_look(settings)
        if orientation in ("vertical", "horizontal"):
            _save_config_value("video_orientation", orientation)
            settings["orientation"] = orientation
        if resolution is not None and str(resolution).lower() in look.RESOLUTIONS:
            settings["resolution"] = look.clean_resolution(resolution)
            _save_config_value("video_resolution", settings["resolution"])
        return {"ok": True, "look": settings}

    def get_montage_data(self, target=None):
        """The list of montages, the chosen one as a timeline, and the clips that can be added."""
        listed = []
        for montage_id in montages.ids():
            recipe = montages.read(montage_id)
            listed.append({"id": montage_id, "title": recipe["title"], "count": len(recipe["items"]), "state": _montage_state(montage_id, recipe)})
        chosen = target if target in {item["id"] for item in listed} else listed[0]["id"] if listed else None
        clips = []
        for path in _list_cuts():
            data = look.read_cut(CUT_DIR, path.stem) or {}
            clips.append({"id": path.stem, "label": _clip_label(path.stem), "streamer": _source_detail(path.stem, "streamer"), "seconds": float(data.get("duration") or 0)})
        return {
            "ok": True, "montages": listed, "target": chosen, "clips": clips,
            "recipe": montages.read(chosen) if chosen else None, "timeline": _timeline(chosen) if chosen else None,
            "sound": sound.read(chosen) if chosen else None, **_sound_playing(), "margin_limits": [look.MARGIN_MIN, look.MARGIN_MAX], "job": self._snapshot_job(),
        }

    def create_montage(self, title, clip_ids):
        known = {path.stem for path in _list_cuts()}
        chosen = [clip_id for clip_id in map(str, clip_ids or []) if clip_id in known]
        if not chosen:
            return {"ok": False, "error": stitch.EMPTY}
        return {"ok": True, "id": montages.create(title, chosen[:montages.MOST_CLIPS])}

    def save_montage(self, montage_id, recipe):
        try:
            saved = montages.save(montage_id, recipe if isinstance(recipe, dict) else {})
            return {"ok": True, "recipe": saved, "timeline": _timeline(montage_id), "state": _montage_state(montage_id, saved)}
        except (OSError, ValueError) as exc:
            return {"ok": False, "error": str(exc)}

    def delete_montage(self, montage_id):
        if self._snapshot_job()["busy"]:
            return {"ok": False, "error": BUSY}
        try:
            montages.delete(montage_id)
            sound.delete(montage_id)
            return {"ok": True}
        except (OSError, ValueError) as exc:
            return {"ok": False, "error": str(exc)}

    def make_montage(self, montage_id):
        try:
            if not montages.read(montage_id)["items"]:
                raise ValueError(stitch.EMPTY)
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}
        return self._start_job([str(SCRIPTS_DIR / "stitch.py"), montage_id], "Make montage")

    def clip_gains(self, clip_ids):
        """How much louder or quieter each clip becomes in a montage, in decibels."""
        found = {}
        known = {path.stem for path in _list_cuts()}
        wanted = [clip_id for clip_id in dict.fromkeys(map(str, clip_ids or [])) if clip_id in known]
        with ThreadPoolExecutor(max_workers=3) as pool:
            for clip_id, gain in zip(wanted, pool.map(stitch.clip_gain, wanted)):
                found[clip_id] = gain
        return {"ok": True, "gains": found}

    def get_audio_data(self, target=None):
        """The videos that can get music or a voice-over, and the chosen one as a timeline."""
        targets = [{"id": montage_id, "label": _clip_label(montage_id), "kind": "montage"} for montage_id in montages.ids()]
        targets += [{"id": path.stem, "label": _clip_label(path.stem), "kind": "clip"} for path in _list_cuts()]
        chosen = target if target in {item["id"] for item in targets} else targets[0]["id"] if targets else None
        return {
            "ok": True, "targets": targets, "target": chosen, "timeline": _timeline(chosen) if chosen else None,
            "sound": sound.read(chosen) if chosen else None, **_sound_playing(),
            "voices": [{"id": key, "name": name, "accent": "british" if key[0] == "b" else "american", "kind": "female" if key[1] == "f" else "male"} for key, name in speak.VOICES.items()],
            "standard_voice": speak.STANDARD_VOICE, "voice_ready": speak.installed(), "speeds": [speak.SPEED_MIN, speak.SPEED_MAX], "text_limit": speak.MAX_TEXT,
            "say_words": speak.read_sounds(), "job": self._snapshot_job(),
        }

    def save_sound(self, target, choices):
        try:
            return {"ok": True, "sound": sound.save(target, choices)}
        except (OSError, ValueError) as exc:
            return {"ok": False, "error": str(exc)}

    def save_look_preset(self, name, margin_v, background, style):
        label = " ".join(str(name or "").split())[:40]
        if not label:
            label = "Custom preset"
        settings = self._look(margin_v, background, style)
        custom = [p for p in _load_look_presets() if not p.get("builtin")]
        preset = {
            "id": f"custom-{int(time.time() * 1000)}",
            "name": label,
            "margin_v": settings["margin_v"],
            "background": settings["background"],
            "style": {**settings["style"], "size": settings["font_size"], "hook_size": settings["hook_font_size"]},
        }
        custom = [preset, *[p for p in custom if p.get("name", "").lower() != label.lower()]][:20]
        _save_custom_presets(custom)
        return {"ok": True, "presets": _load_look_presets(), "id": preset["id"]}

    def delete_look_preset(self, preset_id):
        custom = [p for p in _load_look_presets() if not p.get("builtin") and p.get("id") != str(preset_id or "")]
        _save_custom_presets(custom)
        return {"ok": True, "presets": _load_look_presets()}

    def download_music(self, url):
        if not str(url or "").strip():
            return {"ok": False, "error": BAD_MUSIC_LINK}
        try:
            item = sound.download_music(url)
            return {"ok": True, "item": item, "library": sound.music_library()}
        except (ValueError, RuntimeError, OSError):
            return {"ok": False, "error": sound.MUSIC_DOWNLOAD_FAILED}

    def set_gpu_acceleration(self, enabled):
        gpu = look.detect_gpu_encoder()
        target = gpu if (enabled and gpu) else "libx264"
        saved = _save_config_value("ffmpeg_encoder", target)
        return {"ok": True, "ffmpeg_encoder": saved, "gpu_encoder": gpu}

    def set_preview_proxies(self, enabled):
        saved = _save_config_value("preview_proxies", "on" if enabled else "off")
        return {"ok": True, "preview_proxies": saved == "on"}

    def list_montage_backups(self, montage_id):
        try:
            return {"ok": True, "backups": montages.list_backups(montage_id)}
        except ValueError:
            return {"ok": False, "error": UNKNOWN_CHOICE}

    def restore_montage_backup(self, montage_id, backup_id):
        if self._snapshot_job()["busy"]:
            return {"ok": False, "error": BUSY}
        try:
            recipe = montages.restore_backup(montage_id, backup_id)
            return {"ok": True, "recipe": recipe}
        except (ValueError, OSError):
            return {"ok": False, "error": UNKNOWN_CHOICE}

    def add_sound(self, kind):
        """Let the user pick a music file or a recording."""
        import webview

        indonesian = _load_config_value("ui_language", "en", ("en", "id")) == "id"
        pattern = ";".join(f"*{ext}" for ext in sound.SOUND_EXTENSIONS)
        picked = webview.windows[0].create_file_dialog(webview.OPEN_DIALOG, file_types=(f"{'File suara' if indonesian else 'Sound files'} ({pattern})",))
        if not picked:
            return {"ok": True, "cancelled": True}
        try:
            return {"ok": True, "item": sound.add_file(picked[0], "music" if kind == "music" else "voice")}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def add_recording(self, data, name):
        """Keep what was recorded in the window."""
        try:
            with tempfile.TemporaryDirectory() as temporary:
                path = Path(temporary) / "recording.webm"
                path.write_bytes(base64.b64decode(str(data)))
                return {"ok": True, "item": sound.add_file(path, "voice", name)}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def make_voice(self, text, voice, speed):
        """Turn typed text into speech."""
        if not str(text or "").strip():
            return {"ok": False, "error": speak.NOTHING_TO_SAY}
        request = Path(tempfile.gettempdir()) / "roman_voice.json"
        request.write_text(json.dumps({"text": str(text)[:speak.MAX_TEXT], "voice": voice, "speed": speed}), encoding="utf-8")
        return self._start_job([str(SCRIPTS_DIR / "speak.py"), str(request)], "Make voice")

    def keep_voice(self, name):
        """Keep a typed voice after the user listened to it."""
        try:
            return {"ok": True, "file": sound.keep_trial(name)}
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}
        except OSError:
            return {"ok": False, "error": sound.TRIAL_GONE}

    def discard_voice(self, name):
        try:
            sound.discard(name)
        except OSError:
            pass
        return {"ok": True}

    def save_say_words(self, words):
        try:
            return {"ok": True, "words": speak.save_sounds(words)}
        except OSError as exc:
            return {"ok": False, "error": str(exc)}

    def get_storage(self):
        details = storage.overview()
        for item in details["items"]:
            if item["kind"] != "sound":
                item["name"] = _clip_label(item["name"])
        return {"ok": True, **details}

    def delete_files(self, chosen):
        if self._snapshot_job()["busy"]:
            return {"ok": False, "error": BUSY}
        freed, stayed = storage.delete(chosen)
        return {"ok": True, "freed": freed, "stayed": stayed}

    def get_post_data(self):
        return {
            "clips": _post_clips(),
            "platforms": list(posting.PLATFORMS),
            "upload_platforms": list(posting.UPLOAD_URLS),
            "unorganized_count": len(final_files.unorganized_mp4(FINAL_DIR)),
            "title_limit": posting.TITLE_LIMIT,
            "job": self._snapshot_job(),
        }

    def _post_change(self, clip_id, change):
        try:
            if clip_id not in {clip["clip_id"] for clip in _post_clips()}:
                raise ValueError("This video was moved or deleted.")
            change()
            return {"ok": True, "clip": next(clip for clip in _post_clips() if clip["clip_id"] == clip_id)}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def fetch_post_details(self, clip_id):
        processed = _processed_entries()
        entry = processed.get(find_state_key(processed, str(clip_id)) or "") or {}
        return self._post_change(clip_id, lambda: posting.fetch_source(clip_id, str(entry.get("url") or "")))

    def save_post_text(self, clip_id, title, description):
        return self._post_change(clip_id, lambda: posting.save_text(clip_id, title, description))

    def mark_posted(self, clip_id, platform, url="", file=""):
        def change():
            posting.add_post(clip_id, platform, url, Path(str(file or "")).name)
            final_files.sync_posted_location(clip_id, True, base_dir=BASE_DIR, final_dir=FINAL_DIR, load_state_fn=load_state, save_state_fn=save_state)

        return self._post_change(clip_id, change)

    def remove_post(self, clip_id, at, platform):
        def change():
            record = posting.remove_post(clip_id, at, platform)
            processed = _processed_entries()
            entry = processed.get(find_state_key(processed, str(clip_id)) or "") or {}
            still_posted = bool(record.get("posts")) or bool(entry.get("youtube_video_id"))
            if not still_posted:
                final_files.sync_posted_location(clip_id, False, base_dir=BASE_DIR, final_dir=FINAL_DIR, load_state_fn=load_state, save_state_fn=save_state)

        return self._post_change(clip_id, change)

    def open_upload_site(self, platform):
        url = posting.UPLOAD_URLS.get(str(platform or ""))
        if not url:
            return {"ok": False, "error": "Roman can't open this upload page."}
        webbrowser.open(url)
        return {"ok": True}

    def save_cover(self, rel_name, seconds=0):
        path = final_files.resolve_under_final(FINAL_DIR, rel_name)
        if path is None:
            return {"ok": False, "error": "This video was moved or deleted."}
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            return {"ok": False, "error": runtime.ffmpeg_missing_message()}
        try:
            at = max(0.0, float(seconds or 0))
        except (TypeError, ValueError):
            at = 0.0
        cover = final_files.cover_path_for(path)
        result = subprocess.run(
            [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{at:.3f}", "-i", str(path), "-frames:v", "1", "-q:v", "2", str(cover)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=CREATE_NO_WINDOW,
        )
        if result.returncode or not cover.is_file() or not cover.stat().st_size:
            return {"ok": False, "error": "The cover image could not be saved."}
        return {"ok": True, "cover": cover.relative_to(FINAL_DIR).as_posix(), "name": cover.name, "url": _file_url(cover)}

    def rename_final(self, clip_id, rel_name, new_name):
        return self._post_change(clip_id, lambda: final_files.rename_final_file(clip_id, rel_name, new_name, base_dir=BASE_DIR, final_dir=FINAL_DIR, load_state_fn=load_state, save_state_fn=save_state))

    def delete_final(self, clip_id, rel_name):
        if self._snapshot_job()["busy"]:
            return {"ok": False, "error": BUSY}
        try:
            final_files.delete_final_file(clip_id, rel_name, base_dir=BASE_DIR, final_dir=FINAL_DIR, load_state_fn=load_state, save_state_fn=save_state)
            return {"ok": True}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def organize_finals(self):
        if self._snapshot_job()["busy"]:
            return {"ok": False, "error": BUSY}
        try:
            summary = final_files.organize_existing_finals(base_dir=BASE_DIR, final_dir=FINAL_DIR, load_state_fn=load_state, save_state_fn=save_state)
            return {"ok": True, **summary}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def show_final(self, name):
        path = final_files.resolve_under_final(FINAL_DIR, name, allowed_suffixes=(".mp4", ".jpg", ".png"))
        if path is None:
            return {"ok": False, "error": "This video was moved or deleted."}
        try:
            if os.name == "nt":
                subprocess.Popen(f'explorer /select,"{path.resolve()}"')
            elif sys.platform == "darwin":
                subprocess.Popen(["open", "-R", str(path.resolve())])
            else:
                subprocess.Popen(["xdg-open", str(path.resolve().parent)])
            return {"ok": True}
        except OSError as exc:
            return {"ok": False, "error": str(exc)}

    def copy_text(self, text):
        try:
            _copy_to_clipboard(str(text or ""))
            return {"ok": True}
        except OSError as exc:
            return {"ok": False, "error": "The text could not be copied. Try again."}

    def add_image(self):
        import webview

        indonesian = _load_config_value("ui_language", "en", ("en", "id")) == "id"
        pattern = ";".join(f"*{ext}" for ext in images.IMAGE_EXTENSIONS)
        picked = webview.windows[0].create_file_dialog(webview.OPEN_DIALOG, file_types=(f"{'File gambar' if indonesian else 'Image files'} ({pattern})",))
        if not picked:
            return {"ok": True, "cancelled": True}
        try:
            return {"ok": True, "item": images.add_file(picked[0])}
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}
        except OSError:
            return {"ok": False, "error": images.BAD_IMAGE}

    def save_images(self, target_name, version, items):
        def _save(clip_id):
            data = look.read_cut(CUT_DIR, clip_id)
            if data is None:
                raise ValueError(NOT_EDITABLE)
            cleaned = images.clean(items, float(data.get("duration") or 0))
            data["images"] = cleaned
            _, json_path = look.cut_paths(CUT_DIR, clip_id)
            json_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            return cleaned

        return self._save_edit(target_name, _save)

    def _reload_paths(self):
        global VIDEOS_DIR, RAW_DIR, CUT_DIR, READY_DIR, FINAL_DIR
        videos_override = _load_config_value("videos_dir", "")
        if videos_override and Path(videos_override).is_absolute():
            VIDEOS_DIR = Path(videos_override)
        else:
            VIDEOS_DIR = BASE_DIR / "videos"
        RAW_DIR = VIDEOS_DIR / "raw"
        CUT_DIR = VIDEOS_DIR / "cut"
        READY_DIR = VIDEOS_DIR / "ready"
        final_override = _load_config_value("final_dir", "")
        if final_override and Path(final_override).is_absolute():
            FINAL_DIR = Path(final_override)
        else:
            FINAL_DIR = VIDEOS_DIR / "final"
        ALLOWED_OPEN_KEYS.update({"videos": VIDEOS_DIR, "raw": RAW_DIR, "cut": CUT_DIR, "ready": READY_DIR, "final": FINAL_DIR})
        PREVIEW_FOLDERS.update({"cut": CUT_DIR, "ready": READY_DIR, "final": FINAL_DIR})
        finish.CUT_DIR = CUT_DIR
        finish.FINAL_DIR = FINAL_DIR

    def choose_folder(self, key):
        if key not in ("videos_dir", "final_dir"):
            return {"ok": False, "error": UNKNOWN_CHOICE}
        import webview

        picked = webview.windows[0].create_file_dialog(webview.FOLDER_DIALOG)
        if not picked:
            return {"ok": True, "cancelled": True}
        folder = str(Path(picked[0]).resolve())
        _save_config_value(key, folder)
        self._reload_paths()
        return {"ok": True, "path": folder}

    def reset_folder(self, key):
        if key not in ("videos_dir", "final_dir"):
            return {"ok": False, "error": UNKNOWN_CHOICE}
        _save_config_value(key, "")
        self._reload_paths()
        return {"ok": True}

    def clear_log(self, kind):
        target = PIPELINE_LOG if kind == "pipeline" else APP_LOG_FILE if kind == "app" else None
        if target is None:
            return {"ok": False, "error": UNKNOWN_CHOICE}
        try:
            if target.exists():
                target.write_text("", encoding="utf-8")
            return {"ok": True}
        except OSError:
            return {"ok": False, "error": "The log could not be cleared."}

    def get_logs(self):
        try:
            free_gb = round(shutil.disk_usage(BASE_DIR).free / (1024 ** 3), 1)
        except OSError:
            free_gb = 0.0
        return {
            "pipeline_log": _read_last_lines(PIPELINE_LOG, 400),
            "app_log": _read_last_lines(APP_LOG_FILE, 200),
            "log_path": str(PIPELINE_LOG),
            "health": {
                "ffmpeg": bool(shutil.which("ffmpeg")),
                "ffprobe": bool(shutil.which("ffprobe")),
                "yt_dlp": _downloader_version(),
                "whisper": speech_model.installed(),
                "free_gb": free_gb,
                "version": updates.VERSION,
            },
            "job": self._snapshot_job(),
        }

    def delete_whisper_model(self, model_id):
        if self._snapshot_job()["busy"]:
            return {"ok": False, "error": BUSY}
        try:
            removed = speech_model.delete_installed(model_id)
        except OSError:
            return {"ok": False, "error": BUSY}
        if not removed:
            return {"ok": False, "error": UNKNOWN_CHOICE}
        return {"ok": True, "models": speech_model.list_installed()}

    def get_settings(self):
        cfg = _read_json_file(CONFIG_FILE)
        state = _read_json_file(STATE_FILE)
        safe_cfg = None
        if isinstance(cfg.get("data"), dict):
            safe_cfg = {}
            for k, v in cfg["data"].items():
                lk = k.lower()
                if any(s in lk for s in ("secret", "token", "password", "api_key", "client_secret")):
                    safe_cfg[k] = "***"
                else:
                    safe_cfg[k] = v
        return {
            "language": _load_config_value("ui_language", "en", ("en", "id")),
            "video_orientation": _load_config_value("video_orientation", "vertical", ("vertical", "horizontal")),
            "whisper_model": _load_config_value("whisper_model", "small", ("small", "medium", "large-v3-turbo")),
            "whisper_models": speech_model.list_installed(),
            "gpu_encoder": look.detect_gpu_encoder(),
            "ffmpeg_encoder": _load_config_value("ffmpeg_encoder", "libx264", tuple(look.ENCODER_FLAGS.keys())),
            "preview_proxies": _load_config_value("preview_proxies", "off", ("on", "off")) == "on",
            "paths": {
                "BASE_DIR": str(BASE_DIR),
                "videos/raw": str(RAW_DIR),
                "videos/cut": str(CUT_DIR),
                "videos/ready": str(READY_DIR),
                "videos/final": str(FINAL_DIR),
                "logs/pipeline.log": str(PIPELINE_LOG),
                "logs/roman_app.log": str(APP_LOG_FILE),
                "data/state.json": str(STATE_FILE),
                "config/config.json": str(CONFIG_FILE),
                "config/manual_urls.txt": str(MANUAL_URLS_FILE),
                "Whisper cache": str(WHISPER_CACHE),
            },
            "version": updates.VERSION,
            "downloader_version": _downloader_version(),
            "config_exists": CONFIG_FILE.exists(),
            "manual_urls_exists": MANUAL_URLS_FILE.exists(),
            "python_exists": PY.exists(),
            "python_path": str(PY),
            "config_preview": safe_cfg,
            "config_error": cfg.get("error"),
            "state_error": state.get("error"),
            "job": self._snapshot_job(),
        }

    def open_path(self, key_or_path):
        target = None
        if isinstance(key_or_path, str) and key_or_path in ALLOWED_OPEN_KEYS:
            target = ALLOWED_OPEN_KEYS[key_or_path]
        else:
            raw = Path(str(key_or_path))
            if not raw.is_absolute():
                return {"ok": False, "error": "Roman can only open its own folders."}
            resolved = raw.resolve()
            allowed_roots = [BASE_DIR.resolve(), WHISPER_CACHE.resolve()]
            if not any(str(resolved).lower().startswith(str(root).lower()) for root in allowed_roots):
                return {"ok": False, "error": "Roman can only open its own folders."}
            target = resolved
        target = Path(target)
        if not target.exists():
            if target.suffix:
                return {"ok": False, "error": "This file does not exist yet."}
            target.mkdir(parents=True, exist_ok=True)
        try:
            if os.name == "nt":
                os.startfile(str(target))  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(target)])
            else:
                subprocess.Popen(["xdg-open", str(target)])
            return {"ok": True, "path": str(target)}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def _start_job(self, args, name, then=None, after=None):
        """Run a script in the background.

        then may return the arguments of a second script; after runs at the end.
        """
        with self._lock:
            if self.busy:
                return {"ok": False, "error": BUSY}
            if not PY.exists():
                return {"ok": False, "error": PARTS_MISSING_INSTALLED if runtime.installed() else PARTS_MISSING}
            self.busy = True
            self.job_name = name
            self.job_lines = []
            self.job_results = []
            self.job_progress = None
            self.job_step = None
            self.job_phase = 1
            self.job_exit_code = None
            self.stopping = False

        started = time.time()
        self._push_line(f">>> {name}")

        def worker():
            code = 1
            try:
                code = self._run_script(args)
                following = then() if then and not self.stopping else None
                if following:
                    with self._lock:
                        self.job_phase = 2
                    code = max(code, self._run_script(following))
            except Exception as e:
                self._push_line(f"[GUI ERROR] {e}")
                self._push_line(traceback.format_exc())
                code = 1
            finally:
                if after:
                    after()
                stopped = self.stopping
                if stopped:
                    _clear_unfinished(started)
                with self._lock:
                    self.proc = None
                    self.busy = False
                    self.job_exit_code = code
                self.log_q.put(("done", {"name": name, "exit_code": code, "stopped": stopped}))

        threading.Thread(target=worker, daemon=True).start()
        return {"ok": True, "name": name}

    def _run_script(self, args):
        cmd = [str(PY), "-u"] + [str(a) for a in args]
        self._push_line(" ".join(cmd))
        proc = subprocess.Popen(
            cmd,
            cwd=str(BASE_DIR),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            **({"creationflags": CREATE_NO_WINDOW} if os.name == "nt" else {}),
        )
        with self._lock:
            self.proc = proc
            self.job_step = None
            self.job_stage = ""
            if Path(str(args[0])).name == "process.py":
                self.process_args = list(args)
            stopping = self.stopping
        if stopping:
            stop_process(proc)
        for line in proc.stdout:
            self._push_line(line.rstrip())
        code = proc.wait()
        with self._lock:
            self.proc = None
        return code

    def stop_job(self):
        """Stop the running script and everything it started, such as a download."""
        with self._lock:
            proc = self.proc
            if not self.busy or proc is None or self.job_name == UPDATE_DOWNLOADER:
                return {"ok": False, "error": "There is nothing to stop."}
            self.stopping = True
        stop_process(proc)
        return {"ok": True}

    def shutdown(self):
        """Leave nothing running after the window closes."""
        deadline = time.time() + 10
        if self.busy and self.job_name == UPDATE_DOWNLOADER:
            deadline = time.time() + 2 * updates.PIP_TIMEOUT
        else:
            self.stopping = True
            self.stop_job()
        while self.busy and time.time() < deadline:
            time.sleep(0.1)

    def check_update(self):
        """Ask GitHub for the newest version of Roman."""
        try:
            release = updates.latest()
        except Exception as exc:
            return {"ok": False, "error": "Roman could not check for a new version. Check your internet, then try again.", "detail": str(exc)}
        self.release = release
        return {
            "ok": True,
            "version": updates.VERSION,
            "latest": release["version"],
            "newer": updates.is_newer(release["version"]),
            "can_install": bool(release["installer"]) and updates.can_install(),
        }

    def update_roman(self):
        """Download the newest installer; install_update runs it afterwards."""
        release = self.release or {}
        if not release.get("installer") or not updates.is_newer(release["version"]) or not updates.can_install():
            return {"ok": False, "error": "This copy of Roman can't update itself. Get the new version from the download page."}
        return self._start_job([SCRIPTS_DIR / "updates.py", "roman", json.dumps(release["installer"])], "Update Roman")

    def install_update(self):
        """Start the downloaded installer and close Roman, so its files can be replaced."""
        if self._snapshot_job()["busy"]:
            return {"ok": False, "error": BUSY}
        path = updates.downloaded((self.release or {}).get("installer")) if updates.can_install() else None
        if path is None:
            return {"ok": False, "error": "The update could not be downloaded. Check your internet, then try again."}
        try:
            updates.install(path)
        except OSError as exc:
            return {"ok": False, "error": str(exc)}
        import webview

        threading.Timer(1.5, lambda: [window.destroy() for window in list(webview.windows)]).start()
        return {"ok": True}

    def update_downloader(self):
        return self._start_job([SCRIPTS_DIR / "updates.py", "downloader"], UPDATE_DOWNLOADER)

    def open_download_page(self):
        webbrowser.open(updates.PAGE_URL)
        return {"ok": True}

    def run_fetch(self):
        return self._start_job([str(SCRIPTS_DIR / "fetch.py")], "Fetch")

    def _start_add(self, kind, items, name, **following):
        listing = Path(tempfile.gettempdir()) / f"roman_add_{kind}.txt"
        listing.write_text("\n".join(items) + "\n", encoding="utf-8")
        return self._start_job([str(SCRIPTS_DIR / "add_video.py"), kind, str(listing)], name, **following)

    def _process_pending_files(self):
        pending = [p for p in _list_mp4(RAW_DIR) if look.read_cut(CUT_DIR, p.stem) is None]
        return [SCRIPTS_DIR / "process.py", "--cut-only"] if pending else None

    def add_videos(self, auto_process=False):
        """Let the user pick video files, then copy them into videos/raw/."""
        if self._snapshot_job()["busy"]:
            return {"ok": False, "error": BUSY}
        import webview

        indonesian = _load_config_value("ui_language", "en", ("en", "id")) == "id"
        pattern = ";".join(f"*{ext}" for ext in add_video.VIDEO_EXTENSIONS)
        picked = webview.windows[0].create_file_dialog(
            webview.OPEN_DIALOG,
            allow_multiple=True,
            file_types=(f"{'File video' if indonesian else 'Video files'} ({pattern})", f"{'Semua file' if indonesian else 'All files'} (*.*)"),
        )
        if not picked:
            return {"ok": True, "cancelled": True}
        extra = {"then": self._process_pending_files} if auto_process else {}
        return self._start_add("files", [str(path) for path in picked], "Add videos", **extra)

    def run_fetch_links(self, links_text, mode="top5", auto_process=False):
        links = [line.strip() for line in (links_text or "").splitlines()]
        links = list(dict.fromkeys(line for line in links if line and not line.startswith("#")))
        if not links:
            return {"ok": False, "error": "Paste a link first."}
        extra = {"then": self._process_pending_files} if auto_process else {}
        if mode == "full":
            return self._start_add("links_full", links, "Download links", **extra)
        if mode in ("silence", "whole"):
            _save_config_value("cut_mode", "silence" if mode == "silence" else "none")
            return self._start_add("links_full", links, "Download links", **extra)
        return self._start_add("links", links, "Download links", **extra)

    def find_clips(self, names, period):
        """List the most watched clips of these streamers, and remember the names."""
        names = find_clips.clean_names(names)
        if not names:
            return {"ok": False, "error": "Type the name of at least one Twitch streamer."}
        find_clips.save_streamers(names)
        clips, problems = find_clips.find(names, period)
        have = {path.stem.casefold() for path in _list_mp4(RAW_DIR)} | {path.stem.casefold() for path in _list_mp4(CUT_DIR)}
        return {"ok": True, "names": names, "problems": problems, "clips": [{**clip, "saved": clip["id"].casefold() in have} for clip in clips]}

    def watch_clip(self, url):
        found = add_video.link_id(str(url))
        if not found:
            return {"ok": False, "error": "This video has no Twitch clip link."}
        webbrowser.open(found[1])
        return {"ok": True}

    def download_clips(self, urls, prepare=False):
        """Download the chosen clips; with prepare they are also cut and get subtitles."""
        found = [found for found in map(add_video.link_id, map(str, urls or [])) if found and not found[2]]
        if not found:
            return {"ok": False, "error": "Tick at least one clip."}
        following = self._prepare_after([clip_id for clip_id, _, _ in found]) if prepare else {}
        return self._start_add("links", [url for _, url, _ in found], "Prepare clips" if prepare else "Save clips", **following)

    def _prepare_after(self, clip_ids):
        """The second half of a job: cut the videos that were just saved, and report how that went."""
        def cut_saved():
            waiting = [RAW_DIR / f"{clip_id}.mp4" for clip_id in clip_ids if look.read_cut(CUT_DIR, clip_id) is None]
            files = [value for path in waiting if path.is_file() for value in ("--file", path)]
            return [SCRIPTS_DIR / "process.py", "--cut-only", *files] if files else None

        def report():
            for clip_id in clip_ids:
                if look.read_cut(CUT_DIR, clip_id) is not None:
                    self.job_results.append({"name": clip_id, "status": "prepared", "reason": "", "detail": ""})
                elif (RAW_DIR / f"{clip_id}.mp4").is_file():
                    self.job_results.append({"name": clip_id, "status": "unprepared", "reason": "", "detail": ""})

        return {"then": cut_saved, "after": report}

    def scan_moments(self, video_id):
        """Listen to a long video to find its best moments."""
        try:
            add_video.read_moments(video_id)
        except (OSError, ValueError) as exc:
            return {"ok": False, "error": str(exc)}
        return self._start_add("scan", [video_id], "Find moments")

    def download_moments(self, video_id, ranges, prepare=False):
        """Download the chosen [start, end] parts of a long video, each as its own video.

        With prepare, the same videos are then cut and get subtitles, ready for Preview.
        """
        clip_ids = []
        try:
            duration = float(add_video.read_moments(video_id)["duration"])
            lines = []
            for start, end in ranges:
                start, end = int(start), int(end)
                if not 0 <= start < end <= duration + 1:
                    raise ValueError("The end must be after the start and inside the video.")
                lines.append(f"{video_id} {start} {end}")
                clip_ids.append(add_video.moment_id(video_id, start, end))
            if not lines:
                raise ValueError("Tick at least one moment.")
        except (OSError, ValueError, TypeError, KeyError) as exc:
            return {"ok": False, "error": str(exc)}
        if not prepare:
            return self._start_add("cut", lines, "Download moments")
        return self._start_add("cut", lines, "Prepare moments", **self._prepare_after(clip_ids))

    def close_moments(self, video_id):
        try:
            add_video.moments_file(video_id).unlink(missing_ok=True)
            return {"ok": True}
        except (OSError, ValueError) as exc:
            return {"ok": False, "error": str(exc)}

    def watch_moment(self, video_id, start):
        """Open the video in the browser at this time."""
        try:
            url = add_video.read_moments(video_id)["url"]
            start = int(start)
            twitch_time = f"{start // 3600}h{start // 60 % 60}m{start % 60}s"
            webbrowser.open(f"{url}&t={start}s" if "youtube.com/" in url else f"{url}?t={twitch_time}")
            return {"ok": True}
        except (OSError, ValueError, KeyError) as exc:
            return {"ok": False, "error": str(exc)}

    def _replaces_edits(self, clip_id):
        """True when processing this clip now would throw away subtitles the user edited."""
        data = look.read_cut(CUT_DIR, clip_id) or {}
        if "captions" not in data:
            return False
        current = {
            "cut_mode": _load_config_value("cut_mode", "none", ("none", "silence", "interesting")),
            "subtitles_in": _load_config_value("subtitles_in", "english", ("english", "spoken")),
        }
        if current["cut_mode"] == "interesting":
            current["interesting_method"] = _load_config_value("interesting_method", "analysis", ("analysis", "audio"))
        saved = {"subtitles_in": "english", **data}
        return look.silence_pending(data) or any(saved.get(key) != value for key, value in current.items())

    def redetect_subtitles(self, clip_id):
        clip_id = Path(str(clip_id or "")).stem
        if not clip_id or look.read_cut(CUT_DIR, clip_id) is None:
            return {"ok": False, "error": NOT_EDITABLE}
        return self._start_job([str(SCRIPTS_DIR / "process.py"), "--redetect", clip_id], "Redetect subtitles")

    def run_process(self, target_name=None, replace_edits=False):
        target = (target_name or "").strip()
        if not target or target == "all":
            return self._start_job([str(SCRIPTS_DIR / "process.py"), "--cut-only"], "Process Pending")
        candidate = RAW_DIR / target
        if not candidate.exists():
            return {"ok": False, "error": "This video was moved or deleted."}
        if not replace_edits and self._replaces_edits(candidate.stem):
            return {"ok": True, "cancelled": True, "replaces_edits": True}
        return self._start_job([str(SCRIPTS_DIR / "process.py"), "--cut-only", "--file", str(candidate)], f"Process {target}")

    def retry_process(self):
        """Process the same videos again, after the speech model could not be downloaded."""
        return self._start_job(self.process_args or [str(SCRIPTS_DIR / "process.py"), "--cut-only"], "Process Pending")


def main():
    try:
        import webview
    except Exception as e:
        print("pywebview is not installed. Run setup.bat.")
        print(e)
        raise SystemExit(1)

    updates.clear_downloads()
    sound.clear_trials()
    api = Api()
    index = GUI_DIR / "index.html"
    if not index.exists():
        print(f"GUI file not found: {index}")
        raise SystemExit(1)

    window = webview.create_window(
        title=f"Roman - Clip Pipeline - v{updates.VERSION}",
        url=index.resolve().as_uri(),
        js_api=api,
        width=1440,
        height=920,
        min_size=(1200, 760),
        background_color="#101114",
        text_select=True,
        on_top=False,
    )
    icon = _app_icon_path()
    ensure_favicon()

    api._window = window
    window.events.before_show += lambda: (_set_window_icon(window), _set_window_theme(window, _load_theme_pref() == "dark"))
    webview.start(debug=False, icon=icon)
    api.shutdown()


def _app_icon_path():
    if not ICON_ICO.exists():
        return None
    try:
        ICON_STAGE.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ICON_ICO, ICON_STAGE)
    except Exception:
        pass
    return str(ICON_ICO)


def ensure_favicon():
    if not ICON_PNG.exists() or not GUI_DIR.exists():
        return None
    try:
        from PIL import Image
        import base64
        import io
        img = Image.open(ICON_PNG).convert("RGBA")
        img.thumbnail((256, 256))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        uri = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
        target = GUI_DIR / "favicon.js"
        target.write_text('document.addEventListener("DOMContentLoaded", () => {\n'
                          '  const l = document.createElement("link");\n'
                          '  l.rel = "icon";\n'
                          '  l.type = "image/png";\n'
                          f'  l.href = "{uri}";\n'
                          '  document.head.appendChild(l);\n'
                          '});\n', encoding="utf-8")
        return uri
    except Exception:
        return None


def _set_window_theme(window, dark=True):
    if os.name != "nt" or window is None:
        return
    try:
        import ctypes
        import clr
        clr.AddReference("System.Windows.Forms")
        from System import Action
        form = window.native

        def apply():
            hwnd = int(form.Handle.ToInt64())
            val = ctypes.c_int(1 if dark else 0)
            dwmapi = ctypes.windll.dwmapi
            if dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(val), ctypes.sizeof(val)) != 0:
                dwmapi.DwmSetWindowAttribute(hwnd, 19, ctypes.byref(val), ctypes.sizeof(val))
            color = ctypes.c_int(0x00201B19 if dark else 0x00FFFFFF)
            dwmapi.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(color), ctypes.sizeof(color))

        if form.InvokeRequired:
            form.Invoke(Action(apply))
        else:
            apply()
    except Exception:
        pass


def _set_window_icon(window):
    """Give the window Roman's own icon; from outside it would fall back to the Python icon."""
    if os.name != "nt" or not ICON_ICO.exists():
        return
    try:
        import clr
        clr.AddReference("System.Drawing")
        clr.AddReference("System.Windows.Forms")
        from System import Action
        from System.Drawing import Icon
        form = window.native

        def apply():
            form.Icon = Icon(str(ICON_ICO))

        if form.InvokeRequired:
            form.Invoke(Action(apply))
        else:
            apply()
    except Exception:
        traceback.print_exc()


if __name__ == "__main__":
    main()
