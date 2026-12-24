from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from ..config import (
    BASE_DIR,
    CONFIG_FILE,
    READY_DIR,
    FINAL_DIR,
    load_config,
    load_state,
    log,
    save_state,
)
from .binaries import require_binaries

UPLOAD_INTERVAL_SECONDS = 3 * 60 * 60
UPLOAD_SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
UPLOAD_CHUNK_SIZE = 4 * 1024 * 1024
DEFAULT_TITLE_TEMPLATE = "{channel} - {title}"
DEFAULT_DESCRIPTION = "Clip. #shorts"
DEFAULT_CATEGORY_ID = "20"
DEFAULT_PRIVACY = "private"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_timestamp(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def seconds_until(timestamp, interval_seconds: int, now=None) -> int:
    last = parse_timestamp(timestamp)
    if last is None:
        return 0
    now = now or datetime.now(timezone.utc)
    return max(0, int(interval_seconds - (now - last).total_seconds()))


def format_duration(seconds: int) -> str:
    seconds = max(0, int(seconds))
    hours, remainder = divmod(seconds, 3600)
    minutes = remainder // 60
    return f"{hours}h {minutes}m" if hours else f"{minutes}m"


def load_options() -> dict:
    data = load_config()

    def pick_str(key: str, default: str) -> str:
        value = data.get(key)
        return value.strip() if isinstance(value, str) and value.strip() else default

    def resolve_path_setting(value: str, default_name: str) -> Path:
        p = Path(value.strip() if isinstance(value, str) and value.strip() else default_name)
        if p.is_absolute():
            return p
        for candidate in (BASE_DIR / p, BASE_DIR / "config" / p):
            if candidate.exists():
                return candidate
        return BASE_DIR / p

    privacy = pick_str("youtube_privacy_status", DEFAULT_PRIVACY).lower()
    if privacy not in ("public", "unlisted", "private"):
        privacy = DEFAULT_PRIVACY
    return {
        "client_secrets": resolve_path_setting(pick_str("youtube_client_secrets", "client_secrets.json"), "client_secrets.json"),
        "token": resolve_path_setting(pick_str("youtube_token", "token.json"), "token.json"),
        "privacy": privacy,
        "category_id": pick_str("youtube_category_id", DEFAULT_CATEGORY_ID),
        "title_template": pick_str("youtube_title_template", DEFAULT_TITLE_TEMPLATE),
        "description": pick_str("youtube_description", DEFAULT_DESCRIPTION),
        "review_only": bool(data.get("upload_review_only", True)),
    }


def credential_status() -> tuple[bool, str]:
    options = load_options()
    if not options["client_secrets"].exists():
        return False, f"missing YouTube client secrets ({options['client_secrets']})"
    if not options["token"].exists():
        return True, "client secrets found; OAuth token will be created on first upload"
    return True, "configured"


def build_video_metadata(entry: dict, options: dict, overrides: dict | None = None) -> dict:
    overrides = overrides or {}
    clip_id = entry.get("id") or Path(str(entry.get("file") or entry.get("ready_file") or "clip")).stem
    title = entry.get("title") or clip_id or "Clip"
    channel = entry.get("channel") or entry.get("creator") or "Valorant"
    rendered_title = options["title_template"].format(channel=channel, title=title, clip_id=clip_id)
    rendered_title = overrides.get("title") or rendered_title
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
        "status": {"privacyStatus": privacy},
    }


def get_credentials(options: dict):
    from google.auth.exceptions import RefreshError
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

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
            return creds
        except RefreshError as exc:
            log(f"WARNING: token refresh failed ({exc}); re-authenticating.")
    if not options["client_secrets"].exists():
        raise RuntimeError(f"client_secrets.json not found at {options['client_secrets']}")
    flow = InstalledAppFlow.from_client_secrets_file(str(options["client_secrets"]), UPLOAD_SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent")
    token_path.write_text(creds.to_json(), encoding="utf-8")
    return creds


def upload_video(youtube, path: Path, metadata: dict) -> str | None:
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload

    media = MediaFileUpload(str(path), chunksize=UPLOAD_CHUNK_SIZE, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=metadata, media_body=media)
    log(f"Uploading {path.name} ({path.stat().st_size / 1024 / 1024:.1f} MB)...")
    response = None
    try:
        while response is None:
            status, response = request.next_chunk()
            if status:
                log(f"Upload progress: {int(status.progress() * 100)}%")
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


def upload(
    file_path: Path,
    *,
    title: str | None = None,
    description: str | None = None,
    privacy: str | None = None,
    no_cooldown: bool = False,
    dry_run: bool = False,
) -> str | None:
    """Upload one file after explicit caller consent. Returns YouTube video id."""
    file_path = Path(file_path)
    if not file_path.exists() or file_path.stat().st_size == 0:
        raise FileNotFoundError(f"Video missing or empty: {file_path}")
    state = load_state()
    options = load_options()
    remaining = seconds_until(state.get("last_upload_at"), UPLOAD_INTERVAL_SECONDS)
    if remaining > 0 and not no_cooldown:
        log(f"Cooldown active. Next upload in {format_duration(remaining)}. (Use --no-cooldown to override.)")
        return None

    processed = state.setdefault("processed", {})
    clip_id = file_path.stem
    key = next((k for k in processed if isinstance(k, str) and k.casefold() == clip_id.casefold()), clip_id)
    entry = processed.get(key) if isinstance(processed.get(key), dict) else {}
    if entry.get("youtube_video_id") or entry.get("uploaded_at"):
        log(f"SKIP duplicate: {clip_id} already uploaded ({entry.get('youtube_video_id') or 'recorded in state'}).")
        return None
    metadata = build_video_metadata(entry, options, overrides={
        "title": title, "description": description, "privacy": privacy,
    })
    if dry_run or options["review_only"]:
        log("REVIEW ONLY / DRY RUN - upload not performed")
        print(f"File: {file_path}")
        print(f"Title: {metadata['snippet']['title']}")
        print(f"Privacy: {metadata['status']['privacyStatus']}")
        return None

    from googleapiclient.discovery import build

    creds = get_credentials(options)
    youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)
    video_id = upload_video(youtube, file_path, metadata)
    if not video_id:
        return None
    entry["youtube_video_id"] = video_id
    entry["youtube_url"] = f"https://youtu.be/{video_id}"
    entry["uploaded_at"] = utc_now_iso()
    processed[key] = entry
    state["last_upload_at"] = entry["uploaded_at"]
    save_state(state)
    return video_id
