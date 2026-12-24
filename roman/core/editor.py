from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from ..config import (
    BASE_DIR,
    FINAL_DIR,
    MANUAL_URLS_FILE,
    PREVIEW_DIR,
    RAW_DIR,
    READY_DIR,
    STATE_FILE,
    find_state_key,
    load_config,
    load_state,
    log,
    save_state,
)
from .cut import cut_clip, resolve_manual_cut
from .fetch import download_clip, fetch_one, is_twitch_vod, is_youtube_video, normalize_source, run_auto_fetch
from .hook import apply_hook
from .llm_cut import llm_cut_candidates
from .preview import make_preview
from .probe import probe
from .silence import silence_cut_candidates
from .subtitles import export_sidecar, load_model, render, transcribe
from .upload import credential_status, upload


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def record_entry(clip_id: str, **updates) -> None:
    state = load_state()
    processed = state.setdefault("processed", {})
    key = find_state_key(processed, clip_id) or clip_id
    entry = processed.get(key)
    if not isinstance(entry, dict):
        entry = {"id": clip_id, "created_at": utc_now_iso()}
    for name, value in updates.items():
        if value is not None:
            entry[name] = value
    entry["updated_at"] = utc_now_iso()
    processed[key] = entry
    save_state(state)


def list_videos(folder: Path) -> list[Path]:
    if not folder.exists():
        return []
    return sorted([p for p in folder.glob("*.mp4") if p.is_file()], key=lambda p: p.name.lower())


def cut_options_for(video_path: Path, options: dict) -> list[dict]:
    mode = str(options.get("cut_mode") or "none").lower()
    if mode == "silence":
        return silence_cut_candidates(video_path)
    if mode in ("llm", "agent", "ollama", "openai"):
        return llm_cut_candidates(video_path, options)
    return []


def process_video(
    input_path: Path,
    options: dict | None = None,
    *,
    cut_start: float | None = None,
    cut_duration: float | None = None,
    cut_end: float | None = None,
    subtitles: bool = True,
    subtitle_format: str | None = None,
    hook_text: str | None = None,
    preview: bool = False,
) -> dict:
    """Run optional cut -> subtitles -> render -> hook -> preview for one file.

    Every stage after fetch is optional. Returns a dict of produced paths and
    detected metadata. The user can discard outputs and return to any earlier stage.
    """
    options = options or load_config()
    input_path = Path(input_path)
    clip_id = input_path.stem
    result: dict = {"clip_id": clip_id, "input": str(input_path), "discarded": False}

    work = input_path
    if cut_start is not None or cut_duration is not None or cut_end is not None:
        total = probe(work)["duration"]
        start, duration = resolve_manual_cut(cut_start, cut_end, cut_duration, total)
        cut_path = RAW_DIR / f"{clip_id}_cut.mp4"
        cut_clip(work, cut_path, start, duration)
        work = cut_path
        result["cut_file"] = str(cut_path)
        record_entry(clip_id, cut_file=str(cut_path.relative_to(BASE_DIR)).replace("\\", "/"))

    bursts: list[dict] = []
    language = None
    trim_start = 0.0
    trim_duration = None
    meta = probe(work)
    if subtitles and meta["has_audio"]:
        model = load_model(options)
        bursts, language, (trim_start, trim_duration) = transcribe(work, options, meta["duration"], model=model)
        result["language"] = language
        result["burst_count"] = len(bursts)
    else:
        subtitles = False

    fmt = (subtitle_format or options.get("subtitle_format") or "burn").lower()
    if fmt in ("srt", "vtt") and bursts:
        sidecar = READY_DIR / f"{clip_id}.{fmt}"
        export_sidecar(bursts, sidecar, fmt)
        result["subtitle_file"] = str(sidecar)
        record_entry(clip_id, subtitle_file=str(sidecar.relative_to(BASE_DIR)).replace("\\", "/"))

    ready_path = READY_DIR / f"{clip_id}.mp4"
    render(
        work,
        ready_path,
        options,
        bursts if fmt == "burn" and bursts else None,
        trim_start=trim_start,
        trim_duration=trim_duration,
        workdir=READY_DIR,
    )
    result["ready_file"] = str(ready_path)
    record_entry(
        clip_id,
        ready_file=str(ready_path.relative_to(BASE_DIR)).replace("\\", "/"),
        processed_at=utc_now_iso(),
        status=None,
        error=None,
        failed_at=None,
    )

    current = ready_path
    if hook_text and hook_text.strip():
        final_path = FINAL_DIR / f"{clip_id}.mp4"
        apply_hook(current, hook_text, final_path, config=options)
        current = final_path
        result["final_file"] = str(final_path)
        record_entry(clip_id, hook_file=str(final_path.relative_to(BASE_DIR)).replace("\\", "/"), hook_generated_at=utc_now_iso())

    if preview:
        preview_path = PREVIEW_DIR / f"{clip_id}_preview.mp4"
        make_preview(current, preview_path, scale_height=int(options.get("preview_scale", 360)))
        result["preview_file"] = str(preview_path)

    return result


def discard_outputs(clip_id: str, *, stages: list[str] | None = None) -> list[str]:
    """Delete produced files for a clip so the user can return to an earlier step."""
    folders = {
        "cut": RAW_DIR,
        "subtitles": READY_DIR,
        "ready": READY_DIR,
        "hook": FINAL_DIR,
        "final": FINAL_DIR,
        "preview": PREVIEW_DIR,
    }
    active = stages or list(folders)
    removed: list[str] = []
    for stage in active:
        folder = folders.get(stage)
        if folder is None:
            continue
        patterns = [f"{clip_id}.mp4", f"{clip_id}.srt", f"{clip_id}.vtt", f"{clip_id}_cut.mp4", f"{clip_id}_preview.mp4", f"{clip_id}_*.mp4"]
        seen: set[Path] = set()
        for pattern in patterns:
            for path in folder.glob(pattern):
                if path in seen or not path.is_file():
                    continue
                seen.add(path)
                path.unlink(missing_ok=True)
                removed.append(str(path))
    return removed
