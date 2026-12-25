"""Where the face cam of a streamer is, kept in data/faces.json so it is chosen only once."""

import json
import os
import threading

try:
    from fetch import BASE_DIR
except ImportError:
    from scripts.fetch import BASE_DIR

FACES_FILE = BASE_DIR / "data" / "faces.json"
_lock = threading.Lock()


def _read():
    try:
        saved = json.loads(FACES_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return saved if isinstance(saved, dict) else {}


def remembered(streamer):
    """The last face cam used for this streamer, or None."""
    return _read().get(str(streamer or "").strip().casefold())


def remember(streamer, face):
    key = str(streamer or "").strip().casefold()
    if not key:
        return
    with _lock:
        saved = {**_read(), key: {"box": face["box"], "game": face["game"], "split": face["split"]}}
        part = FACES_FILE.with_suffix(".json.part")
        try:
            FACES_FILE.parent.mkdir(parents=True, exist_ok=True)
            part.write_text(json.dumps(saved, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            os.replace(part, FACES_FILE)
        finally:
            part.unlink(missing_ok=True)
