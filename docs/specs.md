# Roman Specs

## Runtime
- OS: Windows (tested host), PowerShell 5.1 shell.
- Python: 3.12-3.14 (tested on 3.13.3), venv at `.venv\` (use `.venv\Scripts\python.exe`).
- ffmpeg/ffprobe: required for cutting, rendering, and audio decode. `scripts/runtime.py` uses the copy on PATH, then other installed copies, then `bin/`.
- Whisper cache: `D:\data\whisper` when a writable D: drive exists, otherwise `%LOCALAPPDATA%\Roman\whisper` (`HF_HOME`, `HUGGINGFACE_HUB_CACHE`).

## Install
- Create env, install deps, check ffmpeg and the Visual C++ runtime: `setup.bat` (uses `requirements.txt`; `/auto` installs missing parts without asking).
- Release files: `installer\build.ps1 -Version <x.y.z> -Iscc <path to ISCC.exe>` writes `Roman-Setup-<version>.exe` and `Roman-<version>.zip` to `dist/`. The installer adds Python to the app folder and runs `setup.bat /auto`; Python packages and ffmpeg are downloaded, not redistributed.
- Pinned dependencies: `requirements.txt` (source of truth for installs).
- Project metadata: `pyproject.toml` (informational; does not replace `requirements.txt`).

## Dependency groups
- Fetch/scrape: `requests`, `beautifulsoup4`, `yt-dlp`.
- Transcription: `faster-whisper`, `ctranslate2`, `onnxruntime`, `av`, `numpy`, `huggingface_hub`, `tokenizers`.
- Hook rendering: `Pillow` (+ ffmpeg).
- Upload: `google-api-python-client`, `google-auth*`, `googleapis-common-protos`.
- GUI: `pywebview` (WebView2); the older `scripts/gui.py` uses Tkinter.

## Config / state
- `config/config.json`: local settings (Whisper, encoder, YouTube OAuth names, GUI theme, trim/subtitle options). No secrets committed.
- `config/manual_urls.txt`: manual clip URLs.
- `data/state.json`: pipeline state schema must remain stable.
- `data/posts/`: titles, descriptions, and posting history per clip.
- Video layout: `videos/raw/`, `videos/cut/`, `videos/ready/`, `videos/final/`.

### Optional trim/subtitle/layout config keys
```json
{
  "trim_start_offset": -0.5,
  "trim_end_offset": 0.5,
  "trim_start": null,
  "trim_duration": null,
  "subtitle_margin_v": 400,
  "layout": "blurred_fill"
}
```
- A negative start offset begins earlier; a negative end offset ends earlier.
- `trim_start`/`trim_duration` (seconds) are absolute overrides (CLI flags win over config).
- `subtitle_margin_v`: distance of the subtitles from the bottom (ASS `MarginV`, default 680; a higher value moves them up).
- `layout`: `blurred_fill` (default, 16:9 foreground + blurred background, 9:16) or `center_crop`.

## Adding videos
- `scripts/add_video.py files|links <list.txt>` is what the Add video page runs. Each item prints one `ROMAN_RESULT {json}` line (`name`, `status`: added/duplicate/failed, `reason`, `detail`).
- Files: checked with ffprobe, then copied (`.mp4`), rewrapped without re-encoding, or converted to H.264/AAC when the format needs it. The id is made from the file name (`A-Z a-z 0-9 -`) and is never reused. State entries get `source: "local"`, `source_name` and `source_size`, which also detect files that were already added.
- Links: Twitch clips are downloaded whole; VOD and YouTube links use the highlight ingest below.

## VOD/YouTube highlight ingest (segment-only)
- Input: Twitch VOD (`twitch.tv/videos/<id>`) / YouTube URL.
- `scripts/highlights.py` detects candidates (chat spikes via TwitchDownloaderCLI when available; otherwise audio energy via the ffmpeg/yt-dlp stream URL, without downloading the full VOD) and writes `data/candidates.json`:
  `{"source","generated_at","count","candidates":[{"start","end","score","reason"}]}`.
- `scripts/fetch.py` / `scripts/main.py --vod-url <url>` download only the candidate sections via yt-dlp `--download-sections` + `--force-keyframes-at-cuts` (needs ffmpeg/ffprobe). There is no full-VOD fallback; without candidates or sections, the run fails with a clear error.

## Verification commands
- ` .venv\Scripts\python.exe -m py_compile scripts\<file>.py`
- ` .venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v`
- ` .venv\Scripts\python.exe scripts\process.py` (idempotent when no pending clips)