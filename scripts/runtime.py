"""Find ffmpeg and the speech model folder on any PC.

Run directly, it reports whether ffmpeg is available, or with "speech"
whether the Visual C++ runtime is installed (both used by setup.bat).
"""

import ctypes
import os
import shutil
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
FFMPEG_MISSING = "ffmpeg was not found. Run setup.bat to install it, then open Roman again."
FFMPEG_MISSING_INSTALLED = "ffmpeg was not found. Close Roman and open it again to install it."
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
    if os.name != "nt":
        for folder in (str(BASE_DIR / "bin"), "/opt/homebrew/bin", "/usr/local/bin", "/usr/bin"):
            if all(os.path.isfile(os.path.join(folder, name)) for name in ("ffmpeg", "ffprobe")):
                return folder
        return None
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


def speech_runtime_ready():
    """The speech engine needs the Visual C++ runtime, which a new PC may not have."""
    if os.name != "nt":
        return True
    try:
        for name in ("msvcp140.dll", "msvcp140_1.dll"):
            ctypes.CDLL(name)
    except OSError:
        return False
    return True


def installed():
    """True for a Roman from the installer, where Roman.exe repairs missing parts."""
    return (BASE_DIR / "unins000.exe").is_file()


def ffmpeg_missing_message():
    return FFMPEG_MISSING_INSTALLED if installed() else FFMPEG_MISSING


def ask_for_setup():
    """Let Roman.exe run setup the next time Roman is opened."""
    if installed():
        try:
            (BASE_DIR / "setup-unfinished").touch()
        except OSError:
            pass


def whisper_home():
    """Use D:\\data\\whisper when it can be used, otherwise the user's app data."""
    if sys.platform == "darwin":
        candidates = (Path.home() / "Library" / "Application Support" / "Roman" / "whisper",)
        fallback = candidates[0]
    elif os.name != "nt":
        candidates = (Path.home() / ".local" / "share" / "roman" / "whisper",)
        fallback = candidates[0]
    else:
        fallback = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Roman" / "whisper"
        candidates = (PREFERRED_WHISPER_HOME, fallback)
    for folder in candidates:
        try:
            folder.mkdir(parents=True, exist_ok=True)
            if os.access(folder, os.W_OK):
                return folder
        except OSError:
            continue
    return fallback


FFMPEG_READY = add_ffmpeg_to_path()

if __name__ == "__main__":
    if sys.argv[1:] == ["speech"]:
        sys.exit(0 if speech_runtime_ready() else 1)
    if FFMPEG_READY:
        print(f"ffmpeg found: {shutil.which('ffmpeg')}")
    else:
        print("ffmpeg was not found.")
    sys.exit(0 if FFMPEG_READY else 1)
