from __future__ import annotations

import csv
import io
import json
import os
import re
import subprocess
import urllib.error
import urllib.request

from ..config import CONFIG_DIR, log
from .binaries import require_binaries
from .probe import probe
from .silence import silence_cut_candidates

FALLBACK_CATEGORIES = ["action", "highlight", "clutch", "goal", "win", "funny", "fail", "impact"]
SYSTEM_PROMPT = (
    "You are a video editor assistant. Given clip metadata and candidate audio/silence "
    "windows, return ONLY a JSON array of ranked cut candidates. Each object must have "
    "numeric start and end (seconds), numeric score, and a short reason string. "
    "Do not apply cuts automatically; the user reviews and selects."
)


def _extract_json(text: str) -> list[dict]:
    cleaned = (text or "").strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", cleaned, re.S | re.I)
    if fence:
        cleaned = fence.group(1).strip()
    start = cleaned.find("[")
    end = cleaned.rfind("]")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("LLM response contained no JSON array")
    parsed = json.loads(cleaned[start:end + 1])
    if not isinstance(parsed, list):
        raise ValueError("LLM response was not a JSON array")
    results: list[dict] = []
    for item in parsed:
        if not isinstance(item, dict):
            continue
        try:
            start_s = float(item.get("start"))
            end_s = float(item.get("end"))
        except (TypeError, ValueError):
            continue
        if end_s <= start_s:
            continue
        try:
            score = float(item.get("score", 0.0))
        except (TypeError, ValueError):
            score = 0.0
        results.append({
            "start": round(start_s, 3),
            "end": round(end_s, 3),
            "score": round(score, 3),
            "reason": str(item.get("reason") or "llm_candidate"),
        })
    return results


def _csv_speech_windows(video_path: Path, duration: float) -> list[dict]:
    ffmpeg, _ = require_binaries()
    command = [
        str(ffmpeg),
        "-hide_banner", "-nostats",
        "-i", str(video_path),
        "-af", "silencedetect=noise=-35dB:d=0.4",
        "-f", "null", "-",
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=900)
    silences = []
    start = None
    for line in (result.stderr or "").splitlines():
        if "silence_start:" in line:
            try:
                start = float(line.split("silence_start:", 1)[1].strip().split()[0])
            except (IndexError, ValueError):
                start = None
        elif "silence_end:" in line and start is not None:
            try:
                end = float(line.split("silence_end:", 1)[1].strip().split()[0])
                silences.append((start, end))
            except (IndexError, ValueError):
                pass
            start = None
    cursor = 0.0
    windows = []
    for s, e in silences:
        if e - cursor >= 2.0:
            windows.append({"start": round(cursor, 2), "end": round(s, 2), "reason": "speech_window"})
        cursor = max(cursor, e)
    if duration - cursor >= 2.0:
        windows.append({"start": round(cursor, 2), "end": round(duration, 2), "reason": "speech_window"})
    return windows


def _call_openai_compatible(payload: dict, config: dict) -> str:
    base_url = str(config.get("llm_base_url") or "https://api.openai.com/v1").rstrip("/")
    api_key = str(config.get("llm_api_key") or os.environ.get("OPENAI_API_KEY") or "")
    if not api_key:
        raise ValueError("llm_api_key missing in config/config.json (or OPENAI_API_KEY env var)")
    model = str(config.get("llm_model") or "gpt-4o-mini")
    request = urllib.request.Request(
        base_url + "/chat/completions",
        data=json.dumps({
            "model": model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
            ],
            "temperature": 0.2,
        }, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + api_key,
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        body = json.loads(response.read().decode("utf-8"))
    choices = body.get("choices") or []
    if not choices:
        raise ValueError("LLM returned no choices")
    return choices[0]["message"]["content"]


def _call_ollama(payload: dict, config: dict) -> str:
    base_url = str(config.get("ollama_base_url") or "http://localhost:11434").rstrip("/")
    model = str(config.get("ollama_model") or "llama3.1")
    request = urllib.request.Request(
        base_url + "/api/chat",
        data=json.dumps({
            "model": model,
            "stream": False,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
            ],
        }, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        body = json.loads(response.read().decode("utf-8"))
    return body.get("message", {}).get("content", "")


def llm_cut_candidates(video_path: Path, config: dict) -> list[dict]:
    """Return ranked JSON cut candidates from an OpenAI-compatible API or Ollama.

    Never applies a cut; the caller presents candidates for user review.
    """
    provider = str(config.get("llm_provider") or ("ollama" if config.get("ollama_model") else "openai")).lower()
    meta = probe(video_path)
    duration = meta["duration"]
    windows = _csv_speech_windows(video_path, duration) if meta["has_audio"] else [
        {"start": 0.0, "end": round(duration, 2), "reason": "no_audio"}
    ]
    payload = {
        "file": video_path.name,
        "duration": round(duration, 2),
        "resolution": [meta["width"], meta["height"]],
        "has_audio": meta["has_audio"],
        "candidate_windows": windows[:20],
        "keywords": FALLBACK_CATEGORIES,
    }
    try:
        raw = _call_ollama(payload, config) if provider == "ollama" else _call_openai_compatible(payload, config)
        candidates = _extract_json(raw)
    except (urllib.error.URLError, ValueError, KeyError, json.JSONDecodeError) as exc:
        log(f"WARNING: LLM cut suggestion unavailable ({exc}); falling back to silence detection.")
        return silence_cut_candidates(video_path)
    if not candidates:
        log("WARNING: LLM returned no usable candidates; falling back to silence detection.")
        return silence_cut_candidates(video_path)
    for candidate in candidates:
        candidate["start"] = max(0.0, min(candidate["start"], max(0.0, duration - 0.1)))
        candidate["end"] = max(candidate["start"] + 0.1, min(candidate["end"], duration))
    candidates.sort(key=lambda item: item["score"], reverse=True)
    log(f"LLM returned {len(candidates)} ranked cut candidate(s) for review.")
    return candidates
