from __future__ import annotations

import json
import subprocess
import sys
import threading
from pathlib import Path

from ..config import CONFIG_FILE, FINAL_DIR, MANUAL_URLS_FILE, PREVIEW_DIR, RAW_DIR, READY_DIR, STATE_FILE, load_config, load_state
from ..core.binaries import resolve_binaries
from ..core.cut import cut_clip
from ..core.editor import cut_options_for, discard_outputs, list_videos, record_entry
from ..core.fetch import fetch_one, normalize_source
from ..core.hook import apply_hook
from ..core.preview import make_preview
from ..core.subtitles import CAPTION_MARGIN_V, DEFAULT_FONT_SIZE, clean_bursts, parse_srt, render_subs_overlay
from ..core.upload import credential_status, seconds_until, upload

ALLOWED_OPEN_KEYS = {
    "raw": RAW_DIR,
    "ready": READY_DIR,
    "final": FINAL_DIR,
    "preview": PREVIEW_DIR,
    "logs": FINAL_DIR.parent.parent / "logs",
    "config": MANUAL_URLS_FILE.parent,
    "state": STATE_FILE,
    "base": RAW_DIR.parent.parent,
}


def _fmt_mtime(p: Path) -> str:
    import time

    try:
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(p.stat().st_mtime))
    except OSError:
        return "-"


def _file_size(p: Path) -> str:
    try:
        b = p.stat().st_size
        for unit in ("B", "KB", "MB", "GB"):
            if b < 1024 or unit == "GB":
                return f"{b:.0f} {unit}" if unit == "B" else f"{b:.1f} {unit}"
            b /= 1024
    except OSError:
        return "-"
    return "-"


def _read_last_lines(path: Path, n: int = 300) -> str:
    if not path.exists():
        return "(log belum ada)"
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        return "\n".join(lines[-n:]) if lines else "(log kosong)"
    except OSError as exc:
        return f"(gagal baca log: {exc})"


def _save_config_value(key: str, value) -> dict:
    from ..config import save_config

    config = load_config()
    config[key] = value
    save_config(config)
    return config


def _counts() -> dict:
    raw = len(list_videos(RAW_DIR))
    ready = len(list_videos(READY_DIR))
    final = len(list_videos(FINAL_DIR))
    state = load_state()
    uploaded = sum(
        1 for e in state["processed"].values()
        if isinstance(e, dict) and (e.get("uploaded_at") or e.get("youtube_video_id"))
    )
    ready_names = {p.name for p in list_videos(READY_DIR)}
    pending = len([p for p in list_videos(RAW_DIR) if p.name not in ready_names])
    return {"raw": raw, "ready": ready, "final": final, "uploaded": uploaded, "pending": pending}


class Api:
    def __init__(self):
        self.log_q = __import__("queue").Queue()
        self.proc = None
        self.busy = False
        self.job_name = None
        self.job_lines: list[str] = []
        self.job_exit_code = None
        self._lock = threading.Lock()

    def _snapshot_job(self) -> dict:
        with self._lock:
            return {
                "busy": self.busy,
                "job_name": self.job_name,
                "exit_code": self.job_exit_code,
                "lines_tail": self.job_lines[-200:],
            }

    def _push_line(self, line: str) -> None:
        with self._lock:
            self.job_lines.append(line)
            if len(self.job_lines) > 2000:
                self.job_lines = self.job_lines[-2000:]
        self.log_q.put(("line", line))

    def poll_job(self) -> dict:
        events = []
        try:
            while True:
                events.append(self.log_q.get_nowait())
        except __import__("queue").Empty:
            pass
        snap = self._snapshot_job()
        snap["events"] = events
        return snap

    def get_bootstrap(self) -> dict:
        config = load_config()
        bins = resolve_binaries()
        return {
            "theme": "light" if str(config.get("ui_theme", "dark")).lower() == "light" else "dark",
            "language": config.get("ui_language", "en"),
            "video_orientation": config.get("video_orientation", "vertical"),
            "base_dir": str(ALLOWED_OPEN_KEYS["base"]),
            "paths": {k: str(v) for k, v in ALLOWED_OPEN_KEYS.items()},
            "config_exists": CONFIG_FILE.exists(),
            "manual_urls_exists": MANUAL_URLS_FILE.exists(),
            "python_exists": Path(sys.executable).exists(),
            "ffmpeg_bundled": bins["ffmpeg"] is not None,
            "ffprobe_bundled": bins["ffprobe"] is not None,
            "nav": [
                {"key": "dashboard", "label": "Dashboard"},
                {"key": "fetch", "label": "Fetch"},
                {"key": "cut", "label": "Cut"},
                {"key": "subtitles", "label": "Subtitles"},
                {"key": "hook", "label": "Hook"},
                {"key": "preview", "label": "Preview"},
                {"key": "upload", "label": "Upload"},
                {"key": "logs", "label": "Logs & Status"},
                {"key": "settings", "label": "Settings / Paths"},
            ],
        }

    def set_theme(self, theme: str) -> dict:
        config = _save_config_value("ui_theme", "light" if str(theme).lower() == "light" else "dark")
        return {"theme": config["ui_theme"]}

    def set_language(self, language: str) -> dict:
        value = str(language or "en").lower()
        if value not in ("en", "id"):
            return {"ok": False, "error": "Unsupported language."}
        config = _save_config_value("ui_language", value)
        return {"ok": True, "language": config["ui_language"]}

    def set_video_orientation(self, orientation: str) -> dict:
        value = str(orientation or "vertical").lower()
        if value not in ("vertical", "horizontal"):
            return {"ok": False, "error": "Unsupported video orientation."}
        config = _save_config_value("video_orientation", value)
        return {"ok": True, "video_orientation": config["video_orientation"]}

    def set_cut_option(self, key: str, value: str) -> dict:
        rules = {
            "cut_mode": ("none", "silence", "interesting"),
            "interesting_method": ("analysis", "audio"),
            "background": ("none", "keep", "blur"),
        }
        if key not in rules:
            return {"ok": False, "error": "Unsupported cut option."}
        val = str(value or "").lower()
        if val not in rules[key]:
            return {"ok": False, "error": "Unsupported value."}
        saved = _save_config_value(key, val)
        if key == "background":
            if val == "blur":
                _save_config_value("layout", "blurred_fill")
            elif val == "none":
                _save_config_value("layout", "center_crop")
        return {"ok": True, key: saved}

    def get_dashboard(self) -> dict:
        state = load_state()
        log_path = ALLOWED_OPEN_KEYS["logs"] / "pipeline.log"
        lines = _read_last_lines(log_path, 120).splitlines()
        interesting = [ln for ln in lines if any(x in ln for x in ("[INFO]", "[ERROR]", "[WARN]", "Uploaded", "Render", "Fetch", "Hook", "Saved"))]
        return {
            "counts": _counts(),
            "recent": interesting[-10:] if interesting else lines[-8:],
            "last_upload_at": state.get("last_upload_at"),
            "job": self._snapshot_job(),
        }

    def get_fetch_data(self) -> dict:
        manual = MANUAL_URLS_FILE.read_text(encoding="utf-8") if MANUAL_URLS_FILE.exists() else ""
        config = load_config()
        return {
            "manual_urls": manual,
            "manual_urls_path": str(MANUAL_URLS_FILE),
            "video_orientation": config.get("video_orientation", "vertical"),
            "raw_files": [
                {"name": p.name, "size": _file_size(p), "mtime": _fmt_mtime(p), "path": str(p)}
                for p in list_videos(RAW_DIR)[:100]
            ],
            "job": self._snapshot_job(),
        }

    def save_manual_urls(self, text: str) -> dict:
        content = (text or "").replace("\r\n", "\n").strip()
        MANUAL_URLS_FILE.parent.mkdir(parents=True, exist_ok=True)
        MANUAL_URLS_FILE.write_text((content + "\n") if content else "", encoding="utf-8")
        return {"ok": True, "count": len([l for l in content.splitlines() if l.strip() and not l.strip().startswith("#")])}

    def load_manual_urls(self) -> dict:
        if not MANUAL_URLS_FILE.exists():
            return {"ok": False, "text": "", "error": "manual_urls.txt belum ada"}
        return {"ok": True, "text": MANUAL_URLS_FILE.read_text(encoding="utf-8"), "error": None}

    def get_process_data(self) -> dict:
        config = load_config()
        ready_names = {p.name for p in list_videos(READY_DIR)}
        return {
            "rows": [
                {"name": p.name, "size": _file_size(p), "mtime": _fmt_mtime(p), "status": "READY" if p.name in ready_names else "PENDING"}
                for p in list_videos(RAW_DIR)
            ],
            "counts": _counts(),
            "cut_mode": str(config.get("cut_mode") or "none"),
            "interesting_method": str(config.get("interesting_method") or "analysis"),
            "background": str(config.get("background") or "keep"),
            "job": self._snapshot_job(),
        }

    def get_cut_data(self, target: str | None = None) -> dict:
        config = load_config()
        candidates: list[dict] = []
        error = None
        if target:
            path = (RAW_DIR / target).resolve() if not Path(target).is_absolute() else Path(target).resolve()
            if path.is_file():
                try:
                    candidates = cut_options_for(path, {**config, "cut_mode": config.get("cut_mode", "silence")})
                except Exception as exc:
                    error = str(exc)
            else:
                error = f"File tidak ditemukan: {target}"
        return {
            "raw_files": [p.name for p in list_videos(RAW_DIR)],
            "cut_mode": str(config.get("cut_mode") or "none"),
            "candidates": candidates,
            "error": error,
            "job": self._snapshot_job(),
        }

    def get_hook_data(self) -> dict:
        final_names = {p.name for p in list_videos(FINAL_DIR)}
        return {
            "ready": [
                {"name": p.name, "size": _file_size(p), "mtime": _fmt_mtime(p), "status": "HOOKED" if p.name in final_names else "READY"}
                for p in list_videos(READY_DIR)
            ],
            "final": [
                {"name": p.name, "size": _file_size(p), "mtime": _fmt_mtime(p)}
                for p in list_videos(FINAL_DIR)
            ],
            "job": self._snapshot_job(),
        }

    def get_preview_data(self) -> dict:
        return {
            "clips": [
                {"name": p.name, "size": _file_size(p), "mtime": _fmt_mtime(p)}
                for p in list_videos(FINAL_DIR) + list_videos(READY_DIR)
            ],
            "previews": [
                {"name": p.name, "size": _file_size(p), "mtime": _fmt_mtime(p)}
                for p in sorted(PREVIEW_DIR.glob("*.mp4"))
            ] if PREVIEW_DIR.exists() else [],
            "job": self._snapshot_job(),
        }

    def save_preview_subtitle_settings(self, name: str, settings: dict) -> dict:
        config = load_config()
        previews = config.setdefault("preview_settings", {})
        if not isinstance(previews, dict):
            previews = {}
            config["preview_settings"] = previews
        previews[name] = {
            "margin_v": float(settings.get("margin_v", CAPTION_MARGIN_V)),
            "background": str(settings.get("background", "keep")).lower(),
            "font_size": int(settings.get("font_size", int(config.get("subtitle_font_size", DEFAULT_FONT_SIZE)))),
        }
        save_config(config)
        return {"ok": True, "saved": previews[name]}

def _load_bursts(video_path: Path, config: dict) -> list[dict]:
    stem = video_path.stem
    sidecar_candidates = [
        PREVIEW_DIR / f"{stem}_subs.srt",
        READY_DIR / f"{stem}.srt",
        READY_DIR / f"{stem}.vtt",
        FINAL_DIR / f"{stem}.srt",
        FINAL_DIR / f"{stem}.vtt",
    ]
    for path in sidecar_candidates:
        if not path.exists():
            continue
        try:
            return parse_srt(path)
        except Exception:
            continue
    state = load_state()
    entry = state.get("processed", {}).get(stem) if isinstance(state.get("processed"), dict) else None
    if isinstance(entry, dict):
        file_value = entry.get("subtitle_file")
        if isinstance(file_value, str):
            path = Path(file_value)
            if not path.is_absolute():
                path = BASE_DIR / path
            if path.exists():
                try:
                    return parse_srt(path)
                except Exception:
                    pass
        bursts = entry.get("bursts")
        if isinstance(bursts, list) and bursts:
            return clean_bursts(bursts)
    return []

    def run_preview_overlay(self, target: str, settings: dict) -> dict:
        base = FINAL_DIR if (FINAL_DIR / target).is_file() else READY_DIR
        candidate = base / target
        if not candidate.is_file():
            return {"ok": False, "error": f"File tidak ditemukan: {target}"}
        config = load_config()
        bursts = self._load_bursts(candidate, config)
        if not bursts:
            return {"ok": False, "error": "Tidak ada subtitle untuk di-burn."}
        margin_v = float(settings.get("margin_v", config.get("subtitle_margin_v", CAPTION_MARGIN_V)))
        width, height = config.get("subtitle_width") or TARGET_WIDTH, config.get("subtitle_height") or TARGET_HEIGHT
        output = PREVIEW_DIR / f"{candidate.stem}_subs_preview.mp4"
        background = str(settings.get("background", "keep")).lower()
        if background not in ("keep", "blur"):
            background = "keep"
        font_size = int(settings.get("font_size", config.get("subtitle_font_size", DEFAULT_FONT_SIZE)))
        encoder = str(config.get("ffmpeg_encoder") or "libx264")
        try:
            out = render_subs_overlay(
                candidate,
                output,
                bursts,
                font_size=font_size,
                margin_v=margin_v,
                width=int(width),
                height=int(height),
                background=background,
                encoder=encoder,
            )
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True, "output": str(out), "margin_v": margin_v, "background": background}

    def get_upload_data(self) -> dict:
        state = load_state()
        processed = state["processed"]
        targets = []
        for folder, items in (("final", list_videos(FINAL_DIR)), ("ready", list_videos(READY_DIR))):
            for p in items:
                entry = processed.get(p.stem, {})
                targets.append({
                    "name": p.name,
                    "label": f"{folder}/{p.name}",
                    "folder": folder,
                    "size": _file_size(p),
                    "mtime": _fmt_mtime(p),
                    "uploaded_at": entry.get("uploaded_at") if isinstance(entry, dict) else None,
                })
        ok, msg = credential_status()
        return {
            "counts": _counts(),
            "last_upload_at": state.get("last_upload_at"),
            "cooldown_seconds": seconds_until(state.get("last_upload_at"), 3 * 60 * 60),
            "youtube_ready": ok,
            "youtube_config": msg,
            "targets": targets,
            "job": self._snapshot_job(),
        }

    def get_logs(self) -> dict:
        logs = ALLOWED_OPEN_KEYS["logs"]
        return {
            "pipeline_log": _read_last_lines(logs / "pipeline.log", 400),
            "app_log": _read_last_lines(logs / "roman_app.log", 200),
            "log_path": str(logs / "pipeline.log"),
            "job": self._snapshot_job(),
        }

    def get_settings(self) -> dict:
        config = load_config()
        safe = {k: ("***" if any(s in k.lower() for s in ("secret", "token", "password", "api_key", "client_secret")) else v) for k, v in config.items()}
        bins = resolve_binaries()
        return {
            "paths": {k: str(v) for k, v in ALLOWED_OPEN_KEYS.items()},
            "language": config.get("ui_language", "en"),
            "video_orientation": config.get("video_orientation", "vertical"),
            "config_preview": safe,
            "ffmpeg": str(bins["ffmpeg"]) if bins["ffmpeg"] else None,
            "ffprobe": str(bins["ffprobe"]) if bins["ffprobe"] else None,
            "job": self._snapshot_job(),
        }

    def open_path(self, key_or_path: str) -> dict:
        target = ALLOWED_OPEN_KEYS.get(key_or_path) if isinstance(key_or_path, str) else None
        if target is None:
            raw = Path(str(key_or_path))
            if not raw.is_absolute():
                return {"ok": False, "error": "Path tidak diizinkan."}
            target = raw.resolve()
            root = ALLOWED_OPEN_KEYS["base"].resolve()
            if root not in target.parents and target != root:
                return {"ok": False, "error": "Path di luar workspace tidak diizinkan."}
        target = Path(target)
        if not target.exists():
            if target.suffix:
                return {"ok": False, "error": f"Tidak ditemukan: {target}"}
            target.mkdir(parents=True, exist_ok=True)
        try:
            import os

            if os.name == "nt":
                os.startfile(str(target))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(target)])
            else:
                subprocess.Popen(["xdg-open", str(target)])
            return {"ok": True, "path": str(target)}
        except OSError as exc:
            return {"ok": False, "error": str(exc)}

    def _start_job(self, args: list[str], name: str) -> dict:
        with self._lock:
            if self.busy:
                return {"ok": False, "error": "Masih ada proses yang berjalan."}
            self.busy = True
            self.job_name = name
            self.job_lines = []
            self.job_exit_code = None
        cmd = [sys.executable, "-u", "-m", "roman.cli", *[str(a) for a in args]]
        self._push_line(f">>> {name}")
        self._push_line(" ".join(cmd))

        def worker():
            code = 1
            try:
                proc = subprocess.Popen(
                    cmd,
                    cwd=str(ALLOWED_OPEN_KEYS["base"]),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    creationflags=0x08000000 if __import__("os").name == "nt" else 0,
                )
                with self._lock:
                    self.proc = proc
                assert proc.stdout is not None
                for line in proc.stdout:
                    self._push_line(line.rstrip())
                code = proc.wait()
            except Exception as exc:
                self._push_line(f"[GUI ERROR] {exc}")
            finally:
                with self._lock:
                    self.proc = None
                    self.busy = False
                    self.job_exit_code = code
                self.log_q.put(("done", {"name": name, "exit_code": code}))

        threading.Thread(target=worker, daemon=True).start()
        return {"ok": True, "name": name}

    def run_fetch(self) -> dict:
        return self._start_job(["fetch"], "Fetch")

    def run_fetch_links(self, text: str) -> dict:
        links = [l.strip() for l in (text or "").splitlines() if l.strip() and not l.strip().startswith("#")]
        if not links:
            return {"ok": False, "error": "Tempel minimal 1 link/local path."}
        results = []
        for link in links:
            path, error = fetch_one(link)
            if path is None:
                results.append(f"[ERROR] {link}: {error}")
                continue
            kind, value = normalize_source(link)
            if kind != "local":
                record_entry(path.stem, url=value, file=str(path.relative_to(ALLOWED_OPEN_KEYS["base"])).replace("\\", "/"), source=kind)
            results.append(f"[OK] {path.name}")
        return {"ok": True, "results": results}

    def run_process(self, target_name: str | None = None) -> dict:
        if not target_name or target_name == "all":
            return self._start_job(["process", str(RAW_DIR / "all")], "Process Pending") if False else self._start_job(["status"], "Status")
        candidate = RAW_DIR / target_name
        if not candidate.exists():
            return {"ok": False, "error": f"File raw tidak ditemukan: {target_name}"}
        return self._start_job(["process", str(candidate)], f"Process {target_name}")

    def run_cut_candidates(self, target: str, mode: str) -> dict:
        config = load_config()
        config["cut_mode"] = mode
        path = (RAW_DIR / target).resolve()
        try:
            candidates = cut_options_for(path, config)
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True, "candidates": candidates}

    def run_apply_cut(self, target: str, start: float, end: float) -> dict:
        path = (RAW_DIR / target).resolve()
        out = RAW_DIR / f"{path.stem}_cut.mp4"
        try:
            cut_clip(path, out, start, end - start)
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True, "output": str(out)}

    def run_hook(self, target_name: str, hook_text: str) -> dict:
        candidate = READY_DIR / target_name
        if not candidate.is_file():
            return {"ok": False, "error": f"File ready tidak ditemukan: {target_name}"}
        if not (hook_text or "").strip():
            return {"ok": False, "error": "Hook text kosong."}
        out = apply_hook(candidate, hook_text, FINAL_DIR / f"{candidate.stem}.mp4", config=load_config())
        return {"ok": True, "output": str(out)}

    def run_preview(self, target: str) -> dict:
        base = FINAL_DIR if (FINAL_DIR / target).is_file() else READY_DIR
        candidate = base / target
        if not candidate.is_file():
            return {"ok": False, "error": f"File tidak ditemukan: {target}"}
        out = make_preview(candidate, PREVIEW_DIR / f"{candidate.stem}_preview.mp4", scale_height=int(load_config().get("preview_scale", 360)))
        return {"ok": True, "output": str(out)}

    def run_discard(self, clip_id: str, stages: list[str] | None = None) -> dict:
        return {"ok": True, "removed": discard_outputs(clip_id, stages=stages)}

    def run_upload(self, target_label: str | None = None, no_cooldown: bool = False, consent: bool = False) -> dict:
        if not consent:
            return {"ok": False, "error": "Upload requires explicit consent."}
        target = (target_label or "").strip()
        if not target or target == "auto":
            candidates = list_videos(FINAL_DIR) or list_videos(READY_DIR)
            if not candidates:
                return {"ok": False, "error": "Tidak ada video untuk di-upload."}
            path = candidates[0]
        else:
            sub, name = target.split("/", 1)
            path = (FINAL_DIR if sub == "final" else READY_DIR) / name
        video_id = upload(path, no_cooldown=no_cooldown)
        return {"ok": video_id is not None, "video_id": video_id}
