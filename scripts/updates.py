#!/usr/bin/env python3
"""Update Roman itself, or only yt-dlp, the tool that downloads from links.

updates.py roman <installer json>   download and check the new installer
updates.py downloader               get the newest yt-dlp, or keep the old one if that fails
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

import requests

try:
    import add_video
    import fetch
    from version import VERSION
except ImportError:
    from scripts import add_video, fetch
    from scripts.version import VERSION

LATEST_URL = "https://api.github.com/repos/Adineradofn/roman/releases/latest"
PAGE_URL = "https://github.com/Adineradofn/roman/releases/latest"
DOWNLOADS = "https://github.com/Adineradofn/roman/releases/download/"
DOWNLOADER_URL = "https://pypi.org/pypi/yt-dlp/json"
UPDATE_DIR = fetch.BASE_DIR / "data" / "update"
PIP_TIMEOUT = 300


class UpdateError(Exception):
    pass


def is_newer(version, current=VERSION):
    def numbers(text):
        parts = [int(number) for number in text.split(".")]
        return parts + [0] * (4 - len(parts))
    return numbers(version) > numbers(current)


def _valid(installer):
    return (
        isinstance(installer, dict)
        and str(installer.get("url")).startswith(DOWNLOADS)
        and re.fullmatch(r"[0-9a-f]{64}", str(installer.get("sha256"))) is not None
        and re.fullmatch(r"Roman-Setup-[\d.]+\.exe", str(installer.get("name"))) is not None
    )


def latest():
    """Return the newest release as {"version", "installer"}; installer is None if it cannot be checked."""
    response = requests.get(LATEST_URL, headers={"Accept": "application/vnd.github+json", "User-Agent": "Roman"}, timeout=10)
    response.raise_for_status()
    release = response.json()
    version = str(release.get("tag_name", "")).lstrip("v")
    if not re.fullmatch(r"\d+(\.\d+){1,3}", version):
        raise UpdateError(f"Unknown version: {version}")
    name = f"Roman-Setup-{version}.exe"
    asset = next((asset for asset in release.get("assets", []) if asset.get("name") == name), {})
    installer = {
        "name": name,
        "url": asset.get("browser_download_url"),
        "sha256": str(asset.get("digest") or "").removeprefix("sha256:").lower(),
        "size": int(asset.get("size") or 0),
    }
    return {"version": version, "installer": installer if _valid(installer) else None}


def can_install():
    """Only a Roman that came from the installer can be replaced by it; never a copy with the source code."""
    return (fetch.BASE_DIR / "unins000.exe").is_file() and not (fetch.BASE_DIR / ".git").exists()


def downloaded(installer):
    """Return the downloaded installer if it is exactly the published file."""
    if not _valid(installer):
        return None
    path = UPDATE_DIR / installer["name"]
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != installer["sha256"]:
        return None
    return path


def download(installer, progress=lambda percent: None):
    if not _valid(installer):
        raise UpdateError("The new version cannot be checked.")
    if downloaded(installer):
        return
    UPDATE_DIR.mkdir(parents=True, exist_ok=True)
    part = UPDATE_DIR / f"{installer['name']}.part"
    shown = -1
    try:
        with requests.get(installer["url"], headers={"User-Agent": "Roman"}, timeout=30, stream=True) as response, part.open("wb") as file:
            response.raise_for_status()
            for chunk in response.iter_content(1 << 18):
                file.write(chunk)
                percent = min(99, int(100 * file.tell() / max(installer["size"], 1)))
                if percent != shown:
                    progress(percent)
                    shown = percent
        os.replace(part, UPDATE_DIR / installer["name"])
    finally:
        part.unlink(missing_ok=True)
    if not downloaded(installer):
        clear_downloads()
        raise UpdateError("The downloaded file is not the published one.")


def clear_downloads():
    shutil.rmtree(UPDATE_DIR, ignore_errors=True)


def install(path):
    """Start the installer. It waits for this process to close, updates Roman and opens it again."""
    environment = {key: value for key, value in os.environ.items() if key != "__PYVENV_LAUNCHER__"}
    subprocess.Popen(
        [str(path), "/SILENT", "/NORESTART", "/UPDATE=1", f"/WAITPID={os.getpid()}", f"/DIR={fetch.BASE_DIR}"],
        cwd=str(path.parent), env=environment, close_fds=True,
    )


def downloader_version():
    """Return the yt-dlp version, or None when it does not start."""
    try:
        code, lines = fetch.run_tool([sys.executable, "-m", "yt_dlp", "--version"], 60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return lines[-1].strip() if code == 0 and lines else None


def _pip(*args):
    try:
        code, lines = fetch.run_tool([sys.executable, "-m", "pip", "install", "--disable-pip-version-check", *args], PIP_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as exc:
        code, lines = 1, [str(exc)]
    for line in lines:
        fetch.log(line)
    return code == 0


def _newest_downloader():
    response = requests.get(DOWNLOADER_URL, headers={"User-Agent": "Roman"}, timeout=15)
    response.raise_for_status()
    return response.json()["info"]["version"]


def update_downloader():
    """Return (status, version). status: updated, current, restored or failed.

    pip also reports success without internet, so PyPI is asked first.
    """
    before = downloader_version()
    try:
        newest = _newest_downloader()
        if before and not is_newer(newest, before):
            return "current", before
    except (OSError, ValueError, KeyError) as exc:
        fetch.log(f"ERROR: could not look for a new yt-dlp: {exc}")
        return "failed", before
    installed = _pip("--upgrade", *([] if before else ["--force-reinstall"]), "yt-dlp")
    after = downloader_version()
    if after is None and before:
        _pip("--force-reinstall", "--no-deps", f"yt-dlp=={before}")
        after = downloader_version()
        return ("restored" if after else "failed"), after
    if not installed or after is None or after == before:
        return "failed", after
    return "updated", after


def main(argv):
    if argv[:1] == ["downloader"]:
        status, version = update_downloader()
        print(add_video.RESULT_PREFIX + json.dumps({"name": "yt-dlp", "status": status, "detail": version or ""}), flush=True)
        return 0 if status in ("updated", "current") else 1
    if argv[:1] == ["roman"] and len(argv) == 2:
        try:
            download(json.loads(argv[1]), lambda percent: print(f"{add_video.PROGRESS_PREFIX}{percent}", flush=True))
        except (OSError, ValueError, UpdateError) as exc:
            fetch.log(f"ERROR: the update could not be downloaded: {exc}")
            return 1
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
