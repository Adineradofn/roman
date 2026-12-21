# Google Stitch Prompt — Roman

Design a clean, modern desktop dashboard UI for a Windows app called **“Roman”** — an automated Valorant clip pipeline. The app helps a solo creator fetch, process, subtitle, add a hook, and optionally upload short-form vertical clips.

## Platform & Style
- Desktop app (Windows), dark theme with Valorant-inspired accents (deep charcoal background, red/crimson primary, soft neutral text).
- Minimal, professional, not gamey; clear hierarchy, rounded corners, subtle borders, good spacing.
- Typography: clean sans-serif (Segoe UI/Inter feel); strong section headings, readable body text.

## Main Layout
- Left sidebar navigation with icons + labels: **Dashboard, Fetch, Process, Hook, Upload, Logs, Settings**.
- Top bar: app name “Roman” + tagline “Valorant Clip Pipeline”, current workspace path indicator, and a small status pill (Idle / Running / Error).

## Dashboard (Home)
- Top row of 4 stat cards: “Raw Clips” (count), “Ready Clips”, “Final Clips”, “Pending/Failed”.
- Primary action panel with large buttons: “Run Full Pipeline”, “Fetch”, “Process”, “Add Hook” (each with a short description). “Upload” shown as secondary/optional.
- “Pipeline Status” card showing step progress (Fetch → Process → Hook → Upload optional) with a horizontal stepper/progress indicator.
- “Recent Activity” table: Clip ID, Stage, Status (Downloaded/Processed/Hooked/Failed), Updated time, and a small action menu.
- Right-side “Quick Info” card: last run time, output folders (`videos/raw`, `videos/ready`, `videos/final`), and note “Upload is optional (3h cooldown)”.

## Fetch Screen
- Section to add manual clip URLs (multi-line text input) with “Save URLs” and “Fetch Clips” buttons.
- Source label/info: “TwitchTracker (auto) / Manual URL list (`config/manual_urls.txt`)”. Show note that auto source can fail (403) and manual is reliable.
- Table of fetched clips: Clip ID, URL/Source, Download status, File size, Action (Open folder / Retry).

## Process Screen
- Settings panel (compact, mostly read-only defaults): Whisper model, Task = Translate to English, VAD filter = On, Word timestamps = On, Output = 1080x1920.
- “Process Pending Clips” primary button.
- Queue table: Clip ID, Audio/Transcribe/Render status, Duration, Output path, Error message if failed.
- Small note: “Idempotent — ready clips are skipped; failed clips can be retried.”

## Hook Screen
- Left: 9:16 vertical video preview placeholder.
- Right: “Hook Text” input (short headline), “Apply Hook” button.
- Batch option: “Apply to all ready clips” checkbox.
- Output list showing generated files in `videos/final/` with open-folder action.

## Upload Screen (Optional)
- Notice banner: “Optional step. 3-hour cooldown between uploads.”
- List of final clips ready to upload with selectable rows and “Upload Selected” button (disabled state shown when on cooldown/not configured).
- Cooldown/status indicator.

## Logs Screen
- Scrollable monospace log viewer with timestamped lines, filter by level (Info/Warning/Error), and “Open log file” button.
- Read-only state summary panel (from pipeline state) with Refresh.

## Settings Screen
- Read-only paths/config summary: workspace, raw/ready/final folders, state file, log file, whisper cache (`D:\data\whisper`).
- Config presence indicators for `config/manual_urls.txt` and `config/config.json` (never display secrets).
- Open-folder/file buttons.

## UX Details
- Clear empty states (e.g., “No clips in queue”), loading/running states, and success/error toasts.
- Status chips: Pending (gray), Running (blue), Done (green), Failed (red).
- Folder-open icons next to output paths.
- Keep layout uncluttered and suitable for a 1440px-wide desktop window. Preserve feature parity with the existing Roman pipeline (no invented features).
