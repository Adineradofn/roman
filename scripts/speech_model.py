"""Find the speech model on this PC, or download it with visible progress.

huggingface_hub starts an interrupted download from zero and leaves the
unfinished file behind, so the files are fetched here instead.
"""

import hashlib
import os
import shutil
from fnmatch import fnmatch
from pathlib import Path

import requests

try:
    import runtime
except ImportError:
    from scripts import runtime

FILES = ("config.json", "preprocessor_config.json", "model.bin", "tokenizer.json", "vocabulary.*")
SPARE_BYTES = 200 * 1024 * 1024
ATTEMPTS = 4
FOLDER = "roman-speech-"


class SpeechModelError(RuntimeError):
    """The speech model is not available. The message is a short reason: internet or space."""


def installed(home=None):
    """True when any speech model is complete. Used by the window, so it loads nothing heavy."""
    home = Path(home or runtime.whisper_home())
    return any(home.glob("models--*/snapshots/*/model.bin")) or any(path.parent.suffix != ".part" for path in home.glob(f"{FOLDER}*/model.bin"))


def _own_folder(size, home):
    return Path(home) / f"{FOLDER}{size.replace('/', '-')}"


def find(size, home):
    """Return the folder of this model without using the internet, or None."""
    if os.path.isdir(size):
        return size
    if (_own_folder(size, home) / "model.bin").is_file():
        return str(_own_folder(size, home))
    from faster_whisper.utils import download_model

    try:
        folder = Path(download_model(size, local_files_only=True, cache_dir=str(home)))
    except Exception:
        return None
    return str(folder) if (folder / "model.bin").is_file() and (folder / "config.json").is_file() else None


def _published_files(size):
    from faster_whisper.utils import _MODELS
    from huggingface_hub import HfApi, hf_hub_url

    repo = size if "/" in size else _MODELS[size]
    info = HfApi().model_info(repo, files_metadata=True, timeout=20)
    return [
        {"name": file.rfilename, "size": file.size, "sha256": file.lfs.sha256 if file.lfs else None, "url": hf_hub_url(repo, file.rfilename, revision=info.sha)}
        for file in info.siblings if any(fnmatch(file.rfilename, pattern) for pattern in FILES)
    ]


def _complete(file, path):
    if not path.is_file() or path.stat().st_size != file["size"]:
        return False
    if not file["sha256"]:
        return True
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest() == file["sha256"]


def _fetch(file, path, advance):
    """Download one file, continuing after what is already there."""
    have = path.stat().st_size if path.is_file() else 0
    if have >= file["size"]:
        path.unlink(missing_ok=True)
        have = 0
    headers = {"Range": f"bytes={have}-"} if have else {}
    with requests.get(file["url"], headers=headers, stream=True, timeout=30) as response:
        response.raise_for_status()
        if response.status_code != 206:
            have = 0
        advance(have)
        with path.open("ab" if have else "wb") as handle:
            for chunk in response.iter_content(1 << 20):
                handle.write(chunk)
                have += len(chunk)
                advance(have)


def download_files(files, folder, progress=lambda percent: None):
    """Download files into folder, checked and all at once. A stopped download continues later."""
    folder = Path(folder)
    part = folder.with_name(f"{folder.name}.part")
    part.mkdir(parents=True, exist_ok=True)
    total = sum(file["size"] for file in files)
    saved = sum(path.stat().st_size for path in part.iterdir() if path.is_file())
    if shutil.disk_usage(part).free < total - saved + SPARE_BYTES:
        raise SpeechModelError("space")
    before, shown = 0, -1

    def advance(have):
        nonlocal shown
        percent = min(99, int(100 * (before + have) / total))
        if percent > shown:
            shown = percent
            progress(percent)

    for file in sorted(files, key=lambda file: -file["size"]):
        path = part / file["name"]
        for attempt in range(ATTEMPTS):
            if _complete(file, path):
                break
            try:
                _fetch(file, path, advance)
            except requests.RequestException as exc:
                if attempt == ATTEMPTS - 1:
                    raise SpeechModelError("internet") from exc
            except OSError as exc:
                raise SpeechModelError("space") from exc
        if not _complete(file, path):
            path.unlink(missing_ok=True)
            raise SpeechModelError("internet")
        before += file["size"]
        advance(0)
    os.replace(part, folder)
    return str(folder)


def download(size, home, progress=lambda percent: None):
    """Download the model into home and return its folder."""
    try:
        files = _published_files(size)
    except Exception as exc:
        raise SpeechModelError("internet") from exc
    return download_files(files, _own_folder(size, home), progress)
