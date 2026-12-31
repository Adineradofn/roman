#!/usr/bin/env python3
r"""Step 1 - fetch new videos from TwitchTracker.

Run with:
    .venv\Scripts\python.exe scripts\fetch.py

Flow:
  1. Scrape https://twitchtracker.com/clips (all games) and collect direct
     Twitch clip links (clips.twitch.tv/<slug> or twitch.tv/<channel>/clip/<slug>).
  2. Deduplicate links and, when falling back, compare manual_urls.txt against
     the clip files already present in videos/raw/ and videos/ready/. A URL is "new" only if
     no matching clip file exists, even if state.json records an earlier
     failed/attempted download.
  3. Try the missing clips in order until one downloads into videos/raw/ with yt-dlp.
     Clips whose download fails (e.g. "This clip is no longer available") are
     recorded as failed in state.json and the next candidate is tried.
  4. Stop after the first successful download, then record it in state.json.

There is no cooldown here: every run fetches immediately. Upload throttling
lives in upload.py. A blocked or empty scrape never crashes the run.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import traceback
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import requests
from bs4 import BeautifulSoup

try:
    import runtime
except ImportError:
    from scripts import runtime

BASE_DIR = Path(__file__).resolve().parent.parent
STATE_FILE = BASE_DIR / "data" / "state.json"
MANUAL_URLS_FILE = BASE_DIR / "config" / "manual_urls.txt"
CONFIG_FILE = BASE_DIR / "config" / "config.json"


def _configured_dir(key, default):
    try:
        raw = str((json.loads(CONFIG_FILE.read_text(encoding="utf-8")) or {}).get(key) or "").strip()
        if raw and Path(raw).is_absolute():
            return Path(raw)
    except (OSError, ValueError, TypeError):
        pass
    return default


VIDEOS_DIR = _configured_dir("videos_dir", BASE_DIR / "videos")
RAW_DIR = VIDEOS_DIR / "raw"
READY_DIR = VIDEOS_DIR / "ready"

CLIP_EXTENSIONS = (".mp4", ".mkv", ".webm", ".mov")

SOURCE_URL = "https://twitchtracker.com/clips"
REQUEST_TIMEOUT = 30
DOWNLOAD_TIMEOUT = 300  # seconds per yt-dlp call
DOWNLOAD_ATTEMPTS = 4  # YouTube refuses some requests at random
FAST_FORMATS = "lang,res:1080,fps,proto:m3u8"  # YouTube slows down cutting from its other formats
BACKUP_FORMATS = "res:1080"
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
MAX_STATE_ENTRIES = 1000  # trim state.json so it does not grow forever

# Twitch VOD / YouTube video detection
VOD_URL_RE = re.compile(
    r"twitch\.tv/videos/(\d+)",
    re.IGNORECASE,
)
YOUTUBE_VIDEO_RE = re.compile(
    r"(?:youtube\.com/(?:watch\?(?:[^#\s]*&)?v=|shorts/|live/)|youtu\.be/)([A-Za-z0-9_-]{6,})",
    re.IGNORECASE,
)

BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)
BROWSER_HEADERS = {
    "User-Agent": BROWSER_UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

SLUG_RE = re.compile(r"^[A-Za-z0-9_-]+$")
CHANNEL_CLIP_RE = re.compile(r"^/([A-Za-z0-9_]+)/clip/([A-Za-z0-9_-]+)$")

def log(message):
    """Tiny timestamped logger so scheduled runs stay readable."""
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {message}", flush=True)

def load_state():
    """Load state.json, tolerating a missing or corrupt file."""
    default = {"last_fetch_at": None, "last_upload_at": None, "processed": {}}
    if not STATE_FILE.exists():
        return default

    try:
        state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        log(f"WARNING: {STATE_FILE.name} is unreadable ({exc}); starting fresh.")
        return default

    if not isinstance(state, dict):
        log(f"WARNING: {STATE_FILE.name} does not contain an object; starting fresh.")
        return default

    state.setdefault("last_fetch_at", None)
    state.setdefault("last_upload_at", None)
    if not isinstance(state.get("processed"), dict):
        state["processed"] = {}
    return state

def save_state(state):
    """Write state atomically so an interrupted run cannot corrupt it."""
    processed = state.get("processed") or {}
    if len(processed) > MAX_STATE_ENTRIES:
        newest = sorted(
            processed.items(),
            key=lambda item: (
                (item[1] or {}).get("downloaded_at")
                or (item[1] or {}).get("processed_at")
                or (item[1] or {}).get("uploaded_at")
                or (item[1] or {}).get("failed_at")
                or ""
            ),
            reverse=True,
        )[:MAX_STATE_ENTRIES]
        state["processed"] = dict(newest)

    tmp_path = STATE_FILE.with_suffix(".json.tmp")
    try:
        tmp_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp_path, STATE_FILE)
    except OSError as exc:
        log(f"WARNING: could not save {STATE_FILE.name}: {exc}")

def utc_now_iso():
    """Current UTC time as the ISO timestamp format stored in state.json."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def parse_timestamp(value):
    """Parse a stored UTC ISO timestamp; return None when missing/invalid."""
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)

def seconds_until(timestamp, interval_seconds, now=None):
    """Seconds remaining before `timestamp + interval_seconds`; 0 when due."""
    last = parse_timestamp(timestamp)
    if last is None:
        return 0
    now = now or datetime.now(timezone.utc)
    elapsed = (now - last).total_seconds()
    return max(0, int(interval_seconds - elapsed))

def format_duration(seconds):
    """Render seconds as e.g. '2h 14m' for readable logs."""
    seconds = max(0, int(seconds))
    hours, remainder = divmod(seconds, 3600)
    minutes = remainder // 60
    if hours:
        return f"{hours}h {minutes}m"
    return f"{minutes}m"

def parse_clip_url(raw):
    """Return (clip_id, canonical_url) for a Twitch clip link, else None.

    Accepts clips.twitch.tv/<slug>, twitch.tv/<channel>/clip/<slug>,
    protocol-relative links and links with query strings/fragments.
    """
    if not raw:
        return None

    url = raw.strip()
    if url.startswith("//"):
        url = "https:" + url
    if not re.match(r"^https?://", url, re.IGNORECASE):
        return None

    parts = urlsplit(url)
    host = parts.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    path = parts.path.rstrip("/")

    slug = None
    if host == "clips.twitch.tv":
        slug = path.lstrip("/")
    elif host in ("twitch.tv", "m.twitch.tv"):
        match = CHANNEL_CLIP_RE.match(path)
        if not match:
            return None
        slug = match.group(2)
    else:
        return None

    if not slug or not SLUG_RE.match(slug):
        return None
    return slug, f"https://clips.twitch.tv/{slug}"

def dedupe_clips(pairs):
    """Deduplicate (clip_id, url) pairs, preserving first-seen order."""
    seen = set()
    result = []
    for clip_id, url in pairs:
        if clip_id in seen:
            continue
        seen.add(clip_id)
        result.append((clip_id, url))
    return result

def normalized_clip_id(url):
    """Return the case-insensitive clip id/slug for a Twitch clip URL."""
    parsed = parse_clip_url(url)
    if not parsed:
        return None
    return parsed[0].casefold()

def index_clip_files():
    """Map casefolded clip id -> Path for every clip file in videos/raw/ and videos/ready/."""
    index = {}
    for directory in (RAW_DIR, READY_DIR):
        if not directory.is_dir():
            continue
        for path in directory.iterdir():
            if path.is_file() and path.suffix.lower() in CLIP_EXTENSIONS:
                index.setdefault(path.stem.casefold(), path)
    return index

def index_state_files(state):
    """Map casefolded clip id -> Path for clip files recorded in state.json."""
    index = {}
    processed = state.get("processed")
    if not isinstance(processed, dict):
        return index
    for clip_id, entry in processed.items():
        if not isinstance(entry, dict) or not isinstance(clip_id, str):
            continue
        for key in ("file", "ready_file"):
            relative = entry.get(key)
            if not isinstance(relative, str) or not relative:
                continue
            path = BASE_DIR / relative
            if path.is_file() and path.suffix.lower() in CLIP_EXTENSIONS:
                index.setdefault(clip_id.casefold(), path)
    return index

def build_existing_index(state):
    """Union of clip files on disk (videos/raw/ + videos/ready/) and files recorded in state."""
    index = index_clip_files()
    for clip_id, path in index_state_files(state).items():
        index.setdefault(clip_id, path)
    return index

def partition_manual_urls(pairs, index):
    """Split manual URL pairs into (missing, matched) using the disk index.

    A URL is "missing" when no clip file for its slug exists in videos/raw/, videos/ready/,
    or state.json. Earlier failed/attempted state entries do not count.
    """
    missing = []
    matched = []
    for clip_id, url in pairs:
        existing = index.get(clip_id.casefold())
        if existing is None:
            missing.append((clip_id, url))
        else:
            matched.append((clip_id, url, existing))
    return missing, matched

def scrape_twitchtracker():
    """Scrape the TwitchTracker clips page.

    Returns a list of (clip_id, url) pairs, or None when the page could not
    be fetched (blocked, error, or empty). An empty list means the page was
    fetched but contained no recognizable clip links.
    """
    log(f"Fetching {SOURCE_URL}")
    try:
        response = requests.get(SOURCE_URL, headers=BROWSER_HEADERS, timeout=REQUEST_TIMEOUT)
    except requests.RequestException as exc:
        log(f"ERROR: could not reach TwitchTracker: {exc}")
        return None

    if response.status_code in (403, 429):
        log(f"Blocked by TwitchTracker (HTTP {response.status_code}).")
        return None
    if response.status_code != 200:
        log(f"ERROR: TwitchTracker returned HTTP {response.status_code}.")
        return None
    if not response.text or not response.text.strip():
        log("ERROR: TwitchTracker returned an empty page.")
        return None

    try:
        soup = BeautifulSoup(response.text, "html.parser")
    except Exception as exc:  # defensive: parser failures should not crash the run
        log(f"ERROR: could not parse TwitchTracker HTML: {exc}")
        return None

    pairs = []
    for anchor in soup.find_all("a", href=True):
        parsed = parse_clip_url(anchor["href"])
        if parsed:
            pairs.append(parsed)

    clips = dedupe_clips(pairs)
    log(f"Found {len(clips)} distinct clip link(s) on TwitchTracker.")
    return clips

def load_manual_urls():
    """Read and validate clip links from manual_urls.txt (one per line, '#' comments)."""
    if not MANUAL_URLS_FILE.exists():
        return []

    try:
        lines = MANUAL_URLS_FILE.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        log(f"ERROR: could not read {MANUAL_URLS_FILE.name}: {exc}")
        return []

    pairs = []
    seen = set()
    invalid = 0
    duplicates = 0
    non_twitch = 0
    total = 0
    for line_number, raw_line in enumerate(lines, start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        total += 1
        if not (line.lower().startswith("http://") or line.lower().startswith("https://") or line.startswith("//")):
            invalid += 1
            log(f"SKIP invalid URL (missing scheme) at line {line_number}: {line}")
            continue
        if ("twitch.tv/" not in line.lower()) and ("clips.twitch.tv/" not in line.lower()):
            non_twitch += 1
            log(f"WARN non-Twitch URL at line {line_number}: {line}")
        parsed = parse_clip_url(line)
        if not parsed:
            invalid += 1
            log(f"SKIP unrecognized Twitch clip URL at line {line_number}: {line}")
            continue
        clip_id, url = parsed
        norm = clip_id.casefold()
        if norm in seen:
            duplicates += 1
            log(f"SKIP duplicate manual URL: {url}")
            continue
        seen.add(norm)
        pairs.append((clip_id, url))

    log(f"Manual URL check: {len(pairs)} valid, {duplicates} duplicate, {invalid} invalid, {non_twitch} non-twitch (from {total} line(s)).")
    return pairs

def collect_candidates(processed, state=None):
    """Return the clip pairs worth trying this run.

    Scraped links come first. If none are new, manual_urls.txt is used, and its
    URLs are matched against clip files already in videos/raw/, videos/ready/ and state.json.
    Only manual URLs with no matching clip file are returned, so failed or
    attempted state entries alone never block a missing file from downloading.
    """
    state = state if state is not None else {"processed": processed}
    scraped = scrape_twitchtracker()
    candidates = []

    if scraped is None:
        log(f"Scrape unavailable; using {MANUAL_URLS_FILE.name} if it has new clips.")
    elif scraped:
        new_scraped = [(clip_id, url) for clip_id, url in scraped if clip_id not in processed]
        log(f"{len(new_scraped)} of {len(scraped)} scraped clip(s) not in state.json.")
        candidates.extend(new_scraped)

    if candidates:
        return dedupe_clips(candidates)

    manual = load_manual_urls()
    if not manual:
        return []

    index = build_existing_index(state)
    missing, matched = partition_manual_urls(manual, index)
    log(
        f"{MANUAL_URLS_FILE.name}: {len(matched)} URL(s) already on disk "
        f"(videos/raw/ or videos/ready/), {len(missing)} URL(s) genuinely missing."
    )
    for clip_id, _url, path in matched:
        log(f"  matched existing file: {clip_id} -> {path.relative_to(BASE_DIR).as_posix()}")

    return dedupe_clips(missing)

def yt_dlp_command():
    """Prefer the module installed in this venv, fall back to a PATH binary."""
    try:
        import yt_dlp  # noqa: F401  (presence check only)

        return [sys.executable, "-m", "yt_dlp"]
    except ImportError:
        executable = shutil.which("yt-dlp")
        if executable:
            return [executable]
    return None


def stop_process(process):
    """Stop a process and everything it started; ffmpeg would otherwise keep running."""
    if process.poll() is None:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True, creationflags=CREATE_NO_WINDOW)
        else:
            process.kill()


def run_tool(command, timeout):
    """Run a command and return (exit code, output lines). Nothing is left running after the timeout."""
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    try:
        output, _ = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        stop_process(process)
        try:
            process.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            pass
        raise
    return process.returncode, [line for line in output.splitlines() if line.strip()]


def failure_reason(lines, default):
    return next((line for line in reversed(lines) if "ERROR" in line), lines[-1] if lines else default).strip()


def cleanup_partial_files(clip_id):
    """Remove leftover partial yt-dlp files for a clip after a failure."""
    for leftover in list(RAW_DIR.glob(f"{clip_id}.*")) + list(RAW_DIR.glob(f"{clip_id}.part*")):
        if leftover.name.endswith(".part") or leftover.name.endswith(".ytdl"):
            leftover.unlink(missing_ok=True)
        elif leftover.is_file() and leftover.stat().st_size == 0:
            leftover.unlink(missing_ok=True)

def save_clip_details(clip_id, url, details_path):
    """Keep the clip's title, streamer and game for the Ready to post page."""
    try:
        if details_path.exists():
            try:
                from posting import save_source
            except ImportError:
                from scripts.posting import save_source
            save_source(clip_id, json.loads(details_path.read_text(encoding="utf-8").splitlines()[0]), url)
    except (OSError, ValueError, IndexError) as exc:
        log(f"WARNING: could not save the title for {clip_id} ({exc}).")
    finally:
        details_path.unlink(missing_ok=True)

def download_clip(clip_id, url, sections=None):
    """Download one clip/segment source into videos/raw/.

    For Twitch VOD / YouTube URLs, downloads ONLY highlight sections
    (no full-VOD fallback). Manual clip URLs are downloaded whole.
    Returns (path, None) on success or (None, error_message) on failure.
    """
    if is_twitch_vod(url) or is_youtube_video(url):
        if not sections:
            try:
                from highlights import find_candidates
                candidates = find_candidates(url)
            except Exception as exc:
                return None, f"highlight detection failed ({exc})"
            sections = []
            for c in (candidates or []):
                try:
                    s = float(c.get("start", 0.0))
                    e = float(c.get("end", 0.0))
                except (TypeError, ValueError):
                    continue
                if e > s:
                    sections.append((s, e))
        if not sections:
            return None, "no highlight sections found (refusing full VOD download)"
        sections = sections[:3]
        return download_vod_segments(url, sections, clip_id)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    target = RAW_DIR / f"{clip_id}.mp4"
    if target.exists() and target.stat().st_size > 0:
        log(f"File already exists, reusing: {target.name}")
        return target, None

    base_cmd = yt_dlp_command()
    if not base_cmd:
        message = "yt-dlp is not installed and no yt-dlp executable was found"
        log(f"ERROR: {message}")
        return None, message

    log(f"Downloading {url}")
    details_path = RAW_DIR / f"_{clip_id}.details"
    details_path.unlink(missing_ok=True)
    command = base_cmd + [
        "--print-to-file",
        "%(.{title,channel,categories,webpage_url})j",
        str(details_path),
        "--no-playlist",
        "--no-warnings",
        "--retries",
        "3",
        "--fragment-retries",
        "3",
        "--merge-output-format",
        "mp4",
        "-o",
        str(RAW_DIR / f"{clip_id}.%(ext)s"),
        url,
    ]

    try:
        code, detail = run_tool(command, DOWNLOAD_TIMEOUT)
        save_clip_details(clip_id, url, details_path)
    except subprocess.TimeoutExpired:
        log(f"ERROR: download timed out for {clip_id}")
        details_path.unlink(missing_ok=True)
        cleanup_partial_files(clip_id)
        return None, "download timed out"
    except OSError as exc:
        log(f"ERROR: could not run yt-dlp ({exc})")
        return None, f"could not run yt-dlp ({exc})"

    if code != 0:
        tail = " | ".join(detail[-3:]) if detail else "no output"
        log(f"ERROR: yt-dlp failed for {clip_id}: {tail}")
        cleanup_partial_files(clip_id)
        return None, failure_reason(detail, "download failed")

    produced = target if target.exists() else None
    if produced is None:
        matches = sorted(RAW_DIR.glob(f"{clip_id}.*"))
        produced = matches[0] if matches else None
    if produced is None or produced.stat().st_size == 0:
        log(f"ERROR: yt-dlp finished but no file was found for {clip_id}")
        cleanup_partial_files(clip_id)
        return None, "yt-dlp finished but produced no file"

    log(f"Saved {produced.name} ({produced.stat().st_size / 1024:.0f} KB)")
    return produced, None


def _ffmpeg_on_path():
    """Return True if ffmpeg/ffprobe are available on PATH."""
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


def build_segment_download_command(output_path, url, start, end, formats=FAST_FORMATS):
    """Build the yt-dlp command that downloads only start-end (seconds) of a video."""
    base_cmd = yt_dlp_command()
    if not base_cmd:
        return None
    return base_cmd + [
        "--no-playlist",
        "--no-warnings",
        "--retries", "3",
        "--fragment-retries", "3",
        "-N", "4",
        "-S", formats,
        "--download-sections", f"*{start:.3f}-{end:.3f}",
        "--force-keyframes-at-cuts",
        "--merge-output-format", "mp4",
        "-o", str(output_path),
        url,
    ]


def download_section(url, start, end, target):
    """Download start-end of a long video to target. Returns None, or an error message."""
    if not _ffmpeg_on_path():
        return "ffmpeg/ffprobe not found on PATH; cannot download VOD segments."
    data_dir = BASE_DIR / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="part_", dir=data_dir, ignore_cleanup_errors=True) as folder:
        output = Path(folder) / "part.mp4"
        error = "segment download failed"
        for attempt in range(DOWNLOAD_ATTEMPTS):
            formats = BACKUP_FORMATS if attempt == DOWNLOAD_ATTEMPTS - 1 else FAST_FORMATS
            command = build_segment_download_command(output, url, start, end, formats)
            if command is None:
                return "yt-dlp is not installed and no yt-dlp executable was found"
            try:
                code, detail = run_tool(command, DOWNLOAD_TIMEOUT + 4 * (end - start))
            except subprocess.TimeoutExpired:
                return "segment download timed out"
            except OSError as exc:
                return f"could not run yt-dlp ({exc})"
            if code == 0 and output.is_file() and output.stat().st_size > 0:
                target.parent.mkdir(parents=True, exist_ok=True)
                os.replace(output, target)
                return None
            error = failure_reason(detail, error)
            log(f"Attempt {attempt + 1} failed: {error}")
        return error


def download_vod_segments(source_url, sections, clip_id):
    """Download the highlighted sections of a Twitch VOD / YouTube video, one file each.

    A single section is saved as <clip_id>.mp4, several as <clip_id>_<start>-<end>.mp4.
    Returns (first path, None) on success or (None, error_message) on failure.
    """
    wanted = []
    for section in sections or []:
        start, end = section if section else (None, None)
        if start is not None and end is not None and float(end) > max(0.0, float(start)):
            wanted.append((max(0.0, float(start)), float(end)))
    if not wanted:
        message = "no highlight sections provided; refusing full VOD download"
        log(f"ERROR: {message}")
        return None, message

    saved, error = [], None
    for start, end in wanted:
        name = clip_id if len(wanted) == 1 else f"{clip_id}_{start:.0f}-{end:.0f}"
        target = RAW_DIR / f"{name}.mp4"
        if target.exists() and target.stat().st_size > 0:
            log(f"File already exists, reusing: {target.name}")
            saved.append(target)
            continue
        log(f"Downloading {start:.0f}s-{end:.0f}s of {source_url}")
        problem = download_section(source_url, start, end, target)
        if problem:
            error = problem
            log(f"ERROR: {problem}")
        else:
            log(f"Saved {target.name} ({target.stat().st_size / 1024:.0f} KB)")
            saved.append(target)
    return (saved[0], None) if saved else (None, error)


def is_twitch_vod(url):
    """Return True if url is a twitch.tv/videos/<id> VOD link."""
    return bool(VOD_URL_RE.search(url or ""))


def is_youtube_video(url):
    """Return True if url is a YouTube watch/shorts link."""
    return bool(YOUTUBE_VIDEO_RE.search(url or ""))


def find_state_key(processed, clip_id):
    """Return the existing state key for clip_id, comparing case-insensitively."""
    if clip_id in processed:
        return clip_id
    folded = clip_id.casefold()
    for key in processed:
        if isinstance(key, str) and key.casefold() == folded:
            return key
    return None

def main():
    state = load_state()
    processed = state["processed"]

    # If the first argument is a VOD/YouTube URL, run segment-only ingestion.
    if len(sys.argv) > 1 and sys.argv[1].strip():
        first = sys.argv[1].strip()
        if is_twitch_vod(first) or is_youtube_video(first):
            print(f"Twitch VOD / YouTube URL detected: {first}")
            print("Auto-detecting highlight sections (no full VOD download)...")
            sections = None
            sections_input = input("Optional manual sections override (e.g. 120-165,300-340) or Enter: ").strip()
            if sections_input:
                pairs = []
                for part in sections_input.split(","):
                    part = part.strip()
                    if "-" in part:
                        a, b = part.split("-", 1)
                        try:
                            pairs.append((float(a.strip()), float(b.strip())))
                        except ValueError:
                            pass
                if pairs:
                    sections = pairs
                else:
                    log("No valid manual sections provided; falling back to auto-detect.")
            clip_id = f"vod_{(VOD_URL_RE.search(first) or YOUTUBE_VIDEO_RE.search(first)).group(1)}"
            path, error = download_clip(clip_id, first, sections=sections)
            if path is None:
                log(f"FAILED: {error}")
                raise SystemExit(1)
            processed = state.setdefault("processed", {})
            entry = processed.setdefault(clip_id, {})
            entry.update({"url": first, "source": "vod_segment", "downloaded_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
            save_state(state)
            print(f"Saved: {path}")
            return
        else:
            log(f"Ignored non-VOD/non-YouTube URL argument: {first}")

    # Original TwitchTracker + manual_urls flow continues unchanged below.
    candidates = collect_candidates(processed, state)
    if not candidates:
        log("No new clips found.")
        return

    log(f"{len(candidates)} missing clip(s) to try; stopping after one downloads.")
    attempted = 0
    for clip_id, url in candidates:
        attempted += 1
        path, error = download_clip(clip_id, url)
        state_key = find_state_key(processed, clip_id) or clip_id
        if path is not None:
            processed[state_key] = {
                "url": url,
                "file": str(path.relative_to(BASE_DIR)).replace("\\", "/"),
                "downloaded_at": utc_now_iso(),
            }
            state["last_fetch_at"] = utc_now_iso()
            save_state(state)
            log(f"Done. Downloaded {clip_id}; state.json updated.")
            return

        entry = processed.get(state_key)
        if not isinstance(entry, dict) or not entry.get("file"):
            processed[state_key] = {
                "url": url,
                "status": "failed",
                "error": error or "download failed",
                "failed_at": utc_now_iso(),
            }
        else:
            entry["last_error"] = error or "download failed"
            entry["last_failed_at"] = utc_now_iso()
        save_state(state)
        log(f"Recorded {clip_id} as failed; trying the next clip.")

    log(f"No more candidates left; {attempted} clip(s) attempted, none downloaded.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        raise SystemExit(130)
    except SystemExit:
        raise
    except BaseException:
        traceback.print_exc()
        raise SystemExit(1)
