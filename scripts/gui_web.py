#!/usr/bin/env python3
"""Roman desktop GUI (pywebview + local HTML/JS/Tailwind frontend)."""

import base64
import io
import json
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

if os.name == "nt":
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Roman.ClipPipeline")
    except Exception:
        pass

try:
    from fetch import BASE_DIR, READY_DIR, RAW_DIR, VIDEOS_DIR, STATE_FILE, find_state_key, load_state, save_state
except Exception:
    from scripts.fetch import BASE_DIR, READY_DIR, RAW_DIR, VIDEOS_DIR, STATE_FILE, find_state_key, load_state, save_state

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

SCRIPTS_DIR = BASE_DIR / "scripts"
CONFIG_FILE = BASE_DIR / "config" / "config.json"
MANUAL_URLS_FILE = BASE_DIR / "config" / "manual_urls.txt"
PY = BASE_DIR / ".venv" / "Scripts" / "python.exe"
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


def _final_from_preview(entry):
    """Return the final video that Preview made for this clip, if it still exists."""
    name = entry.get("final_file") if isinstance(entry, dict) else None
    path = BASE_DIR / name if isinstance(name, str) and name else None
    return path if path and path.is_file() and path.stat().st_size > 0 else None


def _counts():
    state_err = _read_json_file(STATE_FILE)["error"]
    processed = _processed_entries()
    done = {str(key).casefold() for key, entry in processed.items() if _final_from_preview(entry)}
    raw = _list_mp4(RAW_DIR)
    cuts = {p.stem.casefold() for p in _list_cuts()}
    ready = {p.stem.casefold() for p in _list_mp4(READY_DIR)}
    posted = sum(1 for clip in _post_clips(processed) if clip["posts"])
    return {
        "raw": len(raw),
        "cut": len(cuts),
        "to_finish": len(cuts - done),
        "ready": len(ready),
        "final": len(_list_mp4(FINAL_DIR)),
        "posted": posted,
        "pending": len([p for p in raw if p.stem.casefold() not in ready | cuts | done]),
        "state_error": state_err,
    }


def _post_clips(processed=None):
    """One item per clip in videos/final/, newest first, with its posting details."""
    processed = _processed_entries() if processed is None else processed
    known = {str(key) for key in processed} | {p.stem for p in _list_mp4(RAW_DIR)} | {p.stem for p in _list_mp4(CUT_DIR)}
    clips = {}
    for path in _list_mp4(FINAL_DIR):
        clip_id = posting.clip_for_file(path.stem, known)
        if clip_id not in clips:
            entry = processed.get(find_state_key(processed, clip_id) or "") or {}
            try:
                record = posting.read_record(clip_id)
                error = ""
            except (OSError, ValueError) as exc:
                record, error = {}, str(exc)
            title, description = posting.suggested_text(record)
            url = str(entry.get("url") or "")
            posts = [dict(post) for post in record.get("posts") or []]
            if entry.get("youtube_video_id"):
                posts.append({"platform": "YouTube", "url": f"https://youtu.be/{entry['youtube_video_id']}", "at": entry.get("uploaded_at"), "automatic": True})
            clips[clip_id] = {
                "clip_id": clip_id,
                "files": [],
                "suggested_title": title,
                "suggested_description": description,
                "title": record.get("title") or title,
                "description": record.get("description") or description,
                "streamer": (record.get("source") or {}).get("streamer") or "",
                "missing_details": not record.get("source") and url.startswith("https://") and "twitch.tv" in url,
                "posts": posts,
                "error": error,
            }
        clips[clip_id]["files"].append({
            "name": path.name,
            "size": _file_size(path),
            "mtime": _fmt_mtime(path),
            "url": f"{path.resolve().as_uri()}?v={path.stat().st_mtime_ns}",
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
        return f"(log belum ada: {path})"
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        return "\n".join(lines[-n:]) if lines else "(log kosong)"
    except Exception as e:
        return f"(gagal baca log: {e})"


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
    clips = [{"id": f"cut/{p.name}", "name": p.name, "folder": "cut", "editable": True} for p in _list_cuts()]
    for folder in ("ready", "final"):
        clips += [{"id": f"{folder}/{p.name}", "name": p.name, "folder": folder, "editable": False} for p in _list_mp4(PREVIEW_FOLDERS[folder])]
    return clips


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
        self.job_exit_code = None
        self._lock = threading.Lock()

    def _snapshot_job(self):
        with self._lock:
            return {
                "busy": self.busy,
                "job_name": self.job_name,
                "exit_code": self.job_exit_code,
                "lines_tail": self.job_lines[-200:],
            }

    def _push_line(self, line):
        with self._lock:
            self.job_lines.append(line)
            if len(self.job_lines) > 2000:
                self.job_lines = self.job_lines[-2000:]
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
            "theme": _load_theme_pref(),
            "language": _load_config_value("ui_language", "en", ("en", "id")),
            "video_orientation": _load_config_value("video_orientation", "vertical", ("vertical", "horizontal")),
            "base_dir": str(BASE_DIR),
            "paths": {k: str(v) for k, v in ALLOWED_OPEN_KEYS.items()},
            "config_exists": CONFIG_FILE.exists(),
            "manual_urls_exists": MANUAL_URLS_FILE.exists(),
            "python_exists": PY.exists(),
            "ffmpeg_cache": str(WHISPER_CACHE),
            "queued_preview_target": getattr(self, "_queued_preview_target", None),
            "nav": [
                {"key": "dashboard", "label": "Dashboard"},
                {"key": "fetch", "label": "Fetch"},
                {"key": "process", "label": "Process"},
                {"key": "post", "label": "Ready to post"},
                {"key": "logs", "label": "Logs & Status"},
                {"key": "settings", "label": "Settings / Paths"},
            ],
        }

    def set_theme(self, theme):
        return {"theme": _save_theme_pref(theme)}

    def set_language(self, language):
        value = str(language or "en").lower()
        if value not in ("en", "id"):
            return {"ok": False, "error": "Unsupported language."}
        return {"ok": True, "language": _save_config_value("ui_language", value)}

    def set_video_orientation(self, orientation):
        value = str(orientation or "vertical").lower()
        if value not in ("vertical", "horizontal"):
            return {"ok": False, "error": "Unsupported video orientation."}
        return {"ok": True, "video_orientation": _save_config_value("video_orientation", value)}

    def set_cut_option(self, key, value):
        rules = {
            "cut_mode": ("none", "silence", "interesting"),
            "interesting_method": ("analysis", "audio"),
        }
        if key not in rules:
            return {"ok": False, "error": "Unsupported cut option."}
        val = str(value or "").lower()
        if val not in rules[key]:
            return {"ok": False, "error": "Unsupported value."}
        saved = _save_config_value(key, val)
        return {"ok": True, key: saved}

    def get_dashboard(self):
        c = _counts()
        posts = [post for clip in _post_clips() for post in clip["posts"]]
        recent = []
        log_lines = _read_last_lines(PIPELINE_LOG, 120).splitlines()
        interesting = [ln for ln in log_lines if any(x in ln for x in ("[INFO]", "[ERROR]", "[WARN]", "Uploaded", "Render", "Fetch", "Hook", "Saved", "clip"))]
        for ln in (interesting[-10:] if interesting else log_lines[-8:]):
            recent.append(ln)
        return {
            "counts": c,
            "recent": recent,
            "ffmpeg_ready": bool(shutil.which("ffmpeg") and shutil.which("ffprobe")) or runtime.add_ffmpeg_to_path(),
            "last_posted_at": max((post.get("at") or "" for post in posts), default="") or None,
            "job": self._snapshot_job(),
        }

    def get_fetch_data(self):
        manual = ""
        if MANUAL_URLS_FILE.exists():
            try:
                manual = MANUAL_URLS_FILE.read_text(encoding="utf-8")
            except Exception:
                manual = ""
        raw = []
        for p in _list_mp4(RAW_DIR)[:100]:
            raw.append({"name": p.name, "size": _file_size(p), "mtime": _fmt_mtime(p), "path": str(p)})
        return {
            "manual_urls": manual,
            "manual_urls_path": str(MANUAL_URLS_FILE),
            "video_orientation": _load_config_value("video_orientation", "vertical", ("vertical", "horizontal")),
            "raw_files": raw,
            "job": self._snapshot_job(),
        }

    def save_manual_urls(self, text):
        MANUAL_URLS_FILE.parent.mkdir(parents=True, exist_ok=True)
        content = (text or "").replace("\r\n", "\n").strip()
        MANUAL_URLS_FILE.write_text((content + "\n") if content else "", encoding="utf-8")
        return {"ok": True, "path": str(MANUAL_URLS_FILE), "count": len([l for l in content.splitlines() if l.strip() and not l.strip().startswith("#")])}

    def load_manual_urls(self):
        if not MANUAL_URLS_FILE.exists():
            return {"ok": False, "text": "", "error": "manual_urls.txt belum ada"}
        return {"ok": True, "text": MANUAL_URLS_FILE.read_text(encoding="utf-8"), "error": None}

    def get_process_data(self):
        raw = _list_mp4(RAW_DIR)
        ready_names = {p.name for p in _list_mp4(READY_DIR)}
        cut_names = {p.name for p in _list_cuts()}
        processed = _processed_entries()
        done = {p.name for p in raw if _final_from_preview(processed.get(find_state_key(processed, p.stem) or ""))}
        rows = []
        for p in raw:
            rows.append({
                "name": p.name,
                "size": _file_size(p),
                "mtime": _fmt_mtime(p),
                "status": "DONE" if p.name in done else "READY" if p.name in ready_names else "CUT" if p.name in cut_names else "PENDING",
            })
        c = _counts()
        return {
            "rows": rows,
            "counts": c,
            "cut_mode": _load_config_value("cut_mode", "none", ("none", "silence", "interesting")),
            "interesting_method": _load_config_value("interesting_method", "analysis", ("analysis", "audio")),
            "job": self._snapshot_job(),
        }

    def open_preview_window(self, target_name=None):
        import webview

        selected = (target_name or "").strip() if isinstance(target_name, str) else ""
        name = selected or next((c["id"] for c in _preview_clips()), None)
        self._preview_target = name
        preview_html = (GUI_DIR / "preview.html").resolve()
        if not preview_html.exists():
            return {"ok": False, "error": f"Preview window tidak ditemukan: {preview_html}"}
        api = self
        window = webview.create_window(
            title="Roman - Preview",
            url=preview_html.as_uri(),
            js_api=api,
            width=820,
            height=960,
            min_size=(640, 680),
            background_color="#101114",
            text_select=True,
            on_top=False,
        )
        try:
            window.evaluate_js(f"window.__romanPreviewTarget = {json.dumps(name)};")
        except Exception:
            pass
        if len(webview.windows) > 1:
            return {"ok": True, "target": name, "reused": True}
        main_win = webview.windows[0] if webview.windows else None
        if main_win is None:
            return {"ok": False, "error": "Main window belum siap."}
        main_win._roman_initial_target = name
        try:
            main_win.evaluate_js(
                "window.__romanOpenPreview = window.__romanOpenPreview || function(){};"
                f"window.__romanOpenPreview({json.dumps(name)});"
            )
            return {"ok": True, "target": name}
        except Exception:
            self._queued_preview_target = name
            return {"ok": True, "target": name, "queued": True}

    def get_preview_data(self, target_name=None):
        clips = _preview_clips()
        if not clips:
            return {"ok": True, "clips": [], "target": None, "job": self._snapshot_job()}
        wanted = str(target_name or "").strip() or getattr(self, "_preview_target", None)
        clip = next((c for c in clips if c["id"] == wanted), clips[0])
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
            "hook": look.clean_hook(
                data.get("hook") if data else None,
                _load_int_config_value("hook_safe_zone_top", look.HOOK_TOP, look.HOOK_TOP_MIN, look.HOOK_TOP_MAX),
                _load_config_value("hook_seconds", "0"),
            ),
            "hook_top_min": look.HOOK_TOP_MIN,
            "hook_top_max": look.HOOK_TOP_MAX,
            "hook_fade": look.HOOK_FADE,
            "margin_v": look.clamp_margin(_load_int_config_value("subtitle_margin_v", look.CAPTION_MARGIN_V)),
            "margin_min": look.MARGIN_MIN,
            "margin_max": look.MARGIN_MAX,
            "font_size": _load_int_config_value("subtitle_font_size", look.DEFAULT_FONT_SIZE, 8, 200),
            "background": look.resolve_background(_load_config_value("background", ""), _load_config_value("layout", "")),
            "width": width,
            "height": height,
            "job": self._snapshot_job(),
        }

    def save_captions(self, target_name, version, edits):
        folder, _, name = str(target_name or "").partition("/")
        if folder != "cut" or Path(name).name != name:
            return {"ok": False, "error": "This video has no editable subtitles."}
        try:
            data = look.save_captions(CUT_DIR, Path(name).stem, version, edits)
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True, "captions": look.all_captions(data), "edited": "captions" in data}

    def save_hook(self, target_name, version, hook):
        folder, _, name = str(target_name or "").partition("/")
        if folder != "cut" or Path(name).name != name:
            return {"ok": False, "error": "This video cannot be edited."}
        try:
            data = look.save_hook(CUT_DIR, Path(name).stem, version, hook)
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True, "hook": data["hook"]}

    def draw_hook(self, text):
        """Return the hook exactly as the renderer draws it."""
        try:
            width, _ = look.target_dimensions(_load_config_value("video_orientation", "vertical", ("vertical", "horizontal")))
            image = look.draw_hook(look.clean_hook({"text": text})["text"], width, _load_int_config_value("hook_font_size", look.HOOK_FONT_SIZE, 8, 200))
            if image is None:
                return {"ok": True, "image": None}
            buffer = io.BytesIO()
            image.save(buffer, format="PNG")
            return {
                "ok": True,
                "image": "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii"),
                "pad": look.HOOK_OUTLINE,
            }
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def apply_preview(self, target_name, margin_v=look.CAPTION_MARGIN_V, background="blur"):
        folder, _, name = str(target_name or "").partition("/")
        clip_id = Path(name).stem
        data = look.read_cut(CUT_DIR, clip_id) if folder == "cut" and Path(name).name == name else None
        if data is None:
            return {"ok": False, "error": "No editable cut for this video. Run Process on it first."}
        with self._lock:
            if self.busy:
                return {"ok": False, "error": "Masih ada proses yang berjalan."}
            self.busy = True
            self.job_name = f"Apply {name}"
            self.job_lines = []
            self.job_exit_code = None
        code = 1
        try:
            margin = look.clamp_margin(margin_v)
            background = look.resolve_background(background)
            font_size = _load_int_config_value("subtitle_font_size", look.DEFAULT_FONT_SIZE, 8, 200)
            orientation = _load_config_value("video_orientation", "vertical", ("vertical", "horizontal"))
            video_path, _data_path = look.cut_paths(CUT_DIR, clip_id)
            hook = look.clean_hook(data.get("hook"))
            entry = _processed_entries()
            entry = entry.get(find_state_key(entry, clip_id) or "")
            output = _final_from_preview(entry) or FINAL_DIR / f"{clip_id}.mp4"
            number = 2
            while output.exists() and output != _final_from_preview(entry):
                output = FINAL_DIR / f"{clip_id}_{number}.mp4"
                number += 1
            ok, error = look.render_look(
                video_path, look.shown_captions(data), output,
                background=background, margin_v=margin, font_size=font_size, orientation=orientation,
                encoder=_load_config_value("ffmpeg_encoder", "libx264", tuple(look.ENCODER_FLAGS)),
                hook=hook, hook_font_size=_load_int_config_value("hook_font_size", look.HOOK_FONT_SIZE, 8, 200),
            )
            if not ok:
                return {"ok": False, "error": error}
            posting.update_record(clip_id, lambda record: record.update(hook=hook["text"]))
            if hook["text"]:
                _save_config_value("hook_safe_zone_top", hook["top"])
                _save_config_value("hook_seconds", hook["seconds"])
            _save_config_value("subtitle_margin_v", margin)
            _save_config_value("background", background)
            state = load_state()
            processed = state.setdefault("processed", {})
            entry = processed.setdefault(find_state_key(processed, clip_id) or clip_id, {})
            now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            entry.update({
                "final_file": str(output.relative_to(BASE_DIR)).replace("\\", "/"),
                "processed_at": now,
                "preview_applied_at": now,
                "subtitle_margin_v": margin,
                "background": background,
                "orientation": orientation,
            })
            save_state(state)
            code = 0
            return {"ok": True, "output": f"final/{output.name}", "margin_v": margin, "background": background}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        finally:
            with self._lock:
                self.busy = False
                self.job_exit_code = code
            self.log_q.put(("done", {"name": f"Apply {name}", "exit_code": code}))

    def get_post_data(self):
        return {"clips": _post_clips(), "platforms": list(posting.PLATFORMS), "title_limit": posting.TITLE_LIMIT, "job": self._snapshot_job()}

    def _post_change(self, clip_id, change):
        try:
            if clip_id not in {clip["clip_id"] for clip in _post_clips()}:
                raise ValueError("This video is no longer in videos/final/.")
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
        return self._post_change(clip_id, lambda: posting.add_post(clip_id, platform, url, Path(str(file or "")).name))

    def remove_post(self, clip_id, at, platform):
        return self._post_change(clip_id, lambda: posting.remove_post(clip_id, at, platform))

    def show_final(self, name):
        path = next((p for p in _list_mp4(FINAL_DIR) if p.name == name), None)
        if path is None:
            return {"ok": False, "error": f"Not found: {name}"}
        try:
            subprocess.Popen(f'explorer /select,"{path.resolve()}"')
            return {"ok": True}
        except OSError as exc:
            return {"ok": False, "error": str(exc)}

    def copy_text(self, text):
        try:
            _copy_to_clipboard(str(text or ""))
            return {"ok": True}
        except OSError as exc:
            return {"ok": False, "error": f"Could not copy the text: {exc}"}

    def get_logs(self):
        return {
            "pipeline_log": _read_last_lines(PIPELINE_LOG, 400),
            "app_log": _read_last_lines(APP_LOG_FILE, 200),
            "log_path": str(PIPELINE_LOG),
            "job": self._snapshot_job(),
        }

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
                return {"ok": False, "error": "Path tidak diizinkan."}
            resolved = raw.resolve()
            allowed_roots = [BASE_DIR.resolve(), WHISPER_CACHE.resolve()]
            if not any(str(resolved).lower().startswith(str(root).lower()) for root in allowed_roots):
                return {"ok": False, "error": "Path di luar workspace tidak diizinkan."}
            target = resolved
        target = Path(target)
        if not target.exists():
            if target.suffix:
                return {"ok": False, "error": f"Tidak ditemukan: {target}"}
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

    def _start_job(self, args, name):
        with self._lock:
            if self.busy:
                return {"ok": False, "error": "Masih ada proses yang berjalan."}
            if not PY.exists():
                return {"ok": False, "error": f"Python venv tidak ditemukan: {PY}"}
            self.busy = True
            self.job_name = name
            self.job_lines = []
            self.job_exit_code = None

        cmd = [str(PY), "-u"] + [str(a) for a in args]
        self._push_line(f">>> {name}")
        self._push_line(" ".join(cmd))

        def worker():
            code = 1
            try:
                proc = subprocess.Popen(
                    cmd,
                    cwd=str(BASE_DIR),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    creationflags=CREATE_NO_WINDOW,
                )
                with self._lock:
                    self.proc = proc
                assert proc.stdout is not None
                for line in proc.stdout:
                    self._push_line(line.rstrip())
                code = proc.wait()
            except Exception as e:
                self._push_line(f"[GUI ERROR] {e}")
                self._push_line(traceback.format_exc())
                code = 1
            finally:
                with self._lock:
                    self.proc = None
                    self.busy = False
                    self.job_exit_code = code
                self.log_q.put(("done", {"name": name, "exit_code": code}))

        threading.Thread(target=worker, daemon=True).start()
        return {"ok": True, "name": name}

    def run_fetch(self):
        return self._start_job([str(SCRIPTS_DIR / "fetch.py")], "Fetch")

    def run_fetch_links(self, links_text):
        links = []
        for line in (links_text or "").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                links.append(line)
        seen = set()
        uniq = []
        for l in links:
            if l not in seen:
                seen.add(l)
                uniq.append(l)
        if not uniq:
            return {"ok": False, "error": "Tempel minimal 1 link VOD/clip."}
        tmp = Path(tempfile.gettempdir()) / "roman_gui_urls.txt"
        tmp.write_text("\n".join(uniq) + "\n", encoding="utf-8")
        code = (
            "import sys, pathlib, datetime\n"
            "urls_path = pathlib.Path(sys.argv[1])\n"
            f"sys.path.insert(0, r'{str(SCRIPTS_DIR)}')\n"
            "import fetch\n"
            "urls = [l.strip() for l in urls_path.read_text(encoding='utf-8').splitlines() if l.strip() and not l.strip().startswith('#')]\n"
            "ok = 0\n"
            "for url in urls:\n"
            "    print(f'[GUI] Fetching: {url}')\n"
            "    try:\n"
            "        state = fetch.load_state()\n"
            "        processed = state.setdefault('processed', {})\n"
            "        if fetch.is_twitch_vod(url) or fetch.is_youtube_video(url):\n"
            "            m = fetch.VOD_URL_RE.search(url)\n"
            "            vod_id = m.group(1) if m else f\"vod_{abs(hash(url)) % 10**8}\"\n"
            "            clip_id = f\"vod_{vod_id}\"\n"
            "            path, err = fetch.download_clip(clip_id, url, sections=None)\n"
            "            source = 'vod_segment'\n"
            "        else:\n"
            "            parsed = fetch.parse_clip_url(url)\n"
            "            if not parsed:\n"
            "                print(f'[GUI] SKIP invalid clip URL: {url}')\n"
            "                continue\n"
            "            clip_id, canon = parsed\n"
            "            path, err = fetch.download_clip(clip_id, canon)\n"
            "            url = canon\n"
            "            source = 'manual'\n"
            "        if path is None:\n"
            "            print(f'[GUI] ERROR: {err}')\n"
            "            continue\n"
            "        key = fetch.find_state_key(processed, clip_id) or clip_id\n"
            "        processed[key] = {'url': url, 'file': str(path.relative_to(fetch.BASE_DIR)).replace('\\\\','/'), 'source': source, 'downloaded_at': fetch.utc_now_iso()}\n"
            "        state['last_fetch_at'] = fetch.utc_now_iso()\n"
            "        fetch.save_state(state)\n"
            "        print(f'[GUI] Saved: {path.name}')\n"
            "        ok += 1\n"
            "    except Exception as e:\n"
            "        print(f'[GUI] ERROR: {e}')\n"
            "print(f'[GUI] Done. downloaded={ok}/{len(urls)}')\n"
            "sys.exit(0 if ok > 0 else 1)\n"
        )
        return self._start_job(["-c", code, str(tmp)], "Fetch Links")

    def run_find_moments(self, url):
        url = (url or "").strip()
        if not url:
            return {"ok": False, "error": "URL kosong."}
        return self._start_job([str(SCRIPTS_DIR / "find_moments.py"), url], f"Find Moments")

    def run_process(self, target_name=None):
        target = (target_name or "").strip()
        if not target or target == "all":
            return self._start_job([str(SCRIPTS_DIR / "process.py"), "--cut-only"], "Process Pending")
        candidate = RAW_DIR / target
        if not candidate.exists():
            return {"ok": False, "error": f"File raw tidak ditemukan: {target}"}
        return self._start_job([str(SCRIPTS_DIR / "process.py"), "--cut-only", "--file", str(candidate)], f"Process {target}")


def main():
    try:
        import webview
    except Exception as e:
        print("pywebview belum terpasang. Jalankan: .venv\\Scripts\\python.exe -m pip install pywebview")
        print(e)
        raise SystemExit(1)

    api = Api()
    index = GUI_DIR / "index.html"
    if not index.exists():
        print(f"GUI file tidak ditemukan: {index}")
        raise SystemExit(1)

    main_window = webview.create_window(
        title="Roman - Clip Pipeline",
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

    def _on_started():
        _apply_winforms_icon()
        queued = getattr(api, "_queued_preview_target", None) or getattr(main_window, "_roman_initial_target", None)
        if queued:
            api._queued_preview_target = None
            try:
                main_window.evaluate_js(
                    "window.__romanBootPreview = " + json.dumps(queued) + ";"
                )
            except Exception:
                pass

    threading.Thread(target=lambda: (time.sleep(1.5), _apply_winforms_icon()), daemon=True).start()
    webview.start(func=_on_started, debug=False, icon=icon)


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


def _apply_winforms_icon():
    if os.name != "nt" or not ICON_ICO.exists():
        return
    try:
        import ctypes
        from ctypes import wintypes
        import clr
        clr.AddReference("System.Drawing")
        from System.Drawing import Icon as DotNetIcon
        u = ctypes.windll.user32
        u.SendMessageW.restype = ctypes.c_void_p
        u.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
        u.GetWindowTextLengthW.restype = ctypes.c_int
        u.GetWindowTextW.restype = ctypes.c_int
        EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        target_pid = os.getpid()
        icon = DotNetIcon(str(ICON_ICO))
        ptr = ctypes.c_void_p(icon.Handle.ToInt64())
        def cb(hwnd, lparam):
            if not u.IsWindowVisible(hwnd):
                return True
            n = u.GetWindowTextLengthW(hwnd)
            if n <= 0:
                return True
            buf = ctypes.create_unicode_buffer(n + 1)
            u.GetWindowTextW(hwnd, buf, n + 1)
            pid = wintypes.DWORD()
            u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == target_pid and "Roman" in buf.value:
                u.SendMessageW(ctypes.c_void_p(hwnd), 0x0080, ctypes.c_void_p(1), ptr)
                u.SendMessageW(ctypes.c_void_p(hwnd), 0x0080, ctypes.c_void_p(0), ptr)
            return True
        u.EnumWindows(EnumWindowsProc(cb), 0)
    except Exception:
        pass


if __name__ == "__main__":
    main()
