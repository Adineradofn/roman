from __future__ import annotations

import argparse
import json
import sys

from .config import BASE_DIR, FINAL_DIR, RAW_DIR, READY_DIR, load_config, log
from .core.cut import cut_clip, resolve_manual_cut
from .core.editor import cut_options_for, discard_outputs, list_videos, process_video, record_entry
from .core.fetch import fetch_one, normalize_source, run_auto_fetch
from .core.hook import apply_hook
from .core.preview import make_preview
from .core.probe import probe
from .core.upload import credential_status, seconds_until, upload
from .core.subtitles import export_sidecar, transcribe


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Roman — open-source desktop video editor")
    sub = parser.add_subparsers(dest="command")

    p = sub.add_parser("fetch", help="Fetch a local file, YouTube URL, or Twitch URL (or auto-fetch when omitted)")
    p.add_argument("source", nargs="?", help="Local path or URL")
    p.add_argument("--sections", help="Manual VOD sections e.g. 120-165,300-340")

    p = sub.add_parser("probe", help="Probe a media file")
    p.add_argument("file", type=str)

    p = sub.add_parser("cut", help="Cut a video (none / silence / llm / manual)")
    p.add_argument("file", type=str)
    p.add_argument("--mode", choices=["none", "silence", "llm", "manual"], default="none")
    p.add_argument("--start", type=float, default=None)
    p.add_argument("--end", type=float, default=None)
    p.add_argument("--duration", type=float, default=None)
    p.add_argument("--apply-index", type=int, default=None, help="Apply ranked candidate N (1-based)")

    p = sub.add_parser("subtitles", help="Transcribe and burn or export subtitles")
    p.add_argument("file", type=str)
    p.add_argument("--language", default=None, help="Language code (e.g. en, id); default auto-detect")
    p.add_argument("--task", choices=["transcribe", "translate"], default="transcribe")
    p.add_argument("--format", choices=["burn", "srt", "vtt"], default="burn")
    p.add_argument("--output", default=None)

    p = sub.add_parser("hook", help="Burn a timed hook text with safe zone")
    p.add_argument("file", type=str)
    p.add_argument("text", nargs="?", default=None)
    p.add_argument("--hook-file", default=None)
    p.add_argument("-o", "--output", default=None)
    p.add_argument("--force", action="store_true")

    p = sub.add_parser("preview", help="Generate low-res review preview")
    p.add_argument("file", type=str)
    p.add_argument("-o", "--output", default=None)
    p.add_argument("--seek", type=float, default=0.0)

    p = sub.add_parser("process", help="Run the optional stages for one video")
    p.add_argument("file", type=str)
    p.add_argument("--cut-start", type=float, default=None)
    p.add_argument("--cut-end", type=float, default=None)
    p.add_argument("--cut-duration", type=float, default=None)
    p.add_argument("--no-subtitles", action="store_true")
    p.add_argument("--subtitle-format", choices=["burn", "srt", "vtt"], default=None)
    p.add_argument("--hook", default=None)
    p.add_argument("--preview", action="store_true")

    p = sub.add_parser("discard", help="Discard produced outputs for a clip")
    p.add_argument("clip_id")
    p.add_argument("--stages", nargs="*", default=None)

    p = sub.add_parser("upload", help="Upload to YouTube with explicit consent")
    p.add_argument("file", type=str)
    p.add_argument("--title", default=None)
    p.add_argument("--description", default=None)
    p.add_argument("--privacy", choices=["public", "unlisted", "private"], default=None)
    p.add_argument("--no-cooldown", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--yes", action="store_true", help="Explicit consent to upload")

    p = sub.add_parser("status", help="Show workspace counts and upload cooldown")
    return parser


def _resolve(value: str):
    from pathlib import Path

    path = Path(value)
    if not path.is_absolute():
        path = (RAW_DIR / path).resolve() if (RAW_DIR / path).exists() else (BASE_DIR / path).resolve()
    return path


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    config = load_config()
    cmd = args.command or "status"

    if cmd == "fetch":
        if args.source:
            sections = None
            if args.sections:
                sections = []
                for part in args.sections.split(","):
                    a, b = part.strip().split("-", 1)
                    sections.append((float(a), float(b)))
            path, error = fetch_one(args.source, sections=sections)
            if path is None:
                log(f"FAILED: {error}")
                return 1
            kind, value = normalize_source(args.source)
            if kind != "local":
                record_entry(path.stem, url=value, file=str(path.relative_to(BASE_DIR)).replace("\\", "/"), source=kind)
            print(f"Saved: {path}")
            return 0
        downloaded = run_auto_fetch()
        print(f"Downloaded {len(downloaded)} clip(s).")
        return 0

    if cmd == "status":
        from .config import PREVIEW_DIR, load_state

        state = load_state()
        ok, msg = credential_status()
        print(json.dumps({
            "raw": len(list_videos(RAW_DIR)),
            "ready": len(list_videos(READY_DIR)),
            "final": len(list_videos(FINAL_DIR)),
            "uploaded": sum(1 for e in state["processed"].values() if isinstance(e, dict) and (e.get("uploaded_at") or e.get("youtube_video_id"))),
            "cooldown_seconds": seconds_until(state.get("last_upload_at"), 3 * 60 * 60),
            "youtube_config": msg,
            "youtube_ready": ok,
        }, indent=2))
        return 0

    if cmd == "probe":
        print(json.dumps(probe(_resolve(args.file)), indent=2))
        return 0

    if cmd == "cut":
        file_path = _resolve(args.file)
        if args.mode == "manual":
            start, duration = resolve_manual_cut(args.start, args.end, args.duration, probe(file_path)["duration"])
            out = RAW_DIR / f"{file_path.stem}_cut.mp4"
            cut_clip(file_path, out, start, duration)
            print(f"Saved: {out}")
            return 0
        candidates = cut_options_for(file_path, {**config, "cut_mode": args.mode})
        if args.apply_index is not None:
            if not (1 <= args.apply_index <= len(candidates)):
                log("Candidate index out of range.")
                return 1
            chosen = candidates[args.apply_index - 1]
            out = RAW_DIR / f"{file_path.stem}_cut.mp4"
            cut_clip(file_path, out, chosen["start"], chosen["end"] - chosen["start"])
            print(f"Saved: {out}")
            return 0
        print(json.dumps(candidates, indent=2))
        return 0

    if cmd == "subtitles":
        file_path = _resolve(args.file)
        opts = {**config, "language": args.language, "task": args.task}
        bursts, language, (trim_start, trim_duration) = transcribe(file_path, opts, probe(file_path)["duration"])
        if args.format == "burn":
            from .core.subtitles import render

            target = _resolve(args.output) if args.output else READY_DIR / f"{file_path.stem}.mp4"
            render(file_path, target, opts, bursts, trim_start=trim_start, trim_duration=trim_duration, workdir=READY_DIR)
        else:
            target = _resolve(args.output) if args.output else READY_DIR / f"{file_path.stem}.{args.format}"
            export_sidecar(bursts, target, args.format)
        print(json.dumps({"language": language, "bursts": len(bursts), "output": str(target)}, indent=2))
        return 0

    if cmd == "hook":
        from pathlib import Path

        file_path = _resolve(args.file)
        text = args.text or ""
        if args.hook_file:
            text = Path(args.hook_file).read_text(encoding="utf-8-sig").strip()
        target = _resolve(args.output) if args.output else FINAL_DIR / f"{file_path.stem}.mp4"
        out = apply_hook(file_path, text, target, config=config, force=args.force)
        print(f"OUTPUT={out}")
        return 0

    if cmd == "preview":
        file_path = _resolve(args.file)
        from .config import PREVIEW_DIR

        target = _resolve(args.output) if args.output else PREVIEW_DIR / f"{file_path.stem}_preview.mp4"
        out = make_preview(file_path, target, seek=args.seek, scale_height=int(config.get("preview_scale", 360)))
        print(f"Saved: {out}")
        return 0

    if cmd == "process":
        file_path = _resolve(args.file)
        result = process_video(
            file_path,
            config,
            cut_start=args.cut_start,
            cut_duration=args.cut_duration,
            cut_end=args.cut_end,
            subtitles=not args.no_subtitles,
            subtitle_format=args.subtitle_format,
            hook_text=args.hook,
            preview=args.preview,
        )
        print(json.dumps(result, indent=2))
        return 0

    if cmd == "discard":
        removed = discard_outputs(args.clip_id, stages=args.stages)
        print(json.dumps({"removed": removed}, indent=2))
        return 0

    if cmd == "upload":
        file_path = _resolve(args.file)
        if not args.yes and not args.dry_run:
            print("Upload requires --yes (explicit consent) or --dry-run.")
            return 1
        video_id = upload(
            file_path,
            title=args.title,
            description=args.description,
            privacy=args.privacy,
            no_cooldown=args.no_cooldown,
            dry_run=args.dry_run,
        )
        print(f"Uploaded: {video_id}" if video_id else "Upload not performed.")
        return 0

    return 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except BaseException:
        import traceback

        traceback.print_exc()
        raise SystemExit(1)
