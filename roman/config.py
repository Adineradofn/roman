from __future__ import annotations

import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
VIDEOS_DIR = BASE_DIR / "videos"
RAW_DIR = VIDEOS_DIR / "raw"
READY_DIR = VIDEOS_DIR / "ready"
FINAL_DIR = VIDEOS_DIR / "final"
PREVIEW_DIR = VIDEOS_DIR / "preview"
LOGS_DIR = BASE_DIR / "logs"
CONFIG_DIR = BASE_DIR / "config"
DATA_DIR = BASE_DIR / "data"
GUI_DIR = BASE_DIR / "gui"
BUNDLE_DIR = BASE_DIR / "bin"
STATE_FILE = DATA_DIR / "state.json"
CANDIDATES_FILE = DATA_DIR / "candidates.json"
WORKFLOW_STATE_FILE = DATA_DIR / "workflow_state.json"
CONFIG_FILE = CONFIG_DIR / "config.json"
MANUAL_URLS_FILE = CONFIG_DIR / "manual_urls.txt"
PIPELINE_LOG = LOGS_DIR / "pipeline.log"
APP_LOG_FILE = LOGS_DIR / "roman_app.log"
WHISPER_HOME = Path(r"D:\data\whisper")

os.environ.setdefault("HF_HOME", str(WHISPER_HOME))
os.environ.setdefault("HUGGINGFACE_HUB_CACHE", str(WHISPER_HOME / "hub"))

DEFAULT_CONFIG = {
    "ui_theme": "dark",
    "ui_language": "en",
    "video_orientation": "vertical",
    "source": "manual",
    "cut_mode": "none",
    "interesting_method": "analysis",
    "interesting_duration": 30,
    "background": "keep",
    "subtitle_language": None,
    "subtitle_task": "transcribe",
    "subtitle_format": "burn",
    "subtitle_burst_words": 3,
    "subtitle_font_size": 42,
    "subtitle_margin_v": 680,
    "whisper_model": "small",
    "whisper_device": "cpu",
    "whisper_compute_type": "int8",
    "ffmpeg_encoder": "libx264",
    "layout": "blurred_fill",
    "trim_start_offset": -0.5,
    "trim_end_offset": 0.5,
    "trim_start": None,
    "trim_duration": None,
    "hook_safe_zone_top": 320,
    "hook_font_size": 64,
    "preview_scale": 360,
    "upload_review_only": True,
    "youtube_privacy_status": "private",
}


def log(message: str) -> None:
    from datetime import datetime

    print(f"[{datetime.now().strftime('%H:%M:%S')}] {message}", flush=True)


def ensure_dirs() -> None:
    for directory in (RAW_DIR, READY_DIR, FINAL_DIR, PREVIEW_DIR, LOGS_DIR, CONFIG_DIR, DATA_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def load_json(path: Path, default):
    if not path.exists():
        return default
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data
    except (OSError, json.JSONDecodeError) as exc:
        log(f"WARNING: could not read {path.name} ({exc}); using defaults.")
        return default


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def load_config() -> dict:
    data = load_json(CONFIG_FILE, {})
    if not isinstance(data, dict):
        data = {}
    result = dict(DEFAULT_CONFIG)
    result.update(data)
    if str(result.get("ui_language", "en")).lower() not in ("en", "id"):
        result["ui_language"] = "en"
    if str(result.get("video_orientation", "vertical")).lower() not in ("vertical", "horizontal"):
        result["video_orientation"] = "vertical"
    return result


def save_config(data: dict) -> None:
    save_json(CONFIG_FILE, data)


def load_state() -> dict:
    default = {"last_fetch_at": None, "last_upload_at": None, "processed": {}}
    state = load_json(STATE_FILE, default)
    if not isinstance(state, dict):
        return default
    state.setdefault("last_fetch_at", None)
    state.setdefault("last_upload_at", None)
    if not isinstance(state.get("processed"), dict):
        state["processed"] = {}
    return state


def save_state(state: dict) -> None:
    save_json(STATE_FILE, state)


def find_state_key(processed: dict, clip_id: str) -> str | None:
    if not isinstance(processed, dict) or not isinstance(clip_id, str):
        return None
    if clip_id in processed:
        return clip_id
    folded = clip_id.casefold()
    for key in processed:
        if isinstance(key, str) and key.casefold() == folded:
            return key
    return None
