"""Titles, descriptions and posting history for finished videos.

Each clip has its own file in data/posts/, so fetch.py and the GUI can write
at the same time without losing each other's changes.
"""

import json
import os
import re
import subprocess
import threading
from datetime import datetime, timezone

try:
    from fetch import BASE_DIR, parse_clip_url, yt_dlp_command
except ImportError:
    from scripts.fetch import BASE_DIR, parse_clip_url, yt_dlp_command

POSTS_DIR = BASE_DIR / "data" / "posts"
PLATFORMS = ("YouTube", "TikTok", "Instagram", "Other")
UPLOAD_URLS = {
    "YouTube": "https://studio.youtube.com/",
    "TikTok": "https://www.tiktok.com/tiktokstudio/upload",
    "Instagram": "https://www.instagram.com/",
}
TITLE_LIMIT = 100
DETAILS_TIMEOUT = 60
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_lock = threading.Lock()


def _record_path(clip_id):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", str(clip_id or "")):
        raise ValueError("This video was moved or deleted.")
    return POSTS_DIR / f"{clip_id}.json"


def read_record(clip_id):
    path = _record_path(clip_id)
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path.name} is not valid.")
    return data


def update_record(clip_id, change):
    with _lock:
        record = read_record(clip_id)
        change(record)
        path = _record_path(clip_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".json.part")
        try:
            part.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            os.replace(part, path)
        finally:
            part.unlink(missing_ok=True)
        return record


def source_details(info):
    categories = info.get("categories")
    return {
        "title": str(info.get("title") or "").strip(),
        "streamer": str(info.get("channel") or "").strip(),
        "game": str(categories[0] or "").strip() if isinstance(categories, list) and categories else "",
        "url": str(info.get("webpage_url") or "").strip(),
    }


def save_source(clip_id, info, url=""):
    details = source_details(info)
    details["url"] = url or details["url"]
    return update_record(clip_id, lambda record: record.update(source=details))


def save_local_source(clip_id, title):
    """Mark a clip as the user's own video, named after its file."""
    source = {"title": title, "streamer": "", "game": "", "url": "", "local": True}
    return update_record(clip_id, lambda record: record.update(source=source))


def fetch_source(clip_id, url):
    """Ask Twitch for the clip's title, streamer and game."""
    if not parse_clip_url(url):
        raise ValueError("This video has no Twitch clip link.")
    command = yt_dlp_command()
    if not command:
        raise RuntimeError("yt-dlp is not installed.")
    result = subprocess.run(
        command + ["--skip-download", "--no-playlist", "--no-warnings", "--dump-json", url],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        timeout=DETAILS_TIMEOUT, creationflags=CREATE_NO_WINDOW,
    )
    if result.returncode != 0:
        detail = (result.stderr or "").strip().splitlines()
        raise RuntimeError(detail[-1] if detail else "yt-dlp failed")
    return save_source(clip_id, json.loads(result.stdout.strip().splitlines()[-1]), url)


def _hashtag(text):
    tag = "".join(ch for ch in str(text or "") if ch.isalnum()).lower()
    return f"#{tag}" if tag else ""


def _montage_text(montage):
    """Return (title, description) with YouTube chapters and a credit for every streamer."""
    lines = []
    for chapter in montage.get("chapters") or []:
        minutes, seconds = divmod(int(chapter["start"]), 60)
        time = f"{minutes // 60}:{minutes % 60:02d}:{seconds:02d}" if minutes >= 60 else f"{minutes}:{seconds:02d}"
        lines.append(f"{time} {' '.join(str(chapter['title']).split())}")
    credits, tags = {}, []
    for credit in montage.get("credits") or []:
        credits.setdefault(credit.get("streamer") or "", []).append(credit.get("url") or "")
        tags += [_hashtag(credit.get("game")), _hashtag(credit.get("streamer"))]
    if credits:
        lines += [""] * bool(lines) + ["Clips from:"]
    for streamer, links in credits.items():
        lines.append(" ".join([f"{streamer}:" if streamer else "", *dict.fromkeys(filter(None, links))]).strip())
    tags = sorted(dict.fromkeys(filter(None, tags)), key=tags.count, reverse=True)[:8]
    if tags:
        lines += ["", " ".join(tags)]
    return str(montage.get("title") or ""), "\n".join(lines).translate(str.maketrans("<>", "()"))


def suggested_text(record):
    """Return (title, description) made from the hook and the Twitch details."""
    if isinstance(record.get("montage"), dict):
        return _montage_text(record["montage"])
    source = record.get("source") or {}
    title = " ".join(str(record.get("hook") or source.get("title") or "").split())
    if source.get("local"):
        return title, ""
    streamer = source.get("streamer") or ""
    youtube = "youtube.com/" in str(source.get("url") or "")
    lines = []
    if streamer:
        lines.append(f"Clip from {streamer} on {'YouTube' if youtube else 'Twitch'}")
    if source.get("url"):
        lines.append(source["url"])
    tags = [_hashtag(streamer), _hashtag(source.get("game")), "" if youtube else "#twitchclips"]
    if lines:
        lines.append("")
    lines.append(" ".join(dict.fromkeys(tag for tag in tags if tag)))
    return title, "\n".join(lines)


def social_caption(title, description):
    title_text = " ".join(str(title or "").split())
    tags = []
    for token in str(description or "").split():
        if token.startswith("#") and len(token) > 1:
            clean = token.rstrip(".,;:!?)")
            if clean and clean not in tags:
                tags.append(clean)
    if title_text and tags:
        return f"{title_text}\n\n{' '.join(tags)}"
    return title_text or " ".join(tags)


def save_text(clip_id, title, description):
    """Save typed text. Empty or unchanged text keeps following the suggestion."""
    def change(record):
        suggested = suggested_text(record)
        typed = (" ".join(str(title or "").split()), str(description or "").replace("\r", "").strip())
        for key, value, suggestion in zip(("title", "description"), typed, suggested):
            if value and value != suggestion:
                record[key] = value
            else:
                record.pop(key, None)

    return update_record(clip_id, change)


def add_post(clip_id, platform, url="", file=""):
    if platform not in PLATFORMS:
        raise ValueError("Choose where you posted it.")
    url = str(url or "").strip()
    if url and not re.fullmatch(r"https?://[^\s/]+\.[^\s]+", url):
        raise ValueError("The link must start with https://")
    post = {
        "platform": platform, "url": url, "file": file,
        "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    return update_record(clip_id, lambda record: record.setdefault("posts", []).append(post))


def remove_post(clip_id, at, platform):
    def change(record):
        posts = record.get("posts") or []
        match = next((post for post in posts if post.get("at") == at and post.get("platform") == platform), None)
        if match is not None:
            posts.remove(match)

    return update_record(clip_id, change)


def clip_for_file(stem, clip_ids):
    """Match a final file such as <clip>_hook_1 to its clip id."""
    folded = stem.casefold()
    matches = [clip for clip in clip_ids if folded == clip.casefold() or folded.startswith(clip.casefold() + "_")]
    return max(matches, key=len, default=stem)
