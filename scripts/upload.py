#!/usr/bin/env python3
r"""Step 3 - upload a finished clip to YouTube (YouTube Data API v3).

Run with:
    .venv\Scripts\python.exe scripts\upload.py
    .venv\Scripts\python.exe scripts\upload.py --file ready\\clip.mp4 --title "..." --no-cooldown

Flow:
  1. Optionally enforce a 3-hour cooldown (last_upload_at in state.json). Use
     --no-cooldown to bypass for manual/interactive uploads.
  2. Pick a target video: --file if provided, else the first ready/*.mp4 not yet
     uploaded per state.json.
  3. Upload via videos.insert (resumable), reusing token.json (OAuth Desktop
     client flow; created from client_secrets.json on first run).
  4. Record youtube_video_id/uploaded_at in state.json; advance last_upload_at
     only on successful upload.

Optional config.json keys:
    youtube_client_secrets   "client_secrets.json"
    youtube_token            "token.json"
    youtube_privacy_status   "public"   # public / unlisted / private
    youtube_category_id      "20"       # 20 = Gaming
    youtube_title_template   "{channel} - {title}"
    youtube_description      "..."
"""

import argparse
import json
import sys
import traceback
from pathlib import Path

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

# Reuse paths, logging and state helpers from fetch.py so every step agrees on
# state.json's shape and trimming rules.
try:
    from fetch import (
        BASE_DIR,
        format_duration,
        load_state,
        log,
        save_state,
        seconds_until,
        utc_now_iso,
    )
except ImportError:
    from scripts.fetch import (
        BASE_DIR,
        format_duration,
        load_state,
        log,
        save_state,
        seconds_until,
        utc_now_iso,
    )

READY_DIR = BASE_DIR / "ready"
CONFIG_FILE = BASE_DIR / "config" / "config.json"

UPLOAD_INTERVAL_SECONDS = 3 * 60 * 60  # 10800 seconds between uploads
UPLOAD_SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
UPLOAD_CHUNK_SIZE = 4 * 1024 * 1024  # resumable upload chunk size
DEFAULT_TITLE_TEMPLATE = "{channel} - {title}"
DEFAULT_DESCRIPTION = "Valorant clip. #valorant #shorts"
DEFAULT_CATEGORY_ID = "20"  # Gaming
DEFAULT_PRIVACY = "public"


# --- Config -----------------------------------------------------------------

def load_options():
    """Read optional YouTube settings from config.json, with defaults."""
    file_config = {}
    if CONFIG_FILE.exists():
        try:
            parsed = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(parsed, dict):
                file_config = parsed
        except (OSError, json.JSONDecodeError) as exc:
            log(f"WARNING: could not read {CONFIG_FILE.name} ({exc}); using defaults.")

    def pick_str(key, default):
        value = file_config.get(key)
        return value.strip() if isinstance(value, str) and value.strip() else default

    def resolve_path_setting(value, default_name):
        name = value.strip() if isinstance(value, str) and value.strip() else default_name
        p = Path(name)
        if p.is_absolute():
            return p
        # Prefer config/ for secrets, but also accept project root for backward compat.
        candidate = BASE_DIR / name
        if candidate.exists():
            return candidate
        config_candidate = BASE_DIR / "config" / name
        if config_candidate.exists():
            return config_candidate
        # Default new location for secrets/tokens is project root unless placed in config/.
        return candidate

    privacy = pick_str("youtube_privacy_status", DEFAULT_PRIVACY).lower()
    if privacy not in ("public", "unlisted", "private"):
        log(f"WARNING: invalid youtube_privacy_status {privacy!r}; using {DEFAULT_PRIVACY}.")
        privacy = DEFAULT_PRIVACY

    client_name = pick_str("youtube_client_secrets", "client_secrets.json")
    token_name = pick_str("youtube_token", "token.json")
    return {
        "client_secrets": resolve_path_setting(client_name, "client_secrets.json"),
        "token": resolve_path_setting(token_name, "token.json"),
        "privacy": privacy,
        "category_id": pick_str("youtube_category_id", DEFAULT_CATEGORY_ID),
        "title_template": pick_str("youtube_title_template", DEFAULT_TITLE_TEMPLATE),
        "description": pick_str("youtube_description", DEFAULT_DESCRIPTION),
        "review_only": bool(file_config.get("upload_review_only", False)),
    }


# --- Auth -------------------------------------------------------------------

def get_credentials(options):
    """Return valid YouTube credentials, running the OAuth flow if needed."""
    token_path = options["token"]
    creds = None

    if token_path.exists():
        try:
            creds = Credentials.from_authorized_user_file(str(token_path), UPLOAD_SCOPES)
        except (OSError, ValueError) as exc:
            log(f"WARNING: could not read {token_path.name} ({exc}); re-authenticating.")

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            token_path.write_text(creds.to_json(), encoding="utf-8")
            log("Refreshed YouTube access token.")
            return creds
        except RefreshError as exc:
            log(f"WARNING: token refresh failed ({exc}); re-authenticating.")
            creds = None

    if not options["client_secrets"].exists():
        log(
            f"ERROR: {options['client_secrets'].name} not found. Download your OAuth "
            "client (Desktop app) from Google Cloud Console and place it in the project root."
        )
        return None

    try:
        flow = InstalledAppFlow.from_client_secrets_file(
            str(options["client_secrets"]), UPLOAD_SCOPES
        )
        # Opens a browser for the one-time consent screen.
        creds = flow.run_local_server(port=0, prompt="consent")
    except Exception as exc:
        log(f"ERROR: OAuth flow failed ({exc}).")
        return None

    try:
        token_path.write_text(creds.to_json(), encoding="utf-8")
        log(f"Saved credentials to {token_path.name}.")
    except OSError as exc:
        log(f"WARNING: could not save {token_path.name}: {exc}")

    return creds


# --- Selection --------------------------------------------------------------

def build_video_metadata(entry, options, overrides=None):
    """Build the videos.insert snippet/status body for one clip."""
    overrides = overrides or {}
    clip_id = entry.get("id") or Path(str(entry.get("file") or entry.get("ready_file") or "clip")).stem
    title = entry.get("title") or clip_id or "Valorant clip"
    channel = entry.get("channel") or entry.get("creator") or "Valorant"
    rendered_title = options["title_template"].format(
        channel=channel, title=title, clip_id=clip_id
    )
    rendered_title = overrides.get("title") or rendered_title
    # YouTube titles cap at 100 characters; trim defensively.
    rendered_title = rendered_title.replace("\n", " ").strip()[:100]

    description = overrides.get("description") if overrides.get("description") is not None else options["description"]
    tags = overrides.get("tags") if overrides.get("tags") else ["valorant", "gaming", "clips", "shorts"]
    privacy = overrides.get("privacy") or options["privacy"]
    if privacy not in ("public", "unlisted", "private"):
        privacy = options["privacy"]

    return {
        "snippet": {
            "title": rendered_title,
            "description": description,
            "tags": tags,
            "categoryId": options["category_id"],
        },
        "status": {
            "privacyStatus": privacy,
        },
    }


def find_pending_clip(state):
    """Return (clip_id, ready_path, entry) for the first not-yet-uploaded clip."""
    processed = state["processed"]
    videos = sorted(path for path in READY_DIR.glob("*.mp4") if path.is_file())

    for path in videos:
        clip_id = path.stem
        entry = processed.get(clip_id)
        if not isinstance(entry, dict):
            # Render exists but state has no record: adopt it so it can upload.
            entry = {"id": clip_id, "ready_file": str(path.relative_to(BASE_DIR)).replace("\\", "/")}
            processed[clip_id] = entry
        if entry.get("uploaded_at") or entry.get("youtube_video_id"):
            continue
        return clip_id, path, entry
    return None


# --- Upload -----------------------------------------------------------------

def upload_video(youtube, path, metadata):
    """Upload one file. Returns the new YouTube video id, or None on failure."""
    media = MediaFileUpload(str(path), chunksize=UPLOAD_CHUNK_SIZE, resumable=True)
    request = youtube.videos().insert(
        part="snippet,status",
        body=metadata,
        media_body=media,
    )

    log(f"Uploading {path.name} ({path.stat().st_size / 1024 / 1024:.1f} MB)...")
    response = None
    try:
        while response is None:
            status, response = request.next_chunk()
            if status:
                pct = int(status.progress() * 100)
                log(f"Upload progress: {pct}%")
                print(f"Upload progress: {pct}%")
    except HttpError as exc:
        log(f"ERROR: YouTube rejected the upload ({exc.status_code}): {exc.reason}")
        return None
    except (OSError, AttributeError) as exc:
        log(f"ERROR: upload failed ({exc})")
        return None

    video_id = (response or {}).get("id")
    if not video_id:
        log("ERROR: YouTube response did not include a video id.")
        return None
    log(f"Uploaded: https://youtu.be/{video_id}")
    return video_id


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Upload a clip to YouTube (optional 3-hour cooldown).")
    parser.add_argument("--file", help="Video file to upload (default: next pending ready/*.mp4)")
    parser.add_argument("--title", help="Override video title")
    parser.add_argument("--description", help="Override description")
    parser.add_argument("--tags", help="Comma-separated tags")
    parser.add_argument("--privacy", choices=["public", "unlisted", "private"], help="Privacy status")
    parser.add_argument("--no-cooldown", action="store_true", help="Ignore 3-hour cooldown for this run")
    parser.add_argument("--dry-run", action="store_true", help="Validate inputs/metadata and print plan; do not upload")
    return parser.parse_args(argv)


def resolve_target_file(file_arg):
    if not file_arg:
        return None
    p = Path(file_arg)
    if not p.is_absolute():
        p = (BASE_DIR / p).resolve()
    return p


# --- Main -------------------------------------------------------------------

def main(argv=None):
    args = parse_args(argv)
    state = load_state()
    options = load_options()

    remaining = seconds_until(state.get("last_upload_at"), UPLOAD_INTERVAL_SECONDS)
    if remaining > 0 and not args.no_cooldown:
        log(f"Cooldown active. Next upload in {format_duration(remaining)}. (Use --no-cooldown to override.)")
        return 0

    target_path = resolve_target_file(args.file)
    clip_id = None
    entry = None
    if target_path is not None:
        if not target_path.exists():
            log(f"ERROR: file not found: {target_path}")
            return 1
        if target_path.suffix.lower() != ".mp4":
            log(f"ERROR: only .mp4 uploads are supported: {target_path.name}")
            return 1
        clip_id = target_path.stem
        processed = state.setdefault("processed", {})
        existing = processed.get(clip_id)
        if isinstance(existing, dict):
            entry = existing
        else:
            entry = {"id": clip_id, "file": str(target_path.relative_to(BASE_DIR)).replace("\\", "/")}
            processed[clip_id] = entry
    else:
        pending = find_pending_clip(state)
        if pending is None:
            log("No pending clips to upload in ready/.")
            return 0
        clip_id, target_path, entry = pending

    if not target_path.exists() or target_path.stat().st_size == 0:
        log(f"ERROR: {target_path.name} is missing or empty.")
        return 1

    # Explicit local duplicate guard (state is source of truth for upload history).
    processed = state.setdefault("processed", {})
    state_key = clip_id
    for key in processed:
        if isinstance(key, str) and key.casefold() == clip_id.casefold():
            state_key = key
            break
    state_entry = processed.get(state_key) if isinstance(processed.get(state_key), dict) else entry
    if isinstance(state_entry, dict):
        uploaded_id = state_entry.get("youtube_video_id")
        if uploaded_id or state_entry.get("uploaded_at"):
            log(f"SKIP duplicate: {clip_id} already uploaded ({uploaded_id or 'recorded in state'}).")
            return 0

    overrides = {
        "title": args.title.strip() if isinstance(args.title, str) and args.title.strip() else None,
        "description": args.description if isinstance(args.description, str) else None,
        "tags": [t.strip() for t in args.tags.split(",") if t.strip()] if isinstance(args.tags, str) else None,
        "privacy": args.privacy,
    }
    metadata = build_video_metadata(entry or {}, options, overrides=overrides)

    if options.get("review_only") and not args.dry_run:
        print("REVIEW ONLY - upload skipped (upload_review_only=true)")
        print(f"File: {target_path}")
        print(f"Title: {metadata['snippet']['title']}")
        print(f"Privacy: {metadata['status']['privacyStatus']}")
        print(f"Tags: {', '.join(metadata['snippet']['tags'])}")
        print(f"Description: {metadata['snippet']['description']}")
        log(f"REVIEW ONLY: skipped upload for {clip_id}.")
        return 0

    if args.dry_run:
        print("DRY RUN - upload not performed")
        print(f"File: {target_path}")
        print(f"Title: {metadata['snippet']['title']}")
        print(f"Privacy: {metadata['status']['privacyStatus']}")
        print(f"Tags: {', '.join(metadata['snippet']['tags'])}")
        print(f"Client secrets: {options['client_secrets']}")
        print(f"Token: {options['token']}")
        return 0

    creds = get_credentials(options)
    if creds is None:
        return 1
    try:
        youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)
    except Exception as exc:
        log(f"ERROR: could not create YouTube client ({exc}).")
        return 1

    video_id = upload_video(youtube, target_path, metadata)
    if video_id is None:
        log("Upload failed; last_upload_at left unchanged.")
        return 1

    entry["youtube_video_id"] = video_id
    entry["youtube_url"] = f"https://youtu.be/{video_id}"
    entry["uploaded_at"] = utc_now_iso()
    state["last_upload_at"] = entry["uploaded_at"]
    save_state(state)
    log(f"State updated: uploaded {clip_id} as {video_id}.")
    if not args.no_cooldown:
        log("Next scheduled upload in 3h.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        raise SystemExit(130)
    except SystemExit:
        raise
    except BaseException:
        # Print the full traceback so run.bat captures it in logs/pipeline.log.
        traceback.print_exc()
        raise SystemExit(1)
