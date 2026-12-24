#!/usr/bin/env python3
"""Roman desktop GUI (pywebview + local HTML/JS/Tailwind frontend)."""

import base64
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

SCRIPTS_DIR = BASE_DIR / "scripts"
CONFIG_FILE = BASE_DIR / "config" / "config.json"
MANUAL_URLS_FILE = BASE_DIR / "config" / "manual_urls.txt"
PY = BASE_DIR / ".venv" / "Scripts" / "python.exe"
PIPELINE_LOG = BASE_DIR / "logs" / "pipeline.log"
APP_LOG_FILE = BASE_DIR / "logs" / "roman_app.log"
FINAL_DIR = VIDEOS_DIR / "final"
CUT_DIR = VIDEOS_DIR / "cut"
WHISPER_CACHE = Path(r"D:\data\whisper")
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


def _counts():
    raw = len(list(RAW_DIR.glob("*.mp4"))) if RAW_DIR.exists() else 0
    ready = len(list(READY_DIR.glob("*.mp4"))) if READY_DIR.exists() else 0
    final = len(list(FINAL_DIR.glob("*.mp4"))) if FINAL_DIR.exists() else 0
    uploaded = 0
    state_err = None
    try:
        state = load_state()
        processed = state.get("processed", {}) if isinstance(state, dict) else {}
        if isinstance(processed, dict):
            for c in processed.values():
                if isinstance(c, dict) and c.get("uploaded_at"):
                    uploaded += 1
    except Exception as e:
        state_err = str(e)
    pending = 0
    if RAW_DIR.exists():
        ready_names = {p.name for p in READY_DIR.glob("*.mp4")} if READY_DIR.exists() else set()
        cut_names = {p.name for p in _list_cuts()}
        pending = len([p for p in RAW_DIR.glob("*.mp4") if p.name not in ready_names and p.name not in cut_names])
    return {"raw": raw, "cut": len(_list_cuts()), "ready": ready, "final": final, "uploaded": uploaded, "pending": pending, "state_error": state_err}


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
                {"key": "hook", "label": "Hook"},
                {"key": "upload", "label": "Upload"},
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
        recent = []
        log_lines = _read_last_lines(PIPELINE_LOG, 120).splitlines()
        interesting = [ln for ln in log_lines if any(x in ln for x in ("[INFO]", "[ERROR]", "[WARN]", "Uploaded", "Render", "Fetch", "Hook", "Saved", "clip"))]
        for ln in (interesting[-10:] if interesting else log_lines[-8:]):
            recent.append(ln)
        state = _read_json_file(STATE_FILE)
        last_upload = None
        if isinstance(state.get("data"), dict):
            last_upload = state["data"].get("last_upload_at")
        return {
            "counts": c,
            "recent": recent,
            "last_upload_at": last_upload,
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
        rows = []
        for p in raw:
            rows.append({
                "name": p.name,
                "size": _file_size(p),
                "mtime": _fmt_mtime(p),
                "status": "READY" if p.name in ready_names else "CUT" if p.name in cut_names else "PENDING",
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
            "bursts": look.readable_bursts(data["bursts"], data.get("duration")) if data else [],
            "margin_v": look.clamp_margin(_load_int_config_value("subtitle_margin_v", look.CAPTION_MARGIN_V)),
            "margin_min": look.MARGIN_MIN,
            "margin_max": look.MARGIN_MAX,
            "font_size": _load_int_config_value("subtitle_font_size", look.DEFAULT_FONT_SIZE, 8, 200),
            "background": look.resolve_background(_load_config_value("background", ""), _load_config_value("layout", "")),
            "width": width,
            "height": height,
            "job": self._snapshot_job(),
        }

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
            output = READY_DIR / f"{clip_id}.mp4"
            ok, error = look.render_look(
                video_path, look.readable_bursts(data["bursts"], data.get("duration")), output,
                background=background, margin_v=margin, font_size=font_size, orientation=orientation,
                encoder=_load_config_value("ffmpeg_encoder", "libx264", tuple(look.ENCODER_FLAGS)),
            )
            if not ok:
                return {"ok": False, "error": error}
            _save_config_value("subtitle_margin_v", margin)
            _save_config_value("background", background)
            state = load_state()
            processed = state.setdefault("processed", {})
            entry = processed.setdefault(find_state_key(processed, clip_id) or clip_id, {})
            now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            entry.update({
                "ready_file": str(output.relative_to(BASE_DIR)).replace("\\", "/"),
                "processed_at": now,
                "preview_applied_at": now,
                "subtitle_margin_v": margin,
                "background": background,
                "orientation": orientation,
            })
            save_state(state)
            code = 0
            return {"ok": True, "output": f"ready/{name}", "margin_v": margin, "background": background}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        finally:
            with self._lock:
                self.busy = False
                self.job_exit_code = code
            self.log_q.put(("done", {"name": f"Apply {name}", "exit_code": code}))

    def get_hook_data(self):
        ready = _list_mp4(READY_DIR)
        final_names = {p.name for p in _list_mp4(FINAL_DIR)}
        ready_rows = []
        for p in ready:
            ready_rows.append({
                "name": p.name,
                "size": _file_size(p),
                "mtime": _fmt_mtime(p),
                "status": "HOOKED" if p.name in final_names else "READY",
                "path": str(p),
            })
        final_rows = []
        for p in _list_mp4(FINAL_DIR)[:100]:
            final_rows.append({"name": p.name, "size": _file_size(p), "mtime": _fmt_mtime(p), "path": str(p)})
        return {"ready": ready_rows, "final": final_rows, "job": self._snapshot_job()}

    def get_upload_data(self):
        c = _counts()
        state = _read_json_file(STATE_FILE)
        last_upload = None
        processed = {}
        if isinstance(state.get("data"), dict):
            last_upload = state["data"].get("last_upload_at")
            processed = state["data"].get("processed", {}) if isinstance(state["data"].get("processed"), dict) else {}
        targets = []
        for p in _list_mp4(FINAL_DIR):
            entry = processed.get(p.stem, {}) if isinstance(processed, dict) else {}
            targets.append({
                "name": p.name,
                "label": f"final/{p.name}",
                "folder": "final",
                "size": _file_size(p),
                "mtime": _fmt_mtime(p),
                "uploaded_at": entry.get("uploaded_at") if isinstance(entry, dict) else None,
                "youtube_video_id": entry.get("youtube_video_id") if isinstance(entry, dict) else None,
            })
        for p in _list_mp4(READY_DIR):
            entry = processed.get(p.stem, {}) if isinstance(processed, dict) else {}
            targets.append({
                "name": p.name,
                "label": f"ready/{p.name}",
                "folder": "ready",
                "size": _file_size(p),
                "mtime": _fmt_mtime(p),
                "uploaded_at": entry.get("uploaded_at") if isinstance(entry, dict) else None,
                "youtube_video_id": entry.get("youtube_video_id") if isinstance(entry, dict) else None,
            })
        return {"counts": c, "last_upload_at": last_upload, "targets": targets, "job": self._snapshot_job()}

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

    def run_hook(self, target_name, hook_text):
        target = (target_name or "").strip()
        text = (hook_text or "").strip()
        if not target:
            return {"ok": False, "error": "Pilih video ready."}
        if not text:
            return {"ok": False, "error": "Hook text kosong."}
        candidate = READY_DIR / target
        if not candidate.exists():
            return {"ok": False, "error": f"File ready tidak ditemukan: {target}"}
        return self._start_job([str(SCRIPTS_DIR / "add_hook.py"), str(candidate), text], f"Hook {target}")

    def run_upload(self, target_label=None, no_cooldown=False):
        args = [str(SCRIPTS_DIR / "upload.py")]
        target = (target_label or "").strip()
        if target and target != "auto":
            if "/" not in target:
                return {"ok": False, "error": "Target upload tidak valid."}
            sub, name = target.split("/", 1)
            base = FINAL_DIR if sub == "final" else READY_DIR if sub == "ready" else None
            if base is None:
                return {"ok": False, "error": "Target upload tidak valid."}
            candidate = base / name
            if not candidate.exists():
                return {"ok": False, "error": f"File tidak ditemukan: {target}"}
            args += ["--file", str(candidate)]
        else:
            base = FINAL_DIR if FINAL_DIR.exists() and list(FINAL_DIR.glob("*.mp4")) else READY_DIR
            pending = sorted([p for p in base.glob("*.mp4") if p.is_file()], key=lambda x: x.stat().st_mtime, reverse=True)
            if pending:
                args += ["--file", str(pending[0])]
        if no_cooldown:
            args.append("--no-cooldown")
        return self._start_job(args, "Upload")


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
