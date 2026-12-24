from __future__ import annotations

import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import requests
from bs4 import BeautifulSoup

from ..config import (
    BASE_DIR,
    MANUAL_URLS_FILE,
    RAW_DIR,
    READY_DIR,
    find_state_key,
    load_state,
    log,
    save_state,
)

CLIP_EXTENSIONS = (".mp4", ".mkv", ".webm", ".mov")
SOURCE_URL = "https://twitchtracker.com/games/516575/clips"
REQUEST_TIMEOUT = 30
DOWNLOAD_TIMEOUT = 300
SLUG_RE = re.compile(r"^[A-Za-z0-9_-]+$")
CHANNEL_CLIP_RE = re.compile(r"^/([A-Za-z0-9_]+)/clip/([A-Za-z0-9_-]+)$")
VOD_URL_RE = re.compile(r"twitch\.tv/videos/(\d+)", re.IGNORECASE)
YOUTUBE_VIDEO_RE = re.compile(
    r"(?:youtube\.com/watch\?v=|youtu\.be/)([A-Za-z0-9_-]{6,})", re.IGNORECASE
)
BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def is_twitch_vod(url: str) -> bool:
    return bool(VOD_URL_RE.search(url or ""))


def is_youtube_video(url: str) -> bool:
    return bool(YOUTUBE_VIDEO_RE.search(url or ""))


def is_url(value: str) -> bool:
    text = (value or "").strip()
    if text.startswith("//"):
        text = "https:" + text
    return bool(re.match(r"^https?://", text, re.IGNORECASE))


def is_local_file(value: str) -> bool:
    candidate = Path((value or "").strip().strip('"'))
    if not candidate.is_absolute():
        candidate = (BASE_DIR / candidate).resolve()
    return candidate.is_file() and candidate.suffix.lower() in CLIP_EXTENSIONS + (".avi", ".m4v")


def normalize_source(source: str) -> tuple[str, str]:
    """Return (kind, normalized_value) for a local file or remote URL."""
    text = (source or "").strip().strip('"')
    if not text:
        raise ValueError("Empty source")
    if is_local_file(text):
        path = Path(text)
        if not path.is_absolute():
            path = (BASE_DIR / path).resolve()
        return "local", str(path)
    if not is_url(text):
        raise ValueError(f"Not a local file or URL: {text}")
    if text.startswith("//"):
        text = "https:" + text
    if is_twitch_vod(text) or is_youtube_video(text):
        return "vod", text
    parsed = parse_clip_url(text)
    if parsed:
        return "clip", parsed[1]
    return "url", text


def parse_clip_url(raw: str) -> tuple[str, str] | None:
    if not raw:
        return None
    url = raw.strip()
    if url.startswith("//"):
        url = "https:" + url
    if not re.match(r"^https?://", url, re.IGNORECASE):
        return None
    parts = urlsplit(url)
    host = parts.netloc.lower().removeprefix("www.")
    path = parts.path.rstrip("/")
    slug = None
    if host == "clips.twitch.tv":
        slug = path.lstrip("/")
    elif host in ("twitch.tv", "m.twitch.tv"):
        match = CHANNEL_CLIP_RE.match(path)
        if match:
            slug = match.group(2)
    else:
        return None
    if not slug or not SLUG_RE.match(slug):
        return None
    return slug, f"https://clips.twitch.tv/{slug}"


def dedupe_clips(pairs: list[tuple[str, str]]) -> list[tuple[str, str]]:
    seen: set[str] = set()
    out: list[tuple[str, str]] = []
    for clip_id, url in pairs:
        if clip_id in seen:
            continue
        seen.add(clip_id)
        out.append((clip_id, url))
    return out


def normalized_clip_id(url: str) -> str | None:
    parsed = parse_clip_url(url)
    return parsed[0].casefold() if parsed else None


def index_clip_files() -> dict[str, Path]:
    index: dict[str, Path] = {}
    for directory in (RAW_DIR, READY_DIR):
        if not directory.is_dir():
            continue
        for path in directory.iterdir():
            if path.is_file() and path.suffix.lower() in CLIP_EXTENSIONS:
                index.setdefault(path.stem.casefold(), path)
    return index


def index_state_files(state: dict) -> dict[str, Path]:
    index: dict[str, Path] = {}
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


def build_existing_index(state: dict) -> dict[str, Path]:
    index = index_clip_files()
    for clip_id, path in index_state_files(state).items():
        index.setdefault(clip_id, path)
    return index


def partition_manual_urls(
    pairs: list[tuple[str, str]], index: dict[str, Path]
) -> tuple[list[tuple[str, str]], list[tuple[str, str, Path]]]:
    missing: list[tuple[str, str]] = []
    matched: list[tuple[str, str, Path]] = []
    for clip_id, url in pairs:
        existing = index.get(clip_id.casefold())
        if existing is None:
            missing.append((clip_id, url))
        else:
            matched.append((clip_id, url, existing))
    return missing, matched


def scrape_twitchtracker() -> list[tuple[str, str]] | None:
    log(f"Fetching {SOURCE_URL}")
    try:
        response = requests.get(SOURCE_URL, headers=BROWSER_HEADERS, timeout=REQUEST_TIMEOUT)
    except requests.RequestException as exc:
        log(f"ERROR: could not reach TwitchTracker: {exc}")
        return None
    if response.status_code in (403, 429):
        log(f"Blocked by TwitchTracker (HTTP {response.status_code}).")
        return None
    if response.status_code != 200 or not response.text.strip():
        log(f"ERROR: TwitchTracker returned HTTP {response.status_code} or empty page.")
        return None
    try:
        soup = BeautifulSoup(response.text, "html.parser")
    except Exception as exc:
        log(f"ERROR: could not parse TwitchTracker HTML: {exc}")
        return None
    pairs = [parsed for anchor in soup.find_all("a", href=True) if (parsed := parse_clip_url(anchor["href"]))]
    clips = dedupe_clips(pairs)
    log(f"Found {len(clips)} distinct clip link(s) on TwitchTracker.")
    return clips


def load_manual_urls() -> list[tuple[str, str]]:
    if not MANUAL_URLS_FILE.exists():
        return []
    try:
        lines = MANUAL_URLS_FILE.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        log(f"ERROR: could not read {MANUAL_URLS_FILE.name}: {exc}")
        return []
    pairs: list[tuple[str, str]] = []
    seen: set[str] = set()
    for line_number, raw_line in enumerate(lines, start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if not is_url(line):
            log(f"SKIP invalid URL at line {line_number}: {line}")
            continue
        parsed = parse_clip_url(line)
        if not parsed:
            log(f"SKIP unrecognized clip URL at line {line_number}: {line}")
            continue
        clip_id, url = parsed
        norm = clip_id.casefold()
        if norm in seen:
            continue
        seen.add(norm)
        pairs.append((clip_id, url))
    log(f"Manual URL check: {len(pairs)} valid link(s).")
    return pairs


def collect_candidates(processed: dict, state: dict | None = None) -> list[tuple[str, str]]:
    state = state if state is not None else {"processed": processed}
    scraped = scrape_twitchtracker()
    candidates: list[tuple[str, str]] = []
    if scraped is None:
        log(f"Scrape unavailable; using {MANUAL_URLS_FILE.name}.")
    elif scraped:
        candidates.extend(
            (clip_id, url) for clip_id, url in scraped
            if find_state_key(processed, clip_id) is None
        )
    if candidates:
        return dedupe_clips(candidates)
    manual = load_manual_urls()
    if not manual:
        return []
    missing, matched = partition_manual_urls(manual, build_existing_index(state))
    log(
        f"{MANUAL_URLS_FILE.name}: {len(matched)} URL(s) already on disk, "
        f"{len(missing)} URL(s) missing."
    )
    return dedupe_clips(missing)


def yt_dlp_command() -> list[str] | None:
    try:
        import yt_dlp  # noqa: F401

        return [sys.executable, "-m", "yt_dlp"]
    except ImportError:
        executable = shutil.which("yt-dlp")
        return [executable] if executable else None


def cleanup_partial_files(clip_id: str) -> None:
    for leftover in list(RAW_DIR.glob(f"{clip_id}.*")):
        name = leftover.name.lower()
        if name.endswith((".part", ".ytdl")) or (leftover.is_file() and leftover.stat().st_size == 0):
            leftover.unlink(missing_ok=True)


def import_local_file(source: str, target_name: str | None = None) -> Path:
    path = Path(source)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    name = target_name or path.stem
    target = RAW_DIR / f"{name}{path.suffix.lower()}"
    if target.resolve() == path.resolve():
        return target
    counter = 1
    while target.exists():
        target = RAW_DIR / f"{name}_{counter}{path.suffix.lower()}"
        counter += 1
    shutil.copy2(path, target)
    log(f"Imported local file: {path.name} -> {target.name}")
    return target


def build_segment_download_command(output_path: Path, url: str, sections: list[tuple[float, float]]) -> list[str] | None:
    base_cmd = yt_dlp_command()
    if not base_cmd:
        return None
    sections_str = ",".join(f"*{s:.3f}-{e:.3f}" for s, e in sections)
    return base_cmd + [
        "--no-playlist",
        "--no-warnings",
        "--retries", "3",
        "--fragment-retries", "3",
        "--download-sections", sections_str,
        "--force-keyframes-at-cuts",
        "--write-info-json",
        "--merge-output-format", "mp4",
        "-o", str(output_path),
        url,
    ]


def download_clip(clip_id: str, url: str, sections: list[tuple[float, float]] | None = None) -> tuple[Path | None, str | None]:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    target = RAW_DIR / f"{clip_id}.mp4"
    if target.exists() and target.stat().st_size > 0:
        log(f"File already exists, reusing: {target.name}")
        return target, None

    if (is_twitch_vod(url) or is_youtube_video(url)) and not sections:
        from .highlights import find_candidates

        try:
            candidates = find_candidates(url)
        except Exception as exc:
            return None, f"highlight detection failed ({exc})"
        sections = [
            (float(c["start"]), float(c["end"]))
            for c in (candidates or [])
            if float(c.get("end", 0)) > float(c.get("start", 0))
        ][:3]
        if not sections:
            return None, "no highlight sections found (refusing full VOD download)"
        return download_vod_segments(url, sections, clip_id)

    base_cmd = yt_dlp_command()
    if not base_cmd:
        return None, "yt-dlp is not installed and no yt-dlp executable was found"

    command = base_cmd + [
        "--no-playlist",
        "--no-warnings",
        "--retries", "3",
        "--fragment-retries", "3",
        "--merge-output-format", "mp4",
        "-o", str(RAW_DIR / f"{clip_id}.%(ext)s"),
        url,
    ]
    log(f"Downloading {url}")
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=DOWNLOAD_TIMEOUT)
    except subprocess.TimeoutExpired:
        cleanup_partial_files(clip_id)
        return None, "download timed out"
    except OSError as exc:
        return None, f"could not run yt-dlp ({exc})"

    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip().splitlines()
        cleanup_partial_files(clip_id)
        return None, detail[-1] if detail else "download failed"

    produced = target if target.exists() else next(iter(sorted(RAW_DIR.glob(f"{clip_id}.*"))), None)
    if produced is None or produced.stat().st_size == 0:
        cleanup_partial_files(clip_id)
        return None, "yt-dlp finished but produced no file"
    log(f"Saved {produced.name} ({produced.stat().st_size / 1024:.0f} KB)")
    return produced, None


def download_vod_segments(source_url: str, sections: list[tuple[float, float]], clip_id: str) -> tuple[Path | None, str | None]:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    target = RAW_DIR / f"{clip_id}.mp4"
    if target.exists() and target.stat().st_size > 0:
        log(f"File already exists, reusing: {target.name}")
        return target, None
    from .binaries import require_binaries

    try:
        require_binaries()
    except RuntimeError as exc:
        return None, str(exc)
    normalized = [
        (max(0.0, float(start)), float(end))
        for start, end in (sections or [])
        if start is not None and end is not None and float(end) > float(start)
    ]
    if not normalized:
        return None, "no highlight sections provided; refusing full VOD download"
    command = build_segment_download_command(target, source_url, normalized)
    if command is None:
        return None, "yt-dlp is not installed and no yt-dlp executable was found"
    log(f"Downloading segment(s) for {clip_id} from {source_url}")
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=DOWNLOAD_TIMEOUT)
    except subprocess.TimeoutExpired:
        cleanup_partial_files(clip_id)
        return None, "segment download timed out"
    except OSError as exc:
        return None, f"could not run yt-dlp ({exc})"
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip().splitlines()
        cleanup_partial_files(clip_id)
        return None, f"segment download failed: {detail[-1] if detail else 'no output'}"
    produced = target if target.exists() else next(iter(sorted(RAW_DIR.glob(f"{clip_id}.*"))), None)
    if produced is None or produced.stat().st_size == 0:
        cleanup_partial_files(clip_id)
        return None, "yt-dlp finished but produced no file"
    log(f"Saved {produced.name} ({produced.stat().st_size / 1024:.0f} KB)")
    return produced, None


def fetch_one(source: str, *, sections: list[tuple[float, float]] | None = None) -> tuple[Path | None, str | None]:
    """Fetch a local file, clip URL, or VOD/YouTube URL into videos/raw/."""
    try:
        kind, value = normalize_source(source)
    except ValueError as exc:
        return None, str(exc)
    if kind == "local":
        return import_local_file(value), None
    if kind == "clip":
        clip_id, url = parse_clip_url(value)
        return download_clip(clip_id, url)
    match = VOD_URL_RE.search(value)
    clip_id = f"vod_{match.group(1) if match else abs(hash(value)) % 10**8}"
    return download_clip(clip_id, value, sections=sections)


def record_fetch(clip_id: str, url: str, path: Path, source_kind: str) -> None:
    state = load_state()
    processed = state.setdefault("processed", {})
    key = find_state_key(processed, clip_id) or clip_id
    processed[key] = {
        "url": url,
        "file": str(path.relative_to(BASE_DIR)).replace("\\", "/"),
        "source": source_kind,
        "downloaded_at": utc_now_iso(),
    }
    state["last_fetch_at"] = utc_now_iso()
    save_state(state)


def run_auto_fetch(*, stop_after_one: bool = True) -> list[Path]:
    state = load_state()
    processed = state.setdefault("processed", {})
    candidates = collect_candidates(processed, state)
    if not candidates:
        log("No new clips found.")
        return []
    downloaded: list[Path] = []
    log(f"{len(candidates)} missing clip(s) to try.")
    for clip_id, url in candidates:
        path, error = download_clip(clip_id, url)
        key = find_state_key(processed, clip_id) or clip_id
        if path is not None:
            processed[key] = {
                "url": url,
                "file": str(path.relative_to(BASE_DIR)).replace("\\", "/"),
                "source": "manual",
                "downloaded_at": utc_now_iso(),
            }
            state["last_fetch_at"] = utc_now_iso()
            save_state(state)
            log(f"Done. Downloaded {clip_id}; state.json updated.")
            downloaded.append(path)
            if stop_after_one:
                break
        else:
            entry = processed.get(key)
            if not isinstance(entry, dict) or not entry.get("file"):
                processed[key] = {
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
    return downloaded


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1].strip():
        path, error = fetch_one(sys.argv[1])
        if path is None:
            log(f"FAILED: {error}")
            return 1
        print(f"Saved: {path}")
        return 0
    run_auto_fetch()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
