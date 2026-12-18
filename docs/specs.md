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

### Optional trim/subtitle config keys
```json
{
  "trim_start_offset": -0.5,
  "trim_end_offset": 0.5,
  "trim_start": null,
  "trim_duration": null,
  "subtitle_margin_v": 680
}
```
- Offset negatif start = mulai lebih awal; offset negatif end = potong lebih pendek.
- `trim_start`/`trim_duration` (detik) adalah override absolut (CLI flag menang atas config).

## Verification commands
- ` .venv\Scripts\python.exe -m py_compile scripts\<file>.py`
- ` .venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v`
- ` .venv\Scripts\python.exe scripts\process.py` (idempotent when no pending clips)