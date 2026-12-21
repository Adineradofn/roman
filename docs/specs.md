# Roman Specs

## Runtime
- OS: Windows (tested host), PowerShell 5.1 shell.
- Python: 3.13.3 venv at `.venv\` (use `.venv\Scripts\python.exe`).
- ffmpeg/ffprobe: required on PATH for rendering, hook overlay, and audio decode.
- Whisper cache (pinned to D:): `D:\data\whisper` (`HF_HOME`, `HUGGINGFACE_HUB_CACHE`).

## Install
- Create env/install deps: `setup.bat` (uses `requirements.txt`).
- Pinned dependencies: `requirements.txt` (source of truth for installs).
- Project metadata: `pyproject.toml` (informational; does not replace `requirements.txt`).

## Dependency groups
- Fetch/scrape: `requests`, `beautifulsoup4`, `yt-dlp`.
- Transcription: `faster-whisper`, `ctranslate2`, `onnxruntime`, `av`, `numpy`, `huggingface_hub`, `tokenizers`.
- Hook rendering: `Pillow` (+ ffmpeg).
- Upload: `google-api-python-client`, `google-auth*`, `googleapis-common-protos`.
- GUI: Tkinter (Python stdlib, no pip package).

## Config / state
- `config/config.json`: local settings (Whisper, encoder, YouTube OAuth names, GUI theme, trim/subtitle options). No secrets committed.
- `config/manual_urls.txt`: manual clip URLs.
- `data/state.json`: pipeline state schema must remain stable.
- Video layout: `videos/raw/`, `videos/ready/`, `videos/final/`.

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
- Offset negatif start = mulai lebih awal; offset negatif end = potong lebih pendek.
- `trim_start`/`trim_duration` (detik) adalah override absolut (CLI flag menang atas config).
- `subtitle_margin_v`: safe-zone margin bawah subtitle (ASS `MarginV`, default 680; naikkan = lebih naik).
- `layout`: `blurred_fill` (default, 16:9 foreground + blurred background, 9:16) atau `center_crop`.

## VOD/YouTube highlight ingest (segment-only)
- Input: Twitch VOD (`twitch.tv/videos/<id>`) / YouTube URL.
- `scripts/highlights.py` deteksi kandidat (chat spike via TwitchDownloaderCLI bila tersedia; fallback audio-energy RMS via ffmpeg/yt-dlp stream URL, tanpa download VOD penuh) dan tulis `data/candidates.json`:
  `{"source","generated_at","count","candidates":[{"start","end","score","reason"}]}`.
- `scripts/fetch.py` / `scripts/main.py --vod-url <url>` download hanya section kandidat via yt-dlp `--download-sections` + `--force-keyframes-at-cuts` (butuh ffmpeg/ffprobe). Tidak ada fallback download VOD penuh; jika tidak ada kandidat/section, proses gagal dengan error jelas.

## Verification commands
- ` .venv\Scripts\python.exe -m py_compile scripts\<file>.py`
- ` .venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v`
- ` .venv\Scripts\python.exe scripts\process.py` (idempotent when no pending clips)