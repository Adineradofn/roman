# UI_DESIGN_BRIEF.md — Roman

## Scope & Evidence
- **Inspection basis (read-only):** `AGENTS.md` project documentation and documented scripts/pipeline.
- **Not directly inspected in this session:** `scripts/gui.py` source. Items below distinguish **confirmed project features** from **UI structure to confirm in `gui.py`**.
- **Constraint:** Preserve existing Python/Tkinter architecture. No new product features invented.

## 1. Existing Application Features (Confirmed)
- **Pipeline orchestration:** Full pipeline `fetch → process → hook → (upload optional)` via `run.bat` / `scripts/main.py` / GUI (`scripts/gui.py`).
- **Fetch clips (`scripts/fetch.py`):**
  - Collect clip URLs from TwitchTracker (auto) and/or manual list (`config/manual_urls.txt`).
  - Download clips to `videos/raw/` using `yt-dlp`.
  - Shared helpers/state/log utilities (`load_state/save_state/log/BASE_DIR/STATE_FILE/find_state_key`).
  - Known constraint: TwitchTracker scrape can return HTTP 403; manual URL list is the reliable fallback.
- **Process clips (`scripts/process.py`):**
  - Decode audio via `ffmpeg` (16kHz mono PCM buffer; not passing audio path directly to whisper).
  - Transcribe/translate via `faster-whisper` (`task="translate"`, `vad_filter=True`, `word_timestamps=True`).
  - Generate burst subtitle `.ass`.
  - Render vertical 1080x1920 output to `videos/ready/`.
  - Whisper model cache on D: (`HF_HOME`/`HUGGINGFACE_HUB_CACHE` = `D:\data\whisper`, `download_root=r"D:\data\whisper"`).
- **Add hook (`scripts/add_hook.py`, `scripts/hook.bat`, GUI Hook):**
  - Burn hook text onto ready videos.
  - Save output to `videos/final/`.
- **Upload (`scripts/upload.py`, optional):**
  - Upload to YouTube.
  - 3-hour cooldown between uploads; skipped unless explicitly requested.
- **State & idempotency (`data/state.json`):**
  - Tracks per-clip status.
  - A clip is considered processed only if `videos/ready/<clip_id>.mp4` exists and size > 0 (state alone is not sufficient).
  - Failed entries do not block retry.
- **Logging/launch:**
  - Pipeline logs to `logs/pipeline.log` (`run.bat`).
  - GUI launch via `scripts/gui.py` / `run_gui.bat`.
- **Data folders:** `videos/raw/` (source), `videos/ready/` (rendered), `videos/final/` (hooked), `config/manual_urls.txt`, `config/config.json` (secrets; not committed).

## 2. Main User Workflows
1. **Manual-fetch workflow (reliable path):**
   - Add clip URLs to `config/manual_urls.txt` → run Fetch → clips download to `videos/raw/` → state updated.
2. **Auto-fetch workflow (best-effort):**
   - Run Fetch (TwitchTracker source) → may fail with 403 → user falls back to manual URLs.
3. **Process workflow:**
   - Run Process on pending raw clips → audio extracted → whisper translate/transcribe → `.ass` subtitles generated → 1080x1920 MP4 rendered to `videos/ready/`.
   - Re-run is safe/idempotent (already-ready clips skipped; failed clips retryable).
4. **Hook workflow:**
   - Select/provide hook text → apply to ready video(s) → burned output saved to `videos/final/`.
5. **Full pipeline workflow:**
   - Run end-to-end (fetch → process → hook; upload optional/skipped by default) from GUI or `run.bat`/`scripts/main.py`.
6. **Optional upload workflow:**
   - Explicitly run upload for final clips → respects 3-hour cooldown → uploads to YouTube.
7. **Monitoring/troubleshooting workflow:**
   - Check pipeline/log status (`logs/pipeline.log`), inspect `data/state.json` outcomes, open output folders, retry failed items.

## 3. Existing UI Structure & Navigation (To Confirm in `scripts/gui.py`)
- **Confirmed:** A Tkinter GUI exists (`scripts/gui.py`, launched by `run_gui.bat`) and exposes pipeline operations including Hook (`add_hook.py` + GUI Hook).
- **Likely/confirm:** Single desktop window with action controls/buttons for pipeline stages (Fetch/Process/Hook/Run) and log/status output; possibly minimal navigation rather than multi-page.
- **Redesign implication:** Map existing actions into a clear sidebar/navigation model without adding features; preserve 1:1 action parity with current GUI/CLI entry points.

## 4. Screens to Design (Feature-Parity, No New Features)
1. **Dashboard (Overview / Run)**
2. **Fetch**
3. **Process**
4. **Hook**
5. **Upload (Optional)**
6. **Logs & Status**
7. **Settings / Paths (Read-only summary + existing config touchpoints)**

> Note: “Settings” should only surface configuration that already exists (paths, cache, config files). Do not invent new settings.

## 5. Essential Components & Controls per Screen

### 1) Dashboard
- Stat cards (derived from filesystem/state): Raw clips count (`videos/raw`), Ready (`videos/ready`), Final (`videos/final`), Pending/Failed (from `data/state.json` + file-exists rule).
- Primary actions: `Run Full Pipeline`, `Fetch`, `Process`, `Add Hook` (mirrors existing entry points). `Upload` action secondary/marked optional.
- Pipeline stepper: Fetch → Process → Hook → Upload (optional).
- Recent activity table: Clip ID, stage/status, last update/error (from state/log); actions: Open folder, Retry (where applicable).
- Quick info: last run, output paths, “Upload optional (3h cooldown)”.

### 2) Fetch
- Manual URL input/list editor bound to `config/manual_urls.txt` (multiline); `Save`, `Fetch`.
- Source indicator: TwitchTracker (auto, may 403) / Manual list (reliable). No new sources.
- Fetched clips table: Clip ID, source/URL, download status, file/size, actions (Open raw folder, Retry).
- Status/log snippet area for fetch run.

### 3) Process
- Controls reflecting existing behavior (read-only display where not configurable): model = `faster-whisper` (configured model), task = Translate (EN), VAD = On, word timestamps = On; output = 1080x1920.
- Primary action: `Process Pending Clips`.
- Queue table: Clip ID, decode/transcribe/render status, duration (if available), output path (`videos/ready/<id>.mp4`), error.
- Note: processing is idempotent; ready+non-empty clips skipped.

### 4) Hook
- Vertical 9:16 preview placeholder (thumbnail/frame) for selected ready clip.
- Hook text input; `Apply Hook` / apply to selected.
- Batch option: apply to all ready clips (confirm exact current UI control in `gui.py`).
- Output list for `videos/final/`; open-file/folder actions.
- Minimal style controls only if they already exist; otherwise display fixed/default behavior (confirm in code before exposing controls).

### 5) Upload (Optional)
- Prominent notice: “Optional. 3-hour cooldown between uploads.”
- Final-clips list (`videos/final/`) with selectable items.
- Metadata fields only if supported by existing upload flow/config (`config/config.json`); otherwise keep to existing fields.
- `Upload Selected` (disabled during cooldown/when not configured).
- Cooldown/status indicator.

### 6) Logs & Status
- Scrollable log viewer tailing `logs/pipeline.log` (timestamped).
- Filters: Info/Warning/Error (if parseable); `Open Log File` / `Open Logs Folder`.
- State summary view (read-only) from `data/state.json` with refresh.

### 7) Settings / Paths
- Read-only path summary: workspace, `videos/raw`, `videos/ready`, `videos/final`, `data/state.json`, `logs/pipeline.log`, whisper cache `D:\data\whisper`.
- Links/buttons: Open folder/file location (non-destructive).
- Config presence indicators: `config/manual_urls.txt`, `config/config.json` (never display secrets).

## 6. Important Interactions Between Screens
- **Fetch → Process:** Successful downloads in `videos/raw/` become Process queue items.
- **Process → Hook:** Only clips with valid `videos/ready/<clip_id>.mp4` (>0 bytes) appear as hook-eligible.
- **Hook → Upload:** Hooked outputs in `videos/final/` feed the optional Upload screen.
- **All screens → Logs/Status:** Every run appends to `logs/pipeline.log`; errors/status surface in tables and log viewer.
- **All screens ↔ State:** `data/state.json` reflects status, but file existence/size is the source of truth for “processed”.
- **Dashboard ↔ all:** Dashboard aggregates counts/status and deep-links to the relevant screen/action.
- **Failure/retry loop:** Failed fetch/process/hook items remain retryable without blocking others.

## 7. Minimalist Cyberpunk-Inspired Design Direction

### Visual Identity
- Inspired by Cyberpunk 2077's visual identity.
- Minimalist, futuristic, professional, and clean.
- Avoid excessive gaming aesthetics and decorative sci-fi elements.
- Prioritize usability and readability.

### Theme Support
Design both Dark Mode and Light Mode.

**Dark Mode:**
- Background: #101114
- Surface: #191B20
- Elevated surface: #22252B
- Primary text: #F2F2F2
- Secondary text: #A0A4AB
- Primary accent: #FCEE0A (neon yellow)
- Secondary accent: #00D9E8 (muted cyan)

**Light Mode:**
- Background: #F5F5F2
- Surface: #FFFFFF
- Elevated surface: #ECEDE9
- Primary text: #17181A
- Secondary text: #777B82
- Primary accent: #D9C900 (yellow)
- Secondary accent: #008F9A (muted cyan)

### Typography
- Inter or Segoe UI for body text.
- A modern geometric or futuristic font for headings.
- Monospace typography for logs and technical information.
- Maintain readability across both themes.

### Layout
- Left sidebar navigation.
- Compact top bar with theme switching.
- Clean content areas with consistent spacing.
- Subtle borders and restrained corner rounding.
- Consistent component sizing.

### Components
- Minimal buttons and input fields.
- Clear status indicators.
- Compact data tables.
- Subtle progress indicators.
- Consistent icons and navigation states.

### Design Restrictions
- No excessive neon glow.
- No unnecessary gradients.
- No excessive rounded cards.
- No animated backgrounds.
- No decorative cyberpunk illustrations.
- No excessive visual effects.

### Tkinter Compatibility
- Use flat colors and simple borders.
- Avoid blur, transparency, and effects that are difficult to reproduce in Tkinter.
- Ensure both themes can be implemented using existing Python/Tkinter architecture.

### Accessibility
- Maintain readable contrast.
- Support keyboard navigation.
- Never communicate status through color alone.

## Open Confirmation Items (check `scripts/gui.py` before final design)
- Actual current tabs/sections, button labels, and layout.
- Whether batch hook is supported in GUI and what hook style/position controls exist.
- What upload metadata fields/cooldown UI (if any) currently exist.
- Any existing settings/config inputs exposed in GUI vs CLI-only.
