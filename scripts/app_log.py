#!/usr/bin/env python3
r"""Shared application logging for Roman.

Appends timestamped workflow events to logs/pipeline.log while still printing to
console. Kept separate from fetch.log() (stdout-oriented script logging) so
orchestration can log consistently without changing existing scripts.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import re

BASE_DIR = Path(__file__).resolve().parent.parent
LOG_DIR = BASE_DIR / "logs"
APP_LOG_FILE = LOG_DIR / "pipeline.log"

_LAST_EVENT: str | None = None

def _timestamp() -> str:
    return datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S")

def _normalize(message: str) -> str:
    text = str(message).strip()
    text = re.sub(r"^\[\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}(?:Z)?\]\s*", "", text)
    text = re.sub(r"^\[\d{2}:\d{2}:\d{2}\]\s*", "", text)
    return text.strip()

def log_event(message: str, *, also_print: bool = True, echo: bool = False, source: str = "app") -> str:
    """Record one workflow event.

    echo=False avoids duplicate console lines when the caller already printed the
    same message; the event is still written to the log file.
    """
    global _LAST_EVENT
    clean = _normalize(message)
    if not clean:
        return ""

    # Avoid immediate duplicates (e.g. same event emitted by wrapper + caller).
    if clean == _LAST_EVENT:
        return clean
    _LAST_EVENT = clean

    line = f"[{_timestamp()}] [{source}] {clean}"
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        with APP_LOG_FILE.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except Exception:
        # Logging must never break the workflow.
        pass

    if also_print and echo:
        print(line)
    return clean

def log_section(title: str) -> None:
    bar = "-" * 60
    log_event(bar, also_print=False)
    log_event(title, also_print=False)
