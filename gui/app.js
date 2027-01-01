(() => {
  const state = {
    page: 'dashboard',
    theme: 'dark',
    language: 'en',
    video_orientation: 'vertical',
    busy: false,
    job: { busy: false, job_name: null, exit_code: null, lines_tail: [] },
    boot: null,
    dashboard: null,
    fetch: null,
    queueTab: 'auto',
    reprocessConfirm: '',
    linkMode: 'top5',
    linkAutoProcess: true,
    tutorialStep: 0,
    links: '',
    picks: {},
    advancedOpen: false,
    process: null,
    post: { clips: [], tab: 'to_post', kind: 'all', missingPlatform: '', search: '', unorganized: 0, uploadPlatforms: ['YouTube', 'TikTok', 'Instagram'], selected: '', file: '', dirty: null, saveTimer: 0, saving: Promise.resolve(true), tried: new Set(), loading: new Set(), deleteArmed: false, renaming: false, savingCover: false },
    finder: { clips: null, problems: [], names: null, period: '7d', on: new Set() },
    storage: null,
    logs: null,
    settings: null,
    pollTimer: null,
    clockTimer: null,
  };

  const i18n = {
    en: {
      'nav.dashboard': 'Dashboard',
      'nav.fetch': 'Add video',
      'nav.process': 'Process',
      'nav.edit': 'Edit',
      'nav.preview': 'Preview',
      'nav.post': 'Ready to post',
      'nav.logs': 'Logs & Status',
      'nav.settings': 'Settings / Paths',
      'common.idle': 'Nothing running',
      'common.stop': 'Stop',
      'common.stopping': 'Stopping...',
      'job.running': 'Working',
      'job.speech': 'Downloading the speech tool (first time only)',
      'welcome.title': 'Welcome to Roman',
      'welcome.sub': 'From video to finished post in four steps.',
      'welcome.fetch': 'Add a video from your PC, or paste a Twitch or YouTube link.',
      'welcome.process': 'Roman shortens the video and writes the subtitles.',
      'welcome.preview': 'Fix the subtitles, add a hook, choose the look. Then click Apply.',
      'welcome.post': 'Copy the title and description, then post the video yourself.',
      'welcome.download': 'The first time you process a video, Roman downloads its speech tool (about 500 MB). This happens only once.',
      'welcome.start': 'Add your first video',
      'welcome.close': 'Close',
      'speech.failed': 'The speech tool could not be downloaded, so your videos are still waiting.',
      'speech.internet': 'Check your internet, then try again. The download continues where it stopped.',
      'speech.space': 'There is not enough free space on the drive. Free up about 1 GB, then try again.',
      'speech.retry': 'Try again',
      'job.Fetch': 'Getting a new video',
      'job.Add videos': 'Adding video',
      'job.Download links': 'Checking link',
      'job.Find moments': 'Finding the best moments',
      'job.Download moments': 'Saving clip',
      'job.Prepare moments': 'Saving clip',
      'job.Process': 'Cutting and adding subtitles',
      'job.Apply': 'Making the finished video',
      'job.Make videos': 'Making finished video',
      'make.done': '{count} videos are finished. You find them on the Ready to post page.',
      'make.done_one': '1 video is finished. You find it on the Ready to post page.',
      'make.failed': '{count} could not be made. Open them in Preview and click Apply to try again.',
      'job.step': '{name} {current} of {total}',
      'common.refresh': 'Refresh',
      'common.open': 'Open',
      'header.gui': 'EDITOR',
      'header.sidebar_note': 'Your videos stay on this PC.',
      'dashboard.title': 'Dashboard',
      'dashboard.heading': 'Your videos at a glance',
      'dashboard.subtitle': 'Step by step: add → process → preview → post',
      'dashboard.no_ffmpeg': 'ffmpeg is missing, so Roman cannot cut or render videos yet. Run setup.bat to install it, then open Roman again.',
      'dashboard.no_ffmpeg_installed': 'ffmpeg is missing, so Roman cannot cut or render videos yet. Close Roman and open it again to install it.',
      'dashboard.raw': 'Your videos',
      'dashboard.raw_note': 'Videos you added',
      'dashboard.cut': 'Ready to edit',
      'dashboard.cut_note': 'Waiting for you in Preview',
      'dashboard.final': 'Finished',
      'dashboard.final_note': 'Ready to post',
      'dashboard.posted': 'Posted',
      'dashboard.posted_note': 'Clips you marked as posted',
      'dashboard.recent': 'Recent Activity',
      'dashboard.recent_sub': 'What happened to your videos, newest first.',
      'dashboard.recent_empty': 'Nothing yet. Add a video to get started.',
      'dashboard.done': 'Done',
      'dashboard.not_yet': 'Not yet',
      'status.pending': 'Waiting to be cut',
      'status.cut': 'Ready to edit',
      'status.ready': 'Ready',
      'status.done': 'Finished',
      'status.failed': 'Didn’t work',
      'activity.saved': 'Saved “{title}”',
      'activity.cut': '“{title}” is ready to edit in Preview',
      'activity.ready': 'Made an automatic version of “{title}”',
      'activity.finished': 'Finished “{title}”',
      'activity.posted': 'Posted “{title}” on {platform}',
      'activity.failed': '“{title}” didn’t work',
      'problem.no_speech': 'Roman heard little or no speech. Process it again to keep it without subtitles.',
      'problem.gone': 'The clip was deleted by its owner. Try another link.',
      'problem.internet': 'The download was refused or interrupted. Check your internet, then add the link again.',
      'problem.other': 'Try it again. Details are in Logs & Status.',
      'dashboard.quick': 'Shortcuts',
      'dashboard.quick_sub': 'The most used buttons.',
      'dashboard.fetch_new': 'Get a new video',
      'dashboard.process_pending': 'Process all waiting videos',
      'dashboard.open_final': 'Open finished videos',
      'dashboard.pending_raw': 'Waiting to be cut',
      'dashboard.last_posted': 'Last posted',
      'dashboard.status': 'Your progress',
      'dashboard.status_sub': 'The four steps from video to post.',
      'fetch.heading': 'Add video',
      'fetch.subtitle': 'Start here. Add a video from your PC or from a link, then go to Process.',
      'fetch.file_title': 'From your PC',
      'fetch.file_sub': 'Any video works: vlogs, gameplay, podcasts, phone recordings.',
      'fetch.choose': 'Choose videos',
      'fetch.file_note': 'You can pick several at once. Roman works on a copy, so your original file is never changed. MP4, MOV, MKV, WebM, AVI and more.',
      'fetch.link_title': 'From a link',
      'fetch.link_sub': 'Twitch clips, Twitch streams (VODs) and YouTube videos.',
      'fetch.urls_label': 'Links (one per line)',
      'fetch.link_placeholder': 'Paste a Twitch or YouTube link here',
      'fetch.link_note': 'Clips are saved right away. For long videos, you choose which moments to save.',
      'fetch.moments_title': 'Choose moments',
      'fetch.moments_sub': 'Tick what you want to keep. Each one becomes its own video.',
      'fetch.moments_scan': 'Find the best moments',
      'fetch.moments_scan_note': 'Roman listens to the whole video to find where it gets lively. This uses about {size} of internet data. The sound is deleted afterwards.',
      'fetch.moments_none': 'No clear moments found. Add your own times below.',
      'fetch.moments_seconds': '{count} sec',
      'fetch.moments_strength': 'How lively: {percent}%',
      'fetch.moments_watch': 'Watch',
      'fetch.moments_watch_hint': 'Open this moment in your browser',
      'fetch.moments_saved': 'Saved',
      'fetch.moments_own': 'Your own time',
      'fetch.moments_start': 'Start',
      'fetch.moments_end': 'End',
      'fetch.moments_add': 'Add',
      'fetch.moments_earlier': '{name}: {count} seconds earlier',
      'fetch.moments_later': '{name}: {count} seconds later',
      'fetch.moments_bad_time': 'Write the times like 12:30 or 1:02:30, with the end after the start and inside the video ({length}).',
      'fetch.moments_only_save': 'Only save',
      'fetch.moments_prepare': 'Save and get ready to edit ({count})',
      'fetch.moments_prepare_note': 'Shortening: {mode}. You can change this on the Process page.',
      'fetch.moments_close': 'Close',
      'fetch.result_choose': 'Choose your moments below.',
      'fetch.reason_scan': 'could not listen to this video.',
      'fetch.fetch_links': 'Download',
      'fetch.result_added': '{count} added.',
      'fetch.result_duplicate': '{count} already in your videos.',
      'fetch.result_failed': '{count} not added:',
      'fetch.result_prepared': '{count} ready to edit.',
      'fetch.result_unprepared': '{count} saved but not cut yet. Try again on the Process page.',
      'fetch.queue_waiting': 'Waiting',
      'fetch.queue_cut': 'Ready to edit',
      'fetch.queue_done': 'Finished',
      'fetch.queue_all': 'All',
      'fetch.queue_process_waiting': 'Process waiting ({count})',
      'fetch.queue_caught_up': 'All caught up',
      'fetch.queue_open_edit': 'Open in Edit',
      'fetch.queue_process_one': 'Process',
      'fetch.queue_retry': 'Retry',
      'fetch.queue_reprocess': 'Re-process',
      'fetch.queue_empty_tab': 'No videos in this tab.',
      'fetch.next_preview': 'Go to Edit',
      'fetch.next': 'Go to Process',
      'fetch.reason_missing': 'the file was moved or deleted.',
      'fetch.reason_no_video': 'this is not a video Roman can read.',
      'fetch.reason_no_space': 'not enough free space on the drive.',
      'fetch.reason_convert': 'could not convert it to MP4.',
      'fetch.reason_copy': 'could not copy the file.',
      'fetch.reason_no_ffmpeg': 'ffmpeg is missing. Run setup.bat, then open Roman again.',
      'fetch.reason_no_ffmpeg_installed': 'ffmpeg is missing. Close Roman and open it again.',
      'fetch.reason_unsupported': 'not a Twitch clip, Twitch stream or YouTube link.',
      'fetch.reason_download': 'the download failed.',
      'fetch.reason_other': 'something went wrong. See Logs & Status.',
      'fetch.raw_clips': 'Your videos',
      'fetch.raw_sub': '{count} in total.',
      'fetch.raw_sub_limited': 'Newest {shown} of {count}.',
      'fetch.open_raw': 'Open video folder',
      'fetch.empty': 'No videos yet. Add one to get started.',
      'fetch.file': 'Video',
      'fetch.size': 'Size',
      'fetch.modified': 'Added',
      'fetch.status': 'Status',
      'fetch.advanced': 'Advanced',
      'fetch.advanced_sub': 'Automatic search and saved links',
      'fetch.scan': 'Get a new video',
      'fetch.scan_note': 'Looks on TwitchTracker and downloads one popular Twitch clip. That site often blocks Roman; then your saved links are used.',
      'fetch.saved_label': 'Saved links (one per line)',
      'fetch.saved_note': 'Used by the video search and the automatic run. Lines starting with # are ignored.',
      'fetch.save_urls': 'Save links',
      'fetch.reload_urls': 'Undo changes',
      'fetch.open_config': 'Open config folder',
      'fetch.orientation': 'Video format',
      'fetch.orientation_sub': 'The shape of the finished video.',
      'fetch.vertical': 'Vertical (9:16, 1080x1920)',
      'fetch.horizontal': 'Horizontal (16:9, 1920x1080)',
      'process.title': 'Process',
      'process.heading': 'Process',
      'process.subtitle': 'Roman shortens your videos and writes the subtitles. You choose how it looks in Preview.',
      'process.status': 'Overview',
      'process.status_sub': 'How many videos are at each step.',
      'process.actions': 'Process your videos',
      'process.actions_sub': 'When it is done, the videos wait for you in Preview.',
      'process.queue': 'Your videos',
      'process.queue_sub': 'Waiting to be cut: click Process. Ready to edit: open Preview. Ready: an automatic version was made. Finished: ready to post.',
      'process.all': 'Process all waiting videos',
      'process.selected': 'Process this video',
      'process.target': 'Choose a video',
      'process.all_option': 'All waiting videos',
      'process.open_ready': 'Open automatic versions',
      'process.cut_mode': 'How to shorten it',
      'process.cut_mode_sub': 'To change a video that is already processed, choose that video and click Process this video.',
      'process.cut_none': 'Don\u2019t shorten',
      'process.cut_silence': 'Cut silent parts',
      'process.cut_interesting': 'Keep only the best part',
      'process.subtitles_in': 'Subtitle language',
      'process.subtitles_english': 'English (translated when needed)',
      'process.subtitles_spoken': 'The language spoken in the video',
      'process.replaces_edits': 'You edited the subtitles of this video. Processing it again replaces them. Click Process this video again to continue.',
      'process.interesting_method': 'How to find the best part',
      'process.method_analysis': 'By viewers (chat and replays), otherwise by sound',
      'process.method_audio': 'By sound',
      'post.title': 'Ready to post',
      'post.subtitle': 'Copy the title and description, post the video yourself, then mark it as posted.',
      'post.to_post': 'To post',
      'post.posted': 'Posted',
      'post.all': 'All',
      'post.empty_to_post': 'Nothing waiting. Finish a clip in Preview and it shows up here.',
      'post.empty_posted': 'Nothing marked as posted yet.',
      'post.empty_all': 'No finished videos yet.',
      'post.empty_filtered': 'No video matches your filters.',
      'post.search': 'Search title, streamer, or file',
      'post.kind_all': 'Clips & montages',
      'post.kind_clip': 'Clips only',
      'post.kind_montage': 'Montages only',
      'post.badge_clip': 'Clip',
      'post.badge_montage': 'Montage',
      'post.filter_platform_any': 'Any platform',
      'post.filter_not_on': 'Not on {platform}',
      'post.version': 'Version',
      'post.video_title': 'Title',
      'post.title_placeholder': 'Write a title',
      'post.title_long': 'YouTube allows {limit} characters',
      'post.description': 'Description',
      'post.copy': 'Copy',
      'post.copy_social': 'Copy for TikTok / IG',
      'post.copied': 'Copied.',
      'post.show': 'Show in folder',
      'post.save_cover': 'Save cover frame',
      'post.saving_cover': 'Saving cover...',
      'post.cover_saved': 'Cover saved as {name}.',
      'post.show_cover': 'Show cover',
      'post.edit_clip': 'Edit in Preview',
      'post.edit_montage': 'Edit in Montage',
      'post.rename': 'Rename file',
      'post.rename_save': 'Save name',
      'post.rename_cancel': 'Cancel',
      'post.renamed': 'File renamed.',
      'post.delete': 'Delete file',
      'post.delete_sure': 'Delete? Click again',
      'post.deleted': 'Finished file deleted.',
      'post.organize': 'Organize old files ({count})',
      'post.organize_settings': 'Organize finished videos',
      'post.organized': 'Organized: {moved} moved, {archived} archived.',
      'post.organized_none': 'Finished files are already organized.',
      'post.upload_open': 'Open upload page',
      'post.folder_root': 'final/',
      'post.loading': 'Getting the title from Twitch...',
      'post.details_failed': 'Twitch did not give a title for this clip. It may have been deleted.',
      'post.platform': 'Posted on',
      'post.link': 'Link (optional)',
      'post.mark': 'Mark as posted',
      'post.marked': 'Marked as posted on {platform}.',
      'post.history': 'Posted',
      'post.remove': 'Remove',
      'post.untitled': 'No title yet',
      'post.saving': 'Saving...',
      'post.saved': 'Saved',
      'post.not_saved': 'Not saved',
      'post.Other': 'Other',
      'logs.title': 'Logs & Status',
      'logs.heading': 'Logs & Status',
      'logs.subtitle': 'Tail local pipeline log. Filter is display-only.',
      'fetch.link_mode': 'For long videos',
      'fetch.link_mode_top5': 'Find best moments (choose clips)',
      'fetch.link_mode_full': 'Download full video',
      'fetch.link_uses_top': 'Uses the Speech & cut settings above.',
      'fetch.moments_top': 'Top {count}',
      'fetch.moments_clear': 'Clear',
      'fetch.link_mode_silence': 'Full video — cut silent parts',
      'fetch.link_mode_whole': 'Full video — don\'t shorten',
      'fetch.link_auto_process': 'Process & detect subtitles right after download',
      'fetch.link_whisper': 'Speech accuracy',
      'fetch.settings_title': 'Speech & cut settings',
      'fetch.settings_sub': 'Applies to videos added from your PC, links, and Twitch clips.',
      'fetch.auto_process': 'Auto-process & detect subtitles right after adding',
      'fetch.clip_length': 'Clip length',
      'fetch.clip_length_short': 'Short (15–35s)',
      'fetch.clip_length_medium': 'Standard (25–60s)',
      'fetch.clip_length_long': 'Long (45–90s)',
      'tutorial.spot_1_title': '1 · Add video',
      'tutorial.spot_1_body': 'Start here to bring in clips from your PC, YouTube, or Twitch.',
      'tutorial.spot_2_title': '2 · Speech & cut settings',
      'tutorial.spot_2_body': 'Pick how to cut silence, subtitle language, and speech accuracy once.',
      'tutorial.spot_3_title': '3 · Choose videos or links',
      'tutorial.spot_3_body': 'Drop local files or paste links — subtitles run automatically.',
      'tutorial.spot_4_title': '4 · Format & Resolution',
      'tutorial.spot_4_body': 'Switch between 9:16 and 16:9 and export up to 4K.',
      'tutorial.spot_5_title': '5 · Timeline & Zoom',
      'tutorial.spot_5_body': 'Press S to split, Delete to cut, or add smooth Zoom In/Out.',
      'tutorial.spot_6_title': '6 · Ready to post',
      'tutorial.spot_6_body': 'Copy captions, save covers, and track YT / TT / IG posts.',
      'tutorial.btn': 'Tutorial',
      'tutorial.replay': 'Open tutorial',
      'tutorial.replay_sub': 'Walk through how to add videos, edit, add subtitles, and export.',
      'tutorial.step': 'Step {current} of {total}',
      'tutorial.skip': 'Skip',
      'tutorial.back': 'Back',
      'tutorial.next': 'Next',
      'tutorial.done': 'Get started',
      'tutorial.s1_title': 'Welcome to Roman 3.0',
      'tutorial.s1_body': 'Roman turns raw footage into ready-to-post Shorts, Reels, TikToks, and YouTube videos — completely on your PC.',
      'tutorial.s1_p1': 'Click any stat card on the Dashboard to jump straight to that stage.',
      'tutorial.s1_p2': 'Your workflow is 4 simple steps: Dashboard → Add video → Edit → Ready to post.',
      'tutorial.s1_p3': 'Click Tutorial in the top bar anytime to replay this guide.',
      'tutorial.s2_title': 'Add video & auto-subtitles',
      'tutorial.s2_body': 'Bring in footage from your PC, from Twitch/YouTube links, or using the Twitch Clip Finder.',
      'tutorial.s2_p1': 'Paste a link and choose Top 5 clips, Cut silent parts, or Full video.',
      'tutorial.s2_p2': 'Keep "Process & detect subtitles right after download" ticked so clips are ready to edit immediately.',
      'tutorial.s2_p3': 'Pick Speech accuracy: small (fast), medium (balanced), or large-v3-turbo (best accuracy).',
      'tutorial.s3_title': 'Unified Edit studio',
      'tutorial.s3_body': 'Edit single clips and multi-clip montages in one place.',
      'tutorial.s3_p1': 'Switch between 9:16 / 16:9 and pick Resolution (720p, 1080p, 1440p, or 4K) in the top bar.',
      'tutorial.s3_p2': 'Use Text & Images to add hooks, stickers, resize, crop, and rotate overlays live.',
      'tutorial.s3_p3': 'Fix subtitles inline or click Re-detect after changing speech accuracy.',
      'tutorial.s3_p4': 'Add music, record your mic, generate American/British voice-overs, and drag Clips to reorder.',
      'tutorial.s4_title': 'Ready to post hub',
      'tutorial.s4_body': 'Finished videos are organized into dated folders automatically.',
      'tutorial.s4_p1': 'Copy titles, descriptions, or TikTok/IG captions with one click.',
      'tutorial.s4_p2': 'Track YT, TT, and IG status pills and save cover frames from any timestamp.',
      'tutorial.s4_p3': 'Marking a video as posted moves it and its cover into videos/final/posted/.',
      'tutorial.s5_title': 'Shortcuts & Settings',
      'tutorial.s5_body': 'A few quick keys make editing much faster.',
      'tutorial.s5_p1': 'Space: Play/Pause · S: Split at playhead · Delete: Cut selected part.',
      'tutorial.s5_p2': 'Ctrl+Z / Ctrl+Y: Undo and Redo for video clips, music, voice, and images.',
      'tutorial.s5_p3': 'Open Settings / Paths to switch language, speech accuracy, or custom output folders.',
      'logs.pipeline': 'Pipeline Log',
      'logs.app': 'App Log',
      'logs.search': 'Search log...',
      'logs.copy': 'Copy log',
      'logs.clear': 'Clear log',
      'logs.cleared': 'Log cleared.',
      'logs.empty': 'No log entries yet.',
      'logs.health_ffmpeg': 'FFmpeg',
      'logs.health_ytdlp': 'yt-dlp',
      'logs.health_whisper': 'Whisper',
      'logs.health_disk': 'Free space',
      'logs.ready': 'Ready',
      'logs.missing': 'Missing',
      'settings.change_path': 'Change',
      'settings.reset_path': 'Reset',
      'settings.path_updated': 'Folder updated. Existing files stay in their old location.',
      'process.whisper_model': 'Speech accuracy',
      'process.model_small': 'Accuracy: Fast (small)',
      'process.model_medium': 'Accuracy: Balanced (medium)',
      'process.model_large-v3-turbo': 'Accuracy: Best (large-v3-turbo)',
      'process.subtitle_preset': 'Game preset',
      'process.preset_none': 'General',
      'process.preset_valorant': 'FPS / Game',
      'process.custom_words': 'Custom names / callouts',
      'process.isolate_voice': 'Isolate voice before subtitles (noisy FPS)',
      'settings.whisper_sub': 'Higher accuracy catches more words but downloads a larger model once.',
      'settings.whisper_installed': 'Downloaded models',
      'settings.whisper_active': 'Active',
      'settings.whisper_delete': 'Delete',
      'settings.whisper_deleted': 'Removed speech model {name}.',
      'settings.whisper_none': 'No speech models downloaded yet.',
      'settings.gpu_title': 'Hardware acceleration (GPU)',
      'settings.gpu_on': 'Use {encoder} for 3–5× faster renders (falls back to CPU automatically).',
      'settings.gpu_none': 'No supported GPU encoder detected — using CPU (libx264).',
      'settings.gpu_saved': 'Render encoder set to {encoder}.',
      'settings.proxy_title': '540p preview proxies (for 4K sources)',
      'settings.proxy_sub': 'Uses lighter 540p copies while editing 4K/2K clips. Final export always uses the full-resolution original.',
      'settings.proxy_saved': 'Preview proxy setting updated.',
      'job.Redetect subtitles': 'Re-detecting subtitles',
      'logs.filter_all': 'All',
      'logs.filter_error': 'Error',
      'logs.filter_warn': 'Warning',
      'logs.filter_info': 'Info',
      'settings.title': 'Settings / Paths',
      'settings.heading': 'Settings / Paths',
      'settings.subtitle': 'Language, updates, and where Roman keeps its files.',
      'settings.preferences': 'Preferences',
      'settings.language': 'Language',
      'settings.language_sub': 'UI label language (applies immediately).',
      'settings.paths': 'Paths',
      'settings.env': 'Environment',
      'settings.config_preview': 'Config Preview (secrets masked)',
      'job.Update Roman': 'Downloading the new Roman',
      'job.Update downloader': 'Getting the newest download tool',
      'update.available': 'Roman {latest} is ready. You have {version}.',
      'update.note_install': 'Roman closes, updates and opens again by itself. This takes a few minutes. Your videos and settings stay.',
      'update.note_page': 'This copy can\'t update itself. Download the new version from the Roman page.',
      'update.install': 'Update now',
      'update.page': 'Open download page',
      'update.later': 'Later',
      'update.closing': 'Roman closes now and opens again when the update is done.',
      'update.title': 'Updates',
      'update.title_sub': 'Keep Roman and link downloads working.',
      'update.roman': 'Roman {version}',
      'update.roman_note': 'Roman looks for a new version each time it opens.',
      'update.check': 'Check for a new version',
      'update.newest': 'You have the newest version.',
      'update.links': 'Link downloads',
      'update.links_note': 'YouTube or Twitch links not working? This gets the newest download tool (yt-dlp). You have {version}.',
      'update.links_missing': 'none',
      'update.links_fix': 'Fix link downloads',
      'update.links_updated': 'The download tool is now version {version}. Try your link again.',
      'update.links_current': 'You already have the newest download tool. If a link still doesn\'t work, try again later.',
      'update.links_restored': 'The new download tool didn\'t start, so Roman kept version {version}.',
      'update.links_failed': 'The download tool could not be updated. Check your internet, then try again.',
      'update.links_hint': 'If other links fail too, click Fix link downloads, then try again.',
      'settings.no_config': 'There is no settings file yet, or it can\'t be read.',
      'common.failed': 'That didn\'t work. Try again.',
      'toast.api_missing': 'Roman did not start completely. Close it and open it again.',
      'toast.saved_urls': 'Saved ({count} links).',
      'toast.loaded_urls': 'Saved links reloaded.',
      'toast.job_done': '{name}: done.',
      'toast.job_failed': '{name}: something went wrong. See Logs & Status.',
      'toast.job_stopped': 'Stopped. Videos that were already finished are kept.',
      'toast.busy': 'Roman is still working on something. Wait until it is done, or click Stop.',
      'toast.paste_url': 'Paste a link first.',
      'nav.montage': 'Montage',
      'nav.audio': 'Audio',
      'job.voice': 'Downloading the voice tool (first time only)',
      'job.Save clips': 'Saving clip',
      'job.Prepare clips': 'Saving clip',
      'job.Make montage': 'Making the montage',
      'job.Make voice': 'Making the voice',
      'job.Find voices': 'Finding the voices',
      'montage.done': 'The montage is finished. You find it on the Ready to post page.',
      'montage.failed': 'The montage could not be made: {error}',
      'find.title': 'Find Twitch clips',
      'find.sub': 'See the most watched clips of the streamers you like. No account needed.',
      'find.names': 'Streamers',
      'find.names_hint': 'tarik, tenz, shroud',
      'find.period': 'From',
      'find.24h': 'Last 24 hours',
      'find.7d': 'Last 7 days',
      'find.30d': 'Last 30 days',
      'find.all': 'All time',
      'find.start': 'Find clips',
      'find.searching': 'Searching...',
      'find.views': '{count} views',
      'find.saved': 'Already added',
      'find.watch': 'Watch',
      'find.none': 'No clips found. Try a longer time.',
      'find.problem_none': '{name}: no clips in this time, or the name is wrong.',
      'find.problem_missing': '{name}: this streamer does not exist.',
      'find.problem_failed': '{name}: Twitch did not answer. Try again.',
      'find.only_save': 'Only save',
      'find.prepare': 'Save and get ready to edit ({count})',
      'find.note': 'Roman remembers these names.',
      'storage.title': 'Storage',
      'storage.sub': 'See what takes space, and delete what you no longer need. Files that a montage needs are never in this list.',
      'storage.source': 'Original videos',
      'storage.cut': 'Processed videos',
      'storage.ready': 'Automatic videos',
      'storage.final': 'Finished videos',
      'storage.sound': 'Music and recordings',
      'storage.tools': 'Speech and voice tools',
      'storage.group_source': 'Original videos that are already processed. Without them, a video can\'t be processed again.',
      'storage.group_cut': 'Processed videos that are already finished. Without them, you can\'t edit the video again.',
      'storage.group_sound': 'Music and recordings that no video uses.',
      'storage.group_cache': 'Temporary preview proxies and montage render cache.',
      'storage.group_tools': 'Optional offline speech and voice packs.',
      'storage.nothing': 'There is nothing you can safely delete.',
      'storage.select': 'Select all',
      'storage.clear': 'Clear all',
      'storage.delete': 'Delete selected ({size})',
      'storage.sure': 'Delete for good? Click again',
      'storage.freed': '{size} is free again.',
      'storage.stayed': '{size} is free again. Some files are in use and stayed.',
    },
    id: {
      'nav.dashboard': 'Dasbor',
      'nav.fetch': 'Tambah Video',
      'nav.process': 'Proses',
      'nav.edit': 'Edit',
      'nav.preview': 'Pratinjau',
      'nav.post': 'Siap Diposting',
      'nav.logs': 'Log & Status',
      'nav.settings': 'Pengaturan / Path',
      'common.idle': 'Tidak ada yang berjalan',
      'common.stop': 'Hentikan',
      'common.stopping': 'Menghentikan...',
      'job.running': 'Sedang bekerja',
      'job.speech': 'Mengunduh alat pengenal suara (hanya sekali)',
      'welcome.title': 'Selamat datang di Roman',
      'welcome.sub': 'Dari video sampai siap diposting dalam empat langkah.',
      'welcome.fetch': 'Tambahkan video dari PC-mu, atau tempel tautan Twitch atau YouTube.',
      'welcome.process': 'Roman memendekkan videonya dan menulis subtitle.',
      'welcome.preview': 'Perbaiki subtitle, tambahkan hook, pilih tampilannya. Lalu klik Terapkan.',
      'welcome.post': 'Salin judul dan deskripsinya, lalu posting sendiri videonya.',
      'welcome.download': 'Saat pertama kali memproses video, Roman mengunduh alat pengenal suara (sekitar 500 MB). Ini hanya terjadi sekali.',
      'welcome.start': 'Tambahkan video pertamamu',
      'welcome.close': 'Tutup',
      'speech.failed': 'Alat pengenal suara tidak bisa diunduh, jadi videomu masih menunggu.',
      'speech.internet': 'Periksa internetmu, lalu coba lagi. Unduhannya lanjut dari tempat terakhir.',
      'speech.space': 'Ruang kosong di drive tidak cukup. Kosongkan sekitar 1 GB, lalu coba lagi.',
      'speech.retry': 'Coba lagi',
      'job.Fetch': 'Mengambil video baru',
      'job.Add videos': 'Menambahkan video',
      'job.Download links': 'Memeriksa tautan',
      'job.Find moments': 'Mencari momen terbaik',
      'job.Download moments': 'Menyimpan clip',
      'job.Prepare moments': 'Menyimpan clip',
      'job.Process': 'Memotong dan menambah subtitle',
      'job.Apply': 'Membuat video jadi',
      'job.Make videos': 'Membuat video jadi',
      'make.done': '{count} video sudah jadi. Lihat di halaman Siap diposting.',
      'make.done_one': '1 video sudah jadi. Lihat di halaman Siap diposting.',
      'make.failed': '{count} tidak bisa dibuat. Buka di Pratinjau, lalu klik Terapkan untuk mencoba lagi.',
      'job.step': '{name} {current} dari {total}',
      'common.refresh': 'Segarkan',
      'common.open': 'Buka',
      'header.gui': 'EDITOR',
      'header.sidebar_note': 'Videomu tetap di PC ini.',
      'dashboard.title': 'Dasbor',
      'dashboard.heading': 'Ringkasan videomu',
      'dashboard.subtitle': 'Videomu, langkah demi langkah: tambah → proses → pratinjau → posting',
      'dashboard.no_ffmpeg': 'ffmpeg belum ada, jadi Roman belum bisa memotong atau merender video. Jalankan setup.bat untuk memasangnya, lalu buka Roman lagi.',
      'dashboard.no_ffmpeg_installed': 'ffmpeg belum ada, jadi Roman belum bisa memotong atau merender video. Tutup Roman, lalu buka lagi untuk memasangnya.',
      'dashboard.raw': 'Videomu',
      'dashboard.raw_note': 'Video yang kamu tambahkan',
      'dashboard.cut': 'Siap diedit',
      'dashboard.cut_note': 'Menunggumu di Pratinjau',
      'dashboard.final': 'Selesai',
      'dashboard.final_note': 'Siap diposting',
      'dashboard.posted': 'Diposting',
      'dashboard.posted_note': 'Clip yang ditandai sudah diposting',
      'dashboard.recent': 'Aktivitas Terbaru',
      'dashboard.recent_sub': 'Yang terjadi pada videomu, terbaru di atas.',
      'dashboard.recent_empty': 'Belum ada apa-apa. Tambahkan video untuk mulai.',
      'dashboard.done': 'Selesai',
      'dashboard.not_yet': 'Belum',
      'status.pending': 'Menunggu dipotong',
      'status.cut': 'Siap diedit',
      'status.ready': 'Siap',
      'status.done': 'Selesai',
      'status.failed': 'Tidak berhasil',
      'activity.saved': '“{title}” tersimpan',
      'activity.cut': '“{title}” siap diedit di Pratinjau',
      'activity.ready': 'Versi otomatis “{title}” sudah dibuat',
      'activity.finished': '“{title}” selesai',
      'activity.posted': '“{title}” diposting di {platform}',
      'activity.failed': '“{title}” tidak berhasil',
      'problem.no_speech': 'Roman hampir tidak mendengar ucapan. Proses lagi untuk menyimpannya tanpa subtitle.',
      'problem.gone': 'Clip ini sudah dihapus pemiliknya. Coba tautan lain.',
      'problem.internet': 'Unduhan ditolak atau terputus. Periksa internetmu, lalu tambahkan tautannya lagi.',
      'problem.other': 'Coba lagi. Detailnya ada di Log & Status.',
      'dashboard.quick': 'Pintasan',
      'dashboard.quick_sub': 'Tombol yang paling sering dipakai.',
      'dashboard.fetch_new': 'Ambil video baru',
      'dashboard.process_pending': 'Proses semua video yang menunggu',
      'dashboard.open_final': 'Buka video yang selesai',
      'dashboard.pending_raw': 'Menunggu dipotong',
      'dashboard.last_posted': 'Terakhir diposting',
      'dashboard.status': 'Progresmu',
      'dashboard.status_sub': 'Empat langkah dari video sampai posting.',
      'fetch.heading': 'Tambah Video',
      'fetch.subtitle': 'Mulai di sini. Tambah video dari PC atau dari tautan, lalu buka Proses.',
      'fetch.file_title': 'Dari PC kamu',
      'fetch.file_sub': 'Semua jenis video: vlog, gameplay, podcast, rekaman HP.',
      'fetch.choose': 'Pilih video',
      'fetch.file_note': 'Bisa pilih beberapa sekaligus. Roman memakai salinan, jadi file aslimu tidak pernah diubah. MP4, MOV, MKV, WebM, AVI, dan lainnya.',
      'fetch.link_title': 'Dari tautan',
      'fetch.link_sub': 'Clip Twitch, siaran Twitch (VOD), dan video YouTube.',
      'fetch.urls_label': 'Tautan (satu per baris)',
      'fetch.link_placeholder': 'Tempel tautan Twitch atau YouTube di sini',
      'fetch.link_note': 'Clip langsung disimpan. Untuk video panjang, kamu pilih momen mana yang disimpan.',
      'fetch.moments_title': 'Pilih momen',
      'fetch.moments_sub': 'Centang yang mau disimpan. Setiap momen jadi video sendiri.',
      'fetch.moments_scan': 'Cari momen terbaik',
      'fetch.moments_scan_note': 'Roman mendengarkan seluruh video untuk mencari bagian yang ramai. Ini memakai sekitar {size} data internet. Suaranya dihapus setelah itu.',
      'fetch.moments_none': 'Tidak ada momen yang jelas. Tambahkan waktumu sendiri di bawah.',
      'fetch.moments_seconds': '{count} dtk',
      'fetch.moments_strength': 'Tingkat keramaian: {percent}%',
      'fetch.moments_watch': 'Tonton',
      'fetch.moments_watch_hint': 'Buka momen ini di browser',
      'fetch.moments_saved': 'Tersimpan',
      'fetch.moments_own': 'Waktumu sendiri',
      'fetch.moments_start': 'Mulai',
      'fetch.moments_end': 'Selesai',
      'fetch.moments_add': 'Tambah',
      'fetch.moments_earlier': '{name}: {count} detik lebih awal',
      'fetch.moments_later': '{name}: {count} detik lebih akhir',
      'fetch.moments_bad_time': 'Tulis waktu seperti 12:30 atau 1:02:30, dengan selesai setelah mulai dan masih di dalam video ({length}).',
      'fetch.moments_only_save': 'Hanya simpan',
      'fetch.moments_prepare': 'Simpan dan siapkan untuk diedit ({count})',
      'fetch.moments_prepare_note': 'Cara memendekkan: {mode}. Bisa diubah di halaman Proses.',
      'fetch.moments_close': 'Tutup',
      'fetch.result_choose': 'Pilih momenmu di bawah.',
      'fetch.reason_scan': 'video ini tidak bisa didengarkan.',
      'fetch.fetch_links': 'Unduh',
      'fetch.result_added': '{count} ditambahkan.',
      'fetch.result_duplicate': '{count} sudah ada di videomu.',
      'fetch.result_failed': '{count} tidak ditambahkan:',
      'fetch.result_prepared': '{count} siap diedit.',
      'fetch.result_unprepared': '{count} tersimpan tapi belum dipotong. Coba lagi di halaman Proses.',
      'fetch.queue_waiting': 'Menunggu',
      'fetch.queue_cut': 'Siap diedit',
      'fetch.queue_done': 'Selesai',
      'fetch.queue_all': 'Semua',
      'fetch.queue_process_waiting': 'Proses menunggu ({count})',
      'fetch.queue_caught_up': 'Semua sudah diproses',
      'fetch.queue_open_edit': 'Buka di Edit',
      'fetch.queue_process_one': 'Proses',
      'fetch.queue_retry': 'Coba lagi',
      'fetch.queue_reprocess': 'Proses ulang',
      'fetch.queue_empty_tab': 'Tidak ada video di tab ini.',
      'fetch.next_preview': 'Buka Edit',
      'fetch.next': 'Buka Proses',
      'fetch.reason_missing': 'file sudah dipindah atau dihapus.',
      'fetch.reason_no_video': 'ini bukan video yang bisa dibaca Roman.',
      'fetch.reason_no_space': 'ruang kosong di drive tidak cukup.',
      'fetch.reason_convert': 'tidak bisa diubah ke MP4.',
      'fetch.reason_copy': 'file tidak bisa disalin.',
      'fetch.reason_no_ffmpeg': 'ffmpeg belum ada. Jalankan setup.bat, lalu buka Roman lagi.',
      'fetch.reason_no_ffmpeg_installed': 'ffmpeg belum ada. Tutup Roman, lalu buka lagi.',
      'fetch.reason_unsupported': 'bukan tautan clip Twitch, siaran Twitch, atau YouTube.',
      'fetch.reason_download': 'unduhan gagal.',
      'fetch.reason_other': 'terjadi kesalahan. Lihat Log & Status.',
      'fetch.raw_clips': 'Videomu',
      'fetch.raw_sub': 'Total {count}.',
      'fetch.raw_sub_limited': '{shown} terbaru dari {count}.',
      'fetch.open_raw': 'Buka folder video',
      'fetch.empty': 'Belum ada video. Tambahkan satu untuk mulai.',
      'fetch.file': 'Video',
      'fetch.size': 'Ukuran',
      'fetch.modified': 'Ditambahkan',
      'fetch.status': 'Status',
      'fetch.advanced': 'Lanjutan',
      'fetch.advanced_sub': 'Pencarian otomatis dan tautan tersimpan',
      'fetch.scan': 'Ambil video baru',
      'fetch.scan_note': 'Mencari di TwitchTracker dan mengunduh satu clip Twitch populer. Situs itu sering memblokir Roman; kalau begitu tautan tersimpan yang dipakai.',
      'fetch.saved_label': 'Tautan tersimpan (satu per baris)',
      'fetch.saved_note': 'Dipakai pencarian video dan proses otomatis. Baris yang diawali # diabaikan.',
      'fetch.save_urls': 'Simpan tautan',
      'fetch.reload_urls': 'Batalkan perubahan',
      'fetch.open_config': 'Buka folder config',
      'fetch.orientation': 'Format video',
      'fetch.orientation_sub': 'Bentuk video yang sudah jadi.',
      'fetch.vertical': 'Vertikal (9:16, 1080x1920)',
      'fetch.horizontal': 'Horizontal (16:9, 1920x1080)',
      'process.title': 'Proses',
      'process.heading': 'Proses',
      'process.subtitle': 'Roman memendekkan videomu dan menulis subtitle. Tampilannya kamu atur di Pratinjau.',
      'process.status': 'Ringkasan',
      'process.status_sub': 'Jumlah video di setiap langkah.',
      'process.actions': 'Proses videomu',
      'process.actions_sub': 'Setelah selesai, videonya menunggumu di Pratinjau.',
      'process.queue': 'Videomu',
      'process.queue_sub': 'Menunggu dipotong: klik Proses. Siap diedit: buka Pratinjau. Siap: versi otomatis sudah dibuat. Selesai: siap diposting.',
      'process.all': 'Proses semua video yang menunggu',
      'process.selected': 'Proses video ini',
      'process.target': 'Pilih video',
      'process.all_option': 'Semua video yang menunggu',
      'process.open_ready': 'Buka versi otomatis',
      'process.cut_mode': 'Cara memendekkan',
      'process.cut_mode_sub': 'Untuk mengubah video yang sudah diproses, pilih videonya lalu klik Proses video ini.',
      'process.cut_none': 'Jangan dipendekkan',
      'process.cut_silence': 'Potong bagian sunyi',
      'process.cut_interesting': 'Simpan bagian terbaik saja',
      'process.subtitles_in': 'Bahasa subtitle',
      'process.subtitles_english': 'Inggris (diterjemahkan kalau perlu)',
      'process.subtitles_spoken': 'Bahasa yang dipakai di video',
      'process.replaces_edits': 'Subtitle video ini sudah kamu edit. Memprosesnya lagi akan menggantinya. Klik Proses video ini lagi untuk lanjut.',
      'process.interesting_method': 'Cara mencari bagian terbaik',
      'process.method_analysis': 'Dari penonton (chat dan replay), kalau tidak ada dari suara',
      'process.method_audio': 'Dari suara',
      'post.title': 'Siap Diposting',
      'post.subtitle': 'Salin judul dan deskripsi, posting videonya sendiri, lalu tandai sudah diposting.',
      'post.to_post': 'Belum diposting',
      'post.posted': 'Sudah diposting',
      'post.all': 'Semua',
      'post.empty_to_post': 'Tidak ada yang menunggu. Selesaikan clip di Pratinjau dan clip akan muncul di sini.',
      'post.empty_posted': 'Belum ada yang ditandai sudah diposting.',
      'post.empty_all': 'Belum ada video jadi.',
      'post.empty_filtered': 'Tidak ada video yang cocok dengan filter.',
      'post.search': 'Cari judul, streamer, atau file',
      'post.kind_all': 'Clip & montase',
      'post.kind_clip': 'Clip saja',
      'post.kind_montage': 'Montase saja',
      'post.badge_clip': 'Clip',
      'post.badge_montage': 'Montase',
      'post.filter_platform_any': 'Semua platform',
      'post.filter_not_on': 'Belum di {platform}',
      'post.version': 'Versi',
      'post.video_title': 'Judul',
      'post.title_placeholder': 'Tulis judul',
      'post.title_long': 'YouTube membatasi {limit} karakter',
      'post.description': 'Deskripsi',
      'post.copy': 'Salin',
      'post.copy_social': 'Salin untuk TikTok / IG',
      'post.copied': 'Tersalin.',
      'post.show': 'Tampilkan di folder',
      'post.save_cover': 'Simpan frame cover',
      'post.saving_cover': 'Menyimpan cover...',
      'post.cover_saved': 'Cover tersimpan sebagai {name}.',
      'post.show_cover': 'Tampilkan cover',
      'post.edit_clip': 'Edit di Pratinjau',
      'post.edit_montage': 'Edit di Montase',
      'post.rename': 'Ganti nama file',
      'post.rename_save': 'Simpan nama',
      'post.rename_cancel': 'Batal',
      'post.renamed': 'Nama file diganti.',
      'post.delete': 'Hapus file',
      'post.delete_sure': 'Hapus? Klik lagi',
      'post.deleted': 'File jadi sudah dihapus.',
      'post.organize': 'Rapikan file lama ({count})',
      'post.organize_settings': 'Rapikan video jadi',
      'post.organized': 'Dirapikan: {moved} dipindah, {archived} diarsipkan.',
      'post.organized_none': 'File jadi sudah rapi.',
      'post.upload_open': 'Buka halaman unggah',
      'post.folder_root': 'final/',
      'post.loading': 'Mengambil judul dari Twitch...',
      'post.details_failed': 'Twitch tidak memberi judul untuk clip ini. Mungkin sudah dihapus.',
      'post.platform': 'Diposting di',
      'post.link': 'Link (opsional)',
      'post.mark': 'Tandai sudah diposting',
      'post.marked': 'Ditandai sudah diposting di {platform}.',
      'post.history': 'Sudah diposting',
      'post.remove': 'Hapus',
      'post.untitled': 'Belum ada judul',
      'post.saving': 'Menyimpan...',
      'post.saved': 'Tersimpan',
      'post.not_saved': 'Belum tersimpan',
      'post.Other': 'Lainnya',
      'logs.title': 'Log & Status',
      'logs.heading': 'Log & Status',
      'logs.subtitle': 'Tampilkan log pipeline lokal. Filter hanya untuk tampilan.',
      'fetch.link_mode': 'Untuk video panjang',
      'fetch.link_mode_top5': 'Cari momen terbaik (pilih clip)',
      'fetch.link_mode_full': 'Unduh video penuh',
      'fetch.link_uses_top': 'Menggunakan pengaturan suara & potong di atas.',
      'fetch.moments_top': 'Top {count}',
      'fetch.moments_clear': 'Hapus semua',
      'fetch.link_mode_silence': 'Video penuh — potong bagian sunyi',
      'fetch.link_mode_whole': 'Video penuh — jangan dipendekkan',
      'fetch.link_auto_process': 'Langsung proses & deteksi subtitle setelah unduh',
      'fetch.link_whisper': 'Akurasi suara',
      'fetch.settings_title': 'Pengaturan suara & potong',
      'fetch.settings_sub': 'Berlaku untuk video dari PC, link, dan clip Twitch.',
      'fetch.auto_process': 'Langsung proses & deteksi subtitle setelah ditambahkan',
      'fetch.clip_length': 'Durasi clip',
      'fetch.clip_length_short': 'Pendek (15–35 dtk)',
      'fetch.clip_length_medium': 'Standar (25–60 dtk)',
      'fetch.clip_length_long': 'Panjang (45–90 dtk)',
      'tutorial.spot_1_title': '1 · Tambah video',
      'tutorial.spot_1_body': 'Mulai di sini untuk memasukkan video dari PC, YouTube, atau Twitch.',
      'tutorial.spot_2_title': '2 · Pengaturan suara & potong',
      'tutorial.spot_2_body': 'Atur cara potong bagian sunyi, bahasa subtitle, dan akurasi suara sekali saja.',
      'tutorial.spot_3_title': '3 · Pilih video atau link',
      'tutorial.spot_3_body': 'Pilih file lokal atau tempel link — subtitle otomatis dibuat.',
      'tutorial.spot_4_title': '4 · Format & Resolusi',
      'tutorial.spot_4_body': 'Ubah rasio 9:16 / 16:9 dan ekspor hingga 4K.',
      'tutorial.spot_5_title': '5 · Timeline & Zoom',
      'tutorial.spot_5_body': 'Tekan S untuk pisah, Delete untuk potong, atau tambah Zoom Masuk/Keluar.',
      'tutorial.spot_6_title': '6 · Siap diposting',
      'tutorial.spot_6_body': 'Salin caption, simpan cover, dan pantau status YT / TT / IG.',
      'tutorial.btn': 'Tutorial',
      'tutorial.replay': 'Buka tutorial',
      'tutorial.replay_sub': 'Panduan singkat cara menambah video, mengedit, memberi subtitle, dan mengekspor.',
      'tutorial.step': 'Langkah {current} dari {total}',
      'tutorial.skip': 'Lewati',
      'tutorial.back': 'Kembali',
      'tutorial.next': 'Lanjut',
      'tutorial.done': 'Mulai',
      'tutorial.s1_title': 'Selamat datang di Roman 3.0',
      'tutorial.s1_body': 'Roman mengubah rekaman mentah menjadi video siap posting — semuanya berjalan di PC kamu.',
      'tutorial.s1_p1': 'Klik kartu statistik di Dasbor untuk langsung menuju tahap tersebut.',
      'tutorial.s1_p2': 'Alurnya cuma 4 langkah: Dasbor → Tambah Video → Edit → Siap Diposting.',
      'tutorial.s1_p3': 'Klik Tutorial di bagian atas kapan saja untuk membuka panduan ini lagi.',
      'tutorial.s2_title': 'Tambah video & subtitle otomatis',
      'tutorial.s2_body': 'Masukkan video dari PC, link Twitch/YouTube, atau Pencari Clip Twitch.',
      'tutorial.s2_p1': 'Tempel link lalu pilih 5 clip terbaik, potong bagian sunyi, atau video penuh.',
      'tutorial.s2_p2': 'Centang "Langsung proses & deteksi subtitle setelah unduh" agar clip langsung siap diedit.',
      'tutorial.s2_p3': 'Pilih Akurasi suara: small (cepat), medium (seimbang), atau large-v3-turbo (terbaik).',
      'tutorial.s3_title': 'Studio Edit terpadu',
      'tutorial.s3_body': 'Edit satu clip atau gabungkan montase di satu tempat.',
      'tutorial.s3_p1': 'Pilih rasio 9:16 / 16:9 dan Resolusi (720p, 1080p, 1440p, atau 4K) di bilah atas.',
      'tutorial.s3_p2': 'Gunakan tab Teks & Gambar untuk menambah hook, stiker, ubah ukuran, crop, dan putar.',
      'tutorial.s3_p3': 'Perbaiki subtitle langsung atau klik Deteksi ulang setelah mengganti akurasi suara.',
      'tutorial.s3_p4': 'Tambahkan musik, rekam suara, buat TTS Amerika/Inggris, dan seret urutan Clip.',
      'tutorial.s4_title': 'Pusat Siap Diposting',
      'tutorial.s4_body': 'Video jadi otomatis dirapikan ke folder bertanggal.',
      'tutorial.s4_p1': 'Salin judul, deskripsi, atau caption TikTok/IG dengan satu klik.',
      'tutorial.s4_p2': 'Pantau status YT, TT, dan IG serta simpan frame cover.',
      'tutorial.s4_p3': 'Menandai sudah diposting memindahkan video dan cover ke videos/final/posted/.',
      'tutorial.s5_title': 'Pintasan & Pengaturan',
      'tutorial.s5_body': 'Beberapa tombol cepat membuat proses edit jauh lebih ringan.',
      'tutorial.s5_p1': 'Spasi: Putar/Jeda · S: Pisah di posisi sekarang · Delete: Potong bagian terpilih.',
      'tutorial.s5_p2': 'Ctrl+Z / Ctrl+Y: Urungkan dan Ulangi untuk clip video, musik, suara, dan gambar.',
      'tutorial.s5_p3': 'Buka Pengaturan / Path untuk ubah bahasa, akurasi suara, atau folder penyimpanan.',
      'logs.pipeline': 'Log Pipeline',
      'logs.app': 'Log Aplikasi',
      'logs.search': 'Cari di log...',
      'logs.copy': 'Salin log',
      'logs.clear': 'Bersihkan log',
      'logs.cleared': 'Log dibersihkan.',
      'logs.empty': 'Belum ada catatan log.',
      'logs.health_ffmpeg': 'FFmpeg',
      'logs.health_ytdlp': 'yt-dlp',
      'logs.health_whisper': 'Whisper',
      'logs.health_disk': 'Ruang kosong',
      'logs.ready': 'Siap',
      'logs.missing': 'Tidak ada',
      'settings.change_path': 'Ubah',
      'settings.reset_path': 'Reset',
      'settings.path_updated': 'Folder diperbarui. File lama tetap di lokasi sebelumnya.',
      'process.whisper_model': 'Akurasi suara',
      'process.model_small': 'Akurasi: Cepat (small)',
      'process.model_medium': 'Akurasi: Seimbang (medium)',
      'process.model_large-v3-turbo': 'Akurasi: Terbaik (large-v3-turbo)',
      'process.subtitle_preset': 'Preset game',
      'process.preset_none': 'Umum',
      'process.preset_valorant': 'FPS / Game',
      'process.custom_words': 'Nama / callout khusus',
      'process.isolate_voice': 'Pisahkan suara dari SFX game sebelum subtitle',
      'settings.whisper_sub': 'Akurasi lebih tinggi menangkap kata lebih tepat, tapi mengunduh model yang lebih besar sekali saja.',
      'settings.whisper_installed': 'Model yang terunduh',
      'settings.whisper_active': 'Aktif',
      'settings.whisper_delete': 'Hapus',
      'settings.whisper_deleted': 'Model suara {name} dihapus.',
      'settings.whisper_none': 'Belum ada model suara yang diunduh.',
      'settings.gpu_title': 'Akselerasi hardware (GPU)',
      'settings.gpu_on': 'Gunakan {encoder} agar render 3–5× lebih cepat (otomatis kembali ke CPU jika gagal).',
      'settings.gpu_none': 'Encoder GPU tidak ditemukan — memakai CPU (libx264).',
      'settings.gpu_saved': 'Encoder render diatur ke {encoder}.',
      'settings.proxy_title': 'Proxy pratinjau 540p (untuk sumber 4K)',
      'settings.proxy_sub': 'Memakai salinan 540p yang ringan saat mengedit clip 4K/2K. Hasil ekspor tetap memakai file asli resolusi penuh.',
      'settings.proxy_saved': 'Pengaturan proxy pratinjau diperbarui.',
      'job.Redetect subtitles': 'Mendeteksi ulang subtitle',
      'logs.filter_all': 'Semua',
      'logs.filter_error': 'Error',
      'logs.filter_warn': 'Peringatan',
      'logs.filter_info': 'Info',
      'settings.title': 'Pengaturan / Path',
      'settings.heading': 'Pengaturan / Path',
      'settings.subtitle': 'Bahasa, pembaruan, dan tempat Roman menyimpan filenya.',
      'settings.preferences': 'Preferensi',
      'settings.language': 'Bahasa',
      'settings.language_sub': 'Bahasa label UI (langsung diterapkan).',
      'settings.paths': 'Path',
      'settings.env': 'Lingkungan',
      'settings.config_preview': 'Pratinjau Config (rahasia disamarkan)',
      'job.Update Roman': 'Mengunduh Roman yang baru',
      'job.Update downloader': 'Mengambil alat unduh terbaru',
      'update.available': 'Roman {latest} sudah tersedia. Kamu memakai {version}.',
      'update.note_install': 'Roman menutup, memperbarui, lalu terbuka lagi sendiri. Butuh beberapa menit. Video dan pengaturanmu tetap ada.',
      'update.note_page': 'Salinan ini tidak bisa memperbarui diri sendiri. Unduh versi baru dari halaman Roman.',
      'update.install': 'Perbarui sekarang',
      'update.page': 'Buka halaman unduhan',
      'update.later': 'Nanti',
      'update.closing': 'Roman menutup sekarang dan terbuka lagi setelah selesai diperbarui.',
      'update.title': 'Pembaruan',
      'update.title_sub': 'Agar Roman dan unduhan dari tautan tetap berjalan.',
      'update.roman': 'Roman {version}',
      'update.roman_note': 'Roman memeriksa versi baru setiap kali dibuka.',
      'update.check': 'Periksa versi baru',
      'update.newest': 'Kamu sudah memakai versi terbaru.',
      'update.links': 'Unduhan dari tautan',
      'update.links_note': 'Tautan YouTube atau Twitch tidak berfungsi? Ini mengambil alat unduh terbaru (yt-dlp). Kamu memakai {version}.',
      'update.links_missing': 'tidak ada',
      'update.links_fix': 'Perbaiki unduhan tautan',
      'update.links_updated': 'Alat unduh sekarang versi {version}. Coba tautanmu lagi.',
      'update.links_current': 'Alat unduhmu sudah yang terbaru. Kalau tautan masih gagal, coba lagi nanti.',
      'update.links_restored': 'Alat unduh yang baru tidak mau jalan, jadi Roman tetap memakai versi {version}.',
      'update.links_failed': 'Alat unduh tidak bisa diperbarui. Periksa internetmu, lalu coba lagi.',
      'update.links_hint': 'Kalau tautan lain juga gagal, klik Perbaiki unduhan tautan, lalu coba lagi.',
      'settings.no_config': 'File pengaturan belum ada atau tidak bisa dibaca.',
      'common.failed': 'Tidak berhasil. Coba lagi.',
      'toast.api_missing': 'Roman belum terbuka sepenuhnya. Tutup, lalu buka lagi.',
      'toast.saved_urls': 'Tersimpan ({count} URL).',
      'toast.loaded_urls': 'Tautan tersimpan dimuat ulang.',
      'toast.job_done': '{name}: selesai.',
      'toast.job_failed': '{name}: terjadi kesalahan. Lihat Log & Status.',
      'toast.job_stopped': 'Dihentikan. Video yang sudah selesai tetap disimpan.',
      'toast.busy': 'Roman masih mengerjakan sesuatu. Tunggu sampai selesai, atau klik Hentikan.',
      'toast.paste_url': 'Tempel tautan dulu.',
      'nav.montage': 'Montase',
      'nav.audio': 'Audio',
      'job.voice': 'Mengunduh alat suara (hanya sekali)',
      'job.Save clips': 'Menyimpan clip',
      'job.Prepare clips': 'Menyimpan clip',
      'job.Make montage': 'Membuat montase',
      'job.Make voice': 'Membuat suara',
      'job.Find voices': 'Mencari suara orang',
      'montage.done': 'Montasenya sudah jadi. Ada di halaman Siap Diposting.',
      'montage.failed': 'Montasenya tidak bisa dibuat: {error}',
      'find.title': 'Cari clip Twitch',
      'find.sub': 'Lihat clip yang paling banyak ditonton dari streamer pilihanmu. Tanpa akun.',
      'find.names': 'Streamer',
      'find.names_hint': 'tarik, tenz, shroud',
      'find.period': 'Dari',
      'find.24h': '24 jam terakhir',
      'find.7d': '7 hari terakhir',
      'find.30d': '30 hari terakhir',
      'find.all': 'Sepanjang waktu',
      'find.start': 'Cari clip',
      'find.searching': 'Mencari...',
      'find.views': '{count} kali ditonton',
      'find.saved': 'Sudah ditambahkan',
      'find.watch': 'Tonton',
      'find.none': 'Tidak ada clip. Coba waktu yang lebih panjang.',
      'find.problem_none': '{name}: tidak ada clip di waktu ini, atau namanya salah.',
      'find.problem_missing': '{name}: streamer ini tidak ada.',
      'find.problem_failed': '{name}: Twitch tidak menjawab. Coba lagi.',
      'find.only_save': 'Simpan saja',
      'find.prepare': 'Simpan dan siapkan untuk diedit ({count})',
      'find.note': 'Roman mengingat nama-nama ini.',
      'storage.title': 'Penyimpanan',
      'storage.sub': 'Lihat apa yang memakan tempat, dan hapus yang tidak kamu perlukan lagi. File yang dibutuhkan montase tidak pernah ada di daftar ini.',
      'storage.source': 'Video asli',
      'storage.cut': 'Video yang sudah diproses',
      'storage.ready': 'Video otomatis',
      'storage.final': 'Video jadi',
      'storage.sound': 'Musik dan rekaman',
      'storage.tools': 'Alat pengenal dan pembuat suara',
      'storage.group_source': 'Video asli yang sudah diproses. Tanpa file ini, videonya tidak bisa diproses lagi.',
      'storage.group_cut': 'Video yang sudah diproses dan sudah jadi. Tanpa file ini, videonya tidak bisa diedit lagi.',
      'storage.group_sound': 'Musik dan rekaman yang tidak dipakai video mana pun.',
      'storage.group_cache': 'Cache proxy pratinjau dan segmen render montase sementara.',
      'storage.group_tools': 'Paket suara offline opsional.',
      'storage.nothing': 'Tidak ada yang bisa dihapus dengan aman.',
      'storage.select': 'Pilih semua',
      'storage.clear': 'Kosongkan pilihan',
      'storage.delete': 'Hapus yang dipilih ({size})',
      'storage.sure': 'Hapus selamanya? Klik lagi',
      'storage.freed': '{size} sekarang kosong lagi.',
      'storage.stayed': '{size} sekarang kosong lagi. Beberapa file sedang dipakai dan tidak dihapus.',
    },
  };

  const navItems = [
    { key: 'dashboard', label: 'nav.dashboard', icon: 'dashboard' },
    { key: 'fetch', label: 'nav.fetch', icon: 'add_box' },
    { key: 'edit', label: 'nav.edit', icon: 'movie_edit' },
    { key: 'post', label: 'nav.post', icon: 'send' },
    { key: 'logs', label: 'nav.logs', icon: 'terminal', sep: true },
    { key: 'settings', label: 'nav.settings', icon: 'folder_open' },
  ];

  const t = (key, vars = {}) => {
    let s = (i18n[state.language] || i18n.en)[key] || i18n.en[key] || key;
    for (const [k, v] of Object.entries(vars)) s = s.replaceAll(`{${k}}`, String(v));
    return s;
  };

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  const cssEscape = (s) => (window.CSS && CSS.escape ? CSS.escape(s) : String(s).replace(/[^a-zA-Z0-9_-]/g, '\\$&'));

  function toast(msg, kind = 'info') {
    const wrap = $('toast-wrap');
    const el = document.createElement('div');
    el.className = `toast ${kind}`;
    el.textContent = msg;
    wrap.appendChild(el);
    setTimeout(() => { el.style.opacity = '0'; setTimeout(() => el.remove(), 180); }, 3200);
  }

  function setTheme(theme) {
    state.theme = theme === 'light' ? 'light' : 'dark';
    document.documentElement.classList.toggle('dark', state.theme === 'dark');
    document.documentElement.classList.toggle('light', state.theme !== 'dark');
    document.querySelectorAll('.theme-btn').forEach((btn) => {
      const active = btn.id === `theme-${state.theme}`;
      btn.className = `theme-btn px-gutter-sm py-[4px] rounded-sm font-label text-label-sm border transition-colors ${active
        ? 'bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary border-light-primary dark:border-dark-primary'
        : 'bg-transparent text-light-on-surface-muted dark:text-dark-on-surface-muted border-transparent'}`;
    });
  }

  async function setLanguage(language) {
    const value = language === 'id' ? 'id' : 'en';
    state.language = value;
    document.documentElement.lang = value;
    document.querySelectorAll('.lang-btn').forEach((btn) => {
      btn.classList.toggle('active', btn.id === `lang-${value}`);
    });
    renderNav();
    renderUpdateBar();
    renderNotice();
    setBusyUI(state.job);
    $('page-title').textContent = t(navItems.find((n) => n.key === state.page)?.label || state.page);
    $('sidebar-note').textContent = t('header.sidebar_note');
    if ($('tutorial-btn-label')) $('tutorial-btn-label').textContent = t('tutorial.btn');
    try {
      const r = await apiCall('set_language', value);
      if (r?.ok === false) toast(r.error || t('common.failed'), 'error');
      await refreshCurrent();
    } catch (e) {
      toast(String(e.message || e), 'error');
    }
  }

  const errorsId = {
    "Tick at least one clip.": "Centang minimal satu clip.",
    "Type the name of at least one Twitch streamer.": "Ketik minimal satu nama streamer Twitch.",
    "This montage was deleted. Choose another one.": "Montase ini sudah dihapus. Pilih yang lain.",
    "Add at least one clip to the montage first.": "Tambahkan dulu minimal satu clip ke montase.",
    "A clip in this montage was moved or deleted. Remove it from the list, then try again.": "Ada clip di montase ini yang sudah dipindah atau dihapus. Keluarkan dari daftar, lalu coba lagi.",
    "There is not enough free space on the drive for this montage. Free up some space, then try again.": "Ruang kosong di drive tidak cukup untuk montase ini. Kosongkan sebagian, lalu coba lagi.",
    "This file has no sound that Roman can use. Choose another one.": "File ini tidak punya suara yang bisa dipakai Roman. Pilih yang lain.",
    "Type something for the voice to say.": "Ketik dulu sesuatu untuk dibacakan.",
    "Turn on Keep mostly voices again. Its sound is missing.": "Nyalakan lagi Utamakan suara orang. Suaranya hilang.",
    "This voice is gone. Click Listen to make it again.": "Suara ini sudah tidak ada. Klik Dengarkan untuk membuatnya lagi.",
    "This clip has no sound.": "Clip ini tidak punya suara.",
    "Choose at least one video.": "Pilih minimal satu video.",
    "Roman did not start completely. Close it and open it again.": "Roman belum terbuka sepenuhnya. Tutup, lalu buka lagi.",
    "Roman is still working on something. Wait until it is done, or click Stop.": "Roman masih mengerjakan sesuatu. Tunggu sampai selesai, atau klik Hentikan.",
    "This video can't be edited. Process it first, then open it in Preview.": "Video ini tidak bisa diedit. Proses dulu, lalu buka di Pratinjau.",
    "Roman doesn't know this choice. Close Roman and open it again.": "Roman tidak mengenal pilihan ini. Tutup Roman, lalu buka lagi.",
    "There are no saved links yet.": "Belum ada tautan tersimpan.",
    "The original video was moved or deleted, so it can't be cut again.": "Video aslinya sudah dipindah atau dihapus, jadi tidak bisa dipotong lagi.",
    "This font was moved or deleted. Choose another one, or add it again.": "Font ini sudah dipindah atau dihapus. Pilih yang lain, atau tambahkan lagi.",
    "This video was moved or deleted.": "Video ini sudah dipindah atau dihapus.",
    "The text could not be copied. Try again.": "Teksnya tidak bisa disalin. Coba lagi.",
    "Roman can only open its own folders.": "Roman hanya bisa membuka foldernya sendiri.",
    "This file does not exist yet.": "File ini belum ada.",
    "Some parts of Roman are missing. Run setup.bat, then open Roman again.": "Ada bagian Roman yang hilang. Jalankan setup.bat, lalu buka Roman lagi.",
    "Some parts of Roman are missing. Close Roman and open it again.": "Ada bagian Roman yang hilang. Tutup Roman, lalu buka lagi.",
    "ffmpeg was not found. Run setup.bat to install it, then open Roman again.": "ffmpeg tidak ditemukan. Jalankan setup.bat untuk memasangnya, lalu buka Roman lagi.",
    "ffmpeg was not found. Close Roman and open it again to install it.": "ffmpeg tidak ditemukan. Tutup Roman, lalu buka lagi untuk memasangnya.",
    "There is nothing to stop.": "Tidak ada yang perlu dihentikan.",
    "Paste a link first.": "Tempel tautan dulu.",
    "The end must be after the start and inside the video.": "Akhirnya harus setelah awal dan masih di dalam video.",
    "Tick at least one moment.": "Centang minimal satu momen.",
    "Roman could not check for a new version. Check your internet, then try again.": "Roman tidak bisa memeriksa versi baru. Periksa internetmu, lalu coba lagi.",
    "This copy of Roman can't update itself. Get the new version from the download page.": "Salinan Roman ini tidak bisa memperbarui diri sendiri. Ambil versi baru dari halaman unduhan.",
    "The update could not be downloaded. Check your internet, then try again.": "Pembaruan tidak bisa diunduh. Periksa internetmu, lalu coba lagi.",
    "This clip was cut again. Click Refresh, then edit it.": "Clip ini sudah dipotong ulang. Klik Segarkan, lalu edit lagi.",
    "The subtitle list changed. Click Refresh, then edit the subtitles.": "Daftar subtitle berubah. Klik Segarkan, lalu edit subtitlenya.",
    "This clip has no silent parts to choose about.": "Clip ini tidak punya bagian sunyi.",
    "This video has no Twitch clip link.": "Video ini tidak punya tautan clip Twitch.",
    "yt-dlp is not installed.": "Alat unduh (yt-dlp) tidak ada. Buka Pengaturan, lalu klik Perbaiki unduhan tautan.",
    "Choose where you posted it.": "Pilih di mana kamu mempostingnya.",
    "The link must start with https://": "Tautannya harus diawali https://",
    "The list of moments is damaged. Add the link again.": "Daftar momennya rusak. Tambahkan tautannya lagi.",
    "Write a valid file name.": "Tulis nama file yang valid.",
    "Roman can't open this upload page.": "Roman tidak bisa membuka halaman unggah ini.",
    "The cover image could not be saved.": "Gambar cover tidak bisa disimpan.",
    "The log could not be cleared.": "Log tidak bisa dibersihkan.",
    "This file is not an image Roman can use. Choose a PNG, JPG, or WebP file.": "File ini bukan gambar yang bisa dipakai Roman. Pilih file PNG, JPG, atau WebP.",
    "Paste a music link first.": "Tempel link musik dulu.",
    "Could not download music from this link. Check the URL or update yt-dlp in Settings.": "Tidak bisa mengunduh musik dari link ini. Periksa URL atau perbarui yt-dlp di Pengaturan.",
  };

  window.romanError = (text) => (state.language === 'id' && errorsId[text]) || text;

  async function apiCall(name, ...args) {
    const api = window.pywebview?.api;
    if (!api || typeof api[name] !== 'function') throw new Error(t('toast.api_missing'));
    const result = await api[name](...args);
    if (result?.ok === false && result.error) result.error = window.romanError(result.error);
    return result;
  }

  function fmtAgo(iso) {
    if (!iso) return '-';
    const seconds = (new Date(iso).getTime() - Date.now()) / 1000;
    if (Number.isNaN(seconds)) return iso;
    const units = [['year', 31536000], ['month', 2592000], ['week', 604800], ['day', 86400], ['hour', 3600], ['minute', 60]];
    const [unit, size] = units.find(([, length]) => Math.abs(seconds) >= length) || ['second', 60];
    return new Intl.RelativeTimeFormat(state.language, { numeric: 'auto' }).format(unit === 'second' ? 0 : Math.trunc(seconds / size), unit);
  }

  function chip(kind, icon, text) {
    return `<span class="status-chip chip-${kind}"><span class="material-symbols-outlined text-[14px]" aria-hidden="true">${icon}</span>${esc(text)}</span>`;
  }

  const STATUS_CHIPS = { pending: ['pending', 'schedule'], cut: ['running', 'edit'], ready: ['ready', 'check_circle'], done: ['done', 'done_all'], failed: ['failed', 'error'] };

  function badge(status) {
    const key = String(status || '').toLowerCase();
    return STATUS_CHIPS[key] ? chip(...STATUS_CHIPS[key], t(`status.${key}`)) : chip('pending', 'help', status || '-');
  }

  const ACTIVITY_ICONS = { saved: 'download_done', cut: 'edit', ready: 'check_circle', finished: 'done_all', posted: 'send', failed: 'error' };

  function activityRow(event) {
    const problem = event.problem ? `<span class="small-note block">${esc(t(`problem.${event.problem}`))}</span>` : '';
    return `<li class="activity ${event.kind === 'failed' ? 'has-problem' : ''}">
      <span class="material-symbols-outlined text-[18px]" aria-hidden="true">${ACTIVITY_ICONS[event.kind]}</span>
      <span class="min-w-0 flex-1">${esc(t(`activity.${event.kind}`, { title: event.title, platform: platformName(event.platform) }))}${problem}</span>
      <time class="small-note shrink-0" datetime="${esc(event.at)}" title="${esc(new Date(event.at).toLocaleString())}">${esc(fmtAgo(event.at))}</time>
    </li>`;
  }


  function renderNav() {
    const nav = $('nav');
    nav.innerHTML = navItems.map((item) => {
      const active = state.page === item.key;
      const sep = item.sep ? '<div class="my-gutter-xs border-t border-light-outline dark:border-dark-outline"></div>' : '';
      const base = 'flex items-center gap-gutter-md px-gutter-md py-gutter-sm rounded border font-label text-label-lg transition-colors w-full text-left';
      const cls = active
        ? `${base} border-light-secondary dark:border-dark-secondary bg-light-surface-elevated dark:bg-dark-surface-elevated text-light-on-surface dark:text-dark-on-surface`
        : `${base} border-transparent text-light-on-surface-muted dark:text-dark-on-surface-muted hover:bg-light-surface-elevated dark:hover:bg-dark-surface-elevated hover:text-light-on-surface dark:hover:text-dark-on-surface`;
      const label = t(item.label);
      const badgeHtml = item.badge ? `<span class="font-mono text-mono-sm text-light-on-surface-muted dark:text-dark-on-surface-muted">${esc(item.badge)}</span>` : '';
      const right = item.badge ? `<span class="flex items-center gap-gutter-md"><span class="material-symbols-outlined text-title-md ${active ? 'text-light-secondary dark:text-dark-secondary' : ''}" aria-hidden="true">${item.icon}</span><span>${esc(label)}</span></span>${badgeHtml}` : `<span class="material-symbols-outlined text-title-md ${active ? 'text-light-secondary dark:text-dark-secondary' : ''}" aria-hidden="true">${item.icon}</span><span>${esc(label)}</span>`;
      const inner = item.badge ? `<span class="flex items-center justify-between gap-gutter-sm w-full">${right}</span>` : right;
      return `${sep}<button type="button" data-nav="${item.key}" class="${cls}">${inner}</button>`;
    }).join('');
    nav.querySelectorAll('[data-nav]').forEach((btn) => btn.addEventListener('click', () => goPage(btn.dataset.nav)));
    const guiTag = document.querySelector('header .font-mono');
    if (guiTag) guiTag.textContent = t('header.gui');
    $('sidebar-note').textContent = t('header.sidebar_note');
  }

  function jobLabel(job) {
    const name = String(job?.job_name || '');
    const key = job?.phase === 2 ? 'Process' : ['Process', 'Apply'].find((word) => name.startsWith(`${word} `)) || name;
    const label = i18n.en[`job.${key}`] ? t(`job.${key}`) : t('job.running');
    const [current, total] = job?.step || [];
    const progress = job?.progress ? ` ${job.progress}%` : '';
    if (['speech', 'voice'].includes(job?.stage)) return t(`job.${job.stage}`) + progress;
    return (total > 1 ? t('job.step', { name: label, current, total }) : label) + progress;
  }

  function setBusyUI(job) {
    state.job = job || state.job;
    state.busy = !!state.job?.busy;
    const badgeEl = $('job-badge');
    const icon = $('job-badge-icon');
    const text = $('job-badge-text');
    badgeEl.className = 'inline-flex items-center gap-gutter-xs px-gutter-sm py-[2px] rounded-sm border font-label text-label-sm ' +
      (state.busy
        ? 'border-light-primary dark:border-dark-primary text-light-primary dark:text-dark-primary'
        : 'border-light-success dark:border-dark-success text-light-success dark:text-dark-success');
    icon.textContent = state.busy ? 'sync' : 'check_circle';
    text.textContent = state.busy ? jobLabel(state.job) : t('common.idle');
    const stop = $('job-stop');
    stop.hidden = !state.job?.can_stop;
    stop.disabled = false;
    stop.innerHTML = `<span class="material-symbols-outlined text-[16px]">stop_circle</span>${esc(t('common.stop'))}`;
    document.querySelectorAll('[data-busy-disable]').forEach((el) => { el.disabled = state.busy; });
  }

  async function refreshCurrent() {
    try {
      if (state.page === 'dashboard') await loadDashboard();
      else if (state.page === 'fetch') await loadFetch();
      else if (state.page === 'edit') await window.romanEdit.show(state.language);
      else if (state.page === 'post') await loadPost();
      else if (state.page === 'logs') await loadLogs();
      else if (state.page === 'settings') await loadSettings();
      setBusyUI(state.job);
    } catch (e) {
      console.error(e);
    }
  }

  async function goPage(key) {
    if (state.page === 'post' && key !== 'post') {
      savePostText();
      $('post-video')?.pause();
    }
    const studio = { edit: window.romanEdit };
    if (key !== state.page) studio[state.page]?.leave();
    state.page = key;
    renderNav();
    document.querySelectorAll('.page').forEach((p) => p.classList.add('hidden'));
    const page = $(`page-${key}`);
    if (page) page.classList.remove('hidden');
    const item = navItems.find((n) => n.key === key);
    $('page-title').textContent = item ? t(item.label) : key;
    await refreshCurrent();
  }

  function panel(title, subtitle, bodyHtml, extraClass='') {
    return `
      <section class="panel ${extraClass}">
        <div class="panel-header">
          <h2 class="font-headline text-headline-sm text-light-on-surface dark:text-dark-on-surface">${esc(title)}</h2>
          ${subtitle ? `<p class="mt-1 font-body text-body-sm text-light-on-surface-muted dark:text-dark-on-surface-muted">${subtitle}</p>` : ''}
        </div>
        <div class="panel-body">${bodyHtml}</div>
      </section>`;
  }

  function statCard(label, value, note, accentClass='text-light-on-surface dark:text-dark-on-surface') {
    return `
      <div class="panel">
        <div class="panel-body">
          <p class="font-label text-label-sm uppercase tracking-[0.4px] text-light-on-surface-muted dark:text-dark-on-surface-muted">${esc(label)}</p>
          <p class="mt-2 font-display text-display-md ${accentClass}">${esc(value)}</p>
          <p class="mt-1 font-body text-body-sm text-light-on-surface-muted dark:text-dark-on-surface-muted">${esc(note)}</p>
        </div>
      </div>`;
  }

  function openPath(key) {
    return apiCall('open_path', key).then((r) => {
      if (!r?.ok) toast(r?.error || t('common.failed'), 'error');
    }).catch((e) => toast(String(e.message || e), 'error'));
  }

  function welcomeBox(speechReady) {
    const steps = ['fetch', 'process', 'preview', 'post'];
    return `
      <section class="panel welcome" aria-labelledby="welcome-title">
        <div class="panel-header flex items-start justify-between gap-4">
          <div>
            <h2 id="welcome-title" class="font-headline text-headline-sm text-light-on-surface dark:text-dark-on-surface">${esc(t('welcome.title'))}</h2>
            <p class="mt-1 small-note">${esc(t('welcome.sub'))}</p>
          </div>
          <button class="btn-ghost shrink-0" data-action="welcome-close"><span class="material-symbols-outlined text-[16px]" aria-hidden="true">close</span>${esc(t('welcome.close'))}</button>
        </div>
        <div class="panel-body">
          <ol class="welcome-steps">${steps.map((key, i) => `<li><p class="font-semibold">${i + 1}. ${esc(t(`nav.${key}`))}</p><p class="small-note">${esc(t(`welcome.${key}`))}</p></li>`).join('')}</ol>
          <div class="mt-4 flex items-center gap-4">
            <button class="btn-primary shrink-0" data-action="welcome-start">${esc(t('welcome.start'))}</button>
            ${speechReady ? '' : `<p class="small-note">${esc(t('welcome.download'))}</p>`}
          </div>
        </div>
      </section>`;
  }

  async function loadDashboard() {
    const d = await apiCall('get_dashboard');
    state.dashboard = d;
    state.job = d.job || state.job;
    const c = d.counts || {};
    const recent = (d.recent || []).map(activityRow).join('');
    const step = (done) => (done ? chip('done', 'done_all', t('dashboard.done')) : chip('pending', 'schedule', t('dashboard.not_yet')));
    $('page-dashboard').innerHTML = `
      <div class="flex items-end justify-between gap-4 mb-6">
        <div>
          <p class="font-display text-display-md text-light-on-surface dark:text-dark-on-surface">${esc(t('dashboard.heading'))}</p>
          <p class="mt-1 font-body text-body-md text-light-on-surface-muted dark:text-dark-on-surface-muted">${esc(t('dashboard.subtitle'))}</p>
        </div>
        <button class="btn-ghost" data-action="refresh-dashboard"><span class="material-symbols-outlined text-[16px]">refresh</span>${esc(t('common.refresh'))}</button>
      </div>

      ${d.ffmpeg_ready === false ? `<p class="panel panel-body mb-4 text-body-md text-light-error dark:text-dark-error" role="alert">${esc(t(d.installed ? 'dashboard.no_ffmpeg_installed' : 'dashboard.no_ffmpeg'))}</p>` : ''}
      ${d.welcome ? welcomeBox(d.speech_ready) : ''}

      <div class="grid grid-cols-4 gap-4 mb-4">
        <button type="button" class="stat-card-btn text-left" data-goto="fetch-waiting">${statCard(t('dashboard.raw'), c.raw ?? 0, t('dashboard.raw_note'))}</button>
        <button type="button" class="stat-card-btn text-left" data-goto="edit">${statCard(t('dashboard.cut'), c.to_finish ?? 0, t('dashboard.cut_note'), 'text-light-secondary dark:text-dark-secondary')}</button>
        <button type="button" class="stat-card-btn text-left" data-goto="post-to-post">${statCard(t('dashboard.final'), c.final ?? 0, t('dashboard.final_note'), 'text-light-primary dark:text-dark-primary')}</button>
        <button type="button" class="stat-card-btn text-left" data-goto="post-posted">${statCard(t('dashboard.posted'), c.posted ?? 0, t('dashboard.posted_note'))}</button>
      </div>

      <div class="grid grid-cols-12 gap-4">
        <div class="col-span-7">
          ${panel(t('dashboard.recent'), t('dashboard.recent_sub'), recent ? `<ul class="activity-list">${recent}</ul>` : `<p class="small-note">${esc(t('dashboard.recent_empty'))}</p>`)}
        </div>
        <div class="col-span-5 flex flex-col gap-4">
          ${panel(t('dashboard.quick'), t('dashboard.quick_sub'), `
            <div class="flex flex-col gap-2">
              <button class="btn-primary justify-center" data-action="go-add"><span class="material-symbols-outlined text-[18px]">add_box</span>${esc(t('nav.fetch'))}</button>
              <button class="btn-ghost justify-center" data-busy-disable data-action="run-process"><span class="material-symbols-outlined text-[18px]">subtitles</span>${esc(t('dashboard.process_pending'))}</button>
              <button class="btn-ghost justify-center" data-action="open-final"><span class="material-symbols-outlined text-[18px]">folder_open</span>${esc(t('dashboard.open_final'))}</button>
            </div>
            <div class="mt-4 pt-4 border-t border-light-outline dark:border-dark-outline small-note">
              <div>${esc(t('dashboard.pending_raw'))}: <span class="font-semibold text-light-on-surface dark:text-dark-on-surface">${esc(c.pending ?? 0)}</span></div>
              <div class="mt-1">${esc(t('dashboard.last_posted'))}: <span class="mono">${esc(fmtAgo(d.last_posted_at))}</span></div>
            </div>
          `)}
          ${panel(t('dashboard.status'), t('dashboard.status_sub'), `
            <div class="flex items-center gap-2 flex-wrap">
              ${step(c.raw > 0)} <span class="small-note">${esc(t('nav.fetch'))}</span>
              <span class="text-light-on-surface-muted dark:text-dark-on-surface-muted">→</span>
              ${step(c.cut > 0 || c.ready > 0)} <span class="small-note">${esc(t('nav.process'))}</span>
              <span class="text-light-on-surface-muted dark:text-dark-on-surface-muted">→</span>
              ${step(c.final > 0)} <span class="small-note">${esc(t('nav.preview'))}</span>
              <span class="text-light-on-surface-muted dark:text-dark-on-surface-muted">→</span>
              ${step(c.posted > 0)} <span class="small-note">${esc(t('dashboard.posted'))}</span>
            </div>
            ${c.state_error ? `<p class="mt-3 text-body-sm text-light-error dark:text-dark-error">State error: ${esc(c.state_error)}</p>` : ''}
          `)}
        </div>
      </div>`;
    bindDashboardActions();
  }

  function bindDashboardActions() {
    $('page-dashboard').querySelector('[data-action="welcome-start"]')?.addEventListener('click', () => goPage('fetch'));
    $('page-dashboard').querySelector('[data-action="welcome-close"]')?.addEventListener('click', async () => {
      await apiCall('close_welcome');
      await loadDashboard();
    });
    $('page-dashboard').querySelector('[data-action="refresh-dashboard"]')?.addEventListener('click', loadDashboard);
    $('page-dashboard').querySelector('[data-action="go-add"]')?.addEventListener('click', () => goPage('fetch'));
    $('page-dashboard').querySelector('[data-action="run-process"]')?.addEventListener('click', async () => { await runAction(() => apiCall('run_process', 'all')); });
    $('page-dashboard').querySelector('[data-action="open-final"]')?.addEventListener('click', () => openPath('final'));
    $('page-dashboard').querySelectorAll('[data-goto]').forEach((btn) => btn.addEventListener('click', () => {
      const dest = btn.dataset.goto;
      if (dest === 'fetch-waiting') { state.queueTab = 'waiting'; goPage('fetch'); }
      else if (dest === 'edit') goPage('edit');
      else if (dest === 'post-to-post') { state.post.tab = 'to_post'; goPage('post'); }
      else if (dest === 'post-posted') { state.post.tab = 'posted'; goPage('post'); }
    }));
  }

  const ADD_JOBS = ['Add videos', 'Download links', 'Find moments', 'Download moments', 'Prepare moments', 'Save clips', 'Prepare clips'];
  const SUGGESTED = 5;

  function clockTime(seconds) {
    const total = Math.max(0, Math.round(seconds));
    const parts = [Math.floor(total / 60) % 60, total % 60];
    const hours = Math.floor(total / 3600);
    return hours ? [hours, ...parts].map((n, i) => (i ? String(n).padStart(2, '0') : n)).join(':') : `${parts[0]}:${String(parts[1]).padStart(2, '0')}`;
  }

  function parseTime(text) {
    const parts = String(text || '').trim().split(':');
    if (parts.length > 3 || !parts.every((n) => /^\d+$/.test(n))) return null;
    return parts.reduce((sum, n) => sum * 60 + Number(n), 0);
  }

  const momentKey = (m) => `${m.start}-${m.end}`;

  const NUDGE_SECONDS = 10;
  const MIN_MOMENT = 5;

  function momentRows(video) {
    const saved = new Set((video.saved || []).map(([start, end]) => `${start}-${end}`));
    let picks = state.picks[video.id];
    const source = video.moments ? video.moments.map(momentKey).join() : null;
    if (!picks || (source !== null && picks.source !== source)) {
      const own = picks?.own || [];
      const ticked = own.map(momentKey).filter((key) => picks.on.has(key));
      const isNew = (m) => !(video.saved || []).some(([start, end]) => start < m.end && end > m.start);
      const best = [...(video.moments || [])].filter(isNew).sort((a, b) => b.score - a.score).slice(0, SUGGESTED).map(momentKey);
      picks = { source, own, edits: picks?.edits || {}, on: new Set([...ticked, ...best]) };
      state.picks[video.id] = picks;
    }
    const rows = new Map();
    for (const m of [...(video.moments || []), ...picks.own, ...(video.saved || []).map(([start, end]) => ({ start, end }))]) {
      const key = momentKey(m);
      const row = saved.has(key) ? { ...m, key } : { ...m, ...picks.edits[key], key };
      if (!rows.has(momentKey(row))) rows.set(momentKey(row), row);
    }
    return [...rows.values()].sort((a, b) => a.start - b.start).map((m) => ({ ...m, saved: saved.has(momentKey(m)), on: picks.on.has(m.key) }));
  }

  function nudgeMoment(video, key, side, seconds) {
    const row = momentRows(video).find((m) => m.key === key);
    if (!row) return;
    const last = Math.floor(video.duration);
    const start = side === 'start' ? Math.max(0, Math.min(row.start + seconds, row.end - MIN_MOMENT)) : row.start;
    const end = side === 'end' ? Math.min(last, Math.max(row.end + seconds, row.start + MIN_MOMENT)) : row.end;
    state.picks[video.id].edits[key] = { start, end };
  }

  function nudgeButtons(m, side) {
    const name = t(`fetch.moments_${side}`);
    const button = (seconds) => {
      const label = t(seconds < 0 ? 'fetch.moments_earlier' : 'fetch.moments_later', { name, count: NUDGE_SECONDS });
      return `<button type="button" data-moments="nudge" data-key="${m.key}" data-side="${side}" data-seconds="${seconds}" title="${esc(label)}" aria-label="${esc(label)}">${seconds < 0 ? '−' : '+'}${NUDGE_SECONDS}s</button>`;
    };
    return `<span class="moment-nudge"><span class="small-note">${esc(name)}</span>${button(-NUDGE_SECONDS)}${button(NUDGE_SECONDS)}</span>`;
  }

  function momentPanel(video) {
    const rows = momentRows(video);
    const chosen = rows.filter((m) => m.on && !m.saved).length;
    const size = video.sound_mb >= 1000 ? `${(video.sound_mb / 1000).toFixed(1)} GB` : `${video.sound_mb} MB`;
    return `
      <section class="panel mb-4" data-video="${esc(video.id)}" aria-label="${esc(t('fetch.moments_title'))}: ${esc(video.title)}">
        <div class="panel-header flex items-start justify-between gap-4">
          <div class="min-w-0">
            <h2 class="font-headline text-headline-sm">${esc(t('fetch.moments_title'))}</h2>
            <p class="mt-1 text-body-md moment-title">${esc(video.title)}</p>
            <p class="small-note">${esc([video.channel, clockTime(video.duration)].filter(Boolean).join(' · '))}</p>
          </div>
          <button class="btn-ghost shrink-0" data-moments="close"><span class="material-symbols-outlined text-[16px]">close</span>${esc(t('fetch.moments_close'))}</button>
        </div>
        <div class="panel-body">
          ${video.moments ? '' : `
            <div class="flex items-center gap-4 mb-4">
              <button class="btn-primary shrink-0" data-busy-disable data-moments="scan"><span class="material-symbols-outlined text-[18px]">graphic_eq</span>${esc(t('fetch.moments_scan'))}</button>
              <p class="small-note">${esc(t('fetch.moments_scan_note', { size }))}</p>
            </div>`}
          ${video.moments && !video.moments.length ? `<p class="small-note mb-3">${esc(t('fetch.moments_none'))}</p>` : ''}
          ${rows.length ? `<div class="flex flex-wrap items-center justify-between gap-2 mb-2">
            <p class="small-note">${esc(t('fetch.moments_sub'))}</p>
            <div class="flex items-center gap-1">
              <button type="button" class="btn-ghost py-1 px-2 text-xs" data-moments="pick-top" data-count="5">${esc(t('fetch.moments_top', { count: 5 }))}</button>
              ${rows.filter((m) => !m.saved).length >= 6 ? `<button type="button" class="btn-ghost py-1 px-2 text-xs" data-moments="pick-top" data-count="10">${esc(t('fetch.moments_top', { count: 10 }))}</button>` : ''}
              ${rows.filter((m) => !m.saved).length >= 11 ? `<button type="button" class="btn-ghost py-1 px-2 text-xs" data-moments="pick-top" data-count="20">${esc(t('fetch.moments_top', { count: 20 }))}</button>` : ''}
              <button type="button" class="btn-ghost py-1 px-2 text-xs" data-moments="pick-clear">${esc(t('fetch.moments_clear'))}</button>
            </div>
          </div>
          <ul class="moment-list">${rows.map((m) => `
            <li>
              <label>
                <input type="checkbox" data-moment="${m.key}" ${m.saved || m.on ? 'checked' : ''} ${m.saved ? 'disabled' : ''}>
                <span class="mono">${clockTime(m.start)} – ${clockTime(m.end)}</span>
                <span class="small-note">${esc(t('fetch.moments_seconds', { count: m.end - m.start }))}${m.label ? ` · ${esc(m.label)}` : ''}</span>
              </label>
              ${m.saved ? '<span></span>' : `<span class="moment-nudges">${nudgeButtons(m, 'start')}${nudgeButtons(m, 'end')}</span>`}
              ${m.score ? `<span class="moment-bar" role="img" title="${esc(t('fetch.moments_strength', { percent: Math.round(m.score * 100) }))}" aria-label="${esc(t('fetch.moments_strength', { percent: Math.round(m.score * 100) }))}"><span style="width:${Math.round(m.score * 100)}%"></span></span>` : '<span></span>'}
              ${m.saved ? `<span class="status-chip chip-done"><span class="material-symbols-outlined text-[14px]">done_all</span>${esc(t('fetch.moments_saved'))}</span>` : '<span></span>'}
              <button class="btn-ghost" data-moments="watch" data-start="${m.start}" title="${esc(t('fetch.moments_watch_hint'))}"><span class="material-symbols-outlined text-[16px]">open_in_new</span>${esc(t('fetch.moments_watch'))}</button>
            </li>`).join('')}</ul>` : ''}
          <div class="moment-actions">
            <form data-moments="own">
              <span class="small-note">${esc(t('fetch.moments_own'))}</span>
              <input class="input mono" name="start" placeholder="12:30" aria-label="${esc(t('fetch.moments_start'))}" autocomplete="off">
              <span aria-hidden="true">–</span>
              <input class="input mono" name="end" placeholder="13:10" aria-label="${esc(t('fetch.moments_end'))}" autocomplete="off">
              <button class="btn-ghost" type="submit"><span class="material-symbols-outlined text-[16px]">add</span>${esc(t('fetch.moments_add'))}</button>
            </form>
            <div class="moment-save" ${chosen ? '' : 'hidden'}>
              <button class="btn-ghost" data-busy-disable data-moments="save"><span class="material-symbols-outlined text-[16px]">download</span>${esc(t('fetch.moments_only_save'))}</button>
              <button class="btn-primary" data-busy-disable data-moments="prepare"><span class="material-symbols-outlined text-[18px]">subtitles</span><span>${esc(t('fetch.moments_prepare', { count: chosen }))}</span></button>
              <p class="small-note">${esc(t('fetch.moments_prepare_note', { mode: t(`process.cut_${state.fetch?.cut_mode || 'none'}`) }))}</p>
            </div>
          </div>
        </div>
      </section>`;
  }

  function renderMoments() {
    const box = $('moment-panels');
    if (!box) return;
    const videos = state.fetch?.found || [];
    box.innerHTML = videos.map(momentPanel).join('');
    videos.forEach((video) => {
      const el = box.querySelector(`[data-video="${cssEscape(video.id)}"]`);
      const picks = state.picks[video.id];
      const on = (name, event, fn) => el.querySelectorAll(`[data-moments="${name}"]`).forEach((node) => node.addEventListener(event, fn));
      el.querySelectorAll('[data-moment]').forEach((input) => input.addEventListener('change', () => {
        picks.on[input.checked ? 'add' : 'delete'](input.dataset.moment);
        const count = momentRows(video).filter((m) => m.on && !m.saved).length;
        el.querySelector('.moment-save').hidden = !count;
        el.querySelector('[data-moments="prepare"]').lastElementChild.textContent = t('fetch.moments_prepare', { count });
      }));
      on('pick-top', 'click', (e) => {
        const limit = Number(e.currentTarget.dataset.count) || 5;
        picks.on.clear();
        const available = momentRows(video).filter((m) => !m.saved).sort((a, b) => (b.score || 0) - (a.score || 0));
        available.slice(0, limit).forEach((m) => picks.on.add(m.key));
        renderMoments();
      });
      on('pick-clear', 'click', () => {
        picks.on.clear();
        renderMoments();
      });
      on('watch', 'click', async (e) => {
        const r = await apiCall('watch_moment', video.id, Number(e.currentTarget.dataset.start));
        if (!r.ok) toast(r.error, 'error');
      });
      on('nudge', 'click', (e) => {
        const { key, side, seconds } = e.currentTarget.dataset;
        nudgeMoment(video, key, side, Number(seconds));
        renderMoments();
        document.querySelector(`[data-video="${cssEscape(video.id)}"] [data-key="${key}"][data-side="${side}"][data-seconds="${seconds}"]`)?.focus();
      });
      on('scan', 'click', () => runAction(() => apiCall('scan_moments', video.id)));
      const save = (prepare) => runAction(() => apiCall('download_moments', video.id, momentRows(video).filter((m) => m.on && !m.saved).map((m) => [m.start, m.end]), prepare));
      on('save', 'click', () => save(false));
      on('prepare', 'click', () => save(true));
      on('close', 'click', async () => {
        const r = await apiCall('close_moments', video.id);
        if (!r.ok) { toast(r.error, 'error'); return; }
        delete state.picks[video.id];
        state.fetch.found = state.fetch.found.filter((v) => v.id !== video.id);
        renderMoments();
      });
      on('own', 'submit', (e) => {
        e.preventDefault();
        const start = parseTime(e.target.start.value);
        const end = parseTime(e.target.end.value);
        if (start === null || end === null || end <= start || end > Math.ceil(video.duration)) {
          toast(t('fetch.moments_bad_time', { length: clockTime(video.duration) }), 'warn');
          return;
        }
        picks.own.push({ start, end });
        picks.on.add(`${start}-${end}`);
        renderMoments();
      });
    });
    setBusyUI(state.job);
  }

  function resultName(name) {
    const cut = /^(vod_[\w-]+) (\d+) (\d+)$/.exec(name);
    return cut ? `${clockTime(cut[2])} – ${clockTime(cut[3])}` : name;
  }

  function linkTrouble(failed) {
    return failed.some((r) => ['download', 'scan', 'other'].includes(r.reason) && /^(https?:|vod_)/i.test(r.name));
  }

  function addResult(job) {
    const results = job?.results || [];
    if (job?.busy || !ADD_JOBS.includes(job?.job_name) || !results.length) return '';
    const of = (status) => results.filter((r) => r.status === status);
    const failed = of('failed');
    const added = of('added').length;
    const duplicate = of('duplicate').length;
    const prepared = of('prepared').length;
    const unprepared = of('unprepared').length;
    const next = prepared && !unprepared ? ['go-preview', 'fetch.next_preview'] : ['go-process', 'fetch.next'];
    if (!added && !duplicate && !failed.length) return '';
    const known = (reason) => (i18n.en[`fetch.reason_${reason}`] ? reason : 'other');
    return `
      <section class="panel add-result ${failed.length ? 'has-problem' : ''}" role="status">
        <div class="min-w-0">
          ${added || duplicate ? `<p class="font-semibold">${added ? esc(t('fetch.result_added', { count: added })) : ''} ${duplicate ? esc(t('fetch.result_duplicate', { count: duplicate })) : ''} ${prepared ? esc(t('fetch.result_prepared', { count: prepared })) : ''}</p>` : ''}
          ${unprepared ? `<p>${esc(t('fetch.result_unprepared', { count: unprepared }))}</p>` : ''}
          ${failed.length ? `<p class="font-semibold">${esc(t('fetch.result_failed', { count: failed.length }))}</p>
          <ul class="add-problems">${failed.map((r) => `<li><span class="mono">${esc(resultName(r.name))}</span>: ${esc(t(`fetch.reason_${known(r.reason)}`))}${r.detail ? `<span class="small-note block">${esc(r.detail)}</span>` : ''}</li>`).join('')}</ul>` : ''}
          ${linkTrouble(failed) ? `<p class="small-note">${esc(t('update.links_hint'))}</p>` : ''}
        </div>
        ${linkTrouble(failed) ? `<button class="btn-ghost" data-action="fix-links" data-busy-disable>${esc(t('update.links_fix'))}</button>` : ''}
        ${added || duplicate ? `<button class="btn-ghost" data-action="${next[0]}">${esc(t(next[1]))}<span class="material-symbols-outlined text-[16px]">arrow_forward</span></button>` : ''}
      </section>`;
  }

  function finishAddJob(job) {
    const results = job.results || [];
    if (job.job_name === 'Download links') {
      const handled = new Set(results.filter((r) => r.status !== 'failed').map((r) => r.name));
      state.links = state.links.split(/\r?\n/).filter((line) => line.trim() && !handled.has(line.trim())).join('\n');
    }
    const added = results.filter((r) => r.status === 'added').length;
    const duplicate = results.filter((r) => r.status === 'duplicate').length;
    const failed = results.filter((r) => r.status === 'failed').length;
    const text = [
      added && t('fetch.result_added', { count: added }),
      duplicate && t('fetch.result_duplicate', { count: duplicate }),
      results.some((r) => r.status === 'prepared') && t('fetch.result_prepared', { count: results.filter((r) => r.status === 'prepared').length }),
      results.some((r) => r.status === 'unprepared') && t('fetch.result_unprepared', { count: results.filter((r) => r.status === 'unprepared').length }),
      results.some((r) => r.status === 'choose') && t('fetch.result_choose'),
      failed && t('fetch.result_failed', { count: failed }).replace(/:$/, '.'),
    ].filter(Boolean).join(' ');
    toast(text || t('toast.job_failed', { name: jobLabel({ job_name: job.job_name }) }), failed || !text ? 'error' : 'success');
  }

  function finishMaking(job) {
    const results = job.results || [];
    const done = results.filter((r) => r.status === 'finished').length;
    const failed = results.filter((r) => r.status === 'unfinished').length;
    const text = [
      done && t(done === 1 ? 'make.done_one' : 'make.done', { count: done }),
      failed && t('make.failed', { count: failed }),
    ].filter(Boolean).join(' ');
    toast(text || t('toast.job_failed', { name: jobLabel({ job_name: job.job_name }) }), failed || !text ? 'error' : 'success');
  }

  function finishMontage(job) {
    const result = (job.results || [])[0];
    const done = result?.status === 'finished';
    toast(done ? t('montage.done') : t('montage.failed', { error: window.romanError(result?.detail || '') }), done ? 'success' : 'error');
  }

  function finderCards() {
    const found = state.finder.clips;
    if (!found) return '';
    const chosen = found.filter((clip) => state.finder.on.has(clip.url)).length;
    return `
      ${state.finder.problems.map((p) => `<p class="small-note mt-2">${esc(t(`find.problem_${p.reason}`, { name: p.name }))}</p>`).join('')}
      ${found.length ? `<div class="clip-grid">${found.map((clip) => `
        <label class="clip-card ${clip.saved ? 'saved' : ''}">
          <img src="${esc(clip.picture.replace('1920x1080', '480x272'))}" data-large="${esc(clip.picture)}" alt="" loading="lazy">
          <span class="clip-info"><input type="checkbox" data-clip="${esc(clip.url)}" ${clip.saved || state.finder.on.has(clip.url) ? 'checked' : ''} ${clip.saved ? 'disabled' : ''}>
          <span class="min-w-0"><span class="block font-semibold">${esc(clip.title)}</span>
          <span class="small-note block">${esc([clip.streamer, clockTime(clip.seconds)].join(' · '))}</span>
          <span class="small-note block">${esc(clip.saved ? t('find.saved') : t('find.views', { count: clip.views.toLocaleString(state.language) }))}</span></span></span>
          <button type="button" class="btn-ghost" data-watch="${esc(clip.url)}"><span class="material-symbols-outlined text-[16px]">open_in_new</span>${esc(t('find.watch'))}</button>
        </label>`).join('')}</div>` : `<p class="small-note mt-3">${esc(t('find.none'))}</p>`}
      <div class="flex justify-end gap-2 mt-3" ${chosen ? '' : 'hidden'}>
        <button type="button" class="btn-ghost" data-busy-disable data-find="save"><span class="material-symbols-outlined text-[16px]">download</span>${esc(t('find.only_save'))}</button>
        <button type="button" class="btn-primary" data-busy-disable data-find="prepare"><span class="material-symbols-outlined text-[18px]">subtitles</span>${esc(t('find.prepare', { count: chosen }))}</button>
      </div>`;
  }

  function renderFinder() {
    const box = $('finder-clips');
    if (!box) return;
    const scroll = box.querySelector('.clip-grid')?.scrollTop || 0;
    box.innerHTML = finderCards();
    if (box.querySelector('.clip-grid')) box.querySelector('.clip-grid').scrollTop = scroll;
    box.querySelectorAll('img').forEach((img) => img.addEventListener('error', () => { if (img.src !== img.dataset.large) img.src = img.dataset.large; }, { once: true }));
    box.querySelectorAll('[data-clip]').forEach((input) => input.addEventListener('change', () => {
      state.finder.on[input.checked ? 'add' : 'delete'](input.dataset.clip);
      renderFinder();
      box.querySelector(`[data-clip="${cssEscape(input.dataset.clip)}"]`)?.focus({ preventScroll: true });
    }));
    box.querySelectorAll('[data-watch]').forEach((button) => button.addEventListener('click', async (e) => {
      e.preventDefault();
      const r = await apiCall('watch_clip', button.dataset.watch);
      if (!r.ok) toast(r.error, 'error');
    }));
    box.querySelectorAll('[data-find]').forEach((button) => button.addEventListener('click', async () => {
      const urls = state.finder.clips.filter((clip) => state.finder.on.has(clip.url)).map((clip) => clip.url);
      const r = await runAction(() => apiCall('download_clips', urls, button.dataset.find === 'prepare'));
      if (r?.ok) state.finder.on.clear();
    }));
    setBusyUI(state.job);
  }

  async function findClips(e) {
    e.preventDefault();
    const names = $('finder-names').value;
    const button = $('finder-start');
    if (button.disabled) return;
    state.finder.names = names;
    state.finder.period = $('finder-period').value;
    button.disabled = true;
    button.lastElementChild.textContent = t('find.searching');
    try {
      const r = await apiCall('find_clips', names, state.finder.period);
      if (!r?.ok) throw new Error(r?.error || t('common.failed'));
      Object.assign(state.finder, { clips: r.clips, problems: r.problems, names: r.names.join(', '), on: new Set() });
      if ($('finder-names')) $('finder-names').value = state.finder.names;
      renderFinder();
    } catch (error) { toast(String(error.message || error), 'error'); }
    if ($('finder-start')) { $('finder-start').disabled = false; $('finder-start').lastElementChild.textContent = t('find.start'); }
  }

  const sizeText = (bytes) => (bytes >= 1e9 ? `${(bytes / 1e9).toFixed(1)} GB` : `${Math.max(bytes ? 1 : 0, Math.round(bytes / 1e6))} MB`);

  function renderStorage() {
    const box = $('storage-box');
    const { folders, items } = state.storage;
    const on = state.storage.on;
    const size = items.filter((item) => on.has(item.id)).reduce((sum, item) => sum + item.size, 0);
    box.innerHTML = `
      <div class="storage-bars">${Object.entries(folders).map(([key, bytes]) => `<div><span>${esc(t(`storage.${key}`))}</span><span class="mono">${esc(sizeText(bytes))}</span></div>`).join('')}</div>
      ${items.length ? `<ul class="storage-list">${['source', 'cut', 'sound', 'cache', 'tools'].map((kind) => {
        const list = items.filter((item) => item.kind === kind);
        return list.length ? `<li class="group">${esc(t(`storage.group_${kind}`))}</li>${list.map((item) => `<li><label class="check-row"><input type="checkbox" data-file="${esc(item.id)}" ${on.has(item.id) ? 'checked' : ''}><span class="flex-1 min-w-0">${esc(item.name)}</span><span class="mono small-note">${esc(sizeText(item.size))}</span></label></li>`).join('')}` : '';
      }).join('')}</ul>
      <div class="flex gap-2 mt-3"><button type="button" class="btn-ghost" data-storage="all">${esc(t(on.size === items.length ? 'storage.clear' : 'storage.select'))}</button>
      <button type="button" class="btn-ghost" data-storage="delete" ${on.size && !state.busy ? '' : 'disabled'}>${esc(state.storage.armed ? t('storage.sure') : t('storage.delete', { size: sizeText(size) }))}</button>
      <button type="button" class="btn-ghost ml-auto" data-storage="organize" ${state.busy ? 'disabled' : ''}><span class="material-symbols-outlined text-[16px]">folder_managed</span>${esc(t('post.organize_settings'))}</button></div>` : `<p class="small-note mt-3">${esc(t('storage.nothing'))}</p><div class="mt-3"><button type="button" class="btn-ghost" data-storage="organize" ${state.busy ? 'disabled' : ''}><span class="material-symbols-outlined text-[16px]">folder_managed</span>${esc(t('post.organize_settings'))}</button></div>`}`;
    box.querySelectorAll('[data-file]').forEach((input) => input.addEventListener('change', () => {
      on[input.checked ? 'add' : 'delete'](input.dataset.file);
      state.storage.armed = false;
      const scroll = box.querySelector('.storage-list').scrollTop;
      renderStorage();
      box.querySelector('.storage-list').scrollTop = scroll;
      box.querySelector(`[data-file="${cssEscape(input.dataset.file)}"]`)?.focus({ preventScroll: true });
    }));
    box.querySelector('[data-storage="all"]')?.addEventListener('click', () => {
      const all = on.size === items.length;
      items.forEach((item) => on[all ? 'delete' : 'add'](item.id));
      state.storage.armed = false;
      renderStorage();
    });
    box.querySelector('[data-storage="delete"]')?.addEventListener('click', async () => {
      if (!state.storage.armed) { state.storage.armed = true; renderStorage(); return; }
      const r = await apiCall('delete_files', [...on]);
      if (!r.ok) { toast(r.error, 'error'); return; }
      toast(t(r.stayed ? 'storage.stayed' : 'storage.freed', { size: sizeText(r.freed) }), r.stayed ? 'warn' : 'success');
      await loadStorage();
    });
    box.querySelector('[data-storage="organize"]')?.addEventListener('click', async () => {
      const r = await apiCall('organize_finals');
      if (!r?.ok) { toast(r?.error || t('common.failed'), 'error'); return; }
      toast(r.moved || r.archived ? t('post.organized', r) : t('post.organized_none'), 'success');
      await loadStorage();
    });
  }

  async function loadStorage() {
    const r = await apiCall('get_storage');
    state.storage = { ...r, on: new Set(), armed: false };
    if ($('storage-box')) renderStorage();
  }

  function videoCell(row) {
    return `<span class="block font-semibold">${esc(row.label)}</span>${row.problem ? `<span class="small-note block">${esc(t(`problem.${row.problem}`))}</span>` : ''}`;
  }

  async function loadFetch() {
    const d = await apiCall('get_fetch_data');
    state.fetch = d; state.job = d.job || state.job;
    const files = d.raw_files || [];
    const c = d.counts || {};
    const pendingCount = files.filter((r) => r.status === 'PENDING' || r.status === 'FAILED').length;
    const cutCount = files.filter((r) => r.status === 'CUT' || r.status === 'READY').length;
    const doneCount = files.filter((r) => r.status === 'DONE').length;
    const activeTab = state.queueTab === 'auto' ? (pendingCount ? 'waiting' : 'all') : state.queueTab;
    const visible = files.filter((r) => {
      if (activeTab === 'waiting') return r.status === 'PENDING' || r.status === 'FAILED';
      if (activeTab === 'cut') return r.status === 'CUT' || r.status === 'READY';
      if (activeTab === 'done') return r.status === 'DONE';
      return true;
    });
    const rows = visible.map((r) => {
      const isWait = r.status === 'PENDING' || r.status === 'FAILED';
      const actionHtml = isWait
        ? `<button type="button" class="btn-primary py-1 px-2 text-xs" data-busy-disable data-qproc="${esc(r.name)}">${esc(t(r.status === 'FAILED' ? 'fetch.queue_retry' : 'fetch.queue_process_one'))}</button>`
        : `<div class="flex items-center gap-1 justify-end"><button type="button" class="btn-primary py-1 px-2 text-xs" data-qedit="${esc(r.name)}">${esc(t('fetch.queue_open_edit'))}</button><button type="button" class="icon-btn" data-busy-disable data-qproc="${esc(r.name)}" title="${esc(t('fetch.queue_reprocess'))}" aria-label="${esc(t('fetch.queue_reprocess'))}"><span class="material-symbols-outlined text-[16px]">refresh</span></button></div>`;
      return `
      <tr class="border-b border-light-outline/60 dark:border-dark-outline/60">
        <td class="px-3 py-2">${videoCell(r)}</td>
        <td class="px-3 py-2 whitespace-nowrap">${esc(r.size)}</td>
        <td class="px-3 py-2 muted-cell whitespace-nowrap">${esc(r.mtime)}</td>
        <td class="px-3 py-2">${badge(r.status)}</td>
        <td class="px-3 py-2 text-right whitespace-nowrap">${actionHtml}</td>
      </tr>`;
    }).join('') || `<tr><td colspan="5" class="empty">${esc(t(files.length ? 'fetch.queue_empty_tab' : 'fetch.empty'))}</td></tr>`;
    const count = d.raw_count ?? files.length;
    const queueBusy = state.busy && String(state.job?.job_name || '').startsWith('Process');

    $('page-fetch').innerHTML = `
      <div class="mb-6">
        <p class="font-display text-display-md">${esc(t('fetch.heading'))}</p>
        <p class="mt-1 font-body text-body-md text-light-on-surface-muted dark:text-dark-on-surface-muted">${esc(t('fetch.subtitle'))}</p>
      </div>
      ${addResult(state.job)}
      <div id="moment-panels"></div>
      <div class="grid grid-cols-12 gap-4">
        ${panel(t('fetch.settings_title'), t('fetch.settings_sub'), `
          <div class="grid grid-cols-3 gap-3">
            <div>
              <label class="field-label" for="queue-cut-mode">${esc(t('process.cut_mode'))}</label>
              <select id="queue-cut-mode" class="select">
                <option value="none" ${(d.cut_mode || 'none') === 'none' ? 'selected' : ''}>${esc(t('process.cut_none'))}</option>
                <option value="silence" ${d.cut_mode === 'silence' ? 'selected' : ''}>${esc(t('process.cut_silence'))}</option>
                <option value="interesting" ${d.cut_mode === 'interesting' ? 'selected' : ''}>${esc(t('process.cut_interesting'))}</option>
              </select>
            </div>
            <div>
              <label class="field-label" for="queue-subtitles-in">${esc(t('process.subtitles_in'))}</label>
              <select id="queue-subtitles-in" class="select">
                ${['english', 'spoken'].map((v) => `<option value="${v}" ${d.subtitles_in === v ? 'selected' : ''}>${esc(t(`process.subtitles_${v}`))}</option>`).join('')}
              </select>
            </div>
            <div>
              <label class="field-label" for="queue-whisper-model">${esc(t('process.whisper_model'))}</label>
              <select id="queue-whisper-model" class="select">
                ${['small', 'medium', 'large-v3-turbo'].map((v) => `<option value="${v}" ${(d.whisper_model || 'small') === v ? 'selected' : ''}>${esc(t(`process.model_${v}`))}</option>`).join('')}
              </select>
            </div>
          </div>
          <div class="grid grid-cols-3 gap-3 mt-3">
            <div>
              <label class="field-label" for="queue-sub-preset">${esc(t('process.subtitle_preset'))}</label>
              <select id="queue-sub-preset" class="select">
                <option value="none" ${(d.subtitle_preset || 'none') === 'none' ? 'selected' : ''}>${esc(t('process.preset_none'))}</option>
                <option value="fps" ${d.subtitle_preset === 'fps' || d.subtitle_preset === 'valorant' ? 'selected' : ''}>${esc(t('process.preset_valorant'))}</option>
              </select>
            </div>
            <div class="col-span-2">
              <label class="field-label" for="queue-sub-words">${esc(t('process.custom_words'))}</label>
              <input id="queue-sub-words" type="text" class="input" maxlength="300" value="${esc(d.subtitle_custom_words || '')}" placeholder="Your name, teammates, game terms...">
            </div>
          </div>
          <label class="check-row mt-2"><input type="checkbox" id="queue-sub-isolate" ${d.isolate_voice_subs === 'on' ? 'checked' : ''}><span>${esc(t('process.isolate_voice'))}</span></label>
          <label class="check-row mt-2"><input type="checkbox" id="add-auto-process" ${state.linkAutoProcess ? 'checked' : ''}><span>${esc(t('fetch.auto_process'))}</span></label>
        `, 'col-span-12')}
        ${panel(t('fetch.file_title'), t('fetch.file_sub'), `
          <button class="btn-primary add-choose" data-busy-disable data-action="add-videos"><span class="material-symbols-outlined text-[28px]">video_file</span>${esc(t('fetch.choose'))}</button>
          <p class="small-note mt-3">${esc(t('fetch.file_note'))}</p>
        `, 'col-span-6')}
        ${panel(t('fetch.link_title'), t('fetch.link_sub'), `
          <label class="field-label" for="add-links">${esc(t('fetch.urls_label'))}</label>
          <textarea id="add-links" class="textarea mono add-links" spellcheck="false" placeholder="${esc(t('fetch.link_placeholder'))}">${esc(state.links)}</textarea>
          <div class="grid grid-cols-2 gap-2 mt-2">
            <div>
              <label class="field-label" for="link-mode">${esc(t('fetch.link_mode'))}</label>
              <select id="link-mode" class="select">
                <option value="top5" ${state.linkMode === 'top5' ? 'selected' : ''}>${esc(t('fetch.link_mode_top5'))}</option>
                <option value="full" ${state.linkMode === 'full' || state.linkMode === 'silence' || state.linkMode === 'whole' ? 'selected' : ''}>${esc(t('fetch.link_mode_full'))}</option>
              </select>
            </div>
            <div>
              <label class="field-label" for="link-clip-length">${esc(t('fetch.clip_length'))}</label>
              <select id="link-clip-length" class="select">
                ${['short', 'medium', 'long'].map((v) => `<option value="${v}" ${(d.clip_length || 'medium') === v ? 'selected' : ''}>${esc(t(`fetch.clip_length_${v}`))}</option>`).join('')}
              </select>
            </div>
          </div>
          <p class="small-note mt-2">${esc(t('fetch.link_uses_top'))}</p>
          <div class="flex items-center gap-4 mt-3">
            <button class="btn-primary shrink-0" data-busy-disable data-action="fetch-links"><span class="material-symbols-outlined text-[18px]">download</span>${esc(t('fetch.fetch_links'))}</button>
            <p class="small-note">${esc(t('fetch.link_note'))}</p>
          </div>
        `, 'col-span-6')}
        ${panel(t('find.title'), t('find.sub'), `
          <form id="finder" class="finder-form">
            <div class="grow"><label class="field-label" for="finder-names">${esc(t('find.names'))}</label>
            <input id="finder-names" class="input" spellcheck="false" autocomplete="off" placeholder="${esc(t('find.names_hint'))}" value="${esc(state.finder.names ?? (d.streamers || []).join(', '))}"></div>
            <div><label class="field-label" for="finder-period">${esc(t('find.period'))}</label>
            <select id="finder-period" class="select">${['24h', '7d', '30d', 'all'].map((key) => `<option value="${key}" ${key === state.finder.period ? 'selected' : ''}>${esc(t(`find.${key}`))}</option>`).join('')}</select></div>
            <button id="finder-start" type="submit" class="btn-primary shrink-0"><span class="material-symbols-outlined text-[18px]">search</span><span>${esc(t('find.start'))}</span></button>
          </form>
          <p class="small-note mt-2">${esc(t('find.note'))}</p>
          <div id="finder-clips"></div>
        `, 'col-span-12')}
        <section class="panel col-span-12">
          <div class="panel-header flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 class="font-headline text-headline-sm text-light-on-surface dark:text-dark-on-surface">${esc(t('fetch.raw_clips'))}</h2>
              <p class="mt-1 font-body text-body-sm text-light-on-surface-muted dark:text-dark-on-surface-muted">${esc(t(count > files.length ? 'fetch.raw_sub_limited' : 'fetch.raw_sub', { count, shown: files.length }))}</p>
            </div>
            <div class="flex flex-wrap items-center gap-2">
              <button class="btn-primary" data-busy-disable data-action="process-waiting" ${pendingCount ? '' : 'disabled'}><span class="material-symbols-outlined text-[18px]">subtitles</span>${esc(pendingCount ? t('fetch.queue_process_waiting', { count: pendingCount }) : t('fetch.queue_caught_up'))}</button>
              ${(c.ready || 0) > 0 ? `<button class="btn-ghost" data-action="open-ready"><span class="material-symbols-outlined text-[16px]">folder_open</span>${esc(t('process.open_ready'))}</button>` : ''}
              <button class="btn-ghost" data-action="open-raw"><span class="material-symbols-outlined text-[16px]">folder_open</span>${esc(t('fetch.open_raw'))}</button>
            </div>
          </div>
          ${queueBusy ? `<div class="px-4 py-2 border-b border-light-outline dark:border-dark-outline flex items-center gap-3"><span class="material-symbols-outlined text-[16px] text-light-primary dark:text-dark-primary">sync</span><span class="small-note flex-1">${esc(jobLabel(state.job))}</span><button type="button" class="btn-ghost py-1 px-2 text-xs" data-action="queue-stop">${esc(t('common.stop'))}</button></div>` : ''}
          <div class="post-tabs" id="queue-tabs">
            ${[['waiting', pendingCount], ['cut', cutCount], ['done', doneCount], ['all', files.length]].map(([k, n]) => `<button type="button" class="post-tab ${activeTab === k ? 'active' : ''}" data-qtab="${k}">${esc(t(`fetch.queue_${k}`))} <span class="mono">${n}</span></button>`).join('')}
          </div>
          <div class="panel-body">
            <div class="table-wrap max-h-[380px] overflow-auto border border-light-outline dark:border-dark-outline rounded">
              <table class="w-full text-left text-body-sm">
                <thead class="sticky-th bg-light-surface-elevated dark:bg-dark-surface-elevated text-light-on-surface-muted dark:text-dark-on-surface-muted">
                  <tr>
                    <th class="px-3 py-2 font-semibold">${esc(t('fetch.file'))}</th>
                    <th class="px-3 py-2 font-semibold">${esc(t('fetch.size'))}</th>
                    <th class="px-3 py-2 font-semibold">${esc(t('fetch.modified'))}</th>
                    <th class="px-3 py-2 font-semibold">${esc(t('fetch.status'))}</th>
                    <th class="px-3 py-2 font-semibold text-right"></th>
                  </tr>
                </thead>
                <tbody class="bg-light-surface dark:bg-dark-surface">${rows}</tbody>
              </table>
            </div>
          </div>
        </section>
      </div>`;
    bindFetchActions();
  }

  function bindFetchActions() {
    const p = $('page-fetch');
    p.querySelector('[data-action="go-preview"]')?.addEventListener('click', () => goPage('edit'));
    p.querySelector('[data-action="fix-links"]')?.addEventListener('click', fixLinks);
    p.querySelector('[data-action="go-process"]')?.addEventListener('click', () => { state.queueTab = 'waiting'; loadFetch(); });
    p.querySelector('[data-action="process-waiting"]')?.addEventListener('click', () => runAction(() => apiCall('run_process', 'all')));
    p.querySelector('[data-action="queue-stop"]')?.addEventListener('click', () => apiCall('stop_job'));
    p.querySelector('[data-action="open-ready"]')?.addEventListener('click', () => openPath('ready'));
    p.querySelector('#queue-cut-mode')?.addEventListener('change', async (e) => {
      const r = await apiCall('set_cut_option', 'cut_mode', e.target.value);
      if (r?.ok === false) toast(r.error || t('common.failed'), 'error');
    });
    p.querySelector('#queue-subtitles-in')?.addEventListener('change', async (e) => {
      const r = await apiCall('set_cut_option', 'subtitles_in', e.target.value);
      if (r?.ok === false) toast(r.error || t('common.failed'), 'error');
    });
    p.querySelector('#queue-whisper-model')?.addEventListener('change', async (e) => {
      const r = await apiCall('set_cut_option', 'whisper_model', e.target.value);
      if (r?.ok === false) toast(r.error || t('common.failed'), 'error');
    });
    p.querySelector('#queue-sub-preset')?.addEventListener('change', async (e) => {
      const r = await apiCall('set_cut_option', 'subtitle_preset', e.target.value);
      if (r?.ok === false) toast(r.error || t('common.failed'), 'error');
    });
    p.querySelector('#queue-sub-words')?.addEventListener('change', async (e) => {
      const r = await apiCall('set_subtitle_custom_words', e.target.value);
      if (r?.ok === false) toast(r.error || t('common.failed'), 'error');
    });
    p.querySelector('#queue-sub-isolate')?.addEventListener('change', async (e) => {
      const r = await apiCall('set_cut_option', 'isolate_voice_subs', e.target.checked ? 'on' : 'off');
      if (r?.ok === false) toast(r.error || t('common.failed'), 'error');
    });
    p.querySelector('#add-auto-process')?.addEventListener('change', (e) => { state.linkAutoProcess = e.target.checked; });
    p.querySelectorAll('[data-qtab]').forEach((btn) => btn.addEventListener('click', () => {
      state.queueTab = btn.dataset.qtab;
      loadFetch();
    }));
    p.querySelectorAll('[data-qedit]').forEach((btn) => btn.addEventListener('click', () => {
      window.romanEdit.choose(`cut/${btn.dataset.qedit}`);
      goPage('edit');
    }));
    p.querySelectorAll('[data-qproc]').forEach((btn) => btn.addEventListener('click', async () => {
      const name = btn.dataset.qproc;
      const confirmed = state.reprocessConfirm === name;
      const r = await runAction(() => apiCall('run_process', name, confirmed));
      if (r?.replaces_edits) {
        state.reprocessConfirm = name;
        toast(t('process.replaces_edits'), 'warn');
      } else {
        state.reprocessConfirm = '';
      }
    }));
    p.querySelector('[data-action="add-videos"]').addEventListener('click', () => runAction(() => apiCall('add_videos', state.linkAutoProcess)));
    $('add-links').addEventListener('input', (e) => { state.links = e.target.value; });
    p.querySelector('[data-action="open-raw"]').addEventListener('click', () => openPath('raw'));
    p.querySelector('#link-mode')?.addEventListener('change', (e) => { state.linkMode = e.target.value; });
    p.querySelector('#link-clip-length')?.addEventListener('change', async (e) => {
      const r = await apiCall('set_cut_option', 'clip_length', e.target.value);
      if (r?.ok === false) toast(r.error || t('common.failed'), 'error');
    });
    p.querySelector('[data-action="fetch-links"]').addEventListener('click', async () => {
      if (!state.links.trim()) { toast(t('toast.paste_url'), 'warn'); $('add-links').focus(); return; }
      await runAction(() => apiCall('run_fetch_links', state.links, state.linkMode, state.linkAutoProcess));
    });
    $('finder').addEventListener('submit', findClips);
    $('finder-names').addEventListener('input', (e) => { state.finder.names = e.target.value; });
    if (state.finder.clips) {
      const saved = new Set((state.job?.results || []).filter((r) => ['added', 'duplicate'].includes(r.status)).map((r) => r.name));
      state.finder.clips.forEach((clip) => { if (saved.has(clip.url)) clip.saved = true; });
    }
    renderFinder();
    renderMoments();
  }
  async function loadProcess() {
    const d = await apiCall('get_process_data');
    state.process = d; state.job = d.job || state.job;
    const rows = (d.rows || []).map(r => `
      <tr class="border-b border-light-outline/60 dark:border-dark-outline/60">
        <td class="px-3 py-2">${badge(r.status)}</td>
        <td class="px-3 py-2">${videoCell(r)}</td>
        <td class="px-3 py-2">${esc(r.size)}</td>
        <td class="px-3 py-2 muted-cell">${esc(r.mtime)}</td>
      </tr>`).join('') || `<tr><td colspan="4" class="empty">${esc(t('fetch.empty'))}</td></tr>`;
    const options = [`<option value="all">${esc(t('process.all_option'))}</option>`]
      .concat((d.rows || []).map(r => `<option value="${esc(r.name)}">${esc(r.label)} – ${esc(t(`status.${r.status.toLowerCase()}`))}</option>`)).join('');
    const c = d.counts || {};
    $('page-process').innerHTML = `
      <div class="flex items-end justify-between gap-4 mb-6">
        <div>
          <p class="font-display text-display-md">${esc(t('process.heading'))}</p>
          <p class="mt-1 font-body text-body-md text-light-on-surface-muted dark:text-dark-on-surface-muted">${esc(t('process.subtitle'))}</p>
        </div>
        <div class="flex gap-2">
          <button class="btn-ghost" data-action="open-raw"><span class="material-symbols-outlined text-[16px]">folder_open</span>${esc(t('fetch.open_raw'))}</button>
          <button class="btn-ghost" data-action="open-ready"><span class="material-symbols-outlined text-[16px]">folder_open</span>${esc(t('process.open_ready'))}</button>
        </div>
      </div>

      <div class="grid grid-cols-12 gap-4">
        <div class="col-span-4">
          ${panel(t('process.status'), t('process.status_sub'), `
            <div class="space-y-2">
              <div class="flex items-center justify-between"><span class="small-note">${esc(t('dashboard.pending_raw'))}</span><span class="font-semibold text-light-on-surface dark:text-dark-on-surface">${esc(c.pending ?? 0)}</span></div>
              <div class="flex items-center justify-between"><span class="small-note">${esc(t('status.cut'))}</span><span class="font-semibold">${esc(c.to_finish ?? 0)}</span></div>
              <div class="flex items-center justify-between"><span class="small-note">${esc(t('dashboard.final'))}</span><span class="font-semibold text-light-secondary dark:text-dark-secondary">${esc(c.final ?? 0)}</span></div>
              <div class="flex items-center justify-between"><span class="small-note">${esc(t('dashboard.raw'))}</span><span class="font-semibold">${esc(c.raw ?? 0)}</span></div>
            </div>
          `)}
        </div>
        <div class="col-span-8">
          ${panel(t('process.actions'), t('process.actions_sub'), `
            <div class="flex flex-col gap-3">
              <div class="flex gap-2">
                <button class="btn-primary" data-busy-disable data-action="process-all"><span class="material-symbols-outlined text-[18px]">subtitles</span>${esc(t('process.all'))}</button>
                <button class="btn-ghost" data-action="refresh-process"><span class="material-symbols-outlined text-[16px]">refresh</span>${esc(t('common.refresh'))}</button>
              </div>
              <div>
                <label class="field-label" for="process-target">${esc(t('process.target'))}</label>
                <div class="flex gap-2">
                  <select id="process-target" class="select mono">${options}</select>
                  <button class="btn-ghost shrink-0" data-busy-disable data-action="process-selected"><span class="material-symbols-outlined text-[16px]">play_arrow</span>${esc(t('process.selected'))}</button>
                </div>
              </div>
              <div class="grid grid-cols-2 gap-3">
                <div>
                  <label class="field-label" for="process-cut-mode">${esc(t('process.cut_mode'))}</label>
                  <select id="process-cut-mode" class="select">
                    <option value="none" ${(d.cut_mode || 'none') === 'none' ? 'selected' : ''}>${esc(t('process.cut_none'))}</option>
                    <option value="silence" ${d.cut_mode === 'silence' ? 'selected' : ''}>${esc(t('process.cut_silence'))}</option>
                    <option value="interesting" ${d.cut_mode === 'interesting' ? 'selected' : ''}>${esc(t('process.cut_interesting'))}</option>
                  </select>
                </div>
                <div>
                  <label class="field-label" for="process-subtitles-in">${esc(t('process.subtitles_in'))}</label>
                  <select id="process-subtitles-in" class="select">
                    ${['english', 'spoken'].map((value) => `<option value="${value}" ${d.subtitles_in === value ? 'selected' : ''}>${esc(t(`process.subtitles_${value}`))}</option>`).join('')}
                  </select>
                </div>
              </div>
              <div id="interesting-method-row" class="${d.cut_mode === 'interesting' ? '' : 'hidden'}">
                <label class="field-label" for="process-interesting-method">${esc(t('process.interesting_method'))}</label>
                <select id="process-interesting-method" class="select">
                  <option value="analysis" ${(d.interesting_method || 'analysis') === 'analysis' ? 'selected' : ''}>${esc(t('process.method_analysis'))}</option>
                  <option value="audio" ${d.interesting_method === 'audio' ? 'selected' : ''}>${esc(t('process.method_audio'))}</option>
                </select>
              </div>
              <p class="small-note">${esc(t('process.cut_mode_sub'))}</p>
              <p id="process-warning" class="process-warning" role="alert" hidden></p>
            </div>
          `)}
        </div>
        <div class="col-span-12">
          ${panel(t('process.queue'), t('process.queue_sub'), `
            <div class="table-wrap max-h-[420px] overflow-auto border border-light-outline dark:border-dark-outline rounded">
              <table class="w-full text-left text-body-sm">
                <thead class="sticky-th bg-light-surface-elevated dark:bg-dark-surface-elevated text-light-on-surface-muted dark:text-dark-on-surface-muted">
                  <tr><th class="px-3 py-2">${esc(t('fetch.status'))}</th><th class="px-3 py-2">${esc(t('fetch.file'))}</th><th class="px-3 py-2">${esc(t('fetch.size'))}</th><th class="px-3 py-2">${esc(t('fetch.modified'))}</th></tr>
                </thead>
                <tbody class="bg-light-surface dark:bg-dark-surface">${rows}</tbody>
              </table>
            </div>
          `)}
        </div>
      </div>`;
    bindProcessActions();
  }

  function bindProcessActions() {
    const p = $('page-process');
    p.querySelector('[data-action="open-raw"]').addEventListener('click', () => openPath('raw'));
    p.querySelector('[data-action="open-ready"]').addEventListener('click', () => openPath('ready'));
    p.querySelector('[data-action="refresh-process"]').addEventListener('click', loadProcess);
    p.querySelector('[data-action="process-all"]').addEventListener('click', async () => { await runAction(() => apiCall('run_process', 'all')); });
    p.querySelector('[data-action="process-selected"]').addEventListener('click', async () => {
      const v = $('process-target').value;
      const warning = $('process-warning');
      const confirmed = !warning.hidden;
      const r = await runAction(() => apiCall('run_process', v || 'all', confirmed));
      warning.hidden = !r?.replaces_edits;
      warning.textContent = r?.replaces_edits ? t('process.replaces_edits') : '';
    });
    for (const id of ['process-target', 'process-cut-mode', 'process-subtitles-in', 'process-interesting-method']) {
      $(id).addEventListener('change', () => { $('process-warning').hidden = true; });
    }
    $('process-subtitles-in').addEventListener('change', async (e) => {
      try {
        const r = await apiCall('set_cut_option', 'subtitles_in', e.target.value);
        if (r?.ok === false) throw new Error(r.error || t('common.failed'));
      } catch (err) { toast(String(err.message || err), 'error'); }
    });
    p.querySelector('#process-cut-mode').addEventListener('change', async (e) => {
      const value = e.target.value;
      try {
        const r = await apiCall('set_cut_option', 'cut_mode', value);
        if (r?.ok === false) throw new Error(r.error || t('common.failed'));
        $('interesting-method-row').classList.toggle('hidden', value !== 'interesting');
      } catch (err) { toast(String(err.message || err), 'error'); }
    });
    p.querySelector('#process-interesting-method').addEventListener('change', async (e) => {
      try {
        const r = await apiCall('set_cut_option', 'interesting_method', e.target.value);
        if (r?.ok === false) throw new Error(r.error || t('common.failed'));
      } catch (err) { toast(String(err.message || err), 'error'); }
    });
  }
  async function loadPreview() {
    await window.romanPreview.show(state.language);
  }

  const isPosted = (clip) => clip.posts.length > 0;
  const postClip = () => state.post.clips.find((c) => c.clip_id === state.post.selected);
  const PLATFORM_SHORT = { YouTube: 'YT', TikTok: 'TT', Instagram: 'IG', Other: '+' };

  function releasePostVideo() {
    const v = $('post-video');
    if (!v) return;
    v.pause();
    v.removeAttribute('src');
    v.load();
  }

  function postTabClips(tab) {
    const clips = state.post.clips;
    if (tab === 'posted') return clips.filter(isPosted);
    if (tab === 'all') return clips;
    return clips.filter((c) => !isPosted(c));
  }

  function filteredPostClips() {
    const p = state.post;
    const word = p.search.trim().toLowerCase();
    return postTabClips(p.tab).filter((c) => {
      if (p.kind !== 'all' && c.kind !== p.kind) return false;
      if (p.missingPlatform && c.posts.some((x) => x.platform === p.missingPlatform)) return false;
      if (word) {
        const hay = `${c.title} ${c.streamer} ${c.clip_id} ${c.files.map((f) => f.name).join(' ')}`.toLowerCase();
        if (!hay.includes(word)) return false;
      }
      return true;
    });
  }

  function formatPostDuration(sec) {
    const s = Math.max(0, Math.round(Number(sec) || 0));
    return s > 0 ? clockTime(s) : '';
  }

  function orientationBadge(o) {
    if (o === 'vertical') return '9:16';
    if (o === 'horizontal') return '16:9';
    return '';
  }

  function platformPills(clip) {
    const posted = new Set(clip.posts.map((x) => x.platform));
    const core = ['YouTube', 'TikTok', 'Instagram'];
    const html = core.map((name) => `<span class="post-pill${posted.has(name) ? ' done' : ''}" title="${esc(name)}">${PLATFORM_SHORT[name]}</span>`);
    if (posted.has('Other')) html.push(`<span class="post-pill done" title="${esc(t('post.Other'))}">${PLATFORM_SHORT.Other}</span>`);
    return `<span class="post-pills">${html.join('')}</span>`;
  }

  async function loadPost() {
    const p = state.post;
    await savePostText();
    const d = await apiCall('get_post_data');
    state.job = d.job || state.job;
    const before = postClip()?.files[0]?.url;
    p.clips = d.clips;
    p.unorganized = d.unorganized_count || 0;
    p.uploadPlatforms = d.upload_platforms || ['YouTube', 'TikTok', 'Instagram'];
    p.deleteArmed = false;
    p.renaming = false;
    if (postClip()?.files[0]?.url !== before) p.file = '';
    p.platforms = d.platforms;
    p.limit = d.title_limit;
    p.dirty = null;
    $('page-post').innerHTML = `
      <div class="flex items-end justify-between gap-4 mb-6">
        <div>
          <p class="font-display text-display-md">${esc(t('post.title'))}</p>
          <p class="mt-1 font-body text-body-md text-light-on-surface-muted dark:text-dark-on-surface-muted">${esc(t('post.subtitle'))}</p>
        </div>
        <div class="flex gap-2">
          ${p.unorganized ? `<button class="btn-primary" data-busy-disable data-action="organize-finals"><span class="material-symbols-outlined text-[16px]">folder_managed</span>${esc(t('post.organize', { count: p.unorganized }))}</button>` : ''}
          <button class="btn-ghost" data-action="refresh-post"><span class="material-symbols-outlined text-[16px]">refresh</span>${esc(t('common.refresh'))}</button>
        </div>
      </div>
      <div class="grid grid-cols-12 gap-4 items-start">
        <section class="panel col-span-4">
          <div class="post-tabs" id="post-tabs"></div>
          <div class="post-filters">
            <input id="post-search" type="search" class="input" placeholder="${esc(t('post.search'))}" value="${esc(p.search)}">
            <div class="post-filter-row">
              <select id="post-kind" class="select">
                <option value="all" ${p.kind === 'all' ? 'selected' : ''}>${esc(t('post.kind_all'))}</option>
                <option value="clip" ${p.kind === 'clip' ? 'selected' : ''}>${esc(t('post.kind_clip'))}</option>
                <option value="montage" ${p.kind === 'montage' ? 'selected' : ''}>${esc(t('post.kind_montage'))}</option>
              </select>
              <select id="post-missing" class="select">
                <option value="" ${!p.missingPlatform ? 'selected' : ''}>${esc(t('post.filter_platform_any'))}</option>
                ${['YouTube', 'TikTok', 'Instagram'].map((name) => `<option value="${name}" ${p.missingPlatform === name ? 'selected' : ''}>${esc(t('post.filter_not_on', { platform: name }))}</option>`).join('')}
              </select>
            </div>
          </div>
          <div id="post-list" class="post-list"></div>
        </section>
        <section class="panel col-span-8" id="post-detail"></section>
      </div>`;
    $('page-post').querySelector('[data-action="refresh-post"]').addEventListener('click', () => { p.tried.clear(); loadPost(); });
    $('page-post').querySelector('[data-action="organize-finals"]')?.addEventListener('click', async () => {
      releasePostVideo();
      const r = await apiCall('organize_finals');
      if (!r?.ok) { toast(r?.error || t('common.failed'), 'error'); return; }
      toast(r.moved || r.archived ? t('post.organized', r) : t('post.organized_none'), 'success');
      await loadPost();
    });
    $('post-search').addEventListener('input', (e) => { p.search = e.target.value; renderPostList(); });
    $('post-kind').addEventListener('change', (e) => { p.kind = e.target.value; selectPost(p.selected); });
    $('post-missing').addEventListener('change', (e) => { p.missingPlatform = e.target.value; selectPost(p.selected); });
    selectPost(p.selected);
    fetchMissingDetails();
  }

  function renderPostList() {
    const p = state.post;
    const tabs = { to_post: postTabClips('to_post'), posted: postTabClips('posted'), all: postTabClips('all') };
    $('post-tabs').innerHTML = Object.entries(tabs).map(([key, items]) => `
      <button type="button" class="post-tab ${p.tab === key ? 'active' : ''}" data-tab="${key}" aria-pressed="${p.tab === key}">${esc(t(`post.${key}`))} <span class="mono">${items.length}</span></button>`).join('');
    $('post-tabs').querySelectorAll('[data-tab]').forEach((btn) => btn.addEventListener('click', () => { p.tab = btn.dataset.tab; selectPost(''); }));
    const visible = filteredPostClips();
    const hasFilter = !!(p.search.trim() || p.kind !== 'all' || p.missingPlatform);
    const emptyMsg = hasFilter && tabs[p.tab].length ? t('post.empty_filtered') : t(`post.empty_${p.tab}`);
    $('post-list').innerHTML = visible.map((c) => {
      const meta = [c.streamer, orientationBadge(c.orientation), formatPostDuration(c.duration), c.files[0]?.mtime].filter(Boolean).join(' · ');
      return `
      <button type="button" class="post-item ${c.clip_id === p.selected ? 'active' : ''}" data-clip="${esc(c.clip_id)}">
        <span class="post-item-head">
          <span class="post-item-title">${esc(c.title || (p.loading.has(c.clip_id) ? t('post.loading') : t('post.untitled')))}</span>
          <span class="post-kind-tag ${c.kind === 'montage' ? 'is-montage' : ''}">${esc(t(c.kind === 'montage' ? 'post.badge_montage' : 'post.badge_clip'))}</span>
        </span>
        <span class="post-item-note">${esc(meta)}</span>
        <span class="post-item-foot">
          ${platformPills(c)}
          <span class="post-item-note mono truncate">${esc(c.files[0]?.name || c.clip_id)}</span>
        </span>
      </button>`;
    }).join('') || `<p class="empty">${esc(emptyMsg)}</p>`;
    $('post-list').querySelectorAll('[data-clip]').forEach((btn) => btn.addEventListener('click', () => selectPost(btn.dataset.clip)));
  }

  async function selectPost(clipId) {
    const p = state.post;
    await savePostText();
    const visible = filteredPostClips();
    const clip = visible.find((c) => c.clip_id === clipId) || visible[0];
    if (clip?.clip_id !== p.selected) { p.file = ''; p.deleteArmed = false; p.renaming = false; }
    p.selected = clip?.clip_id || '';
    renderPostList();
    renderPostDetail();
  }

  function renderPostDetail() {
    const p = state.post;
    const c = postClip();
    const root = $('post-detail');
    root.classList.toggle('hidden', !c);
    root.innerHTML = '';
    if (!c) return;
    const file = c.files.find((f) => f.rel === p.file || f.name === p.file) || c.files[0];
    p.file = file.rel;
    const badges = [
      t(c.kind === 'montage' ? 'post.badge_montage' : 'post.badge_clip'),
      orientationBadge(c.orientation),
      formatPostDuration(c.duration),
      file.size,
      file.folder ? `${file.folder}/` : t('post.folder_root'),
    ].filter(Boolean);
    const stemNow = file.name.replace(/\.mp4$/i, '');
    root.innerHTML = `
      <div class="panel-body post-detail">
        <div class="post-video">
          <video id="post-video" controls preload="metadata" src="${esc(file.url)}"></video>
          <div class="post-meta-badges">${badges.map((b) => `<span class="post-badge">${esc(b)}</span>`).join('')}</div>
          ${c.files.length > 1 ? `<label class="field-label mt-3" for="post-file">${esc(t('post.version'))}</label>
          <select id="post-file" class="select mono">${c.files.map((f) => `<option value="${esc(f.rel)}" ${f === file ? 'selected' : ''}>${esc([f.mtime, f.name].join(' · '))}</option>`).join('')}</select>` : ''}
          ${p.renaming ? `
            <div class="post-rename-row mt-3">
              <input id="post-rename-input" type="text" class="input mono" value="${esc(stemNow)}">
              <div class="flex gap-2">
                <button type="button" class="btn-primary flex-1 justify-center" data-action="rename-save">${esc(t('post.rename_save'))}</button>
                <button type="button" class="btn-ghost" data-action="rename-cancel">${esc(t('post.rename_cancel'))}</button>
              </div>
            </div>` : ''}
          <div class="post-actions-grid mt-3">
            <button type="button" class="btn-ghost justify-center" data-action="show"><span class="material-symbols-outlined text-[16px]">folder_open</span>${esc(t('post.show'))}</button>
            <button type="button" class="btn-ghost justify-center" data-action="cover" ${p.savingCover ? 'disabled' : ''}><span class="material-symbols-outlined text-[16px]">photo_camera</span>${esc(t(p.savingCover ? 'post.saving_cover' : 'post.save_cover'))}</button>
            ${file.cover ? `<button type="button" class="btn-ghost justify-center" data-action="show-cover"><span class="material-symbols-outlined text-[16px]">image</span>${esc(t('post.show_cover'))}</button>` : ''}
            ${c.can_edit ? `<button type="button" class="btn-ghost justify-center" data-action="edit"><span class="material-symbols-outlined text-[16px]">edit</span>${esc(t(c.kind === 'montage' ? 'post.edit_montage' : 'post.edit_clip'))}</button>` : ''}
            <button type="button" class="btn-ghost justify-center" data-action="rename"><span class="material-symbols-outlined text-[16px]">drive_file_rename_outline</span>${esc(t('post.rename'))}</button>
            <button type="button" class="btn-ghost justify-center post-delete-btn" data-action="delete-final"><span class="material-symbols-outlined text-[16px]">delete</span>${esc(t(p.deleteArmed ? 'post.delete_sure' : 'post.delete'))}</button>
          </div>
        </div>
        <div class="post-form">
          <div>
            <div class="post-label"><label class="field-label" for="post-title">${esc(t('post.video_title'))}</label><span id="post-count" class="small-note"></span></div>
            <div class="post-copy"><input id="post-title" type="text" class="input" value="${esc(c.title)}" placeholder="${esc(t('post.title_placeholder'))}">
            <button type="button" class="btn-ghost" data-copy="post-title"><span class="material-symbols-outlined text-[16px]">content_copy</span>${esc(t('post.copy'))}</button></div>
          </div>
          <div>
            <div class="post-label"><label class="field-label" for="post-description">${esc(t('post.description'))}</label><span id="post-note" class="small-note" role="status"></span></div>
            <div class="post-copy"><textarea id="post-description" class="textarea" rows="6">${esc(c.description)}</textarea>
            <div class="flex flex-col gap-2 shrink-0">
              <button type="button" class="btn-ghost" data-copy="post-description"><span class="material-symbols-outlined text-[16px]">content_copy</span>${esc(t('post.copy'))}</button>
              <button type="button" class="btn-ghost" data-action="copy-social"><span class="material-symbols-outlined text-[16px]">share</span>${esc(t('post.copy_social'))}</button>
            </div></div>
          </div>
          <div class="post-upload-links">
            <span class="field-label mb-0">${esc(t('post.upload_open'))}</span>
            <div class="flex flex-wrap gap-2">
              ${p.uploadPlatforms.map((name) => `<button type="button" class="btn-ghost" data-upload="${esc(name)}"><span class="material-symbols-outlined text-[16px]">open_in_new</span>${esc(name === 'YouTube' ? 'YouTube Studio' : name)}</button>`).join('')}
            </div>
          </div>
          <div class="post-mark">
            <div><label class="field-label" for="post-platform">${esc(t('post.platform'))}</label>
            <select id="post-platform" class="select">${p.platforms.map((name) => `<option value="${esc(name)}" ${name === p.platform ? 'selected' : ''}>${esc(platformName(name))}</option>`).join('')}</select></div>
            <div class="grow"><label class="field-label" for="post-link">${esc(t('post.link'))}</label>
            <input id="post-link" type="text" class="input" placeholder="https://"></div>
            <button type="button" class="btn-primary" data-action="mark"><span class="material-symbols-outlined text-[18px]">check</span>${esc(t('post.mark'))}</button>
          </div>
          ${c.posts.length ? `<div><p class="field-label">${esc(t('post.history'))}</p>${c.posts.map((x, i) => `
            <div class="post-history"><span class="font-semibold">${esc(platformName(x.platform))}</span><span class="small-note">${esc(fmtAgo(x.at))}</span><span class="post-link small-note">${esc(x.url)}</span>
            ${x.automatic ? '' : `<button type="button" class="btn-ghost" data-remove="${i}">${esc(t('post.remove'))}</button>`}</div>`).join('')}</div>` : ''}
        </div>
      </div>`;
    if (c.error) toast(c.error, 'error');
    updatePostCount();
    bindPostDetail(c, file);
  }

  const platformName = (name) => (name === 'Other' ? t('post.Other') : name);

  function updatePostCount() {
    const length = [...$('post-title').value.trim()].length;
    const long = length > state.post.limit;
    $('post-count').textContent = long ? `${length} · ${t('post.title_long', { limit: state.post.limit })}` : `${length} / ${state.post.limit}`;
    $('post-count').classList.toggle('post-warn', long);
  }

  function buildSocialCaption(title, description) {
    const cleanTitle = title.replace(/\s+/g, ' ').trim();
    const tags = [...new Set(description.split(/\s+/).filter((w) => w.startsWith('#') && w.length > 1).map((w) => w.replace(/[.,;:!?)]+$/, '')))];
    if (cleanTitle && tags.length) return `${cleanTitle}\n\n${tags.join(' ')}`;
    return cleanTitle || tags.join(' ');
  }

  function bindPostDetail(c, file) {
    const root = $('post-detail');
    const p = state.post;
    for (const id of ['post-title', 'post-description']) {
      $(id).addEventListener('input', () => {
        p.dirty = { clip: c.clip_id, title: $('post-title').value, description: $('post-description').value };
        $('post-note').textContent = t('post.saving');
        updatePostCount();
        clearTimeout(p.saveTimer);
        p.saveTimer = setTimeout(savePostText, 600);
      });
      $(id).addEventListener('change', async () => {
        await savePostText();
        const saved = p.clips.find((x) => x.clip_id === c.clip_id);
        if ($(id)?.value.trim() === '' && p.selected === c.clip_id && saved) {
          $(id).value = id === 'post-title' ? saved.title : saved.description;
          updatePostCount();
        }
      });
    }
    root.querySelectorAll('[data-copy]').forEach((btn) => btn.addEventListener('click', async () => {
      const r = await apiCall('copy_text', $(btn.dataset.copy).value.trim());
      toast(r?.ok ? t('post.copied') : r?.error || '', r?.ok ? 'success' : 'error');
    }));
    root.querySelector('[data-action="copy-social"]').addEventListener('click', async () => {
      const text = buildSocialCaption($('post-title').value, $('post-description').value);
      const r = await apiCall('copy_text', text);
      toast(r?.ok ? t('post.copied') : r?.error || '', r?.ok ? 'success' : 'error');
    });
    root.querySelectorAll('[data-upload]').forEach((btn) => btn.addEventListener('click', async () => {
      const r = await apiCall('open_upload_site', btn.dataset.upload);
      if (!r?.ok) toast(r?.error || '', 'error');
    }));
    $('post-file')?.addEventListener('change', async (e) => { p.file = e.target.value; p.deleteArmed = false; p.renaming = false; await savePostText(); renderPostDetail(); });
    $('post-platform').addEventListener('change', (e) => { p.platform = e.target.value; });
    root.querySelector('[data-action="show"]').addEventListener('click', async () => {
      const r = await apiCall('show_final', file.rel);
      if (!r?.ok) toast(r?.error || '', 'error');
    });
    root.querySelector('[data-action="show-cover"]')?.addEventListener('click', async () => {
      const r = await apiCall('show_final', file.cover);
      if (!r?.ok) toast(r?.error || '', 'error');
    });
    root.querySelector('[data-action="cover"]').addEventListener('click', async () => {
      const at = $('post-video')?.currentTime || 0;
      p.savingCover = true;
      renderPostDetail();
      const r = await apiCall('save_cover', file.rel, at);
      p.savingCover = false;
      if (!r?.ok) { toast(r?.error || t('common.failed'), 'error'); renderPostDetail(); return; }
      file.cover = r.cover;
      toast(t('post.cover_saved', { name: r.name }), 'success');
      renderPostDetail();
    });
    root.querySelector('[data-action="edit"]')?.addEventListener('click', async () => {
      await savePostText();
      releasePostVideo();
      if (c.kind === 'montage') { window.romanEdit.choose(c.clip_id); goPage('edit'); }
      else { window.romanEdit.choose(`cut/${c.clip_id}.mp4`); goPage('edit'); }
    });
    root.querySelector('[data-action="rename"]').addEventListener('click', () => {
      p.renaming = !p.renaming;
      p.deleteArmed = false;
      renderPostDetail();
      $('post-rename-input')?.focus();
    });
    root.querySelector('[data-action="rename-cancel"]')?.addEventListener('click', () => { p.renaming = false; renderPostDetail(); });
    root.querySelector('[data-action="rename-save"]')?.addEventListener('click', async () => {
      const nextName = $('post-rename-input')?.value || '';
      await savePostText();
      releasePostVideo();
      const clip = await postCall('rename_final', c.clip_id, file.rel, nextName);
      if (!clip) { renderPostDetail(); return; }
      p.renaming = false;
      p.file = clip.files[0]?.rel || '';
      toast(t('post.renamed'), 'success');
      renderPostList();
      renderPostDetail();
    });
    root.querySelector('[data-action="delete-final"]').addEventListener('click', async () => {
      if (!p.deleteArmed) { p.deleteArmed = true; renderPostDetail(); return; }
      p.deleteArmed = false;
      await savePostText();
      releasePostVideo();
      const r = await apiCall('delete_final', c.clip_id, file.rel);
      if (!r?.ok) { toast(r?.error || t('common.failed'), 'error'); renderPostDetail(); return; }
      toast(t('post.deleted'), 'success');
      await loadPost();
    });
    root.querySelector('[data-action="mark"]').addEventListener('click', async (e) => {
      e.currentTarget.disabled = true;
      await savePostText();
      const platform = $('post-platform').value;
      const link = $('post-link').value;
      releasePostVideo();
      const clip = await postCall('mark_posted', c.clip_id, platform, link, file.name);
      if (!clip) { renderPostDetail(); return; }
      p.file = clip.files[0]?.rel || '';
      toast(t('post.marked', { platform: platformName(platform) }), 'success');
      selectPost(p.selected);
    });
    root.querySelectorAll('[data-remove]').forEach((btn) => btn.addEventListener('click', async () => {
      const post = c.posts[Number(btn.dataset.remove)];
      releasePostVideo();
      const clip = await postCall('remove_post', c.clip_id, post.at, post.platform);
      if (clip) { p.file = clip.files[0]?.rel || ''; selectPost(p.selected); }
      else renderPostDetail();
    }));
  }

  async function postCall(name, ...args) {
    try {
      const r = await apiCall(name, ...args);
      if (!r?.ok) throw new Error(r?.error || '');
      state.post.clips = state.post.clips.map((c) => (c.clip_id === r.clip.clip_id ? r.clip : c));
      return r.clip;
    } catch (e) {
      toast(String(e.message || e), 'error');
      return null;
    }
  }

  function savePostText() {
    const p = state.post;
    clearTimeout(p.saveTimer);
    if (!p.dirty) return p.saving;
    const { clip, title, description } = p.dirty;
    p.dirty = null;
    p.saving = p.saving.then(async () => {
      const saved = await postCall('save_post_text', clip, title, description);
      if (p.selected === clip && $('post-note')) $('post-note').textContent = p.dirty ? t('post.saving') : t(saved ? 'post.saved' : 'post.not_saved');
      if (saved && $('post-list')) renderPostList();
      return !!saved;
    });
    return p.saving;
  }

  async function fetchMissingDetails() {
    const p = state.post;
    const waiting = p.clips.filter((c) => c.missing_details && !p.tried.has(c.clip_id)).map((c) => c.clip_id);
    waiting.forEach((id) => { p.tried.add(id); p.loading.add(id); });
    if (!waiting.length) return;
    renderPostList();
    let failed = 0;
    const worker = async () => {
      while (waiting.length) {
        const id = waiting.shift();
        let clip = null;
        try {
          const r = await apiCall('fetch_post_details', id);
          if (r?.ok) clip = r.clip;
        } catch (e) { console.error(e); }
        p.loading.delete(id);
        if (!clip) failed++;
        else p.clips = p.clips.map((c) => (c.clip_id === id ? clip : c));
        if (state.page !== 'post' || !$('post-list')) continue;
        renderPostList();
        if (clip && p.selected === id && !p.dirty) {
          $('post-title').value = clip.title;
          $('post-description').value = clip.description;
          updatePostCount();
        } else if (!clip && p.selected === id) $('post-note').textContent = t('post.details_failed');
      }
    };
    await Promise.all([worker(), worker(), worker()]);
    if (failed) toast(t('post.details_failed'), 'warn');
  }

  async function loadLogs() {
    const d = await apiCall('get_logs');
    state.logs = d; state.job = d.job || state.job;
    state._logTab = state._logTab || 'pipeline';
    state._logSearch = state._logSearch || '';
    const h = d.health || {};
    const statusPill = (label, ok, text) => `<div class="panel panel-body py-3 px-4"><p class="small-note">${esc(label)}</p><p class="font-semibold ${ok ? 'text-light-success dark:text-dark-success' : 'text-light-error dark:text-dark-error'}">${esc(text)}</p></div>`;
    $('page-logs').innerHTML = `
      <div class="flex items-end justify-between gap-4 mb-6">
        <div>
          <p class="font-display text-display-md">${esc(t('logs.heading'))}</p>
          <p class="mt-1 font-body text-body-md text-light-on-surface-muted dark:text-dark-on-surface-muted">${esc(t('logs.subtitle'))}</p>
        </div>
        <div class="flex gap-2">
          <button class="btn-ghost" data-action="refresh-logs"><span class="material-symbols-outlined text-[16px]">refresh</span>${esc(t('common.refresh'))}</button>
          <button class="btn-ghost" data-action="open-log"><span class="material-symbols-outlined text-[16px]">description</span>${esc(t('common.open'))} log</button>
          <button class="btn-ghost" data-action="open-logs-folder"><span class="material-symbols-outlined text-[16px]">folder_open</span>Logs</button>
        </div>
      </div>
      <div class="grid grid-cols-4 gap-3 mb-4">
        ${statusPill(t('logs.health_ffmpeg'), h.ffmpeg && h.ffprobe, h.ffmpeg && h.ffprobe ? t('logs.ready') : t('logs.missing'))}
        ${statusPill(t('logs.health_ytdlp'), !!h.yt_dlp, h.yt_dlp ? `v${h.yt_dlp}` : t('logs.missing'))}
        ${statusPill(t('logs.health_whisper'), !!h.whisper, h.whisper ? t('logs.ready') : t('logs.missing'))}
        ${statusPill(t('logs.health_disk'), (h.free_gb || 0) >= 2, `${h.free_gb ?? 0} GB`)}
      </div>
      <div class="panel">
        <div class="post-tabs">
          <button type="button" class="post-tab ${state._logTab === 'pipeline' ? 'active' : ''}" data-log-tab="pipeline">${esc(t('logs.pipeline'))}</button>
          <button type="button" class="post-tab ${state._logTab === 'app' ? 'active' : ''}" data-log-tab="app">${esc(t('logs.app'))}</button>
        </div>
        <div class="panel-body">
          <div class="flex flex-wrap items-center gap-2 mb-3">
            <input id="log-search" type="search" class="input w-56 py-1.5" placeholder="${esc(t('logs.search'))}" value="${esc(state._logSearch)}">
            <button class="btn-ghost" data-log-filter="all">${esc(t('logs.filter_all'))}</button>
            <button class="btn-ghost" data-log-filter="error">${esc(t('logs.filter_error'))}</button>
            <button class="btn-ghost" data-log-filter="warn">${esc(t('logs.filter_warn'))}</button>
            <button class="btn-ghost" data-log-filter="info">${esc(t('logs.filter_info'))}</button>
            <span id="log-count" class="small-note ml-auto"></span>
            <button class="btn-ghost" data-action="copy-log">${esc(t('logs.copy'))}</button>
            <button class="btn-ghost" data-action="clear-log">${esc(t('logs.clear'))}</button>
          </div>
          <div id="log-view" class="scroll-log max-h-[520px] overflow-auto rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background p-3"></div>
        </div>
      </div>`;
    state._logLines = (state._logTab === 'app' ? d.app_log : d.pipeline_log || '').split(/\r?\n/);
    state._logFilter = state._logFilter || 'all';
    renderLogView();
    bindLogsActions();
  }

  function renderLogView() {
    const filter = state._logFilter || 'all';
    const q = (state._logSearch || '').trim().toLowerCase();
    const lines = (state._logLines || []).filter((ln) => {
      const l = ln.toLowerCase();
      if (q && !l.includes(q)) return false;
      if (filter === 'error') return l.includes('error') || l.includes('failed') || l.includes('traceback');
      if (filter === 'warn') return l.includes('warn');
      if (filter === 'info') return l.includes('[info]') || l.includes('info');
      return true;
    });
    const el = $('log-view');
    if (!el) return;
    el.innerHTML = lines.map((ln) => {
      const l = ln.toLowerCase();
      let cls = 'text-light-on-surface dark:text-dark-on-surface';
      if (l.includes('error') || l.includes('failed') || l.includes('traceback')) cls = 'text-light-error dark:text-dark-error';
      else if (l.includes('warn')) cls = 'text-light-warning dark:text-dark-warning';
      else if (l.includes('[ok]') || l.includes('done') || l.includes('saved')) cls = 'text-light-success dark:text-dark-success';
      return `<div class="${cls}">${esc(ln)}</div>`;
    }).join('') || `<div class="small-note">${esc(t('logs.empty'))}</div>`;
    const count = $('log-count');
    if (count) count.textContent = `${lines.length} line(s)`;
    el.scrollTop = el.scrollHeight;
  }

  function bindLogsActions() {
    const p = $('page-logs');
    p.querySelector('[data-action="refresh-logs"]').addEventListener('click', loadLogs);
    p.querySelector('[data-action="open-log"]').addEventListener('click', () => openPath('pipeline_log'));
    p.querySelector('[data-action="open-logs-folder"]').addEventListener('click', () => openPath('logs'));
    p.querySelector('[data-action="copy-log"]').addEventListener('click', async () => {
      const r = await apiCall('copy_text', (state._logLines || []).join('\n'));
      toast(r?.ok ? t('post.copied') : r?.error || '', r?.ok ? 'success' : 'error');
    });
    p.querySelector('[data-action="clear-log"]').addEventListener('click', async () => {
      const r = await apiCall('clear_log', state._logTab || 'pipeline');
      if (r?.ok) { toast(t('logs.cleared'), 'success'); loadLogs(); }
      else toast(r?.error || t('common.failed'), 'error');
    });
    p.querySelectorAll('[data-log-tab]').forEach((btn) => btn.addEventListener('click', () => {
      state._logTab = btn.dataset.logTab;
      loadLogs();
    }));
    $('log-search').addEventListener('input', (e) => { state._logSearch = e.target.value; renderLogView(); });
    p.querySelectorAll('[data-log-filter]').forEach((btn) => btn.addEventListener('click', () => {
      state._logFilter = btn.dataset.logFilter;
      renderLogView();
    }));
  }

  async function loadSettings() {
    const d = await apiCall('get_settings');
    state.settings = d; state.job = d.job || state.job;
    const rows = Object.entries(d.paths || {}).map(([k,v]) => {
      const keyMap = { 'videos/raw': 'videos_dir', 'videos/final': 'final_dir' };
      const cfgKey = keyMap[k];
      const btns = cfgKey ? `<td class="px-3 py-2 text-right whitespace-nowrap"><button type="button" class="btn-ghost py-1 px-2 text-xs mr-1" data-path-change="${cfgKey}">${esc(t('settings.change_path'))}</button><button type="button" class="btn-ghost py-1 px-2 text-xs" data-path-reset="${cfgKey}">${esc(t('settings.reset_path'))}</button></td>` : '<td class="px-3 py-2"></td>';
      return `
      <tr class="border-b border-light-outline/60 dark:border-dark-outline/60">
        <td class="px-3 py-2 font-semibold text-light-on-surface dark:text-dark-on-surface">${esc(k)}</td>
        <td class="px-3 py-2 mono text-[12px] text-light-on-surface-muted dark:text-dark-on-surface-muted break-all">${esc(v)}</td>
        ${btns}
      </tr>`;
    }).join('');
    const cfgPreview = d.config_preview ? `<pre class="scroll-log max-h-[260px] overflow-auto rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background p-3">${esc(JSON.stringify(d.config_preview, null, 2))}</pre>`
      : `<div class="small-note">${esc(t('settings.no_config'))}</div>`;

    $('page-settings').innerHTML = `
      <div class="flex items-end justify-between gap-4 mb-6">
        <div>
          <p class="font-display text-display-md">${esc(t('settings.heading'))}</p>
          <p class="mt-1 font-body text-body-md text-light-on-surface-muted dark:text-dark-on-surface-muted">${esc(t('settings.subtitle'))}</p>
        </div>
        <button class="btn-ghost" data-action="refresh-settings"><span class="material-symbols-outlined text-[16px]">refresh</span>${esc(t('common.refresh'))}</button>
      </div>

      <div class="grid grid-cols-12 gap-4">
        <div class="col-span-7 flex flex-col gap-4">
          ${panel(t('settings.preferences'), t('settings.language_sub'), `
            <label class="field-label" for="settings-language">${esc(t('settings.language'))}</label>
            <select id="settings-language" class="select">
              <option value="en" ${state.language === 'en' ? 'selected' : ''}>English</option>
              <option value="id" ${state.language === 'id' ? 'selected' : ''}>Bahasa Indonesia</option>
            </select>
            <label class="field-label mt-4" for="settings-whisper-model">${esc(t('process.whisper_model'))}</label>
            <select id="settings-whisper-model" class="select">
              ${['small', 'medium', 'large-v3-turbo'].map((v) => `<option value="${v}" ${(d.whisper_model || 'small') === v ? 'selected' : ''}>${esc(t(`process.model_${v}`))}</option>`).join('')}
            </select>
            <p class="small-note mt-1">${esc(t('settings.whisper_sub'))}</p>
            <div class="mt-3">
              <span class="small-note">${esc(t('settings.whisper_installed'))}</span>
              ${(d.whisper_models || []).length ? `<div class="mt-1 flex flex-col gap-1">${(d.whisper_models || []).map((m) => {
                const active = m.name.toLowerCase().includes((d.whisper_model || 'small').toLowerCase());
                return `<div class="flex items-center justify-between gap-2 text-body-sm py-1 border-b border-light-outline dark:border-dark-outline">
                  <div class="min-w-0 truncate"><span class="mono">${esc(m.name)}</span> <span class="small-note">(${m.size_mb} MB)</span>${active ? ` <span class="status-chip chip-done ml-1">${esc(t('settings.whisper_active'))}</span>` : ''}</div>
                  <button type="button" class="btn-ghost py-1 px-2 text-xs shrink-0" data-whisper-del="${esc(m.id)}" data-whisper-name="${esc(m.name)}" data-busy-disable>${esc(t('settings.whisper_delete'))}</button>
                </div>`;
              }).join('')}</div>` : `<p class="small-note mt-1">${esc(t('settings.whisper_none'))}</p>`}
            </div>
            <div class="mt-4 pt-4 border-t border-light-outline dark:border-dark-outline">
              <label class="check-row"><input type="checkbox" id="settings-gpu" ${d.gpu_encoder ? '' : 'disabled'} ${d.gpu_encoder && d.ffmpeg_encoder !== 'libx264' ? 'checked' : ''}><span>${esc(t('settings.gpu_title'))}</span></label>
              <p class="small-note mt-1">${esc(d.gpu_encoder ? t('settings.gpu_on', { encoder: d.gpu_encoder }) : t('settings.gpu_none'))}</p>
            </div>
            <div class="mt-3">
              <label class="check-row"><input type="checkbox" id="settings-proxies" ${d.preview_proxies ? 'checked' : ''}><span>${esc(t('settings.proxy_title'))}</span></label>
              <p class="small-note mt-1">${esc(t('settings.proxy_sub'))}</p>
            </div>
            <div class="settings-action mt-4">
              <div class="min-w-0">
                <p class="font-semibold">${esc(t('tutorial.btn'))}</p>
                <p class="small-note">${esc(t('tutorial.replay_sub'))}</p>
              </div>
              <button type="button" class="btn-ghost shrink-0" data-action="open-tutorial">${esc(t('tutorial.replay'))}</button>
            </div>
          `)}
          ${panel(t('update.title'), esc(t('update.title_sub')), `
            <div class="settings-action">
              <div class="min-w-0">
                <p class="font-semibold">${esc(t('update.roman', { version: d.version }))}</p>
                <p class="small-note">${esc(t('update.roman_note'))}</p>
              </div>
              <button class="btn-ghost shrink-0" data-action="check-update">${esc(t('update.check'))}</button>
            </div>
            <div class="settings-action">
              <div class="min-w-0">
                <p class="font-semibold">${esc(t('update.links'))}</p>
                <p class="small-note">${esc(t('update.links_note', { version: d.downloader_version || t('update.links_missing') }))}</p>
              </div>
              <button class="btn-ghost shrink-0" data-action="fix-links" data-busy-disable>${esc(t('update.links_fix'))}</button>
            </div>
          `)}
          ${panel(t('storage.title'), t('storage.sub'), '<div id="storage-box"></div>')}
          ${panel(t('settings.paths'), null, `
            <div class="table-wrap overflow-auto border border-light-outline dark:border-dark-outline rounded">
              <table class="w-full text-left text-body-sm">
                <thead class="sticky-th bg-light-surface-elevated dark:bg-dark-surface-elevated text-light-on-surface-muted dark:text-dark-on-surface-muted">
                  <tr><th class="px-3 py-2">Name</th><th class="px-3 py-2">Path</th></tr>
                </thead>
                <tbody class="bg-light-surface dark:bg-dark-surface">${rows}</tbody>
              </table>
            </div>
          `)}
        </div>
        <div class="col-span-5 flex flex-col gap-4">
          ${panel(t('settings.env'), null, `
            <div class="space-y-2 text-body-sm">
              <div class="flex justify-between gap-4"><span class="small-note">Python venv</span><span class="font-semibold ${d.python_exists ? 'text-light-success dark:text-dark-success' : 'text-light-error dark:text-dark-error'}">${d.python_exists ? 'Found' : 'Missing'}</span></div>
              <div class="mono text-[11px] break-all muted-cell">${esc(d.python_path || '')}</div>
              <div class="flex justify-between gap-4"><span class="small-note">config/config.json</span><span class="font-semibold">${d.config_exists ? 'Present' : 'Missing'}</span></div>
              <div class="flex justify-between gap-4"><span class="small-note">config/manual_urls.txt</span><span class="font-semibold">${d.manual_urls_exists ? 'Present' : 'Missing'}</span></div>
              ${d.config_error ? `<div class="text-light-error dark:text-dark-error">config error: ${esc(d.config_error)}</div>` : ''}
              ${d.state_error ? `<div class="text-light-error dark:text-dark-error">state error: ${esc(d.state_error)}</div>` : ''}
            </div>
            <div class="mt-4 flex flex-col gap-2">
              <button class="btn-ghost" data-action="open-config"><span class="material-symbols-outlined text-[16px]">folder_open</span>${esc(t('common.open'))} config</button>
              <button class="btn-ghost" data-action="open-base"><span class="material-symbols-outlined text-[16px]">folder_open</span>${esc(t('common.open'))} project</button>
              <button class="btn-ghost" data-action="open-app-log"><span class="material-symbols-outlined text-[16px]">description</span>${esc(t('common.open'))} app log</button>
            </div>
          `)}
          ${panel(t('settings.config_preview'), null, cfgPreview)}
        </div>
      </div>`;
    bindSettingsActions();
    loadStorage().catch((e) => toast(String(e.message || e), 'error'));
  }

  function bindSettingsActions() {
    const p = $('page-settings');
    p.querySelector('#settings-language').addEventListener('change', async (e) => {
      await setLanguage(e.target.value);
      await loadSettings();
    });
    p.querySelector('#settings-whisper-model').addEventListener('change', async (e) => {
      const r = await apiCall('set_cut_option', 'whisper_model', e.target.value);
      if (r?.ok === false) toast(r.error || t('common.failed'), 'error');
      else loadSettings();
    });
    p.querySelectorAll('[data-whisper-del]').forEach((btn) => btn.addEventListener('click', async () => {
      const name = btn.dataset.whisperName || btn.dataset.whisperDel;
      const r = await apiCall('delete_whisper_model', btn.dataset.whisperDel);
      if (r?.ok) { toast(t('settings.whisper_deleted', { name }), 'info'); loadSettings(); }
      else toast(r?.error || t('common.failed'), 'error');
    }));
    p.querySelector('#settings-gpu')?.addEventListener('change', async (e) => {
      const r = await apiCall('set_gpu_acceleration', e.target.checked);
      if (r?.ok) toast(t('settings.gpu_saved', { encoder: r.ffmpeg_encoder }), 'success');
    });
    p.querySelector('#settings-proxies')?.addEventListener('change', async (e) => {
      const r = await apiCall('set_preview_proxies', e.target.checked);
      if (r?.ok) toast(t('settings.proxy_saved'), 'success');
    });
    p.querySelector('[data-action="open-tutorial"]').addEventListener('click', () => openTutorial(0));
    p.querySelector('[data-action="refresh-settings"]').addEventListener('click', loadSettings);
    p.querySelector('[data-action="fix-links"]').addEventListener('click', fixLinks);
    p.querySelector('[data-action="check-update"]').addEventListener('click', (e) => checkUpdate(e.currentTarget));
    p.querySelector('[data-action="open-config"]').addEventListener('click', () => openPath('config'));
    p.querySelector('[data-action="open-base"]').addEventListener('click', () => openPath('base'));
    p.querySelector('[data-action="open-app-log"]').addEventListener('click', () => openPath('app_log'));
    p.querySelectorAll('[data-path-change]').forEach((btn) => btn.addEventListener('click', async () => {
      const r = await apiCall('choose_folder', btn.dataset.pathChange);
      if (r?.cancelled) return;
      if (r?.ok) { toast(t('settings.path_updated'), 'success'); loadSettings(); }
      else toast(r?.error || t('common.failed'), 'error');
    }));
    p.querySelectorAll('[data-path-reset]').forEach((btn) => btn.addEventListener('click', async () => {
      const r = await apiCall('reset_folder', btn.dataset.pathReset);
      if (r?.ok) { toast(t('settings.path_updated'), 'success'); loadSettings(); }
      else toast(r?.error || t('common.failed'), 'error');
    }));
  }
  function fixLinks() {
    return runAction(() => apiCall('update_downloader'));
  }

  function finishFixLinks(job) {
    const result = (job.results || [])[0] || { status: 'failed' };
    toast(t(`update.links_${result.status}`, { version: result.detail }), ['updated', 'current'].includes(result.status) ? 'success' : 'error');
  }

  function renderUpdateBar() {
    const bar = $('update-bar');
    const update = state.update;
    bar.hidden = !update?.newer;
    if (bar.hidden) return;
    bar.innerHTML = `
      <span class="material-symbols-outlined" aria-hidden="true">system_update_alt</span>
      <div class="min-w-0 flex-1">
        <p class="font-semibold">${esc(t('update.available', update))}</p>
        <p class="small-note">${esc(t(update.can_install ? 'update.note_install' : 'update.note_page'))}</p>
      </div>
      <button type="button" class="btn-ghost shrink-0" data-update="later">${esc(t('update.later'))}</button>
      <button type="button" class="btn-primary shrink-0" data-update="go" ${update.can_install ? 'data-busy-disable' : ''}>${esc(t(update.can_install ? 'update.install' : 'update.page'))}</button>`;
    bar.querySelector('[data-update="later"]').addEventListener('click', () => { state.update = null; renderUpdateBar(); });
    bar.querySelector('[data-update="go"]').addEventListener('click', () => (update.can_install ? runAction(() => apiCall('update_roman')) : apiCall('open_download_page')));
  }

  function renderNotice() {
    const bar = $('notice-bar');
    bar.hidden = !state.notice;
    if (!state.notice) return;
    bar.innerHTML = `
      <span class="material-symbols-outlined" aria-hidden="true">error</span>
      <div class="min-w-0 flex-1">
        <p class="font-semibold">${esc(t('speech.failed'))}</p>
        <p class="small-note">${esc(t(state.notice === 'space' ? 'speech.space' : 'speech.internet'))}</p>
      </div>
      <button type="button" class="btn-primary shrink-0" data-busy-disable>${esc(t('speech.retry'))}</button>`;
    bar.querySelector('button').addEventListener('click', async () => {
      const r = await runAction(() => apiCall('retry_process'));
      if (!r?.ok) return;
      state.notice = '';
      renderNotice();
    });
  }

  async function checkUpdate(button) {
    if (button) button.disabled = true;
    try {
      const r = await apiCall('check_update');
      if (r?.ok) state.update = r;
      renderUpdateBar();
      setBusyUI(state.job);
      if (button && r?.ok === false) toast(r.error, 'error');
      else if (button && !r.newer) toast(t('update.newest'), 'success');
    } catch (e) {
      if (button) toast(String(e.message || e), 'error');
    }
    if (button) button.disabled = false;
  }

  async function installUpdate() {
    await goPage('dashboard');
    const r = await apiCall('install_update');
    toast(r?.ok ? t('update.closing') : r?.error || t('common.failed'), r?.ok ? 'info' : 'error');
  }

  async function runAction(fn) {
    if (state.busy) { toast(t('toast.busy'), 'warn'); return; }
    try {
      const r = await fn();
      if (!r || r.ok === false) {
        toast(r?.error || t('common.failed'), 'error');
        return r;
      }
      if (r.cancelled) return r;
      toast(`${jobLabel({ job_name: r.name })}...`, 'info');
      setBusyUI({ busy: true, job_name: r.name || 'job', exit_code: null, lines_tail: [] });
      // quick poll start
      setTimeout(pollJob, 400);
      return r;
    } catch (e) {
      toast(String(e.message || e), 'error');
    }
  }

  async function pollJob() {
    try {
      const snap = await apiCall('poll_job');
      const wasBusy = state.busy;
      setBusyUI(snap);
      const events = snap.events || [];
      for (const ev of events) {
        if (ev && ev[0] === 'done') {
          const payload = ev[1] || {};
          const ok = payload.exit_code === 0;
          const speech = (snap.results || []).find((r) => r.status === 'speech_tool');
          if (speech) { state.notice = speech.reason; renderNotice(); }
          if (payload.stopped) { toast(t('toast.job_stopped'), 'info'); window.romanEdit.voiceMade({ stopped: true }); }
          else if (ADD_JOBS.includes(payload.name)) finishAddJob(snap);
          else if (payload.name === 'Make videos') finishMaking(snap);
          else if (payload.name === 'Make montage') finishMontage(snap);
          else if (payload.name === 'Make voice') await window.romanEdit.voiceMade(snap);
          else if (payload.name === 'Find voices' && !ok) toast(t('toast.job_failed', { name: jobLabel({ job_name: payload.name }) }), 'error');
          else if (payload.name === 'Update downloader') finishFixLinks(snap);
          else if (payload.name === 'Update Roman' && ok) { await installUpdate(); continue; }
          else if (!speech && !String(payload.name || '').startsWith('Apply ')) toast(ok
            ? t('toast.job_done', { name: jobLabel({ job_name: payload.name }) })
            : t('toast.job_failed', { name: jobLabel({ job_name: payload.name }) }), ok ? 'success' : 'error');
          await refreshCurrent();
        }
      }
      if (wasBusy && !snap.busy && !events.some(e => e && e[0] === 'done')) {
        await refreshCurrent();
      } else if (snap.busy && state.page === 'logs' && $('log-output')) {
        try {
          const ld = await apiCall('get_logs');
          state.logs = ld;
          renderLogView();
        } catch {}
      }
    } catch (e) {
      // ignore transient polling errors during startup
    }
  }

  const TUTORIAL_STEPS = [
    { page: 'dashboard', selector: '[data-nav="fetch"]', icon: 'add_box', title: 'tutorial.spot_1_title', body: 'tutorial.spot_1_body' },
    { page: 'fetch', selector: '#queue-whisper-model', icon: 'tune', title: 'tutorial.spot_2_title', body: 'tutorial.spot_2_body' },
    { page: 'fetch', selector: '[data-action="add-videos"]', icon: 'video_file', title: 'tutorial.spot_3_title', body: 'tutorial.spot_3_body' },
    { page: 'edit', selector: '#edit-resolution', fallback: '[data-nav="edit"]', icon: 'high_quality', title: 'tutorial.spot_4_title', body: 'tutorial.spot_4_body' },
    { page: 'edit', selector: '#edit-timeline', fallback: '[data-nav="edit"]', icon: 'content_cut', title: 'tutorial.spot_5_title', body: 'tutorial.spot_5_body' },
    { page: 'post', selector: '[data-nav="post"]', icon: 'send', title: 'tutorial.spot_6_title', body: 'tutorial.spot_6_body' },
  ];

  function positionTutorial() {
    const overlay = $('tutorial-overlay');
    if (!overlay || overlay.hidden) return;
    const s = TUTORIAL_STEPS[Math.max(0, Math.min(TUTORIAL_STEPS.length - 1, state.tutorialStep))];
    let target = document.querySelector(s.selector);
    if (!target || target.offsetParent === null) target = s.fallback ? document.querySelector(s.fallback) : null;
    const ring = $('tutorial-ring');
    const card = $('tutorial-card');
    if (!target) {
      ring.style.width = '0px'; ring.style.height = '0px'; ring.style.left = '-999px'; ring.style.top = '-999px';
      card.style.left = `${Math.max(12, (window.innerWidth - 340) / 2)}px`;
      card.style.top = `${Math.max(12, (window.innerHeight - 180) / 2)}px`;
      return;
    }
    const r = target.getBoundingClientRect();
    const pad = 5;
    ring.style.left = `${Math.max(0, r.left - pad)}px`;
    ring.style.top = `${Math.max(0, r.top - pad)}px`;
    ring.style.width = `${r.width + pad * 2}px`;
    ring.style.height = `${r.height + pad * 2}px`;
    const cw = Math.min(340, window.innerWidth - 24);
    const ch = card.offsetHeight || 160;
    let left = r.right + 16;
    let top = r.top;
    if (left + cw > window.innerWidth - 12) left = r.left - cw - 16;
    if (left < 12) { left = Math.max(12, Math.min(window.innerWidth - cw - 12, r.left)); top = r.bottom + 14; }
    if (top + ch > window.innerHeight - 12) top = Math.max(12, r.top - ch - 14);
    card.style.left = `${Math.round(left)}px`;
    card.style.top = `${Math.round(top)}px`;
  }

  function renderTutorial() {
    const idx = Math.max(0, Math.min(TUTORIAL_STEPS.length - 1, state.tutorialStep));
    const s = TUTORIAL_STEPS[idx];
    $('tutorial-icon').textContent = s.icon;
    $('tutorial-title').textContent = t(s.title);
    $('tutorial-step').textContent = `${idx + 1} / ${TUTORIAL_STEPS.length}`;
    $('tutorial-body').innerHTML = `<p>${esc(t(s.body))}</p><div class="tutorial-dots">${TUTORIAL_STEPS.map((_, i) => `<span class="tutorial-dot ${i === idx ? 'active' : ''}"></span>`).join('')}</div>`;
    $('tutorial-skip').textContent = t('tutorial.skip');
    $('tutorial-prev').textContent = t('tutorial.back');
    $('tutorial-prev').disabled = idx === 0;
    $('tutorial-next').textContent = t(idx === TUTORIAL_STEPS.length - 1 ? 'tutorial.done' : 'tutorial.next');
    positionTutorial();
  }

  async function openTutorial(step = 0) {
    state.tutorialStep = step;
    const overlay = $('tutorial-overlay');
    if (overlay) overlay.hidden = false;
    await goPage(TUTORIAL_STEPS[step].page);
    setTimeout(() => { renderTutorial(); }, 180);
  }

  async function closeTutorial() {
    const overlay = $('tutorial-overlay');
    if (overlay) overlay.hidden = true;
    try { await apiCall('set_tutorial_seen'); } catch {}
  }

  function bindGlobal() {
    $('theme-dark').addEventListener('click', async () => { setTheme('dark'); try { await apiCall('set_theme', 'dark'); } catch {} });
    $('theme-light').addEventListener('click', async () => { setTheme('light'); try { await apiCall('set_theme', 'light'); } catch {} });
    $('tutorial-open')?.addEventListener('click', () => openTutorial(0));
    $('tutorial-skip')?.addEventListener('click', closeTutorial);
    $('tutorial-prev')?.addEventListener('click', async () => {
      if (state.tutorialStep > 0) { state.tutorialStep--; await goPage(TUTORIAL_STEPS[state.tutorialStep].page); setTimeout(renderTutorial, 150); }
    });
    $('tutorial-next')?.addEventListener('click', async () => {
      if (state.tutorialStep < TUTORIAL_STEPS.length - 1) { state.tutorialStep++; await goPage(TUTORIAL_STEPS[state.tutorialStep].page); setTimeout(renderTutorial, 150); }
      else closeTutorial();
    });
    window.addEventListener('resize', positionTutorial);
    $('job-stop').addEventListener('click', async () => {
      $('job-stop').disabled = true;
      $('job-stop').textContent = t('common.stopping');
      try { await apiCall('stop_job'); } catch (e) { toast(String(e.message || e), 'error'); }
    });
    $('lang-en').addEventListener('click', () => setLanguage('en'));
    $('lang-id').addEventListener('click', () => setLanguage('id'));
  }

  function startClock() {
    const tick = () => {
      const d = new Date();
      $('clock').textContent = d.toLocaleString(undefined, { weekday:'short', year:'numeric', month:'short', day:'2-digit', hour:'2-digit', minute:'2-digit' });
    };
    tick();
    state.clockTimer = setInterval(tick, 15000);
  }

  async function boot() {
    bindGlobal();
    renderNav();
    startClock();
    setTheme('dark');
    // wait for pywebview bridge
    const waitApi = async () => {
      for (let i = 0; i < 50; i++) {
        if (window.pywebview?.api?.get_bootstrap) return true;
        await new Promise(r => setTimeout(r, 100));
      }
      return !!window.pywebview?.api?.get_bootstrap;
    };
    const ok = await waitApi();
    if (!ok) {
      $('page-dashboard').innerHTML = panel('Error', null, `<p class="text-light-error dark:text-dark-error">${esc(t('toast.api_missing'))}</p>`);
      return;
    }
    try {
      state.boot = await apiCall('get_bootstrap');
      document.getElementById('app-version').textContent = `v${state.boot.version}`;
      setTheme(state.boot.theme || 'dark');
      state.language = state.boot.language === 'id' ? 'id' : 'en';
      state.video_orientation = state.boot.video_orientation === 'horizontal' ? 'horizontal' : 'vertical';
      await setLanguage(state.language);
    } catch (e) {
      toast(t('toast.api_missing'), 'error');
    }
    await goPage('dashboard');
    if (state.boot && !state.boot.tutorial_seen) openTutorial(0);
    state.pollTimer = setInterval(pollJob, 1500);
    checkUpdate();
  }

  window.romanApp = { goPage, runAction, toast, language: () => state.language, refreshBusy: () => setBusyUI(state.job) };
  window.addEventListener('DOMContentLoaded', boot);
})();
