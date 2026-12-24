from __future__ import annotations

from pathlib import Path

from ..config import RAW_DIR, READY_DIR
from .hook import apply_hook
from .preview import make_preview
from .subtitles import render as render_video


def render_project(
    input_path: Path,
    output_path: Path,
    *,
    options: dict,
    bursts: list[dict] | None = None,
    hook_text: str | None = None,
    preview: bool = False,
    trim_start: float = 0.0,
    trim_duration: float | None = None,
) -> dict:
    """Render a vertical project with optional subtitles, hook, and preview."""
    ready = render_video(
        input_path,
        output_path,
        options,
        bursts,
        trim_start=trim_start,
        trim_duration=trim_duration,
        workdir=READY_DIR,
    )
    result = {"ready_file": str(ready)}
    current = ready
    if hook_text and hook_text.strip():
        from ..config import FINAL_DIR

        final = apply_hook(current, hook_text, FINAL_DIR / f"{ready.stem}.mp4", config=options)
        result["final_file"] = str(final)
        current = final
    if preview:
        from ..config import PREVIEW_DIR

        preview_path = make_preview(current, PREVIEW_DIR / f"{ready.stem}_preview.mp4", scale_height=int(options.get("preview_scale", 360)))
        result["preview_file"] = str(preview_path)
    return result
