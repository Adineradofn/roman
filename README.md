<p align="center">
  <img src="assets/roman.png" width="160" alt="Roman icon">
</p>

<h1 align="center">ROMAN</h1>

<p align="center"><b>The local auto-editor for Shorts, Reels, TikTok & YouTube. Built for the streets of Night City.</b></p>

<p align="center">
  <a href="https://github.com/Adineradofn/roman/releases/latest"><img src="https://img.shields.io/github/v/release/Adineradofn/roman?style=for-the-badge&color=FCEE0A&labelColor=0B0B0F" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-00F0FF?style=for-the-badge&labelColor=0B0B0F" alt="Windows 10 and 11">
  <img src="https://img.shields.io/badge/macOS-12%2B-A855F7?style=for-the-badge&labelColor=0B0B0F" alt="macOS 12+">
  <img src="https://img.shields.io/badge/runs-locally-FF003C?style=for-the-badge&labelColor=0B0B0F" alt="Runs locally">
</p>

<p align="center">
  <img src=".github/roman-demo.gif" width="840" alt="Roman 3.0 walkthrough: Add video, live preview, hooks, image overlays, 4K render, and Ready to post">
</p>

<p align="center"><sub>Sample footage: <a href="https://mango.blender.org">Tears of Steel</a>, © Blender Foundation, <a href="https://creativecommons.org/licenses/by/3.0/">CC BY 3.0</a></sub></p>

> _"Wake the f\*\*\* up, Samurai. We have a city to burn."_ — Johnny Silverhand

Drop raw footage in. **Roman** cuts dead air, writes timed subtitles, adds hooks, stickers, music & voice-overs, and renders straight to **720p–4K** on your own PC or Mac. **No cloud. No subscription. No watermark.**

---

## The Chrome — What It Does

| Implant | Upgrade |
|---|---|
| **Any format** | MP4, MOV, MKV, WebM, AVI, GIF & more — HDR auto-mapped cleanly. |
| **Smart ingest** | Local files, Twitch/YouTube links (**Find best moments — Top 5 / 10 / 20** or **Full video**), & Twitch Clip Finder — all driven by one shared **Speech & Cut Settings** bar. |
| **Auto-subtitles** | Pick **Speech accuracy** (`small` / `medium` / `large-v3-turbo`), **FPS / Game** preset + custom callouts, optional vocal isolation, edit inline, **Re-detect**, and **delete old Whisper models** in **Settings**. |
| **Unified Edit studio** | Single clips & multi-clip montages on one timeline — **Clips**, **Zoom**, **Music**, **Voice/TTS**, **Images**, & **Text** tracks, **Split** (`S`), **Cut**, **Video Zoom (`−`/`%`/`+`)**, drag-and-drop, and full **Undo / Redo**. |
| **Text, Stickers & Fonts** | **8 built-in creator fonts** (*Montserrat ExtraBold, Bebas Neue, Anton, Poppins Bold, Oswald, Bangers, Rubik, Inter*), custom `.ttf`/`.otf` fonts, **select/drag/resize text & images on the preview**, rotation, align/outline/bold/box, and draggable `9:16` face-cam split line. |
| **Music & TTS** | Add local music, **download music straight from links (`yt-dlp`)**, reuse tracks from your **Recent library**, record mic, or generate **American & British** offline TTS. |
| **Speed & Style** | **9:16 / 16:9**, **720p–4K**, **Look Presets**, and optional **GPU acceleration** (`NVENC` / `QSV` / `AMF`). |
| **Ready to post** | Dated `clips/` / `montages/` / `posted/` folders, 1-click TikTok/IG captions, cover frame capture, `YT`/`TT`/`IG` tracking, EN/ID UI, Dark/Light mode, & built-in **Tutorial**. |

---

## Jack In — Install

### Windows (Easiest)
1. Download **`Roman-Setup-<version>.exe`** from [Releases](https://github.com/Adineradofn/roman/releases/latest) and run it (Python included).
2. Open Roman from the Start menu. *(Unsigned installer: click **More info → Run anyway**.)*

### macOS (Apple Silicon & Intel)
1. Download **`Roman-<version>.zip`** from [Releases](https://github.com/Adineradofn/roman/releases/latest) and extract it *(no separate `.dmg` yet)*.
2. Double-click **`setup-mac.command`** once *(right-click → **Open** if blocked)* — installs `.venv`, packages, and checks `ffmpeg` via Homebrew.
3. Double-click **`Roman-Mac.command`** to launch.

### Source / ZIP (Windows)
Requires **Python 3.12–3.14**. Extract `Roman-<version>.zip`, run `setup.bat`, then open `roman.vbs`.

> **Updates:** Windows installer auto-updates from inside Roman (**Update now**). Links broken? Open **Settings / Paths → Fix link downloads** to update `yt-dlp`.

---

## The 4-Step Gig

1. **Dashboard** — Overview of your pipeline + clickable stat cards.
2. **Add video** — Set your **Cut mode**, **Subtitle language**, and **Speech accuracy** once at the top, then drop local files, paste links, or grab Twitch clips.
3. **Edit** — Pick `9:16`/`16:9` + `720p–4K`, tweak **Text**, **Images**, **Subtitles**, **Style** (Look Presets), **Audio** (file/link music + TTS), and **Clips**, then hit **Render**.
4. **Ready to post** — Preview your finished file, copy YouTube or TikTok/IG captions, grab a cover frame, open your own upload studio, and mark `YT` / `TT` / `IG` as posted.

| Key | Action |
|---|---|
| `Space` | Play / Pause |
| `S` | Split at playhead |
| `Delete` | Cut selected part (video, music, or image) |
| `Ctrl+Z` / `Ctrl+Y` | Undo / Redo across all tracks |
| `←` / `→` | Step frame (`Shift` for fine step) |

---

<p align="center"><sub>Built for creators who own their workflow. First launch includes an interactive spotlight tour.</sub></p>

---

## System Requirements

| Component | Minimum | Recommended |
|---|---|---|
| **OS** | Windows 10 (64-bit) or macOS 12+ | Windows 11 (64-bit) or macOS 14+ |
| **CPU** | 4-core modern CPU | 6+ cores (Intel / AMD / Apple Silicon) |
| **RAM** | 8 GB | 16 GB+ (best for `medium` / `large-v3-turbo` & 4K) |
| **GPU** | Optional (CPU `libx264` works) | NVIDIA (`NVENC`), Intel (`QSV`), or AMD (`AMF`) for 3–5× faster renders |
| **Disk** | ~2 GB free (app + `small` model) | 5–10 GB+ free for videos, render cache, and models |

*Whisper model sizes (delete unused ones anytime in **Settings**):* `small` ~500 MB · `medium` ~1.5 GB · `large-v3-turbo` ~1.6 GB.

---

## License

Roman is open-source and free to use, modify, and share for personal or commercial editing workflows. Attribution is appreciated. External/bundled tools (`ffmpeg`, `yt-dlp`, `faster-whisper`, `kokoro-onnx`) remain under their respective licenses.

## Caution

- **You own what you publish.** Only download, edit, and repost videos, Twitch/YouTube clips, music, or fonts that you have the rights or permission to use.
- **100% local & no bypass.** Roman runs on your own machine and never bypasses logins, paywalls, or DRM.
- **Review before posting.** Always double-check auto-generated subtitles, audio levels, and copyright claims before uploading.
