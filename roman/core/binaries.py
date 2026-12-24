from __future__ import annotations

import shutil
from pathlib import Path

from ..config import BUNDLE_DIR


def _candidates(name: str) -> list[Path]:
    return [
        BUNDLE_DIR / name,
        BUNDLE_DIR / (name + ".exe"),
        Path.cwd() / "bin" / name,
        Path.cwd() / "bin" / (name + ".exe"),
    ]


def resolve_binary(name: str) -> Path | None:
    for candidate in _candidates(name):
        if candidate.is_file():
            return candidate
    found = shutil.which(name)
    return Path(found) if found else None


def resolve_binaries() -> dict[str, Path | None]:
    return {
        "ffmpeg": resolve_binary("ffmpeg"),
        "ffprobe": resolve_binary("ffprobe"),
    }


def bundled_or_path_env() -> dict[str, str]:
    import os

    env = os.environ.copy()
    for name, path in resolve_binaries().items():
        if path is not None and path.parent == BUNDLE_DIR:
            current = env.get("PATH", "")
            if str(BUNDLE_DIR).lower() not in current.lower():
                env["PATH"] = str(BUNDLE_DIR) + os.pathsep + current
    return env


def require_binaries() -> tuple[Path, Path]:
    found = resolve_binaries()
    missing = [name for name, path in found.items() if path is None]
    if missing:
        raise RuntimeError(
            "Missing bundled binaries: " + ", ".join(missing) +
            ". Place ffmpeg.exe/ffprobe.exe in roman/bin/ or install them on PATH."
        )
    return found["ffmpeg"], found["ffprobe"]
