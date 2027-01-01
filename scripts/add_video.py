#!/usr/bin/env python3
r"""Add videos to videos/raw/ from this PC or from links (used by the Add video page).

    .venv\Scripts\python.exe scripts\add_video.py files <list.txt>
    .venv\Scripts\python.exe scripts\add_video.py links <list.txt>
    .venv\Scripts\python.exe scripts\add_video.py scan <list.txt>
    .venv\Scripts\python.exe scripts\add_video.py cut <list.txt>

The list has one path or link per line. Files are copied (and converted to .mp4
when needed); the original is never changed. Twitch clips are downloaded whole.
For a long video, links saves the moments to choose from in data/moments/<id>.json;
scan (one id per line) listens to the video to find them, and cut (id start end)
downloads the chosen ones. Each item prints one result line starting with
RESULT_PREFIX, which the page turns into a message.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import traceback
import unicodedata
from pathlib import Path

try:
    import fetch
    import moments
    import posting
    import runtime
except ImportError:
    from scripts import fetch, moments, posting, runtime

RESULT_PREFIX = "ROMAN_RESULT "
PROGRESS_PREFIX = "ROMAN_PROGRESS "
STEP_PREFIX = "ROMAN_STEP "
STAGE_PREFIX = "ROMAN_STAGE"
MOMENTS_DIR = fetch.BASE_DIR / "data" / "moments"
AUTO_SOUND_MB = 100
WHOLE_SECONDS = 60
VIDEO_EXTENSIONS = (
    ".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".wmv", ".flv", ".ts", ".mts", ".m2ts", ".mpg", ".mpeg", ".3gp",
    ".3g2", ".asf", ".divx", ".dv", ".f4v", ".gif", ".m2v", ".mod", ".mxf", ".ogv", ".rm", ".rmvb", ".vob", ".wtv",
)
MIN_SECONDS = 0.5
MAX_ID_LENGTH = 60
RESERVED_NAMES = {"con", "prn", "aux", "nul"} | {f"{name}{n}" for name in ("com", "lpt") for n in range(1, 10)}


class AddError(Exception):
    def __init__(self, reason, detail=""):
        super().__init__(detail or reason)
        self.reason = reason
        self.detail = detail


def report(name, status, reason="", detail=""):
    print(RESULT_PREFIX + json.dumps({"name": name, "status": status, "reason": reason, "detail": detail}), flush=True)


def safe_id(name):
    """Turn a file name into an id that every later step accepts."""
    text = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-")[:MAX_ID_LENGTH].strip("-")
    if not text or text.lower() in RESERVED_NAMES:
        text = f"video-{text}".strip("-")
    return text


def used_ids(state):
    names = {str(key) for key in state.get("processed", {})}
    for folder in ("raw", "cut", "ready", "final"):
        path = fetch.VIDEOS_DIR / folder
        if path.is_dir():
            names |= {item.stem for item in path.iterdir() if item.is_file()}
    if posting.POSTS_DIR.is_dir():
        names |= {item.stem for item in posting.POSTS_DIR.glob("*.json")}
    return {name.casefold() for name in names}


def unique_id(name, used):
    base = safe_id(name)
    candidate, number = base, 2
    while candidate.casefold() in used:
        candidate = f"{base}-{number}"
        number += 1
    return candidate


def find_added(state, name, size):
    """Return the id of a video that was already added from the same file."""
    for key, entry in state.get("processed", {}).items():
        if isinstance(entry, dict) and entry.get("source_name") == name and entry.get("source_size") == size:
            return key
    return None


def _number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def probe(path):
    """Return (has_video, seconds); seconds is 0 when the file does not say."""
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration:stream_disposition=attached_pic:format=duration", "-of", "json", str(path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    try:
        info = json.loads(result.stdout or "{}")
    except ValueError:
        return False, 0.0
    streams = [s for s in info.get("streams", []) if s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic")]
    if result.returncode != 0 or not streams:
        return False, 0.0
    return True, _number((info.get("format") or {}).get("duration")) or _number(streams[0].get("duration"))


def _convert(source, target, codec):
    result = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-i", str(source), "-map", "0:V:0", "-map", "0:a:0?", *codec, "-f", "mp4", str(target)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    detail = (result.stderr or "").strip().splitlines()
    return result.returncode == 0, detail[-1] if detail else ""


def make_mp4(source, target):
    """Write source to target as an .mp4, without quality loss when possible."""
    has_video, seconds = probe(source)
    if not has_video or 0 < seconds < MIN_SECONDS:
        raise AddError("no_video")
    if source.suffix.lower() == ".mp4":
        shutil.copyfile(source, target)
        return
    ok, _ = _convert(source, target, ["-c", "copy"])
    if ok:
        good, length = probe(target)
        if good and length >= MIN_SECONDS and (not seconds or abs(length - seconds) <= max(1.0, seconds * 0.02)):
            return
    fetch.log(f"Converting {source.name} to .mp4 (this can take a while)...")
    ok, detail = _convert(source, target, [
        "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
    ])
    if not ok:
        raise AddError("convert", detail)
    good, length = probe(target)
    if not good or length < MIN_SECONDS:
        raise AddError("no_video")


def add_file(source):
    """Copy one video into videos/raw/. Returns (clip_id, "added" or "duplicate")."""
    source = Path(source)
    if not source.is_file():
        raise AddError("missing")
    size = source.stat().st_size
    state = fetch.load_state()
    if source.resolve().parent == fetch.RAW_DIR.resolve() and safe_id(source.stem) == source.stem and source.suffix.lower() == ".mp4":
        return source.stem, "duplicate"
    clip_id = find_added(state, source.name, size)
    if clip_id and (fetch.RAW_DIR / f"{clip_id}.mp4").is_file():
        return clip_id, "duplicate"
    clip_id = clip_id or unique_id(source.stem, used_ids(state))

    fetch.RAW_DIR.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(fetch.RAW_DIR).free < size * 1.1 + 50 * 1024 * 1024:
        raise AddError("no_space")
    target = fetch.RAW_DIR / f"{clip_id}.mp4"
    part = fetch.RAW_DIR / f"_{clip_id}.part"
    try:
        make_mp4(source, part)
        os.replace(part, target)
    except OSError as exc:
        raise AddError("copy", str(exc)) from exc
    finally:
        part.unlink(missing_ok=True)

    state = fetch.load_state()
    entry = state["processed"].get(clip_id)
    state["processed"][clip_id] = {
        **(entry if isinstance(entry, dict) else {}),
        "file": f"videos/raw/{target.name}",
        "source": "local",
        "source_name": source.name,
        "source_size": size,
        "downloaded_at": fetch.utc_now_iso(),
    }
    fetch.save_state(state)
    posting.save_local_source(clip_id, " ".join(source.stem.replace("_", " ").split()))
    return clip_id, "added"


def link_id(link):
    """Return (clip_id, url, is_long) for a supported link, or None."""
    url = link if re.match(r"^(https?:)?//", link, re.IGNORECASE) else f"https://{link}"
    twitch = fetch.VOD_URL_RE.search(url)
    if twitch:
        return f"vod_{twitch.group(1)}", f"https://www.twitch.tv/videos/{twitch.group(1)}", True
    youtube = fetch.YOUTUBE_VIDEO_RE.search(url)
    if youtube:
        return f"vod_{youtube.group(1)}", f"https://www.youtube.com/watch?v={youtube.group(1)}", True
    clip = fetch.parse_clip_url(url)
    return (clip[0], clip[1], False) if clip else None


def save_download(clip_id, url, path, source, existed, **details):
    """Remember a downloaded video without losing earlier work on it."""
    state = fetch.load_state()
    processed = state["processed"]
    key = fetch.find_state_key(processed, clip_id) or clip_id
    if existed and isinstance(processed.get(key), dict):
        return clip_id, "duplicate"
    old = processed.get(key) if isinstance(processed.get(key), dict) else {}
    processed[key] = {
        **{name: value for name, value in old.items() if name not in ("status", "error", "failed_at")},
        "url": url,
        "file": path.relative_to(fetch.BASE_DIR).as_posix(),
        "source": source,
        "downloaded_at": fetch.utc_now_iso(),
        **details,
    }
    state["last_fetch_at"] = fetch.utc_now_iso()
    fetch.save_state(state)
    return clip_id, "duplicate" if existed else "added"


def add_link(link):
    found = link_id(link)
    if not found:
        raise AddError("unsupported")
    clip_id, url, is_long = found
    if is_long:
        return add_long_link(clip_id, url)
    target = fetch.RAW_DIR / f"{clip_id}.mp4"
    existed = target.is_file() and target.stat().st_size > 0
    path, error = fetch.download_clip(clip_id, url)
    if path is None:
        raise AddError("download", str(error or ""))
    return save_download(clip_id, url, path, "manual", existed)


def moments_file(video_id):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", str(video_id or "")):
        raise ValueError("The list of moments is damaged. Add the link again.")
    return MOMENTS_DIR / f"{video_id}.json"


def read_moments(video_id):
    data = json.loads(moments_file(video_id).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("The list of moments is damaged. Add the link again.")
    return data


def write_moments(data):
    path = moments_file(data["id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".json.part")
    try:
        part.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(part, path)
    finally:
        part.unlink(missing_ok=True)


def show_progress():
    last = [-1]

    def progress(percent):
        if percent > last[0]:
            last[0] = percent
            print(f"{PROGRESS_PREFIX}{percent}", flush=True)

    return progress


def _clip_length_pref():
    try:
        cfg = json.loads((fetch.BASE_DIR / "config" / "config.json").read_text(encoding="utf-8"))
        val = str(cfg.get("clip_length") or "medium").lower()
        return val if val in ("short", "medium", "long") else "medium"
    except (OSError, ValueError):
        return "medium"


def add_long_link(clip_id, url):
    """Find the moments of a long video, or leave that to the user when it needs a lot of data."""
    try:
        info = moments.lookup(url)
        data = {
            "id": clip_id, "url": url, "title": info["title"], "channel": info["channel"], "duration": info["duration"],
            "sound_mb": info["sound_mb"], "chapters": info["chapters"], "moments": None,
        }
        if info["duration"] <= WHOLE_SECONDS:
            return cut_moment(data, 0, int(info["duration"]) or 1)
        if not moments.needs_sound(info) or info["sound_mb"] <= AUTO_SOUND_MB:
            try:
                data["moments"] = moments.find_moments(url, info, show_progress(), length_preset=_clip_length_pref())
            except moments.MomentError as exc:
                fetch.log(f"WARNING: could not find moments ({exc})")
    except moments.MomentError as exc:
        raise AddError("download", str(exc)) from exc
    write_moments(data)
    return clip_id, "choose"


def scan_moments(video_id):
    data = read_moments(video_id)
    try:
        info = moments.lookup(data["url"])
        data["moments"] = moments.find_moments(data["url"], info, show_progress(), length_preset=_clip_length_pref())
    except moments.MomentError as exc:
        raise AddError("scan", str(exc)) from exc
    write_moments(data)
    return video_id, "choose"


def moment_id(video_id, start, end):
    return f"{video_id}_{int(start)}-{int(end)}"


def cut_moment(data, start, end):
    """Download one part of a long video as its own video."""
    clip_id = moment_id(data["id"], start, end)
    target = fetch.RAW_DIR / f"{clip_id}.mp4"
    existed = target.is_file() and target.stat().st_size > 0
    if not existed:
        problem = fetch.download_section(data["url"], start, end, target)
        if problem:
            raise AddError("download", problem)
    game = ""
    if "twitch.tv/" in data["url"]:
        game = next((item["title"] for item in reversed(data.get("chapters") or []) if item["start"] <= start), "")
    if not posting.read_record(clip_id).get("source"):
        posting.save_source(clip_id, {"title": data["title"], "channel": data["channel"], "categories": [game]}, data["url"])
    return save_download(clip_id, data["url"], target, "vod_segment", existed, segment=[start, end])


def cut_line(line):
    video_id, start, end = line.split()
    return cut_moment(read_moments(video_id), int(start), int(end))


def add_link_full(link):
    found = link_id(link)
    if not found:
        raise AddError("unsupported")
    clip_id, url, _is_long = found
    target = fetch.RAW_DIR / f"{clip_id}.mp4"
    existed = target.is_file() and target.stat().st_size > 0
    path, error = fetch.download_clip(clip_id, url)
    if path is None:
        raise AddError("download", str(error or ""))
    return save_download(clip_id, url, path, "manual", existed)


ACTIONS = {"files": add_file, "links": add_link, "links_full": add_link_full, "scan": scan_moments, "cut": cut_line}
MESSAGES = {"added": "Added", "duplicate": "Already added", "choose": "Moments to choose from"}


def add_all(items, kind):
    """Add every item; one bad item never stops the others."""
    failed = 0
    for number, item in enumerate(items, 1):
        print(f"{STEP_PREFIX}{number} {len(items)}", flush=True)
        name = Path(item).name if kind == "files" else item
        fetch.log(f"Adding {name}")
        try:
            clip_id, status = ACTIONS[kind](item)
            fetch.log(f"{MESSAGES[status]}: {name} ({clip_id})")
            report(name, status)
        except AddError as exc:
            failed += 1
            fetch.log(f"NOT ADDED: {name} ({exc})")
            report(name, "failed", exc.reason, exc.detail)
        except Exception as exc:
            failed += 1
            traceback.print_exc()
            report(name, "failed", "other", str(exc))
    return failed


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(args) != 2 or args[0] not in ACTIONS:
        print("Usage: add_video.py files|links|scan|cut <list.txt>")
        return 2
    items = list(dict.fromkeys(line.strip() for line in Path(args[1]).read_text(encoding="utf-8").splitlines() if line.strip()))
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        for item in items:
            report(Path(item).name if args[0] == "files" else item, "failed", "no_ffmpeg_installed" if runtime.installed() else "no_ffmpeg")
        return 1
    return 1 if add_all(items, args[0]) else 0


if __name__ == "__main__":
    sys.exit(main())
