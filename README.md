<p align="center">
  <img src="assets/roman.png" width="180" alt="Roman icon">
</p>

<h1 align="center">ROMAN</h1>

<p align="center"><b>The auto-editor for any video. Built for the streets of Night City.</b></p>

<p align="center">
  <a href="https://github.com/Adineradofn/roman/releases/latest"><img src="https://img.shields.io/github/v/release/Adineradofn/roman?style=for-the-badge&color=FCEE0A&labelColor=0B0B0F" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-00F0FF?style=for-the-badge&labelColor=0B0B0F" alt="Windows 10 and 11">
  <img src="https://img.shields.io/badge/macOS-12%2B-A855F7?style=for-the-badge&labelColor=0B0B0F" alt="macOS 12+">
  <img src="https://img.shields.io/badge/runs-locally-FF003C?style=for-the-badge&labelColor=0B0B0F" alt="Runs locally">
</p>

<p align="center">
  <img src=".github/roman-demo.gif" width="800" alt="Roman 3.0.0 walkthrough: Dashboard, Add video with auto-subtitles, unified Edit studio, Images and Audio, and Ready to post hub">
</p>

<p align="center"><sub>Sample footage (edited): <a href="https://mango.blender.org">Tears of Steel</a>, © Blender Foundation, <a href="https://creativecommons.org/licenses/by/3.0/">CC BY 3.0</a></sub></p>

> _"Wake the f\*\*\* up, Samurai. We have a city to burn."_ — Johnny Silverhand, _Cyberpunk 2077_

Got raw footage, choom? Jack it in. **Roman** cuts the dead air, writes the subtitles, adds a hook and renders a video that's ready to post.

It works with **your own videos**: vlogs, gameplay, podcasts, tutorials, phone recordings. It can also pull clips from **Twitch** and **YouTube**. Editing runs on your own PC, and your videos are never uploaded for it. No corpo cloud, no subscription, no watermark.

---

## The Chrome — what it does

| Implant | What you get |
|---|---|
| **Any format** | MP4, MOV, MKV, WebM, AVI, WMV, FLV, MTS, MPG, GIF and more. HDR videos get normal colours. |
| **Auto-cut** | Removes silent parts, or keeps only the most active part of a long video. |
| **Auto-subtitles** | Choose **Speech accuracy** (`small` / `medium` / `large-v3-turbo`), auto-process right after downloading from links, normalize quiet speech, edit inline, or click **Re-detect** on any clip. |
| **Unified Edit studio** | Edit single clips and multi-clip montages on one combined NLE timeline with **Split** (`S`), **Cut**, **Restore**, **Zoom**, and full **Undo / Redo** across video, music, voice & images. |
| **Format & Resolution** | Switch between **9:16** and **16:9**, and export in **720p**, **1080p**, **1440p**, or **4K** with scaled subtitles and hooks. |
| **Text / Hooks** | Opening text with emoji support, custom fonts, size, colour, drag-to-position, **rotation** (`-180°` to `+180°`), and optional fade-out. |
| **Images** | Overlay PNG, JPG, or WebP images with proportional **Size** presets, **Width / Height**, **Position X / Y**, **Center**, **Crop**, and **Rotation**. |
| **Face cam** | For streams: face on top, game below. Drag the thin divider line strictly inside the 9:16 frame to adjust the split. |
| **Music & Voice-over** | Add music, record mic, or generate **American & British** TTS voice-overs with live timeline editing and instant volume sliders. |
| **Ready to post** | Copy titles/descriptions or TikTok/IG captions, track `YT`/`TT`/`IG` pills, save cover frames, open upload pages, and auto-sort finished files into dated folders. |
| **Interactive Tutorial** | Built-in 5-step walkthrough on first launch (and replayable anytime from the header or **Settings**). |
| **Logs & Custom Paths** | System health cards, log search/copy/clear, and custom `videos` / `final` output folders in **Settings / Paths**. |

The app comes in English and Indonesian, with a dark and a light theme.

---

## Jack In — install

### Installer (easiest)

1. Download `Roman-Setup-<version>.exe` from the [Releases page](https://github.com/Adineradofn/roman/releases/latest) and run it.
2. Open Roman from the Start menu.

The installer includes Python and downloads the other parts Roman needs, including ffmpeg if you don't have it. It is not signed, so Windows may show "Windows protected your PC": choose **More info → Run anyway**. Uninstalling keeps your videos, settings and history.

If a download fails or a part goes missing, open Roman again: it gets the missing parts and has a **Try again** button. This also works after you move or rename the folder.

### Updates

- **Roman:** when it opens, Roman asks GitHub whether there is a new version and shows **Update now**. It downloads the update, checks that it is the published file, closes, updates and opens again by itself. Your videos, settings and history stay.
- **From 1.1.0 or older,** download and run the new installer once. After that, Roman updates itself.
- **ZIP or source code:** Roman tells you about a new version, but you download it yourself.
- **YouTube or Twitch links stopped working?** Open **Settings / Paths** and click **Fix link downloads**. It gets the newest version of yt-dlp, the tool Roman downloads with. If the new one doesn't start, Roman puts the old one back.

### macOS (Apple Silicon & Intel)

1. Download `Roman-3.0.0.zip` from the [Releases page](https://github.com/Adineradofn/roman/releases/latest) and extract it.
2. Double-click **`setup-mac.command`** once. It creates `.venv`, installs dependencies, and installs/checks `ffmpeg` via Homebrew. If macOS says the developer cannot be verified, right-click → **Open**.
3. Double-click **`Roman-Mac.command`** to launch Roman.

### ZIP or source code (Windows)

1. **Install Python 3.13** from [python.org](https://www.python.org/downloads/) and tick **Add python.exe to PATH**. Versions 3.12 and 3.14 also work; 3.11 and older do not.
2. **Get Roman.** Download `Roman-<version>.zip` from the Releases page and extract it, or clone the repository.
3. **Run `setup.bat`.** It creates `.venv`, installs the Python packages, and checks for ffmpeg and the Visual C++ runtime. If one is missing, it offers to install it with `winget`.
4. **Open Roman** with `roman.vbs`. It also creates a `Roman.lnk` shortcut in the folder.

Things to know:

- The first **Process** run downloads the speech tool (about 500 MB) and shows how far it is. If the internet drops, click **Try again** and it continues where it stopped.
- If you move or rename the folder, run `setup.bat` again.
- To install ffmpeg yourself, run `winget install Gyan.FFmpeg`, or put `ffmpeg.exe` and `ffprobe.exe` in a `bin/` folder inside Roman.
- On Windows 10, the window may need the [WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/). Windows 11 already includes it.

---

## First Gig — make a video

### 1. Add video — load the footage

**From your PC:** choose **Choose videos** and pick one or more files. MP4, MOV, MKV, WebM, AVI and most other formats work, including HDR videos from phones, with any file name. Roman works on a copy, so your original is never changed.

**From a link:** paste a Twitch or YouTube link and choose **Download**.

- **Twitch clips** are saved right away.
- **Twitch clips by streamer:** under **Find Twitch clips**, type one or more names, choose a time, and click **Find clips**. You don't need an account, and Roman remembers the names.
- **Long videos** (Twitch streams and YouTube) are never downloaded whole. Roman scans them for the liveliest moments, like a netrunner skimming a braindance. Tick the ones you want, or type your own times, and each one becomes its own video.
- YouTube often shares which parts are replayed most, so that takes only seconds. Otherwise Roman listens to the whole video, which uses about 90 MB of internet data per hour of Twitch stream, or about 20 MB per hour of YouTube video. It asks first when that is more than 100 MB, and deletes the sound afterwards.

**Out of ideas?** Under **Advanced**, **Get a new video** looks for a popular Twitch clip from any game on TwitchTracker. That site often blocks Roman; then it uses your saved links.

### 2. Process — the ripperdoc's chair

Pick **How to shorten it** and the **Subtitle language**, choose your video, then click **Process this video**.

| How to shorten it | Best for |
|---|---|
| **Don't shorten** | Videos that are already edited. Only silence before the first and after the last words is trimmed. |
| **Cut silent parts** | Vlogs, podcasts, tutorials and anything with long pauses. |
| **Keep only the best part** | Long videos. Keeps about 30 seconds where the most is happening. Clips up to 90 seconds stay whole. |

If a quarter or more of a clip is silent, Roman keeps it whole and asks in Preview: **Cut silent parts** or **Keep whole clip**. Clips with little or no speech are saved without subtitles.

### 3. Preview — your braindance editor

Play the video, fix or remove individual subtitles (or use **Delete all** to clear them at once; **Reset** brings back the original text), add a hook, and set the background. Edits save as you go. Choose **Apply / Render** to create the finished video in `videos/final/`.

- **Text size:** the subtitles and the hook each have their own size and colour. Roman remembers them for your next videos; **Standard look** brings back the standard size, colour and font.
- **Text colour, outline and spoken word:** pick a colour, a thin, medium or thick outline, and a colour for **Highlight the spoken word**. Videos processed with Roman 1.2 or older need **Process again** for the highlight; Roman asks first if that replaces subtitles you edited.
- **Face cam:** choose **On** and drag a box around the face cam. The face goes on top and the game below. Drag the yellow line on the video to make one of them bigger, and drag the game left or right to show the part you want. **Automatic size** lets Roman choose the sizes again. It is off by default, applies only to the video you are editing, and works only in the vertical format. For the next clip of the same streamer, one click on **On** is enough. If the streamer moves the camera, choose **Change the face** and draw the box again.
- **Length and zoom:** drag the ends of the **Length** bar to shorten the clip, or pause where you want a cut and click **Split**, select a part, then click **Cut part** (or press `Delete`) to remove it. Click a cut part to **Restore part**, or use **Uncut** and **Redo** to step back and forward. Playback skips over cut parts smoothly. Pause where you want a zoom and click **Zoom on face** or **Zoom on another spot**, then drag it on the bar and choose how strong it is. **Suggest zooms** puts them where someone talks. Subtitles never zoom. Zoom is off while **Face cam** is on.
- **Keep mostly voices:** makes background music quieter, and also the game sound. How well it works depends on the clip, so listen to **Before** and **After**. It keeps singing, and it can't promise that a video gets no copyright claim.
- **Make all videos:** makes several finished videos with the look on your screen. Each one keeps its own subtitles and hook, and you can untick the ones you don't want.
- **Your own font:** in **Subtitle font** or **Hook font**, choose **Add your own font...** and pick a `.ttf` or `.otf` file. Letters the font doesn't have use the standard one. Variable fonts don't work: use a file from the font's `static` folder. If you earn money from your videos, check that the font's licence allows it.
- **Fall in / Fall off:** how subtitles appear and disappear. **Instant** is the standard; **Fast** and **Slow** let them drop in and out.

### 4. Montage — one long braindance

Click **New montage** and tick processed clips. Then:

- Drag the clips into the right order, or use the arrows. Click a clip to jump the playhead to it.
- Press **Play** to watch the whole video with subtitles, names, zooms, music and voice on **one combined timeline** before anything is rendered.
- Scrub anywhere along the ruler, zoom the timeline (`-` / `Fit` / `+`), and edit across all clips with one playhead: press `S` or **Split** to split at the playhead, select a part and click **Cut part** (or `Delete`) to collapse it out of playback, click a cut seam or turn on **Show cut parts** to restore removed sections, and use montage-wide **Undo** / **Redo**.
- Drag clip edges to trim or add zooms directly on the aligned **Zoom** track. This counts only for the montage; the clips themselves never change.
- Each clip starts with the streamer's name. Type another text, or turn the names off.
- Choose **Horizontal 16:9** (standard) or **Vertical 9:16**. This doesn't change the setting for your short videos.

**Make montage** creates the video in `videos/final/montages/` with a clean date-first filename. All clips get about the same loudness. A 10-minute montage took 3 minutes on our test PC.

### 5. Audio — tune the radio

Choose a montage or a single clip, then add sound:

- **Music:** add your own file, then set its volume, where the song starts, how it fades, and whether it repeats.
- **Record** your voice while the video plays, or add a recording. The video is muted while you record, unless you say that you use headphones.
- **Type a voice-over:** choose one of the English voices and a speed, then click **Listen**. Nothing changes in your video until you click **Add to video**, which puts the voice where the video is paused. Everything runs on your PC; the first time, Roman downloads the voices (about 115 MB). If a name sounds wrong, write how it should sound under **How to say difficult words**.
- Drag music and voice-overs on the bars to move them. The music gets quieter when someone talks.

Then go back to Montage or Preview to make the video.

### 6. Ready to post — meet the fixer

Finished videos are saved with clean date-first names in `videos/final/clips/` and `videos/final/montages/`. When you mark a video as posted, Roman moves it (and its cover image) into `videos/final/posted/`. If you have older files sitting directly in `videos/final/`, click **Organize old files** (or **Settings / Paths → Storage → Organize finished videos**) to sort them safely and move legacy/duplicate files into `videos/final/archive/`.

For a montage, the description already has a credit and link for every streamer, and YouTube chapters when there are enough clips.

- **Filter and track:** switch between **To post**, **Posted**, and **All**, search by title, streamer, or filename, filter by **Clips** / **Montages** or missing platform, and check `YT` / `TT` / `IG` status pills on every card.
- **Copy and upload:** copy the **Title** and **Description** for YouTube, or click **Copy for TikTok / IG** for one combined caption + hashtags. Open **YouTube Studio**, **TikTok**, or **Instagram** straight from the page.
- **Cover frame and file actions:** pause on any frame and click **Save cover frame** (`<video>_cover.jpg`), jump back with **Edit in Preview** / **Edit in Montage**, **Rename file**, or **Delete file**.

Then click **Mark as posted**. Roman never posts from the app on its own.

### Before you post other people's clips

YouTube can turn off earnings for channels that mostly reuse other people's videos. Its [rules on reused content](https://support.google.com/youtube/answer/1311392) ask for a clear change of your own, such as commentary. Your own voice-over helps, but it is no guarantee. Credit the streamers, ask them when you can, and use music you are allowed to use.

### Running out of space?

**Settings / Paths → Storage** shows what takes space and lists files you no longer need. Nothing is deleted until you choose it, and processed clips that a montage uses are never in the list.

### Known glitches

- Videos with little or no speech, such as music only, are saved without subtitles.
- Subtitles can be in English or in the language spoken in the video, not in a third language.
- If a video has several soundtracks, Roman uses the first one. Copy-protected videos, such as films from streaming apps, don't work.
- Add your videos with the **Add video** page. Files copied into `videos/raw/` by hand must be `.mp4`, with only letters, numbers, `-` and `_` in the name.

---

## Netrunner Access — command line

The installed app opens with `Roman.exe` and doesn't include `roman.vbs` or `roman.bat`; those are in the ZIP and source code.

- App window: `roman.vbs` (no console) or `roman.bat`.
- Text menu: `roman.bat cli`.
- Full automatic pipeline: `scripts\run.bat`. It fetches, processes and renders to `videos/ready/` with your last Preview settings, without a hook. It uploads to YouTube only if you add your own upload keys and set `upload_review_only` to `false` in `config/config.json`.
- Run Python scripts from the Roman folder with `.venv\Scripts\python.exe`.

## System Requirements

- 64-bit Windows 10 or 11.
- Python 3.12–3.14, with the packages pinned in `requirements.txt`. The installer includes Python; `setup.bat` installs the packages.
- Microsoft Visual C++ runtime (x64), for speech transcription.
- ffmpeg and ffprobe: on PATH, in `bin/`, or installed by `setup.bat`.
- No graphics card needed. Speech transcription runs on the processor by default.

See `docs/specs.md` for runtime details.

---

## Cyberdeck Schematics — folders

```
roman/
├─ roman.vbs                Opens the app (no console)
├─ roman.bat                Opens the app, or the text menu with "cli"
├─ setup.bat                One-time setup (Python packages + ffmpeg)
├─ requirements.txt         Python dependencies
├─ assets/                  Icons
├─ config/
│  └─ config.example.json   setup.bat copies it to config.json for local settings
├─ docs/                    Notes
├─ gui/                     App pages (HTML, CSS, JavaScript)
├─ installer/               Builds the release files (Inno Setup) and Roman.exe
├─ scripts/                 Pipeline + app source
├─ tests/
└─ videos/
   ├─ raw/                  Copies of the videos you add
   ├─ cut/                  Cut videos and their subtitle text
   ├─ ready/                Videos from the automatic pipeline
   └─ final/                Finished videos and montages
      ├─ clips/             Unposted finished clips
      ├─ montages/          Unposted finished montages
      ├─ posted/            Videos moved here after marking as posted
      └─ archive/           Legacy or duplicate files moved by Organize old files
```

Created on use and ignored by git: `.venv/`, `data/`, `logs/`, `videos/*`, `config/config.json`, `Roman.lnk`.

### Under the hood

- **Tools:** ffmpeg cuts and renders, faster-whisper transcribes, yt-dlp downloads, Pillow draws the hook, and pywebview shows the window.
- **Subtitles** are stored in bursts of 2–4 words with exact timing. On screen, each caption starts with the voice and stays long enough to read (`readable_bursts` in `scripts/render_look.py`).
- **Your edits are kept apart** from the original transcription, so you can always reset them.
- **Nothing is done twice:** finished videos are skipped, and saved cuts are reused.
- **Voices:** [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) (Apache 2.0) reads typed text, with word lists from [misaki](https://github.com/hexgrad/misaki) and [g2p](https://github.com/Kyubyong/g2p). [Spleeter](https://github.com/deezer/spleeter) (MIT) powers Keep mostly voices. Both are downloaded the first time you use them.
- **Speech model folder:** `D:\data\whisper` when there is a writable D: drive, otherwise `%LOCALAPPDATA%\Roman\whisper`.

---

## Upcoming Gigs

1. **Smarter moment picking** — use AI on the picture, sound and speech to rank moments and cut with context.
2. **Subtitle-only mode** — add subtitles to a full-length video without trimming anything.
3. **UI polish** — smoother controls, better progress display and accessibility.
4. **Signed installer** — so Windows no longer warns about it.
5. **New app icon** — more neon, more Night City.

---

## Who's Roman?

The name comes from **Roman Carax** in [_Cyberpunk: Edgerunners 2_](https://en.wikipedia.org/wiki/Cyberpunk:_Edgerunners_2) (Studio Trigger and CD PROJEKT RED, Netflix, 2026): a young aspiring filmmaker obsessed with documenting the unfiltered truth of Night City. This Roman has the same job. You find the moment, and it makes the cut.

New to Night City? A quick shard:

| Slang | In _Cyberpunk 2077_ | In Roman |
|---|---|---|
| **Choom** | A friend | You |
| **Chrome** | Cybernetic implants | The features |
| **Ripperdoc** | Installs and removes implants | The Process page |
| **Braindance** | A recorded experience you can replay and edit | The Preview page |
| **Fixer** | Connects mercs with jobs | The Ready to post page |
| **Netrunner** | A hacker | Anyone using the command line |

---

## Legal Shard

Roman is an unofficial fan-inspired project and is not approved/endorsed by CD PROJEKT RED. _Cyberpunk 2077_ and _Cyberpunk: Edgerunners_ belong to their respective owners.

This is a personal project. Only edit and post videos you have the right to use, and respect the terms of service of Twitch, YouTube and wherever you post.
