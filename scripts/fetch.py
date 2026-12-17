#!/usr/bin/env python3
r"""Step 1 - fetch new Valorant clips from TwitchTracker.

Run with:
    .venv\Scripts\python.exe scripts\fetch.py

Flow:
  1. Scrape https://twitchtracker.com/games/516575/clips and collect direct
     Twitch clip links (clips.twitch.tv/<slug> or twitch.tv/<channel>/clip/<slug>).
  2. Deduplicate links and, when falling back, compare manual_urls.txt against
     the clip files already present in raw/ and ready/. A URL is "new" only if
     no matching clip file exists, even if state.json records an earlier
     failed/attempted download.
  3. Try the missing clips in order until one downloads into raw/ with yt-dlp.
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
import traceback
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import requests
from bs4 import BeautifulSoup

# --- Paths (project root is the parent of scripts/) -------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "raw"
READY_DIR = BASE_DIR / "ready"
STATE_FILE = BASE_DIR / "data" / "state.json"
MANUAL_URLS_FILE = BASE_DIR / "config" / "manual_urls.txt"

# File extensions that represent an actual downloaded/rendered clip.
CLIP_EXTENSIONS = (".mp4", ".mkv", ".webm", ".mov")

# --- Scrape settings --------------------------------------------------------
SOURCE_URL = "https://twitchtracker.com/games/516575/clips"
REQUEST_TIMEOUT = 30
DOWNLOAD_TIMEOUT = 300  # seconds per yt-dlp call
MAX_STATE_ENTRIES = 1000  # trim state.json so it does not grow forever

# A normal desktop browser UA; TwitchTracker rejects obvious bot requests.
BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)
BROWSER_HEADERS = {
    "User-Agent": BROWSER_UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

# clips.twitch.tv/<slug> or twitch.tv/<channel>/clip/<slug>
SLUG_RE = re.compile(r"^[A-Za-z0-9_-]+$")
CHANNEL_CLIP_RE = re.compile(r"^/([A-Za-z0-9_]+)/clip/([A-Za-z0-9_-]+)$")


def log(message):
    """Tiny timestamped logger so scheduled runs stay readable."""
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {message}", flush=True)


# --- State ------------------------------------------------------------------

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
        # Keep only the newest entries so the file stays small over time.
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


# --- Clip URL handling ------------------------------------------------------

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
    # Twitch clip ids are case-sensitive, so keep the original casing.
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


# --- Existing-file matching -------------------------------------------------

def normalized_clip_id(url):
    """Return the case-insensitive clip id/slug for a Twitch clip URL."""
    parsed = parse_clip_url(url)
    if not parsed:
        return None
    return parsed[0].casefold()


def index_clip_files():
    """Map casefolded clip id -> Path for every clip file in raw/ and ready/."""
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
    """Union of clip files on disk (raw/ + ready/) and files recorded in state."""
    index = index_clip_files()
    for clip_id, path in index_state_files(state).items():
        index.setdefault(clip_id, path)
    return index


def partition_manual_urls(pairs, index):
    """Split manual URL pairs into (missing, matched) using the disk index.

    A URL is "missing" when no clip file for its slug exists in raw/, ready/,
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


# --- Sources ----------------------------------------------------------------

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
    URLs are matched against clip files already in raw/, ready/ and state.json.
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

    # No usable scraped clips: fall back to manual_urls.txt with disk matching.
    manual = load_manual_urls()
    if not manual:
        return []

    index = build_existing_index(state)
    missing, matched = partition_manual_urls(manual, index)
    log(
        f"{MANUAL_URLS_FILE.name}: {len(matched)} URL(s) already on disk "
        f"(raw/ or ready/), {len(missing)} URL(s) genuinely missing."
    )
    for clip_id, _url, path in matched:
        log(f"  matched existing file: {clip_id} -> {path.relative_to(BASE_DIR).as_posix()}")

    return dedupe_clips(missing)


# --- Download ---------------------------------------------------------------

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


def cleanup_partial_files(clip_id):
    """Remove leftover partial yt-dlp files for a clip after a failure."""
    for leftover in list(RAW_DIR.glob(f"{clip_id}.*")) + list(RAW_DIR.glob(f"{clip_id}.part*")):
        # Keep a complete .mp4; drop .part/.ytdl/zero-byte fragments.
        if leftover.name.endswith(".part") or leftover.name.endswith(".ytdl"):
            leftover.unlink(missing_ok=True)
        elif leftover.is_file() and leftover.stat().st_size == 0:
            leftover.unlink(missing_ok=True)


def download_clip(clip_id, url):
    """Download one clip into raw/.

    Returns (path, None) on success or (None, error_message) on failure. Any
    yt-dlp failure (removed clip, private clip, network error, timeout) is
    logged and reported to the caller, which decides whether to try the next
    candidate. Partial/leftover files are removed so a retry starts clean.
    """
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
    command = base_cmd + [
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
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=DOWNLOAD_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        log(f"ERROR: download timed out for {clip_id}")
        cleanup_partial_files(clip_id)
        return None, "download timed out"
    except OSError as exc:
        log(f"ERROR: could not run yt-dlp ({exc})")
        return None, f"could not run yt-dlp ({exc})"

    if result.returncode != 0:
        # Show only the tail of stderr; yt-dlp can be very verbose.
        detail = (result.stderr or result.stdout or "").strip().splitlines()
        tail = " | ".join(detail[-3:]) if detail else "no output"
        log(f"ERROR: yt-dlp failed for {clip_id}: {tail}")
        cleanup_partial_files(clip_id)
        # yt-dlp's last stderr line is usually the reason, e.g.
        # "This clip is no longer available".
        reason = detail[-1] if detail else "download failed"
        return None, reason

    # yt-dlp may report success while writing a different extension.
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


# --- Main -------------------------------------------------------------------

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

        # Record the failure so the reason is visible, but do not let it stop
        # the loop: the next missing clip is tried immediately.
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
        # Print the full traceback so run.bat captures it in logs/pipeline.log.
        traceback.print_exc()
        raise SystemExit(1)
