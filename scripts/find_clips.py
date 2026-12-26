"""List the most watched Twitch clips of the streamers the user follows, without an account."""

import json
import re
from concurrent.futures import ThreadPoolExecutor

try:
    import fetch
except ImportError:
    from scripts import fetch

STREAMERS_FILE = fetch.BASE_DIR / "data" / "streamers.json"
RANGES = {"24h": "24hr", "7d": "7d", "30d": "30d", "all": "all"}
CLIPS_PER_STREAMER = 20
MOST_STREAMERS = 30
TIMEOUT = 60


def clean_names(text):
    """Return Twitch names from names, @names or channel links, separated by commas, spaces or lines."""
    names = []
    for word in re.split(r"[\s,;]+", str(text or "")):
        match = re.fullmatch(r"(?:(?:https?://)?(?:www\.|m\.)?twitch\.tv/)?@?([A-Za-z0-9_]{2,25})(?:[/?].*)?", word)
        if match and match.group(1).lower() not in (name.lower() for name in names):
            names.append(match.group(1))
    return names[:MOST_STREAMERS]


def read_streamers():
    try:
        saved = json.loads(STREAMERS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return clean_names(" ".join(map(str, saved))) if isinstance(saved, list) else []


def save_streamers(names):
    names = clean_names(" ".join(map(str, names or [])))
    STREAMERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    STREAMERS_FILE.write_text(json.dumps(names) + "\n", encoding="utf-8")
    return names


def _clips_of(name, period):
    command = fetch.yt_dlp_command()
    if not command:
        raise RuntimeError("yt-dlp is not installed.")
    code, lines = fetch.run_tool(
        command + ["--flat-playlist", "--no-warnings", "--playlist-end", str(CLIPS_PER_STREAMER), "-j", f"https://www.twitch.tv/{name}/clips?range={RANGES[period]}"], TIMEOUT,
    )
    clips = []
    for line in lines:
        if not line.startswith("{"):
            continue
        item = json.loads(line)
        parsed = fetch.parse_clip_url(item.get("url"))
        if parsed:
            clips.append({
                "id": parsed[0], "url": parsed[1], "streamer": name, "title": str(item.get("title") or ""),
                "picture": str(item.get("thumbnail") or ""), "seconds": round(float(item.get("duration") or 0)),
                "views": int(item.get("view_count") or 0), "at": item.get("timestamp"),
            })
    if code and not clips:
        raise RuntimeError(fetch.failure_reason(lines, "yt-dlp failed"))
    return clips


def find(names, period):
    """Return (clips with the most views first, problems per streamer)."""
    period = period if period in RANGES else "7d"
    clips, problems = [], []

    def look_up(name):
        try:
            return name, _clips_of(name, period), ""
        except Exception as exc:
            return name, [], "missing" if "does not exist" in str(exc).lower() else str(exc)

    with ThreadPoolExecutor(max_workers=4) as pool:
        for name, found, problem in pool.map(look_up, names):
            clips += found
            if problem:
                fetch.log(f"WARNING: no clips from {name}: {problem}")
                problems.append({"name": name, "reason": "missing" if problem == "missing" else "failed"})
            elif not found:
                problems.append({"name": name, "reason": "none"})
    unique = {clip["id"]: clip for clip in clips}
    return sorted(unique.values(), key=lambda clip: clip["views"], reverse=True), problems
