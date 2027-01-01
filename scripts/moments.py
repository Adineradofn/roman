"""Find the best moments in a long Twitch or YouTube video without downloading it.

YouTube often shares which parts are replayed most. The sound is fetched into
data/scan/, measured, and deleted: to find the parts when there is no replay
graph, or only to end them at a quiet point when that takes little data.
"""

import re
import shutil
import subprocess

import numpy as np

try:
    import fetch
    from find_moments import read_audio_rms_series, smooth
except ImportError:
    from scripts import fetch
    from scripts.find_moments import read_audio_rms_series, smooth

SCAN_DIR = fetch.BASE_DIR / "data" / "scan"
MAX_MOMENTS = 20
SHORTEST = 20
LONGEST = 90
LENGTH_PRESETS = {"short": (15, 35), "medium": (SHORTEST, LONGEST), "long": (45, 90)}
LEAD_SECONDS = 15
TAIL_SECONDS = 5
PAUSE_SECONDS = 8
LIVELY = 0.35
LIVELY_REPLAYS = 0.6
QUIET_SOUND_MB = 25
MIN_GAP = 60
SNAP_SECONDS = 3
BASELINE_SECONDS = 600
EDGE_SECONDS = 60
COARSE_SECONDS = 40
FORMAT_SORT = ["lang", "+abr"]


class MomentError(Exception):
    pass


def lookup(url):
    """Return title, length and sound details of a video, without downloading it."""
    import yt_dlp

    options = {"quiet": True, "no_warnings": True, "noplaylist": True, "format": "ba/b", "format_sort": FORMAT_SORT}
    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=False)
    except yt_dlp.utils.YoutubeDLError as exc:
        raise MomentError(re.sub(r"^(\x1b\[[0-9;]*m)*ERROR:(\x1b\[[0-9;]*m)*\s*", "", str(exc))) from exc
    duration = float(info.get("duration") or 0)
    if duration <= 0:
        raise MomentError("The video has no length yet. It may still be live.")
    size = info.get("filesize") or info.get("filesize_approx") or duration * float(info.get("abr") or info.get("tbr") or 128) * 125
    return {
        "title": str(info.get("title") or "").strip(),
        "channel": str(info.get("channel") or info.get("uploader") or "").strip(),
        "duration": duration,
        "sound_mb": max(1, round(size / 1e6)),
        "replays": [
            (float(item["start_time"]), float(item["end_time"]), float(item["value"]))
            for item in info.get("heatmap") or []
        ],
        "chapters": [
            {"title": str(item.get("title") or ""), "start": float(item.get("start_time") or 0)}
            for item in info.get("chapters") or []
        ],
    }


def _moment(start, end, duration, score, length_preset="medium", label=""):
    shortest, longest = LENGTH_PRESETS.get(length_preset, (SHORTEST, LONGEST))
    start, end = max(0.0, start), min(duration, end)
    if end - start < shortest:
        start = max(0.0, min(start, duration - shortest))
        end = min(duration, start + shortest)
    start = int(start)
    item = {"start": start, "end": min(int(np.ceil(end)), int(duration), start + longest), "score": round(float(score), 2)}
    if label:
        item["label"] = str(label)[:60]
    return item


def _lively_part(score, peak, hop, limit):
    """Grow from the peak while the score stays high, over short pauses, up to the longest moment."""
    most = int((LONGEST - LEAD_SECONDS - TAIL_SECONDS) / hop)
    pause = max(1, int(PAUSE_SECONDS / hop))
    lively = score >= max(limit, 1e-6)
    first = last = peak
    grew = True
    while grew and last - first < most:
        grew = False
        after = np.flatnonzero(lively[last + 1:last + 1 + pause])
        if len(after):
            last += int(after[0]) + 1
            grew = True
        before = np.flatnonzero(lively[max(0, first - pause):first])
        if len(before) and last - first < most:
            first = max(0, first - pause) + int(before[-1])
            grew = True
    return first * hop, (last + 1) * hop


def _at_quiet_points(start, end, db, hop):
    return _quiet_point(db, start, hop), _quiet_point(db, end, hop)


def _loudness(levels, hop):
    """How much each point stands out from the sound around it, in decibels."""
    db = np.maximum(20 * np.log10(np.maximum(levels, 1e-6)), -60)
    half = int(BASELINE_SECONDS / 2 / hop)
    centers = np.arange(0, len(db), max(1, half))
    base = [np.median(db[max(0, c - half):c + half + 1]) for c in centers]
    above = np.maximum(db - np.interp(np.arange(len(db)), centers, base), 0)
    return db, smooth(above, int(3 / hop)) + 0.5 * smooth(above, int(10 / hop))


def _quiet_point(db, time, hop):
    first = max(0, int((time - SNAP_SECONDS) / hop))
    part = db[first:int((time + SNAP_SECONDS) / hop) + 1]
    return (first + int(np.argmin(part)) + 0.5) * hop if len(part) else time


def _twitch_chat_boost(url, duration, hop, length):
    if "twitch.tv/" not in str(url or "").lower():
        return None
    try:
        try:
            import highlights
        except ImportError:
            from scripts import highlights
        if not shutil.which(highlights.TWITCHDOWNLOADER_NAME):
            return None
        messages = highlights.fetch_twitch_chat(url)
        if not messages:
            return None
        candidates = highlights.score_chat_windows(messages, duration)
        if not candidates:
            return None
        boost = np.zeros(length, dtype=np.float32)
        for item in candidates:
            s_idx = max(0, int(float(item["start"]) / hop))
            e_idx = min(length, int(np.ceil(float(item["end"]) / hop)))
            if e_idx > s_idx:
                boost[s_idx:e_idx] = np.maximum(boost[s_idx:e_idx], float(item.get("score") or 0.0))
        top = float(boost.max())
        return boost / top if top > 0 else None
    except Exception:
        return None


def _chapter_label(chapters, at):
    if not chapters:
        return ""
    return next((str(item.get("title") or "").strip() for item in reversed(chapters) if float(item.get("start") or 0) <= at), "")


def from_sound(levels, hop, duration, count=MAX_MOMENTS, parts=None, chat_boost=None, length_preset="medium", chapters=None):
    """Pick the parts that suddenly get louder than usual, except intro and outro music.

    parts lists (start, end, value) ranges to search, one moment each. A moment
    may continue outside its range, so it is not cut off there.
    """
    levels = np.asarray(levels, dtype=np.float32)
    if not len(levels):
        return []
    db, score = _loudness(levels, hop)
    if chat_boost is not None and len(chat_boost) == len(score):
        a_max = float(score.max()) or 1.0
        score = (0.55 * (score / a_max) + 0.45 * chat_boost) * a_max
    if duration > 10 * EDGE_SECONDS:
        edge = int(EDGE_SECONDS / hop)
        score[:edge] = 0
        score[-edge:] = 0
    best = float(score.max())
    usual = float(np.median(score))
    left = score.copy()
    found = []
    for from_time, to_time, value in parts or [(0, duration, None)] * count:
        first_step = int(from_time / hop)
        inside = left[first_step:max(first_step + 1, int(np.ceil(to_time / hop)))]
        peak = first_step + int(np.argmax(inside)) if len(inside) else 0
        if left[peak] < (1.0 if parts else max(1.0, best * 0.2)):
            continue
        first, last = _lively_part(left, peak, hop, usual + (left[peak] - usual) * LIVELY)
        start, end = _at_quiet_points(first - LEAD_SECONDS, last + TAIL_SECONDS, db, hop)
        fallback_lbl = "Chat + Audio hype" if chat_boost is not None else "High activity"
        lbl = _chapter_label(chapters, start) or fallback_lbl
        moment = _moment(start, end, duration, left[peak] / best if value is None else value, length_preset=length_preset, label=lbl)
        found.append(moment)
        time = (peak + 0.5) * hop
        gap = LEAD_SECONDS + TAIL_SECONDS
        left[max(0, int(min(time - MIN_GAP, moment["start"] - gap) / hop)):int(max(time + MIN_GAP, moment["end"] + gap) / hop) + 1] = 0
    return found


def from_replays(replays, duration, count=MAX_MOMENTS):
    """Pick the most replayed parts as (start, end, score), longer while the graph stays high.

    The opening always ranks high, so it is skipped.
    """
    left = {index: item for index, item in enumerate(replays) if index > 0 and item[2] > 0.2}
    usual = float(np.median([item[2] for item in left.values()])) if left else 0.0
    most = LONGEST - LEAD_SECONDS - TAIL_SECONDS
    picked = []
    while left and len(picked) < count:
        first = last = max(left, key=lambda index: left[index][2])
        value = left[first][2]
        limit = usual + (value - usual) * LIVELY_REPLAYS
        while True:
            sides = [index for index in (first - 1, last + 1) if index in left and left[index][2] >= limit]
            sides = [index for index in sides if left[max(last, index)][1] - left[min(first, index)][0] <= most]
            if not sides or value <= usual:
                break
            side = max(sides, key=lambda index: left[index][2])
            first, last = min(first, side), max(last, side)
        start, end = left[first][0], min(left[last][1], duration)
        picked.append((start, end, value))
        left = {index: item for index, item in left.items() if item[1] <= start - MIN_GAP / 2 or item[0] >= end + MIN_GAP / 2}
    return picked


def sound_levels(url, info, progress=lambda percent: None):
    """Fetch only the sound, measure how loud it is over time, and delete it."""
    command = fetch.yt_dlp_command()
    if not command:
        raise MomentError("yt-dlp is not installed.")
    shutil.rmtree(SCAN_DIR, ignore_errors=True)
    SCAN_DIR.mkdir(parents=True, exist_ok=True)
    try:
        if shutil.disk_usage(SCAN_DIR).free < (info["sound_mb"] + 200) * 1e6:
            raise MomentError("Not enough free space on the drive.")
        command += [
            "--no-playlist", "--no-warnings", "--newline", "-N", "8", "-f", "ba/b", "-S", ",".join(FORMAT_SORT),
            "-o", str(SCAN_DIR / "sound.%(ext)s"), url,
        ]
        for attempt in range(fetch.DOWNLOAD_ATTEMPTS):
            process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
            last = ""
            for line in process.stdout:
                match = re.search(r"\[download\]\s+([\d.]+)%", line)
                if match:
                    progress(int(float(match.group(1)) * 0.9))
                elif line.strip():
                    last = line.strip()
            files = [path for path in SCAN_DIR.glob("sound.*") if path.suffix not in (".part", ".ytdl")]
            if process.wait() == 0 and files:
                levels, hop = read_audio_rms_series(str(files[0]))
                progress(100)
                return levels, hop
            fetch.log(f"Sound attempt {attempt + 1} failed: {last}")
        raise MomentError(last or "The sound could not be downloaded.")
    except RuntimeError as exc:
        raise MomentError(str(exc)) from exc
    finally:
        shutil.rmtree(SCAN_DIR, ignore_errors=True)


def needs_sound(info):
    """The replay graph is enough when its steps are short; long videos have long steps."""
    replays = info["replays"]
    return not replays or replays[0][1] - replays[0][0] > COARSE_SECONDS


def find_moments(url, info, progress=lambda percent: None, length_preset="medium"):
    duration = info["duration"]
    limit = 30 if duration >= 5400 else MAX_MOMENTS
    chapters = info.get("chapters") or []
    parts = from_replays(info["replays"], duration, count=limit)
    if parts and not needs_sound(info):
        found = [(start - LEAD_SECONDS, end + TAIL_SECONDS, value) for start, end, value in parts]
        if info.get("sound_mb", QUIET_SOUND_MB + 1) <= QUIET_SOUND_MB:
            try:
                levels, hop = sound_levels(url, info, progress)
                db, _ = _loudness(np.asarray(levels, dtype=np.float32), hop)
                found = [(*_at_quiet_points(start, end, db, hop), value) for start, end, value in found]
            except MomentError as exc:
                fetch.log(f"WARNING: moments may not end at a quiet point ({exc})")
        return [_moment(start, end, duration, value, length_preset=length_preset, label=_chapter_label(chapters, start) or "Most replayed") for start, end, value in found]
    levels, hop = sound_levels(url, info, progress)
    chat_boost = _twitch_chat_boost(url, duration, hop, len(levels))
    return (from_sound(levels, hop, duration, count=limit, parts=parts, chat_boost=chat_boost, length_preset=length_preset, chapters=chapters) if parts else []) or from_sound(levels, hop, duration, count=limit, chat_boost=chat_boost, length_preset=length_preset, chapters=chapters)


def find(url):
    """Return (info, moments) for a link, using replays when they are there and sound otherwise."""
    info = lookup(url)
    return info, find_moments(url, info)
