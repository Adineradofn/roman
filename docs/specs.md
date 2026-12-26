# Roman Specs

## Runtime
- OS: Windows (tested host), PowerShell 5.1 shell.
- Python: 3.12-3.14 (tested on 3.13.3), venv at `.venv\` (use `.venv\Scripts\python.exe`).
- ffmpeg/ffprobe: required for cutting, rendering, and audio decode. `scripts/runtime.py` uses the copy on PATH, then other installed copies, then `bin/`.
- Whisper cache: `D:\data\whisper` when a writable D: drive exists, otherwise `%LOCALAPPDATA%\Roman\whisper` (`HF_HOME`, `HUGGINGFACE_HUB_CACHE`).

## Install
- Create env, install deps, check ffmpeg and the Visual C++ runtime: `setup.bat` (uses `requirements.txt`; `/auto` installs missing parts without asking).
- Release files: `installer\build.ps1 -Version <x.y.z> -Iscc <path to ISCC.exe>` writes `Roman-Setup-<version>.exe` and `Roman-<version>.zip` to `dist/`. The installer adds Python to the app folder and runs `setup.bat /auto`; Python packages and ffmpeg are downloaded, not redistributed.
- `setup.bat /auto` keeps a working `.venv` that was made with the same Python, so an update only downloads changed packages. Without `/auto` it rebuilds `.venv`.
- `setup.bat` tries failed package downloads 3 times. When winget is missing or fails, `scripts/setup_parts.py` downloads ffmpeg (fixed version, SHA-256 checked) into `bin/`, or the Visual C++ runtime (Microsoft signature checked). It never replaces an existing ffmpeg.
- `setup-unfinished` is locked while `setup.bat` runs and removed only on success. Exit codes: 0 done, 1 failed, 2 ffmpeg or the Visual C++ runtime is missing, 3 already running.
- `Roman.exe` (`installer/launcher.cs`, compiled by `build.ps1`, installer only) opens the app. It runs `setup.bat /auto` in its own window first when `setup-unfinished` exists, `.venv` is missing or belongs to another folder, or the app stops with an error within 15 seconds. It writes `logs/setup.log`. Its text is English unless `ui_language` is `id`.
- Pinned dependencies: `requirements.txt` (source of truth for installs). `yt-dlp` has a minimum version instead, because users can update it from the app.

## Updates
- `scripts/version.py` holds the version. `installer\build.ps1` stops if it differs from `-Version`; `pyproject.toml` should match too.
- `scripts/updates.py` reads the latest GitHub release. The window can only install it when Roman came from the installer (`unins000.exe` present, no `.git`) and the release has `Roman-Setup-<version>.exe` with a SHA-256 digest from GitHub.
- The installer is downloaded to `data/update/`, checked, and started with `/SILENT /UPDATE=1 /WAITPID=<Roman's process> /DIR=<Roman's folder>`. It waits for Roman to close and opens it again. Roman deletes `data/update/` when it starts.
- `updates.py downloader` updates yt-dlp with pip, checks that it starts, and puts the previous version back if it doesn't. This job can't be stopped halfway.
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
- `subtitle_font`, `hook_font`: file name of an added font in `data/fonts/`; empty means Arial Bold. `scripts/fonts.py` checks and copies the file. The font is written into the `[Fonts]` section of the `.ass` file under the name `RomanCaption`, so an installed font with the same name is never used instead. It is scaled to the same letter size as Arial.
- `subtitle_fall_in`, `subtitle_fall_out`: `none` (default), `fast` (0.15 s) or `slow` (0.4 s). Each takes at most a quarter of the subtitle's time.
- `subtitle_color`: text color as `#rrggbb` (default `#ffffff`). `subtitle_outline`: `thin` (default, 2 px), `medium` (4 px) or `thick` (7 px). `subtitle_highlight`: color of the word being spoken, or empty for none.
- `subtitle_font_size` (default 42, slider 24 to 120) and `hook_font_size` (default 64, slider 32 to 160). `hook_color`: hook text color as `#rrggbb`, empty means white. The hook outline grows with its size, and emoji get the same outline (`scripts/hook_image.py`).
- Face cam (not a config key): `face` in `videos/cut/<clip_id>.json` holds `on`, `box` (x, y, width, height as parts of the picture) `game` (0 left to 100 right) and `split` (part of the height for the face, 0.25 to 0.75; empty means the shape of the box decides, 0.3 to 0.45). `data/faces.json` remembers the last box per streamer.
- `subtitle_margin_v`: distance of the subtitles from the bottom (ASS `MarginV`, default 680; a higher value moves them up).
- `layout`: `blurred_fill` (default, 16:9 foreground + blurred background, 9:16) or `center_crop`.

## Adding videos
- `scripts/add_video.py files|links <list.txt>` is what the Add video page runs. Each item prints one `ROMAN_RESULT {json}` line (`name`, `status`: added/duplicate/failed, `reason`, `detail`).
- Files: checked with ffprobe, then copied (`.mp4`), rewrapped without re-encoding, or converted to H.264/AAC when the format needs it. The id is made from the file name (`A-Z a-z 0-9 -`) and is never reused. State entries get `source: "local"`, `source_name` and `source_size`, which also detect files that were already added.
- Links: Twitch clips are downloaded whole. Long videos (Twitch VOD, YouTube) go through the moment search below; videos up to 60 seconds are saved whole.

- Cutting always makes H.264 with normal colors: HDR (PQ and HLG) is converted (`HDR_TO_NORMAL` in `scripts/process.py`, needs an ffmpeg with `zscale`), interlaced video becomes whole frames, and sound or picture that starts late keeps its delay. Only the first audio track is used.

## Moments in long videos (never a full download)
- `scripts/moments.py` finds them. YouTube's most-replayed graph is used alone when its steps are at most 40 seconds. With longer steps the sound narrows each part down, and without a graph the sound decides. The sound is fetched into `data/scan/`, measured, and always deleted.
- `add_video.py links` saves the result in `data/moments/<id>.json`. If the sound is larger than 100 MB, `moments` stays `null` until the user starts `add_video.py scan`. `add_video.py cut` (`<id> <start> <end>` per line) saves each chosen part as `videos/raw/<id>_<start>-<end>.mp4`.
- `fetch.download_section` downloads one part with yt-dlp `--download-sections` + `--force-keyframes-at-cuts` (one range per call; yt-dlp rejects a comma-separated list). It tries up to 4 times, because YouTube refuses some requests at random (HTTP 403).
- `ROMAN_PROGRESS <percent>` lines show progress in the window header.
- CLI: `scripts/fetch.py <url>` and `scripts/main.py --vod-url <url>` save the best 3 parts, one file each. `scripts/highlights.py` uses chat spikes when TwitchDownloaderCLI is available, otherwise `moments.py`, and writes `data/candidates.json`.

## Montage, sound and voices
- `data/montages/<id>.json` is a recipe: the clips in order, with optional label, `trim` and `zooms` per item. `length` is the length of the clip when they were chosen; when the clip is cut again and that changes, they are ignored. `scripts/montages.py` never writes to a clip.
- `scripts/stitch.py <id>` renders every clip with the same size, frame rate (60 when any clip is smooth, otherwise 30), loudness and sound format as `.mov` with PCM sound, joins them without encoding again, and mixes the sound. It needs about twice the size of the finished video as free space and stops first when there is too little.
- `trim`, `zooms` and `voices` in `videos/cut/<clip_id>.json` are the choices from Preview. Zooms use the ffmpeg `perspective` filter, because `crop` moves in whole pixels and shakes.
- `data/sound/<clip or montage id>.json` holds the music and voice-overs, `data/sound/files/` the files, all at -16 LUFS. Music goes to 35% while someone speaks.
- `scripts/speak.py` (Kokoro, about 115 MB) and `scripts/voices_only.py` (Spleeter, about 40 MB) download fixed versions with a SHA-256 check into the Whisper folder and run with `onnxruntime`. `data/say_words.json` holds the user's own spellings.
- `scripts/find_clips.py` lists clips with yt-dlp; `data/streamers.json` remembers the names.
- `scripts/storage.py` decides which files may be deleted.

## Verification commands
- ` .venv\Scripts\python.exe -m py_compile scripts\<file>.py`
- ` .venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v`
- ` .venv\Scripts\python.exe scripts\process.py` (idempotent when no pending clips)