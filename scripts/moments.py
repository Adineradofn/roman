"""Find the best moments in a long Twitch or YouTube video without downloading it.

YouTube often shares which parts are replayed most, so no download is needed.
Otherwise only the sound is fetched into data/scan/, measured, and deleted.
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
MAX_MOMENTS = 8
MOMENT_SECONDS = 35
LEAD_SECONDS = 22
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


def _moment(start, end, duration, score):
    start = max(0.0, min(start, duration - MOMENT_SECONDS))
    end = min(duration, max(end, start + MOMENT_SECONDS / 2))
    return {"start": int(start), "end": min(int(np.ceil(end)), int(duration)), "score": round(float(score), 2)}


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


def from_sound(levels, hop, duration, count=MAX_MOMENTS):
    """Pick the parts that suddenly get louder than usual, except intro and outro music."""
    levels = np.asarray(levels, dtype=np.float32)
    if not len(levels):
        return []
    db, score = _loudness(levels, hop)
    if duration > 10 * EDGE_SECONDS:
        edge = int(EDGE_SECONDS / hop)
        score[:edge] = 0
        score[-edge:] = 0
    best = float(score.max())
    left = score.copy()
    found = []
    while best > 0 and len(found) < count:
        peak = int(np.argmax(left))
        if left[peak] < max(1.0, best * 0.2):
            break
        time = (peak + 0.5) * hop
        start = _quiet_point(db, time - LEAD_SECONDS, hop)
        end = _quiet_point(db, time - LEAD_SECONDS + MOMENT_SECONDS, hop)
        found.append(_moment(start, end, duration, left[peak] / best))
        gap = int(MIN_GAP / hop)
        left[max(0, peak - gap):peak + gap + 1] = 0
    return found


def from_replays(replays, duration, count=MAX_MOMENTS):
    """Pick the most replayed parts as (start, end, score). The opening always ranks high, so it is skipped."""
    left = {index: item for index, item in enumerate(replays) if index > 0 and item[2] > 0.2}
    picked = []
    while left and len(picked) < count:
        start, end, value = left[max(left, key=lambda index: left[index][2])]
        picked.append((start, min(end, duration), value))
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


def find_moments(url, info, progress=lambda percent: None):
    duration = info["duration"]
    parts = from_replays(info["replays"], duration)
    if parts and not needs_sound(info):
        return [
            _moment((start + end - MOMENT_SECONDS) / 2, (start + end + MOMENT_SECONDS) / 2, duration, value)
            for start, end, value in parts
        ]
    levels, hop = sound_levels(url, info, progress)
    found = []
    for start, end, value in parts:
        inside = from_sound(levels[int(start / hop):int(end / hop)], hop, end - start, count=1)
        if inside:
            found.append(_moment(start + inside[0]["start"], start + inside[0]["end"], duration, value))
    return found or from_sound(levels, hop, duration)


def find(url):
    """Return (info, moments) for a link, using replays when they are there and sound otherwise."""
    info = lookup(url)
    return info, find_moments(url, info)
