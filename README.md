<p align="center">
  <img src="assets/roman.png" width="180" alt="Roman icon">
</p>

# Roman — Night City Clip Pipeline

> _"Keep filming. Even when the city burns."_ — inspired by Roman Carax, _Cyberpunk: Edgerunners 2_

**Roman** is a local-first Twitch clip pipeline that turns raw video into punchy, vertical shorts — fetch, process, preview, and post. The name is a nod to **Roman Carax**, the young filmmaker at the heart of _Cyberpunk: Edgerunners 2_ who documents unfiltered truth in Night City with an old 35mm camera. Like Roman, this tool cares about capturing the right moment and cutting it with intent — except our braindances are clips and our editing deck is ffmpeg.

---

## About

This project automates the boring parts of short-form clip production so you can focus on choosing the moments that matter. It runs on Windows with a Python virtual environment, ffmpeg, faster-whisper, and a desktop window (pywebview) — no console windows, no manual command lines needed for day-to-day use.

The pipeline follows four stages:

1. **Fetch** — discover clips from Twitch (manual URL list fallback; live scraping is HTTP 403) and download to `videos/raw/`. For Twitch VOD/YouTube URLs, Roman detects highlight candidates (`data/candidates.json`) and downloads only selected sections (`yt-dlp --download-sections`, no full-VOD fallback).
2. **Process** — cut the clip (`cut_mode`), transcribe with faster-whisper into 2–4 word subtitle bursts, and save a clean video plus its subtitle text in `videos/cut/`.
3. **Preview** — play the clip, fix or remove subtitle lines (saved as you type, kept apart from the original transcription), add a hook (drag it on the video to move it; keep it until the end or fade it out after a set time), set subtitle position and background (blurred bars, black bars, or crop to fill) live, then Apply to render everything in one pass into `videos/final/` (1080x1920, 9:16). `scripts/run.bat` and the CLI menu instead render to `videos/ready/` with the last saved Preview settings and add the hook as a separate step; `scripts/process.py --cut-only` stops before it.
4. **Ready to post** — copy a suggested title and description (from the hook or the Twitch title, streamer and game), post the video yourself, then mark it as posted. History is kept in `data/posts/`. `scripts/upload.py` can still send videos to the YouTube Data API v3 from the command line.

The app window (`scripts/gui_web.py`, pages in `gui/`) covers all four stages, with a dark and a light theme and English or Indonesian labels.

---

## Folder Structure

```
roman/                      (portable release root)
├─ roman.bat                Launcher (GUI default)
├─ roman.vbs                No-console GUI launcher
├─ setup.bat                One-time setup (Python packages + ffmpeg)
├─ requirements.txt         Python dependencies
├─ README.md
├─ assets/                  Icons
├─ config/
│  └─ config.example.json   setup.bat copies it to config.json for local settings
├─ installer/               Builds the release files (Inno Setup)
├─ gui/                     App pages (HTML, CSS, JavaScript)
├─ scripts/                 Pipeline + app source
├─ docs/                    Notes
├─ tests/
└─ videos/                  Runtime media (raw/cut/ready/final) — Night City’s raw footage, analog glitch and all, as if Roman Carax shot it on burnt 35mm in Edgerunners 2
```

Runtime/local folders (created on use, ignored by git): `.venv/`, `data/`, `logs/`, `videos/*`, `config/config.json`, `Roman.lnk`.

---

## Setup

### Installer (easiest)

1. Download `Roman-Setup-<version>.exe` from the [Releases page](https://github.com/Adineradofn/roman/releases/latest) and run it.
2. Open Roman from the Start menu.

The installer includes Python and downloads the other parts Roman needs, including ffmpeg if you don't have it. It is not signed, so Windows may show "Windows protected your PC": choose **More info → Run anyway**. Uninstalling keeps your videos, settings and history.

### ZIP or source code

1. **Install Python 3.13** from [python.org](https://www.python.org/downloads/) and tick **Add python.exe to PATH**. Versions 3.12 and 3.14 also work; 3.11 and older do not.
2. **Get Roman.** Download `Roman-<version>.zip` from the Releases page and extract it, or clone the repository.
3. **Run `setup.bat`.** It creates `.venv`, installs the Python packages, and checks for ffmpeg and the Visual C++ runtime. If one is missing, it offers to install it with `winget`.
4. **Open Roman** with `roman.vbs`. It also creates a `Roman.lnk` shortcut in the folder.

Things to know:

- The first **Process** run downloads the speech model (about 500 MB), so it takes longer.
- If you move or rename the folder, run `setup.bat` again.
- To install ffmpeg yourself, run `winget install Gyan.FFmpeg`, or put `ffmpeg.exe` and `ffprobe.exe` in a `bin/` folder inside Roman.
- On Windows 10, the window may need the [WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/). Windows 11 already includes it.

## Your First Video

1. **Fetch** — paste a Twitch clip link and download it.
2. **Process** — select the clip and choose **Process Selected**.
3. **Preview** — fix the subtitles, add a hook, then choose **Apply / Render**.
4. **Ready to post** — copy the title and description, post the video, then choose **Mark as posted**.

## Command Line

- App window: `roman.vbs` (no console) or `roman.bat`.
- Full automatic pipeline: `scripts\run.bat`.
- Text menu: `roman.bat cli`.
- Run Python scripts from the Roman folder with `.venv\Scripts\python.exe`.

## Requirements

- Windows 10 or 11.
- Python 3.12–3.14, with the packages pinned in `requirements.txt` (installed by `setup.bat`).
- Microsoft Visual C++ runtime (x64), for speech transcription.
- ffmpeg and ffprobe: on PATH, in `bin/`, or installed by `setup.bat`.
- See `docs/specs.md` for runtime details.

---

## Design Notes

- **Subtitle bursts** are stored as 2–4 words with exact word timing. When shown (Preview and render), each caption still starts with the voice but is held long enough to read, and captions in fast speech are joined up to 42 characters (`readable_bursts` in `scripts/render_look.py`).
- **Hook text** wraps to the frame width and supports emoji (Segoe UI Emoji). `scripts/hook_image.py` draws it for Preview, the final render and `scripts/add_hook.py`, so all three look the same.
- **Theme and language** are switched in the window header and saved as `ui_theme` and `ui_language` in `config/config.json`.
- **Idempotency**: clips whose ready or final video still exists are skipped; saved cuts in `videos/cut/` are reused instead of transcribing again; failed state entries do not block retries.
- **Speech model folder**: `D:\data\whisper` when there is a writable D: drive, otherwise `%LOCALAPPDATA%\Roman\whisper` (`scripts/runtime.py`).

---

## Future Goals

> _"The city doesn't care about your dream. Make it care."_

1. **AI-powered clip selection & scoring** — local or cloud models (vision + audio + transcription context) to rank moments, judge "does this cut feel right?", and auto-cut with context awareness. Think of a netrunner scanning braindances for the perfect fragment.
2. **UI polish** — further refine layout, feedback, and accessibility; smoother controls and better progress visibility.
3. **Signed installer** — sign the setup file so Windows no longer warns about it.
4. **Program icon** — design a distinct app icon (Neon / Night City inspired) for the EXE, window title bar, and launchers.
5. **Subtitle-only mode** — add a separate function that burns subtitles onto a video **without cutting it** (reverse pipeline: full-length clip + punchy captions), with configurable styles and no trim.

---

## Reference

- _Cyberpunk: Edgerunners_ — CD Projekt Red & Studio Trigger, Netflix, 2022. Standalone sequel _Cyberpunk: Edgerunners 2_ — a 2026 anime series directed by Yoh Yoshinari, written by Bartosz Sztybor, with character design by Yuto Suzuki — released October 20, 2026. Its story follows **Roman Carax**, a young filmmaker from the Badlands who documents raw, unfiltered truth in Night City with a 35mm camera. Themes: authentic storytelling, cyberware, high-speed action, and the cost of chasing a dream. [Wikipedia](https://en.wikipedia.org/wiki/Cyberpunk:_Edgerunners_2)

---

## License

Personal project. Use responsibly; respect Twitch and YouTube terms of service.
