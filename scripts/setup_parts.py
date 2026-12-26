"""Small jobs for setup.bat.

setup_parts.py same-python   exit 0 when .venv was made with this Python, in this place
setup_parts.py ffmpeg        download ffmpeg into bin/ when winget could not install it
setup_parts.py speech        download and install the Visual C++ runtime from Microsoft
"""

import hashlib
import os
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
FFMPEG_URL = "https://github.com/GyanD/codexffmpeg/releases/download/9.1/ffmpeg-9.1-essentials_build.zip"
FFMPEG_SHA256 = "b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd"
SPEECH_URL = "https://aka.ms/vs/17/release/vc_redist.x64.exe"
TRIES = 3
RETRY_WAIT = 5
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


class SetupError(Exception):
    pass


def same_python(base=None):
    base = Path(base or BASE_DIR)
    try:
        lines = (base / ".venv" / "pyvenv.cfg").read_text(encoding="utf-8").splitlines()
        settings = {key.strip(): value.strip() for key, _, value in (line.partition("=") for line in lines)}
        return settings["version"] == sys.version.split()[0] and os.path.samefile(settings["home"], sys.base_prefix)
    except (OSError, ValueError, KeyError):
        return False


def fetch_file(url, target, name, sha256=None):
    """Download url to target, a few times if needed. A file with the wrong checksum is never kept."""
    import requests

    for attempt in range(1, TRIES + 1):
        try:
            digest = hashlib.sha256()
            shown = -10
            with requests.get(url, headers={"User-Agent": "Roman"}, timeout=30, stream=True) as response, open(target, "wb") as file:
                response.raise_for_status()
                size = int(response.headers.get("Content-Length") or 0)
                for chunk in response.iter_content(1 << 18):
                    file.write(chunk)
                    digest.update(chunk)
                    percent = int(100 * file.tell() / size) if size else 0
                    if percent >= shown + 5:
                        print(f"Downloading {name}: {percent}%", flush=True)
                        shown = percent
            if size and Path(target).stat().st_size != size:
                raise SetupError("the download stopped early")
            if sha256 and digest.hexdigest() != sha256:
                raise SetupError("the file is not the expected one")
            return
        except (OSError, SetupError) as exc:
            Path(target).unlink(missing_ok=True)
            print(f"{name} could not be downloaded (try {attempt} of {TRIES}): {exc}", flush=True)
            if attempt < TRIES:
                time.sleep(RETRY_WAIT)
    raise SetupError(f"{name} could not be downloaded.")


def download_ffmpeg(base=None):
    """Put ffmpeg.exe and ffprobe.exe in bin/. Files that are already there are never replaced."""
    folder = Path(base or BASE_DIR) / "bin"
    missing = [name for name in ("ffmpeg.exe", "ffprobe.exe") if not (folder / name).exists()]
    if not missing:
        return
    folder.mkdir(parents=True, exist_ok=True)
    archive = folder / "ffmpeg.zip.part"
    try:
        fetch_file(FFMPEG_URL, archive, "ffmpeg", FFMPEG_SHA256)
        print("Unpacking ffmpeg...", flush=True)
        with zipfile.ZipFile(archive) as package:
            for name in missing:
                member = next(item for item in package.namelist() if item.endswith(f"/bin/{name}"))
                part = folder / f"{name}.part"
                with package.open(member) as source, part.open("wb") as file:
                    while chunk := source.read(1 << 20):
                        file.write(chunk)
                os.replace(part, folder / name)
        with (folder / "downloaded-by-roman.txt").open("a", encoding="utf-8") as note:
            note.writelines(f"{name}\n" for name in missing)
            note.write(f"source: {FFMPEG_URL}\n")
    finally:
        archive.unlink(missing_ok=True)
        for name in missing:
            (folder / f"{name}.part").unlink(missing_ok=True)


def signed_by_microsoft(path):
    script = (
        "$s = Get-AuthenticodeSignature -LiteralPath $env:ROMAN_FILE; "
        "if ($s.Status -eq 'Valid' -and $s.SignerCertificate.Subject -match '(^|, )O=Microsoft Corporation(,|$)') { exit 0 } else { exit 1 }"
    )
    environment = {key: value for key, value in os.environ.items() if key.upper() != "PSMODULEPATH"}
    environment["ROMAN_FILE"] = str(path)
    powershell = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    try:
        result = subprocess.run(
            [str(powershell), "-NoProfile", "-NonInteractive", "-Command", script],
            env=environment, stdin=subprocess.DEVNULL, capture_output=True, timeout=120, creationflags=CREATE_NO_WINDOW,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def install_speech_runtime():
    with tempfile.TemporaryDirectory(prefix="roman-setup-", ignore_cleanup_errors=True) as folder:
        path = Path(folder) / "vc_redist.x64.exe"
        fetch_file(SPEECH_URL, path, "the Visual C++ runtime")
        if not signed_by_microsoft(path):
            raise SetupError("The Visual C++ runtime is not signed by Microsoft, so it was not started.")
        print("Installing the Visual C++ runtime. Windows may ask for permission...", flush=True)
        code = subprocess.run([str(path), "/install", "/quiet", "/norestart"]).returncode
        if code not in (0, 1638, 3010):
            raise SetupError(f"The Visual C++ runtime could not be installed (code {code}).")


def main(argv):
    if argv == ["same-python"]:
        return 0 if same_python() else 1
    jobs = {"ffmpeg": download_ffmpeg, "speech": install_speech_runtime}
    if len(argv) != 1 or argv[0] not in jobs:
        print(__doc__)
        return 2
    try:
        jobs[argv[0]]()
    except (OSError, SetupError, StopIteration, zipfile.BadZipFile) as exc:
        print(f"[ERROR] {exc}", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
