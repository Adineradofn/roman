<p align="center">
  <img src="assets/roman.png" width="180" alt="Roman icon">
</p>

# Roman — Night City Clip Pipeline

> _"Keep filming. Even when the city burns."_ — inspired by Roman Carax, _Cyberpunk: Edgerunners 2_

**Roman** is a local-first Twitch clip pipeline that turns raw video into punchy, vertical shorts — fetch, process, add hooks, and upload. The name is a nod to **Roman Carax**, the young filmmaker at the heart of _Cyberpunk: Edgerunners 2_ who documents unfiltered truth in Night City with an old 35mm camera. Like Roman, this tool cares about capturing the right moment and cutting it with intent — except our braindances are clips and our editing deck is ffmpeg.

---

## About

This project automates the boring parts of short-form clip production so you can focus on choosing the moments that matter. It runs entirely on Windows with a Python virtual environment, ffmpeg, faster-whisper, and a Tkinter GUI — no console windows, no manual command lines needed for day-to-day use.

The pipeline follows four stages:

1. **Fetch** — discover clips from Twitch (manual URL list fallback; live scraping is HTTP 403) and download to `videos/raw/`. For Twitch VOD/YouTube URLs, Roman detects highlight candidates (`data/candidates.json`) and downloads only selected sections (`yt-dlp --download-sections`, no full-VOD fallback).
2. **Process** — cut the clip (`cut_mode`), transcribe with faster-whisper into 2–4 word subtitle bursts, and save a clean video plus its subtitle text in `videos/cut/`.
3. **Preview** — play the clip, set subtitle position and background (blurred bars, black bars, or crop to fill) live, then Apply to render the 1080x1920 (9:16) video into `videos/ready/`. `scripts/run.bat` and the CLI menu do this step automatically with the last saved Preview settings; `scripts/process.py --cut-only` stops before it.
4. **Upload** — send to YouTube Data API v3 with cooldown and review-only defaults.

On top of the CLI stages, a GUI (`scripts/gui.py`) gives you three main buttons — **Run Program**, **Hook**, **Upload** — plus an Advanced panel, a light/dark lamp toggle, and emoji-safe hook entry.

---

## Folder Structure

```
roman/                      (portable release root)
├─ roman.bat                Launcher (GUI default)
├─ roman.vbs                No-console GUI launcher
├─ setup.bat                One-time setup (creates .venv, installs deps)
├─ requirements.txt         Python dependencies
├─ README.md
├─ assets/                  Icons
├─ config/
│  ├─ config.example.json   Copy to config.json for local settings
│  └─ manual_urls.example.txt
├─ scripts/                 Pipeline + GUI source
├─ docs/                    Notes
├─ tests/
└─ videos/                  Runtime media (raw/cut/ready/final) — Night City’s raw footage, analog glitch and all, as if Roman Carax shot it on burnt 35mm in Edgerunners 2
```

Runtime/local folders (created on use, ignored by git): `.venv/`, `data/`, `logs/`, `videos/*`, `config/config.json`.

---

## Quick Start

- Launch GUI: `roman.vbs` (recommended — no CMD window) or `roman.bat`.
- Run the full pipeline: `scripts\run.bat`.
- CLI entry: `roman.bat cli` or `.venv\Scripts\python.exe scripts\main.py`.
- Use `.venv\Scripts\python.exe` from `D:\Coding\roman` for all Python commands.

## Requirements

- Python 3.13.3 (venv) + pinned deps in `requirements.txt` (install via `setup.bat`).
- ffmpeg/ffprobe on PATH.
- See `docs/specs.md` for full runtime/spec details and `pyproject.toml` metadata.

---

## Design Notes

- **Subtitle bursts** are stored as 2–4 words with exact word timing. When shown (Preview and render), each caption still starts with the voice but is held long enough to read, and captions in fast speech are joined up to 42 characters (`readable_bursts` in `scripts/render_look.py`).
- **Hook text** supports emoji via a UTF-8 file path (`--hook-file`) and a Notepad-safe entry dialog; emoji render with Segoe UI Emoji.
- **GUI theme** is a lamp in the header: lit bulb = light mode, dim bulb = dark mode; preference saved as `gui_theme` in `config/config.json`.
- **Idempotency**: clips with an existing non-zero `videos/ready/<clip_id>.mp4` are skipped; saved cuts in `videos/cut/` are reused instead of transcribing again; failed state entries do not block retries.
- **Whisper cache is pinned to D:** to avoid C: spillover.

---

## Future Goals

> _"The city doesn't care about your dream. Make it care."_

1. **AI-powered clip selection & scoring** — local or cloud models (vision + audio + transcription context) to rank moments, judge "does this cut feel right?", and auto-cut with context awareness. Think of a netrunner scanning braindances for the perfect fragment.
2. **UI polish** — further refine layout, feedback, and accessibility; smoother controls and better progress visibility.
3. **Standalone EXE** — package the GUI and pipeline into a single Windows executable so users can run it without Python setup.
4. **Program icon** — design a distinct app icon (Neon / Night City inspired) for the EXE, window title bar, and launchers.
5. **Subtitle-only mode** — add a separate function that burns subtitles onto a video **without cutting it** (reverse pipeline: full-length clip + punchy captions), with configurable styles and no trim.

---

## Reference

- _Cyberpunk: Edgerunners_ — CD Projekt Red & Studio Trigger, Netflix, 2022. Standalone sequel _Cyberpunk: Edgerunners 2_ — a 2026 anime series directed by Yoh Yoshinari, written by Bartosz Sztybor, with character design by Yuto Suzuki — released October 20, 2026. Its story follows **Roman Carax**, a young filmmaker from the Badlands who documents raw, unfiltered truth in Night City with a 35mm camera. Themes: authentic storytelling, cyberware, high-speed action, and the cost of chasing a dream. [Wikipedia](https://en.wikipedia.org/wiki/Cyberpunk:_Edgerunners_2)

---

## License

Personal project. Use responsibly; respect Twitch and YouTube terms of service.
