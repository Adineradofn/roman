"""Find ffmpeg and the speech model folder on any PC.

Run directly, it reports whether ffmpeg is available (used by setup.bat).
"""

import os
import shutil
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PREFERRED_WHISPER_HOME = Path(r"D:\data\whisper")


def _registry_path():
    """Return PATH as Windows has it now, including programs installed since login."""
    if os.name != "nt":
        return []
    import winreg

    folders = []
    for root, key in (
        (winreg.HKEY_CURRENT_USER, "Environment"),
        (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
    ):
        try:
            with winreg.OpenKey(root, key) as handle:
                value, _ = winreg.QueryValueEx(handle, "Path")
        except OSError:
            continue
        folders += [os.path.expandvars(part.strip()) for part in str(value).split(";") if part.strip()]
    return folders


def find_ffmpeg_folder():
    local = os.environ.get("LOCALAPPDATA", "")
    folders = _registry_path() + [str(BASE_DIR / "bin")]
    if local:
        folders.append(os.path.join(local, "Microsoft", "WinGet", "Links"))
    for folder in folders:
        if all(os.path.isfile(os.path.join(folder, name)) for name in ("ffmpeg.exe", "ffprobe.exe")):
            return folder
    return None


def add_ffmpeg_to_path():
    """Keep the ffmpeg on PATH; otherwise add another installed copy."""
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        return True
    folder = find_ffmpeg_folder()
    if not folder:
        return False
    os.environ["PATH"] = folder + os.pathsep + os.environ.get("PATH", "")
    return True


def whisper_home():
    """Use D:\\data\\whisper when it can be used, otherwise the user's app data."""
    fallback = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Roman" / "whisper"
    for folder in (PREFERRED_WHISPER_HOME, fallback):
        try:
            folder.mkdir(parents=True, exist_ok=True)
            if os.access(folder, os.W_OK):
                return folder
        except OSError:
            continue
    return fallback


FFMPEG_READY = add_ffmpeg_to_path()

if __name__ == "__main__":
    if FFMPEG_READY:
        print(f"ffmpeg found: {shutil.which('ffmpeg')}")
    else:
        print("ffmpeg was not found.")
    sys.exit(0 if FFMPEG_READY else 1)
