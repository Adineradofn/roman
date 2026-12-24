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
    process: null,
    hook: null,
    upload: null,
    logs: null,
    settings: null,
    pollTimer: null,
    clockTimer: null,
  };

  const i18n = {
    en: {
      'nav.dashboard': 'Dashboard',
      'nav.fetch': 'Fetch',
      'nav.process': 'Process',
      'nav.preview': 'Preview',
      'nav.hook': 'Hook',
      'nav.upload': 'Upload',
      'nav.logs': 'Logs & Status',
      'nav.settings': 'Settings / Paths',
      'common.idle': 'Idle',
      'common.refresh': 'Refresh',
      'common.open': 'Open',
      'header.gui': 'EDITOR',
      'header.sidebar_note': 'Ready verified by file size > 0',
      'dashboard.title': 'Dashboard',
      'dashboard.heading': 'Pipeline Dashboard',
      'dashboard.subtitle': 'Local clip automation: fetch → process → preview → hook → (upload optional)',
      'dashboard.raw': 'Raw Clips',
      'dashboard.raw_note': 'Fetched videos in raw folder',
      'dashboard.ready': 'Ready Clips',
      'dashboard.ready_note': 'Processed & waiting for hook',
      'dashboard.final': 'Final Clips',
      'dashboard.final_note': 'Hooked & ready for review',
      'dashboard.uploaded': 'Uploaded',
      'dashboard.uploaded_note': 'Local upload records',
      'dashboard.recent': 'Recent Activity',
      'dashboard.recent_sub': 'Latest events from logs/pipeline.log.',
      'dashboard.recent_empty': 'No activity yet.',
      'dashboard.quick': 'Quick Actions',
      'dashboard.quick_sub': 'Main pipeline actions.',
      'dashboard.fetch_new': 'Fetch New Clips',
      'dashboard.process_pending': 'Process Pending Raw',
      'dashboard.open_ready': 'Open Ready Folder',
      'dashboard.pending_raw': 'Pending raw (no ready yet)',
      'dashboard.last_upload': 'Last upload',
      'dashboard.upload_note': 'Upload is optional. 3-hour cooldown managed by upload.py.',
      'dashboard.status': 'Pipeline Status',
      'dashboard.status_sub': 'Stage status based on local files/state.',
      'fetch.title': 'Fetch',
      'fetch.heading': 'Fetch',
      'fetch.subtitle': 'Download clips/VODs to videos/raw/. Manual source is most reliable (TwitchTracker may return 403).',
      'fetch.open_raw': 'Open raw folder',
      'fetch.manual': 'Manual Fetch',
      'fetch.manual_sub': 'Paste one or more URLs (clip/VOD/YouTube), one per line. Saved to config/manual_urls.txt.',
      'fetch.urls_label': 'Video URL / Links (one per line)',
      'fetch.manual_note': 'Supports Twitch clips, Twitch VODs, and YouTube URLs. VODs are downloaded segment-only.',
      'fetch.fetch_links': 'Fetch Links',
      'fetch.save_urls': 'Save to manual_urls.txt',
      'fetch.reload_urls': 'Reload file',
      'fetch.actions': 'Actions',
      'fetch.actions_sub': 'Automatic fetch/scan actions.',
      'fetch.scan': 'Scan Channel (fetch.py)',
      'fetch.find_moments': 'Find Moments (first URL)',
      'fetch.open_config': 'Open config folder',
      'fetch.note': 'Quick Note',
      'fetch.note_1': 'TwitchTracker scraping may return HTTP 403; manual_urls.txt is the fallback.',
      'fetch.note_2': 'Fetch saves to videos/raw/ and updates state.',
      'fetch.note_3': 'Duplicate URLs/clips are skipped.',
      'fetch.raw_clips': 'Raw Clips',
      'fetch.empty': 'No files in videos/raw/.',
      'fetch.file': 'File',
      'fetch.size': 'Size',
      'fetch.modified': 'Modified',
      'fetch.status': 'Status',
      'fetch.orientation': 'Video format',
      'fetch.orientation_sub': 'Target render orientation used by Process.',
      'fetch.vertical': 'Vertical (9:16, 1080x1920)',
      'fetch.horizontal': 'Horizontal (16:9, 1920x1080)',
      'process.title': 'Process',
      'process.heading': 'Process',
      'process.subtitle': 'Cuts the clip and transcribes speech. Subtitles and background are set on the Preview page.',
      'process.status': 'Processing Status',
      'process.status_sub': 'Raw, cut and ready overview.',
      'process.actions': 'Actions',
      'process.actions_sub': 'Cut raw clips and save them for Preview.',
      'process.queue': 'Raw Queue',
      'process.queue_sub': 'Pending = not cut yet. Cut = waiting in Preview. Ready = finished video in videos/ready/.',
      'process.all': 'Process All Pending',
      'process.selected': 'Process Selected',
      'process.target': 'Target Raw File',
      'process.all_option': 'All pending raw',
      'process.cut_mode': 'Cut Mode',
      'process.cut_mode_sub': 'Changed the mode? Pick the clip and use Process Selected to cut it again.',
      'process.cut_none': 'Leave as is',
      'process.cut_silence': 'Cut silent parts',
      'process.cut_interesting': 'Cut to interesting part',
      'process.interesting_method': 'Interesting Method',
      'process.method_analysis': 'Analysis (chat / heatmap, audio fallback)',
      'process.method_audio': 'Audio activity',
      'preview.title': 'Preview',
      'preview.open': 'Open Preview Window',
      'preview.open_note': 'Play the video, set the subtitle position and background, then apply to create the ready video.',
      'preview.window_ready': 'Preview window opened.',
      'preview.no_video': 'No processed video available yet.',
      'hook.title': 'Hook',
      'hook.heading': 'Hook',
      'hook.subtitle': 'Burn hook text onto ready videos and save to videos/final/.',
      'hook.editor': 'Hook Editor',
      'hook.editor_sub': 'Pick a ready video, enter hook text, then render.',
      'hook.target': 'Target Ready Video',
      'hook.text': 'Hook Text',
      'hook.apply': 'Apply Hook / Render',
      'hook.ready_videos': 'Ready Videos',
      'hook.final_outputs': 'Final Outputs',
      'upload.title': 'Upload',
      'upload.heading': 'Upload (Optional)',
      'upload.subtitle': 'Upload to YouTube. Safe default: optional, 3-hour cooldown managed by upload.py.',
      'upload.control': 'Upload Control',
      'upload.target': 'Target Video',
      'upload.run': 'Upload Selected/Next',
      'upload.status': 'Status',
      'upload.targets': 'Final/Ready Targets',
      'logs.title': 'Logs & Status',
      'logs.heading': 'Logs & Status',
      'logs.subtitle': 'Tail local pipeline log. Filter is display-only.',
      'logs.pipeline': 'Pipeline Log',
      'logs.filter_all': 'All',
      'logs.filter_error': 'Error',
      'logs.filter_warn': 'Warning',
      'logs.filter_info': 'Info',
      'settings.title': 'Settings / Paths',
      'settings.heading': 'Settings / Paths',
      'settings.subtitle': 'Local configuration and paths. Read-only (pipeline logic unchanged).',
      'settings.preferences': 'Preferences',
      'settings.language': 'Language',
      'settings.language_sub': 'UI label language (applies immediately).',
      'settings.paths': 'Paths',
      'settings.env': 'Environment',
      'settings.config_preview': 'Config Preview (secrets masked)',
      'toast.api_missing': 'Python API is not ready.',
      'toast.saved_urls': 'Saved ({count} URLs).',
      'toast.loaded_urls': 'manual_urls.txt loaded.',
      'toast.job_started': '{name} started.',
      'toast.job_done': '{name} finished',
      'toast.job_failed': '{name} failed (exit {code})',
      'toast.busy': 'A process is still running.',
      'toast.paste_url': 'Paste a URL first (first line is used).',
      'toast.select_ready': 'Select a ready video first.',
      'toast.empty_hook': 'Hook text is empty.',
    },
    id: {
      'nav.dashboard': 'Dasbor',
      'nav.fetch': 'Ambil',
      'nav.process': 'Proses',
      'nav.preview': 'Pratinjau',
      'nav.hook': 'Hook',
      'nav.upload': 'Unggah',
      'nav.logs': 'Log & Status',
      'nav.settings': 'Pengaturan / Path',
      'common.idle': 'Siaga',
      'common.refresh': 'Segarkan',
      'common.open': 'Buka',
      'header.gui': 'EDITOR',
      'header.sidebar_note': 'Ready diverifikasi dari ukuran file > 0',
      'dashboard.title': 'Dasbor',
      'dashboard.heading': 'Dasbor Pipeline',
      'dashboard.subtitle': 'Otomasi clip lokal: ambil → proses → pratinjau → hook → (unggah opsional)',
      'dashboard.raw': 'Clip Mentah',
      'dashboard.raw_note': 'Video hasil ambil di folder raw',
      'dashboard.ready': 'Clip Siap',
      'dashboard.ready_note': 'Sudah diproses & menunggu hook',
      'dashboard.final': 'Clip Final',
      'dashboard.final_note': 'Sudah di-hook & siap ditinjau',
      'dashboard.uploaded': 'Terunggah',
      'dashboard.uploaded_note': 'Catatan unggah lokal',
      'dashboard.recent': 'Aktivitas Terbaru',
      'dashboard.recent_sub': 'Event terbaru dari logs/pipeline.log.',
      'dashboard.recent_empty': 'Belum ada aktivitas.',
      'dashboard.quick': 'Aksi Cepat',
      'dashboard.quick_sub': 'Aksi pipeline utama.',
      'dashboard.fetch_new': 'Ambil Clip Baru',
      'dashboard.process_pending': 'Proses Raw Pending',
      'dashboard.open_ready': 'Buka Folder Ready',
      'dashboard.pending_raw': 'Raw pending (belum ready)',
      'dashboard.last_upload': 'Unggah terakhir',
      'dashboard.upload_note': 'Unggah bersifat opsional. Cooldown 3 jam dikelola upload.py.',
      'dashboard.status': 'Status Pipeline',
      'dashboard.status_sub': 'Status tahap berdasarkan file/state lokal.',
      'fetch.title': 'Ambil',
      'fetch.heading': 'Ambil',
      'fetch.subtitle': 'Unduh clip/VOD ke videos/raw/. Sumber manual paling aman (TwitchTracker bisa 403).',
      'fetch.open_raw': 'Buka folder raw',
      'fetch.manual': 'Ambil Manual',
      'fetch.manual_sub': 'Tempel satu/lebih URL (clip/VOD/YouTube), satu per baris. Disimpan ke config/manual_urls.txt.',
      'fetch.urls_label': 'URL Video / Tautan (satu per baris)',
      'fetch.manual_note': 'Mendukung Twitch clip, Twitch VOD, dan YouTube URL. VOD diunduh per segmen.',
      'fetch.fetch_links': 'Ambil Tautan',
      'fetch.save_urls': 'Simpan ke manual_urls.txt',
      'fetch.reload_urls': 'Muat ulang file',
      'fetch.actions': 'Aksi',
      'fetch.actions_sub': 'Aksi ambil/scan otomatis.',
      'fetch.scan': 'Scan Channel (fetch.py)',
      'fetch.find_moments': 'Cari Momen (URL pertama)',
      'fetch.open_config': 'Buka folder config',
      'fetch.note': 'Catatan',
      'fetch.note_1': 'Scrape TwitchTracker bisa HTTP 403; fallback manual_urls.txt.',
      'fetch.note_2': 'Fetch menyimpan ke videos/raw/ dan memperbarui state.',
      'fetch.note_3': 'Duplikat URL/clip akan dilewati.',
      'fetch.raw_clips': 'Clip Mentah',
      'fetch.empty': 'Belum ada file di videos/raw/.',
      'fetch.file': 'File',
      'fetch.size': 'Ukuran',
      'fetch.modified': 'Diubah',
      'fetch.status': 'Status',
      'fetch.orientation': 'Format video',
      'fetch.orientation_sub': 'Orientasi render target yang dipakai Proses.',
      'fetch.vertical': 'Vertikal (9:16, 1080x1920)',
      'fetch.horizontal': 'Horizontal (16:9, 1920x1080)',
      'process.title': 'Proses',
      'process.heading': 'Proses',
      'process.subtitle': 'Memotong clip dan mentranskrip ucapan. Subtitle dan latar belakang diatur di halaman Pratinjau.',
      'process.status': 'Status Proses',
      'process.status_sub': 'Ringkasan raw, hasil potong, dan ready.',
      'process.actions': 'Aksi',
      'process.actions_sub': 'Potong clip raw dan simpan untuk Pratinjau.',
      'process.queue': 'Antrean Raw',
      'process.queue_sub': 'Pending = belum dipotong. Cut = menunggu di Pratinjau. Ready = video jadi di videos/ready/.',
      'process.all': 'Proses Semua Pending',
      'process.selected': 'Proses Terpilih',
      'process.target': 'Target File Raw',
      'process.all_option': 'Semua raw pending',
      'process.cut_mode': 'Mode Potong',
      'process.cut_mode_sub': 'Mode diubah? Pilih clip lalu klik Proses Terpilih untuk memotong ulang.',
      'process.cut_none': 'Biarkan apa adanya',
      'process.cut_silence': 'Potong bagian sunyi',
      'process.cut_interesting': 'Potong bagian menarik',
      'process.interesting_method': 'Metode Bagian Menarik',
      'process.method_analysis': 'Analisis (chat / heatmap, fallback audio)',
      'process.method_audio': 'Aktivitas audio',
      'preview.title': 'Pratinjau',
      'preview.open': 'Buka Jendela Pratinjau',
      'preview.open_note': 'Putar video, atur posisi subtitle dan latar belakang, lalu terapkan untuk membuat video ready.',
      'preview.window_ready': 'Jendela pratinjau dibuka.',
      'preview.no_video': 'Belum ada video yang diproses.',
      'hook.title': 'Hook',
      'hook.heading': 'Hook',
      'hook.subtitle': 'Burn teks hook ke video ready dan simpan ke videos/final/.',
      'hook.editor': 'Editor Hook',
      'hook.editor_sub': 'Pilih video ready, tulis hook text, lalu render.',
      'hook.target': 'Target Video Ready',
      'hook.text': 'Teks Hook',
      'hook.apply': 'Terapkan Hook / Render',
      'hook.ready_videos': 'Video Ready',
      'hook.final_outputs': 'Hasil Final',
      'upload.title': 'Unggah',
      'upload.heading': 'Unggah (Opsional)',
      'upload.subtitle': 'Unggah ke YouTube. Default aman: opsional, cooldown 3 jam dikelola upload.py.',
      'upload.control': 'Kontrol Unggah',
      'upload.target': 'Target Video',
      'upload.run': 'Unggah Terpilih/Berikutnya',
      'upload.status': 'Status',
      'upload.targets': 'Target Final/Ready',
      'logs.title': 'Log & Status',
      'logs.heading': 'Log & Status',
      'logs.subtitle': 'Tampilkan log pipeline lokal. Filter hanya untuk tampilan.',
      'logs.pipeline': 'Log Pipeline',
      'logs.filter_all': 'Semua',
      'logs.filter_error': 'Error',
      'logs.filter_warn': 'Peringatan',
      'logs.filter_info': 'Info',
      'settings.title': 'Pengaturan / Path',
      'settings.heading': 'Pengaturan / Path',
      'settings.subtitle': 'Konfigurasi & path lokal. Read-only (logika pipeline tidak diubah).',
      'settings.preferences': 'Preferensi',
      'settings.language': 'Bahasa',
      'settings.language_sub': 'Bahasa label UI (langsung diterapkan).',
      'settings.paths': 'Path',
      'settings.env': 'Lingkungan',
      'settings.config_preview': 'Pratinjau Config (rahasia disamarkan)',
      'toast.api_missing': 'Python API belum siap.',
      'toast.saved_urls': 'Tersimpan ({count} URL).',
      'toast.loaded_urls': 'manual_urls.txt dimuat.',
      'toast.job_started': '{name} dimulai.',
      'toast.job_done': '{name} selesai',
      'toast.job_failed': '{name} gagal (exit {code})',
      'toast.busy': 'Masih ada proses yang berjalan.',
      'toast.paste_url': 'Tempel URL dulu (baris pertama dipakai).',
      'toast.select_ready': 'Pilih video ready dulu.',
      'toast.empty_hook': 'Hook text kosong.',
    },
  };

  const navItems = [
    { key: 'dashboard', label: 'nav.dashboard', icon: 'dashboard' },
    { key: 'fetch', label: 'nav.fetch', icon: 'download' },
    { key: 'process', label: 'nav.process', icon: 'subtitles' },
    { key: 'preview', label: 'nav.preview', icon: 'visibility' },
    { key: 'hook', label: 'nav.hook', icon: 'title' },
    { key: 'upload', label: 'nav.upload', icon: 'upload', badge: 'OPT' },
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
    setBusyUI(state.job);
    $('page-title').textContent = t(navItems.find((n) => n.key === state.page)?.label || state.page);
    $('sidebar-note').textContent = t('header.sidebar_note');
    try {
      const r = await apiCall('set_language', value);
      if (r?.ok === false) toast(r.error || 'Failed to set language.', 'error');
      await refreshCurrent();
    } catch (e) {
      toast(String(e.message || e), 'error');
    }
  }

  async function apiCall(name, ...args) {
    const api = window.pywebview?.api;
    if (!api || typeof api[name] !== 'function') throw new Error('Python API belum siap.');
    return await api[name](...args);
  }

  function fmtAgo(iso) {
    if (!iso) return '-';
    try {
      const d = new Date(iso);
      if (Number.isNaN(d.getTime())) return iso;
      return d.toLocaleString();
    } catch { return iso; }
  }

  function badge(status) {
    const s = String(status || '').toLowerCase();
    if (s === 'ready') return '<span class="status-chip chip-ready"><span class="material-symbols-outlined text-[14px]">check_circle</span>Ready</span>';
    if (s === 'pending') return '<span class="status-chip chip-pending"><span class="material-symbols-outlined text-[14px]">schedule</span>Pending</span>';
    if (s === 'cut') return '<span class="status-chip chip-running"><span class="material-symbols-outlined text-[14px]">content_cut</span>Cut</span>';
    if (s === 'hooked') return '<span class="status-chip chip-hooked"><span class="material-symbols-outlined text-[14px]">done_all</span>Hooked</span>';
    if (s === 'failed' || s === 'error') return '<span class="status-chip chip-failed"><span class="material-symbols-outlined text-[14px]">error</span>Failed</span>';
    if (s === 'running') return '<span class="status-chip chip-running"><span class="material-symbols-outlined text-[14px]">sync</span>Running</span>';
    if (s === 'uploaded') return '<span class="status-chip chip-uploaded"><span class="material-symbols-outlined text-[14px]">cloud_done</span>Uploaded</span>';
    return `<span class="status-chip chip-pending">${esc(status || '-')}</span>`;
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
    text.textContent = state.busy ? `Running: ${state.job.job_name || 'job'}` : t('common.idle');
    document.querySelectorAll('[data-busy-disable]').forEach((el) => { el.disabled = state.busy; });
  }

  async function refreshCurrent() {
    try {
      if (state.page === 'dashboard') await loadDashboard();
      else if (state.page === 'fetch') await loadFetch();
      else if (state.page === 'process') await loadProcess();
      else if (state.page === 'preview') await loadPreview();
      else if (state.page === 'hook') await loadHook();
      else if (state.page === 'upload') await loadUpload();
      else if (state.page === 'logs') await loadLogs();
      else if (state.page === 'settings') await loadSettings();
      setBusyUI(state.job);
    } catch (e) {
      console.error(e);
    }
  }

  async function goPage(key) {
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
      if (!r?.ok) toast(r?.error || 'Gagal membuka path', 'error');
    }).catch((e) => toast(String(e.message || e), 'error'));
  }

  async function loadDashboard() {
    const d = await apiCall('get_dashboard');
    state.dashboard = d;
    state.job = d.job || state.job;
    const c = d.counts || {};
    const recent = (d.recent || []).map((l) => `<div class="py-1 border-b border-light-outline/60 dark:border-dark-outline/60 last:border-b-0">${esc(l)}</div>`).join('')
      || `<div class="small-note">${esc(t('dashboard.recent_empty'))}</div>`;
    $('page-dashboard').innerHTML = `
      <div class="flex items-end justify-between gap-4 mb-6">
        <div>
          <p class="font-display text-display-md text-light-on-surface dark:text-dark-on-surface">${esc(t('dashboard.heading'))}</p>
          <p class="mt-1 font-body text-body-md text-light-on-surface-muted dark:text-dark-on-surface-muted">${esc(t('dashboard.subtitle'))}</p>
        </div>
        <button class="btn-ghost" data-action="refresh-dashboard"><span class="material-symbols-outlined text-[16px]">refresh</span>${esc(t('common.refresh'))}</button>
      </div>

      <div class="grid grid-cols-4 gap-4 mb-4">
        ${statCard(t('dashboard.raw'), c.raw ?? 0, t('dashboard.raw_note'))}
        ${statCard(t('dashboard.ready'), c.ready ?? 0, t('dashboard.ready_note'), 'text-light-secondary dark:text-dark-secondary')}
        ${statCard(t('dashboard.final'), c.final ?? 0, t('dashboard.final_note'), 'text-light-primary dark:text-dark-primary')}
        ${statCard(t('dashboard.uploaded'), c.uploaded ?? 0, t('dashboard.uploaded_note'))}
      </div>

      <div class="grid grid-cols-12 gap-4">
        <div class="col-span-7">
          ${panel(t('dashboard.recent'), t('dashboard.recent_sub'), `<div class="scroll-log max-h-[360px] overflow-auto">${recent}</div>`)}
        </div>
        <div class="col-span-5 flex flex-col gap-4">
          ${panel(t('dashboard.quick'), t('dashboard.quick_sub'), `
            <div class="flex flex-col gap-2">
              <button class="btn-primary justify-center" data-busy-disable data-action="run-fetch"><span class="material-symbols-outlined text-[18px]">download</span>${esc(t('dashboard.fetch_new'))}</button>
              <button class="btn-ghost justify-center" data-busy-disable data-action="run-process"><span class="material-symbols-outlined text-[18px]">subtitles</span>${esc(t('dashboard.process_pending'))}</button>
              <button class="btn-ghost justify-center" data-action="open-ready"><span class="material-symbols-outlined text-[18px]">folder_open</span>${esc(t('dashboard.open_ready'))}</button>
            </div>
            <div class="mt-4 pt-4 border-t border-light-outline dark:border-dark-outline small-note">
              <div>${esc(t('dashboard.pending_raw'))}: <span class="font-semibold text-light-on-surface dark:text-dark-on-surface">${esc(c.pending ?? 0)}</span></div>
              <div class="mt-1">${esc(t('dashboard.last_upload'))}: <span class="mono">${esc(fmtAgo(d.last_upload_at))}</span></div>
              <div class="mt-1">${esc(t('dashboard.upload_note'))}</div>
            </div>
          `)}
          ${panel(t('dashboard.status'), t('dashboard.status_sub'), `
            <div class="flex items-center gap-2 flex-wrap">
              ${badge(c.raw > 0 ? 'ready' : 'pending')} <span class="small-note">Fetch</span>
              <span class="text-light-on-surface-muted dark:text-dark-on-surface-muted">→</span>
              ${badge(c.ready > 0 ? 'ready' : (c.pending > 0 ? 'pending' : 'pending'))} <span class="small-note">Process</span>
              <span class="text-light-on-surface-muted dark:text-dark-on-surface-muted">→</span>
              ${badge(c.final > 0 ? 'hooked' : 'pending')} <span class="small-note">Hook</span>
              <span class="text-light-on-surface-muted dark:text-dark-on-surface-muted">→</span>
              ${badge(c.uploaded > 0 ? 'uploaded' : 'pending')} <span class="small-note">Upload</span>
            </div>
            ${c.state_error ? `<p class="mt-3 text-body-sm text-light-error dark:text-dark-error">State error: ${esc(c.state_error)}</p>` : ''}
          `)}
        </div>
      </div>`;
    bindDashboardActions();
  }

  function bindDashboardActions() {
    $('page-dashboard').querySelector('[data-action="refresh-dashboard"]')?.addEventListener('click', loadDashboard);
    $('page-dashboard').querySelector('[data-action="run-fetch"]')?.addEventListener('click', async () => { await runAction(() => apiCall('run_fetch')); });
    $('page-dashboard').querySelector('[data-action="run-process"]')?.addEventListener('click', async () => { await runAction(() => apiCall('run_process', 'all')); });
    $('page-dashboard').querySelector('[data-action="open-ready"]')?.addEventListener('click', () => openPath('ready'));
  }  async function loadFetch() {
    const d = await apiCall('get_fetch_data');
    state.fetch = d; state.job = d.job || state.job;
    const rows = (d.raw_files || []).map(r => `
      <tr class="border-b border-light-outline/60 dark:border-dark-outline/60">
        <td class="px-3 py-2 mono text-[12px]">${esc(r.name)}</td>
        <td class="px-3 py-2">${esc(r.size)}</td>
        <td class="px-3 py-2 muted-cell">${esc(r.mtime)}</td>
        <td class="px-3 py-2">${badge('ready')}</td>
      </tr>`).join('')       || `<tr><td colspan="4" class="empty">${esc(t('fetch.empty'))}</td></tr>`;
    const orientation = d.video_orientation || state.video_orientation || 'vertical';

    $('page-fetch').innerHTML = `
      <div class="flex items-end justify-between gap-4 mb-6">
        <div>
          <p class="font-display text-display-md">${esc(t('fetch.heading'))}</p>
          <p class="mt-1 font-body text-body-md text-light-on-surface-muted dark:text-dark-on-surface-muted">${esc(t('fetch.subtitle'))}</p>
        </div>
        <button class="btn-ghost" data-action="open-raw"><span class="material-symbols-outlined text-[16px]">folder_open</span>${esc(t('fetch.open_raw'))}</button>
      </div>

      <div class="grid grid-cols-12 gap-4">
        <div class="col-span-7 flex flex-col gap-4">
          ${panel(t('fetch.orientation'), t('fetch.orientation_sub'), `
            <label class="field-label" for="video-orientation">${esc(t('fetch.orientation'))}</label>
            <select id="video-orientation" class="select">
              <option value="vertical" ${orientation === 'vertical' ? 'selected' : ''}>${esc(t('fetch.vertical'))}</option>
              <option value="horizontal" ${orientation === 'horizontal' ? 'selected' : ''}>${esc(t('fetch.horizontal'))}</option>
            </select>
          `)}
          ${panel(t('fetch.manual'), t('fetch.manual_sub'), `
            <label class="field-label" for="manual-urls">${esc(t('fetch.urls_label'))}</label>
            <textarea id="manual-urls" class="textarea mono" placeholder="https://www.twitch.tv/.../clip/...\nhttps://www.twitch.tv/videos/...">${esc(d.manual_urls || '')}</textarea>
            <p class="small-note mt-2">${esc(t('fetch.manual_note'))}</p>
            <div class="flex flex-wrap gap-2 mt-4">
              <button class="btn-primary" data-busy-disable data-action="fetch-links"><span class="material-symbols-outlined text-[18px]">download</span>${esc(t('fetch.fetch_links'))}</button>
              <button class="btn-ghost" data-action="save-urls"><span class="material-symbols-outlined text-[16px]">save</span>${esc(t('fetch.save_urls'))}</button>
              <button class="btn-ghost" data-action="reload-urls"><span class="material-symbols-outlined text-[16px]">refresh</span>${esc(t('fetch.reload_urls'))}</button>
            </div>
          `)}
        </div>
        <div class="col-span-5 flex flex-col gap-4">
          ${panel(t('fetch.actions'), t('fetch.actions_sub'), `
            <div class="flex flex-col gap-2">
              <button class="btn-ghost justify-center" data-busy-disable data-action="scan-channel"><span class="material-symbols-outlined text-[16px]">travel_explore</span>${esc(t('fetch.scan'))}</button>
              <button class="btn-ghost justify-center" data-busy-disable data-action="find-moments"><span class="material-symbols-outlined text-[16px]">auto_awesome</span>${esc(t('fetch.find_moments'))}</button>
              <button class="btn-ghost justify-center" data-action="open-manual"><span class="material-symbols-outlined text-[16px]">description</span>${esc(t('fetch.open_config'))}</button>
            </div>
          `)}
          ${panel(t('fetch.note'), null, `
            <ul class="text-body-sm text-light-on-surface-muted dark:text-dark-on-surface-muted space-y-2 list-disc pl-5">
              <li>${esc(t('fetch.note_1'))}</li>
              <li>${esc(t('fetch.note_2'))}</li>
              <li>${esc(t('fetch.note_3'))}</li>
            </ul>
          `)}
        </div>
        <div class="col-span-12">
          ${panel(t('fetch.raw_clips'), `videos/raw/ (${(d.raw_files||[]).length})`, `
            <div class="table-wrap max-h-[360px] overflow-auto border border-light-outline dark:border-dark-outline rounded">
              <table class="w-full text-left text-body-sm">
                <thead class="sticky-th bg-light-surface-elevated dark:bg-dark-surface-elevated text-light-on-surface-muted dark:text-dark-on-surface-muted">
                  <tr>
                    <th class="px-3 py-2 font-semibold">${esc(t('fetch.file'))}</th>
                    <th class="px-3 py-2 font-semibold">${esc(t('fetch.size'))}</th>
                    <th class="px-3 py-2 font-semibold">${esc(t('fetch.modified'))}</th>
                    <th class="px-3 py-2 font-semibold">${esc(t('fetch.status'))}</th>
                  </tr>
                </thead>
                <tbody class="bg-light-surface dark:bg-dark-surface">${rows}</tbody>
              </table>
            </div>
          `)}
        </div>
      </div>`;
    bindFetchActions();
  }

  function bindFetchActions() {
    const p = $('page-fetch');
    p.querySelector('#video-orientation').addEventListener('change', async (e) => {
      const value = e.target.value;
      try {
        const r = await apiCall('set_video_orientation', value);
        if (r?.ok === false) throw new Error(r.error || 'Failed');
        state.video_orientation = value;
      } catch (err) {
        toast(String(err.message || err), 'error');
      }
    });
    p.querySelector('[data-action="open-raw"]').addEventListener('click', () => openPath('raw'));
    p.querySelector('[data-action="open-manual"]').addEventListener('click', () => openPath('config'));
    p.querySelector('[data-action="save-urls"]').addEventListener('click', async () => {
      try {
        const r = await apiCall('save_manual_urls', $('manual-urls').value);
        toast(t('toast.saved_urls', { count: r.count }), 'success');
      } catch (e) { toast(String(e.message || e), 'error'); }
    });
    p.querySelector('[data-action="reload-urls"]').addEventListener('click', async () => {
      try {
        const r = await apiCall('load_manual_urls');
        if (r.ok) { $('manual-urls').value = r.text || ''; toast(t('toast.loaded_urls'), 'success'); }
        else toast(r.error || 'Gagal memuat.', 'warn');
      } catch (e) { toast(String(e.message || e), 'error'); }
    });
    p.querySelector('[data-action="fetch-links"]').addEventListener('click', async () => {
      const text = $('manual-urls').value;
      await runAction(() => apiCall('run_fetch_links', text));
    });
    p.querySelector('[data-action="scan-channel"]').addEventListener('click', async () => { await runAction(() => apiCall('run_fetch')); });
    p.querySelector('[data-action="find-moments"]').addEventListener('click', async () => {
      const first = ($('manual-urls').value || '').split(/\r?\n/).map(s=>s.trim()).find(s=>s && !s.startsWith('#'));
      if (!first) { toast(t('toast.paste_url'), 'warn'); return; }
      await runAction(() => apiCall('run_find_moments', first));
    });
  }
  async function loadProcess() {
    const d = await apiCall('get_process_data');
    state.process = d; state.job = d.job || state.job;
    const rows = (d.rows || []).map(r => `
      <tr class="border-b border-light-outline/60 dark:border-dark-outline/60">
        <td class="px-3 py-2">${badge(r.status)}</td>
        <td class="px-3 py-2 mono text-[12px]">${esc(r.name)}</td>
        <td class="px-3 py-2">${esc(r.size)}</td>
        <td class="px-3 py-2 muted-cell">${esc(r.mtime)}</td>
      </tr>`).join('') || `<tr><td colspan="4" class="empty">${esc(t('fetch.empty'))}</td></tr>`;
    const options = [`<option value="all">${esc(t('process.all_option'))}</option>`]
      .concat((d.rows || []).map(r => `<option value="${esc(r.name)}">${esc(r.name)} (${esc(r.status)})</option>`)).join('');
    const c = d.counts || {};
    $('page-process').innerHTML = `
      <div class="flex items-end justify-between gap-4 mb-6">
        <div>
          <p class="font-display text-display-md">${esc(t('process.heading'))}</p>
          <p class="mt-1 font-body text-body-md text-light-on-surface-muted dark:text-dark-on-surface-muted">${esc(t('process.subtitle'))}</p>
        </div>
        <div class="flex gap-2">
          <button class="btn-ghost" data-action="open-raw"><span class="material-symbols-outlined text-[16px]">folder_open</span>Raw</button>
          <button class="btn-ghost" data-action="open-ready"><span class="material-symbols-outlined text-[16px]">folder_open</span>Ready</button>
        </div>
      </div>

      <div class="grid grid-cols-12 gap-4">
        <div class="col-span-4">
          ${panel(t('process.status'), t('process.status_sub'), `
            <div class="space-y-2">
              <div class="flex items-center justify-between"><span class="small-note">${esc(t('dashboard.pending_raw'))}</span><span class="font-semibold text-light-on-surface dark:text-dark-on-surface">${esc(c.pending ?? 0)}</span></div>
              <div class="flex items-center justify-between"><span class="small-note">Cut</span><span class="font-semibold">${esc(c.cut ?? 0)}</span></div>
              <div class="flex items-center justify-between"><span class="small-note">Ready</span><span class="font-semibold text-light-secondary dark:text-dark-secondary">${esc(c.ready ?? 0)}</span></div>
              <div class="flex items-center justify-between"><span class="small-note">Raw total</span><span class="font-semibold">${esc(c.raw ?? 0)}</span></div>
            </div>
            <p class="small-note mt-4">${esc(t('header.sidebar_note'))}</p>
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
                  <button class="btn-ghost" data-busy-disable data-action="process-selected"><span class="material-symbols-outlined text-[16px]">play_arrow</span>${esc(t('process.selected'))}</button>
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
              </div>
              <div id="interesting-method-row" class="${d.cut_mode === 'interesting' ? '' : 'hidden'}">
                <label class="field-label" for="process-interesting-method">${esc(t('process.interesting_method'))}</label>
                <select id="process-interesting-method" class="select">
                  <option value="analysis" ${(d.interesting_method || 'analysis') === 'analysis' ? 'selected' : ''}>${esc(t('process.method_analysis'))}</option>
                  <option value="audio" ${d.interesting_method === 'audio' ? 'selected' : ''}>${esc(t('process.method_audio'))}</option>
                </select>
              </div>
              <p class="small-note">${esc(t('process.cut_mode_sub'))}</p>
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
      await runAction(() => apiCall('run_process', v || 'all'));
    });
    p.querySelector('#process-cut-mode').addEventListener('change', async (e) => {
      const value = e.target.value;
      try {
        const r = await apiCall('set_cut_option', 'cut_mode', value);
        if (r?.ok === false) throw new Error(r.error || 'Failed');
        $('interesting-method-row').classList.toggle('hidden', value !== 'interesting');
      } catch (err) { toast(String(err.message || err), 'error'); }
    });
    p.querySelector('#process-interesting-method').addEventListener('change', async (e) => {
      try {
        const r = await apiCall('set_cut_option', 'interesting_method', e.target.value);
        if (r?.ok === false) throw new Error(r.error || 'Failed');
      } catch (err) { toast(String(err.message || err), 'error'); }
    });
  }
  async function loadPreview() {
    let d;
    try {
      d = await apiCall('get_preview_data');
    } catch (e) {
      $('page-preview').innerHTML = panel(t('preview.title'), null, `<p class="text-light-error dark:text-dark-error">${esc(String(e.message || e))}</p>`);
      return;
    }
    state.preview = d; state.job = d.job || state.job;
    const clips = d.clips || [];
    const options = clips.map(c => `<option value="${esc(c.id)}" ${c.id === d.target ? 'selected' : ''}>${esc(c.id)}</option>`).join('')
      || '<option value="">(no videos)</option>';
    $('page-preview').innerHTML = `
      <div class="flex items-end justify-between gap-4 mb-6">
        <div>
          <p class="font-display text-display-md">${esc(t('preview.title'))}</p>
          <p class="mt-1 font-body text-body-md text-light-on-surface-muted dark:text-dark-on-surface-muted">${esc(t('preview.open_note'))}</p>
        </div>
      </div>
      <div class="grid grid-cols-12 gap-4">
        <div class="col-span-6">
          ${panel(t('preview.title'), t('preview.open_note'), `
            <div class="space-y-4">
              <div>
                <label class="field-label" for="preview-target">${esc(t('hook.target'))}</label>
                <select id="preview-target" class="select mono">${options}</select>
              </div>
              <button class="btn-primary justify-center" data-action="open-preview-window" ${clips.length ? '' : 'disabled'}>
                <span class="material-symbols-outlined text-[18px]">visibility</span>${esc(t('preview.open'))}
              </button>
              <p class="small-note">${esc(t('preview.open_note'))}</p>
            </div>
          `)}
        </div>
      </div>`;
    $('page-preview').querySelector('[data-action="open-preview-window"]').addEventListener('click', async () => {
      const name = $('preview-target').value;
      if (!name) { toast(t('preview.no_video'), 'warn'); return; }
      try {
        const r = await apiCall('open_preview_window', name);
        if (r?.ok === false) toast(r.error || 'Preview failed', 'error');
        else toast(t('preview.window_ready'), 'success');
      } catch (e) { toast(String(e.message || e), 'error'); }
    });
  }

  async function loadHook() {
    const d = await apiCall('get_hook_data');
    state.hook = d; state.job = d.job || state.job;
    const readyRows = (d.ready || []).map(r => `
      <tr class="border-b border-light-outline/60 dark:border-dark-outline/60">
        <td class="px-3 py-2">${badge(r.status === 'HOOKED' ? 'hooked' : 'ready')}</td>
        <td class="px-3 py-2 mono text-[12px]">${esc(r.name)}</td>
        <td class="px-3 py-2">${esc(r.size)}</td>
        <td class="px-3 py-2 muted-cell">${esc(r.mtime)}</td>
      </tr>`).join('') || `<tr><td colspan="4" class="empty">Tidak ada file di videos/ready/.</td></tr>`;
    const finalRows = (d.final || []).map(r => `
      <tr class="border-b border-light-outline/60 dark:border-dark-outline/60">
        <td class="px-3 py-2">${badge('hooked')}</td>
        <td class="px-3 py-2 mono text-[12px]">${esc(r.name)}</td>
        <td class="px-3 py-2">${esc(r.size)}</td>
        <td class="px-3 py-2 muted-cell">${esc(r.mtime)}</td>
      </tr>`).join('') || `<tr><td colspan="4" class="empty">Belum ada output di videos/final/.</td></tr>`;
    const options = (d.ready || []).map(r => `<option value="${esc(r.name)}">${esc(r.name)}</option>`).join('')
      || '<option value="">(belum ada video ready)</option>';
    const selected = (d.ready && d.ready[0] && d.ready[0].name) ? d.ready[0].name : '';

    $('page-hook').innerHTML = `
      <div class="flex items-end justify-between gap-4 mb-6">
        <div>
          <p class="font-display text-display-md">${esc(t('hook.heading'))}</p>
          <p class="mt-1 font-body text-body-md text-light-on-surface-muted dark:text-dark-on-surface-muted">${esc(t('hook.subtitle'))}</p>
        </div>
        <div class="flex gap-2">
          <button class="btn-ghost" data-action="open-ready"><span class="material-symbols-outlined text-[16px]">folder_open</span>Ready</button>
          <button class="btn-ghost" data-action="open-final"><span class="material-symbols-outlined text-[16px]">folder_open</span>Final</button>
        </div>
      </div>

      <div class="grid grid-cols-12 gap-4">
        <div class="col-span-7">
          ${panel(t('hook.editor'), t('hook.editor_sub'), `
            <div class="space-y-4">
              <div>
                <label class="field-label" for="hook-target">${esc(t('hook.target'))}</label>
                <div class="flex gap-2">
                  <select id="hook-target" class="select mono">${options}</select>
                  <button class="btn-ghost" data-action="refresh-hook"><span class="material-symbols-outlined text-[16px]">refresh</span>${esc(t('common.refresh'))}</button>
                </div>
              </div>
              <div>
                <label class="field-label" for="hook-text">${esc(t('hook.text'))}</label>
                <textarea id="hook-text" class="textarea" placeholder="Tulis hook singkat..."></textarea>
                <p class="small-note mt-2">Tip: singkat, kontras, aman di area atas. Emoji didukung (render PNG overlay).</p>
              </div>
              <div class="flex gap-2">
                <button class="btn-primary" data-busy-disable data-action="apply-hook"><span class="material-symbols-outlined text-[18px]">title</span>${esc(t('hook.apply'))}</button>
                <button class="btn-ghost" data-action="open-final2"><span class="material-symbols-outlined text-[16px]">folder_open</span>${esc(t('common.open'))} final</button>
              </div>
            </div>
          `)}
        </div>
        <div class="col-span-5">
          ${panel(t('hook.ready_videos'), 'videos/final/', `
            <div class="table-wrap max-h-[420px] overflow-auto border border-light-outline dark:border-dark-outline rounded">
              <table class="w-full text-left text-body-sm">
                <thead class="sticky-th bg-light-surface-elevated dark:bg-dark-surface-elevated text-light-on-surface-muted dark:text-dark-on-surface-muted">
                  <tr><th class="px-3 py-2">${esc(t('fetch.status'))}</th><th class="px-3 py-2">${esc(t('fetch.file'))}</th><th class="px-3 py-2">${esc(t('fetch.size'))}</th><th class="px-3 py-2">${esc(t('fetch.modified'))}</th></tr>
                </thead>
                <tbody class="bg-light-surface dark:bg-dark-surface">${readyRows}</tbody>
              </table>
            </div>
          `)}
        </div>
        <div class="col-span-12">
          ${panel(t('hook.final_outputs'), 'videos/final/', `
            <div class="table-wrap max-h-[260px] overflow-auto border border-light-outline dark:border-dark-outline rounded">
              <table class="w-full text-left text-body-sm">
                <thead class="sticky-th bg-light-surface-elevated dark:bg-dark-surface-elevated text-light-on-surface-muted dark:text-dark-on-surface-muted">
                  <tr><th class="px-3 py-2">Status</th><th class="px-3 py-2">File</th><th class="px-3 py-2">Size</th><th class="px-3 py-2">Modified</th></tr>
                </thead>
                <tbody class="bg-light-surface dark:bg-dark-surface">${finalRows}</tbody>
              </table>
            </div>
          `)}
        </div>
      </div>`;
    const sel = $('hook-target');
    if (selected) sel.value = selected;
    bindHookActions();
  }

  function bindHookActions() {
    const p = $('page-hook');
    p.querySelector('[data-action="open-ready"]').addEventListener('click', () => openPath('ready'));
    p.querySelector('[data-action="open-final"]').addEventListener('click', () => openPath('final'));
    p.querySelector('[data-action="open-final2"]').addEventListener('click', () => openPath('final'));
    p.querySelector('[data-action="refresh-hook"]').addEventListener('click', loadHook);
    p.querySelector('[data-action="apply-hook"]').addEventListener('click', async () => {
      const target = $('hook-target').value;
      const text = $('hook-text').value;
      if (!target) { toast(t('toast.select_ready'), 'warn'); return; }
      if (!text.trim()) { toast(t('toast.empty_hook'), 'warn'); return; }
      await runAction(() => apiCall('run_hook', target, text));
      await loadHook();
    });
  }
  async function loadUpload() {
    const d = await apiCall('get_upload_data');
    state.upload = d; state.job = d.job || state.job;
    const targets = d.targets || [];
    const options = ['<option value="auto">(auto: next pending ready/final)</option>']
      .concat(targets.map(t => {
        const mark = t.uploaded_at ? ' [UPLOADED]' : '';
        return `<option value="${esc(t.label)}">${esc(t.label)}${mark}</option>`;
      })).join('');
    const rows = targets.map(t => `
      <tr class="border-b border-light-outline/60 dark:border-dark-outline/60">
        <td class="px-3 py-2">${t.uploaded_at ? badge('uploaded') : badge('ready')}</td>
        <td class="px-3 py-2 mono text-[12px]">${esc(t.label)}</td>
        <td class="px-3 py-2">${esc(t.size)}</td>
        <td class="px-3 py-2 muted-cell">${esc(t.mtime)}</td>
        <td class="px-3 py-2 mono text-[11px] muted-cell">${esc(t.uploaded_at || '-')}</td>
      </tr>`).join('') || `<tr><td colspan="5" class="empty">Tidak ada video final/ready.</td></tr>`;

    $('page-upload').innerHTML = `
      <div class="flex items-end justify-between gap-4 mb-6">
        <div>
          <p class="font-display text-display-md">${esc(t('upload.heading'))}</p>
          <p class="mt-1 font-body text-body-md text-light-on-surface-muted dark:text-dark-on-surface-muted">${esc(t('upload.subtitle'))}</p>
        </div>
        <div class="flex gap-2">
          <button class="btn-ghost" data-action="open-final"><span class="material-symbols-outlined text-[16px]">folder_open</span>Final</button>
          <button class="btn-ghost" data-action="open-ready"><span class="material-symbols-outlined text-[16px]">folder_open</span>Ready</button>
        </div>
      </div>

      <div class="grid grid-cols-12 gap-4">
        <div class="col-span-7">
          ${panel(t('upload.control'), t('upload.subtitle'), `
            <div class="space-y-4">
              <div class="rounded border border-light-warning/40 dark:border-dark-warning/40 bg-light-warning/5 dark:bg-dark-warning/5 px-3 py-2 text-body-sm text-light-warning dark:text-dark-warning">
                <span class="font-semibold">Optional.</span> 3-hour cooldown antar upload (kecuali override).
              </div>
              <div>
                <label class="field-label" for="upload-target">${esc(t('upload.target'))}</label>
                <select id="upload-target" class="select mono">${options}</select>
              </div>
              <label class="inline-flex items-center gap-2 text-body-sm text-light-on-surface dark:text-dark-on-surface">
                <input id="upload-no-cooldown" type="checkbox" class="w-4 h-4">
                Override cooldown (<span class="mono">--no-cooldown</span>)
              </label>
              <div class="flex gap-2">
                <button class="btn-primary" data-busy-disable data-action="run-upload"><span class="material-symbols-outlined text-[18px]">upload</span>${esc(t('upload.run'))}</button>
                <button class="btn-ghost" data-action="refresh-upload"><span class="material-symbols-outlined text-[16px]">refresh</span>${esc(t('common.refresh'))}</button>
              </div>
              <p class="small-note">Butuh OAuth YouTube di <span class="mono">config/</span> (client_secret/token). Jangan commit rahasia. Riwayat "uploaded" di sini berdasarkan state lokal.</p>
            </div>
          `)}
        </div>
        <div class="col-span-5">
          ${panel(t('upload.status'), t('dashboard.uploaded_note'), `
            <div class="space-y-2 text-body-sm">
              <div class="flex justify-between"><span class="small-note">Final clips</span><span class="font-semibold">${esc((d.counts||{}).final ?? 0)}</span></div>
              <div class="flex justify-between"><span class="small-note">Ready clips</span><span class="font-semibold">${esc((d.counts||{}).ready ?? 0)}</span></div>
              <div class="flex justify-between"><span class="small-note">Local uploaded records</span><span class="font-semibold">${esc((d.counts||{}).uploaded ?? 0)}</span></div>
              <div class="flex justify-between gap-4"><span class="small-note">Last upload (state)</span><span class="mono text-right">${esc(fmtAgo(d.last_upload_at))}</span></div>
            </div>
          `)}
        </div>
        <div class="col-span-12">
          ${panel(t('upload.targets'), t('upload.subtitle'), `
            <div class="table-wrap max-h-[340px] overflow-auto border border-light-outline dark:border-dark-outline rounded">
              <table class="w-full text-left text-body-sm">
                <thead class="sticky-th bg-light-surface-elevated dark:bg-dark-surface-elevated text-light-on-surface-muted dark:text-dark-on-surface-muted">
                  <tr><th class="px-3 py-2">${esc(t('fetch.status'))}</th><th class="px-3 py-2">${esc(t('upload.target'))}</th><th class="px-3 py-2">${esc(t('fetch.size'))}</th><th class="px-3 py-2">${esc(t('fetch.modified'))}</th><th class="px-3 py-2">${esc(t('dashboard.last_upload'))}</th></tr>
                </thead>
                <tbody class="bg-light-surface dark:bg-dark-surface">${rows}</tbody>
              </table>
            </div>
          `)}
        </div>
      </div>`;
    bindUploadActions();
  }

  function bindUploadActions() {
    const p = $('page-upload');
    p.querySelector('[data-action="open-final"]').addEventListener('click', () => openPath('final'));
    p.querySelector('[data-action="open-ready"]').addEventListener('click', () => openPath('ready'));
    p.querySelector('[data-action="refresh-upload"]').addEventListener('click', loadUpload);
    p.querySelector('[data-action="run-upload"]').addEventListener('click', async () => {
      const target = $('upload-target').value;
      const noCooldown = $('upload-no-cooldown').checked;
      await runAction(() => apiCall('run_upload', target, noCooldown));
      await loadUpload();
    });
  }
  async function loadLogs() {
    const d = await apiCall('get_logs');
    state.logs = d; state.job = d.job || state.job;
    const lines = (d.pipeline_log || '').split(/\r?\n/);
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
      <div class="grid grid-cols-12 gap-4">
        <div class="col-span-12">
          ${panel(t('logs.pipeline'), `<span class="mono">${esc(d.log_path || '')}</span>`, `
            <div class="flex flex-wrap items-center gap-2 mb-3">
              <span class="small-note mr-2">Filter:</span>
              <button class="btn-ghost" data-log-filter="all">${esc(t('logs.filter_all'))}</button>
              <button class="btn-ghost" data-log-filter="error">${esc(t('logs.filter_error'))}</button>
              <button class="btn-ghost" data-log-filter="warn">${esc(t('logs.filter_warn'))}</button>
              <button class="btn-ghost" data-log-filter="info">${esc(t('logs.filter_info'))}</button>
              <span id="log-count" class="small-note ml-auto"></span>
            </div>
            <div id="log-view" class="scroll-log max-h-[560px] overflow-auto rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background p-3"></div>
          `)}
        </div>
      </div>`;
    state._logLines = lines;
    state._logFilter = 'all';
    renderLogView();
    bindLogsActions();
  }

  function renderLogView() {
    const filter = state._logFilter || 'all';
    const lines = (state._logLines || []).filter((ln) => {
      const l = ln.toLowerCase();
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
    }).join('') || '<div class="small-note">(kosong)</div>';
    const count = $('log-count');
    if (count) count.textContent = `${lines.length} line(s)`;
    el.scrollTop = el.scrollHeight;
  }

  function bindLogsActions() {
    const p = $('page-logs');
    p.querySelector('[data-action="refresh-logs"]').addEventListener('click', loadLogs);
    p.querySelector('[data-action="open-log"]').addEventListener('click', () => openPath('pipeline_log'));
    p.querySelector('[data-action="open-logs-folder"]').addEventListener('click', () => openPath('logs'));
    p.querySelectorAll('[data-log-filter]').forEach((btn) => btn.addEventListener('click', () => {
      state._logFilter = btn.dataset.logFilter;
      renderLogView();
    }));
  }

  async function loadSettings() {
    const d = await apiCall('get_settings');
    state.settings = d; state.job = d.job || state.job;
    const rows = Object.entries(d.paths || {}).map(([k,v]) => `
      <tr class="border-b border-light-outline/60 dark:border-dark-outline/60">
        <td class="px-3 py-2 font-semibold text-light-on-surface dark:text-dark-on-surface">${esc(k)}</td>
        <td class="px-3 py-2 mono text-[12px] text-light-on-surface-muted dark:text-dark-on-surface-muted break-all">${esc(v)}</td>
      </tr>`).join('');
    const cfgPreview = d.config_preview ? `<pre class="scroll-log max-h-[260px] overflow-auto rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background p-3">${esc(JSON.stringify(d.config_preview, null, 2))}</pre>`
      : `<div class="small-note">config.json belum ada / tidak terbaca.</div>`;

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
          `)}
          ${panel(t('settings.paths'), t('settings.subtitle'), `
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
          ${panel(t('settings.env'), t('settings.subtitle'), `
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
  }

  function bindSettingsActions() {
    const p = $('page-settings');
    p.querySelector('#settings-language').addEventListener('change', async (e) => {
      await setLanguage(e.target.value);
      await loadSettings();
    });
    p.querySelector('[data-action="refresh-settings"]').addEventListener('click', loadSettings);
    p.querySelector('[data-action="open-config"]').addEventListener('click', () => openPath('config'));
    p.querySelector('[data-action="open-base"]').addEventListener('click', () => openPath('base'));
    p.querySelector('[data-action="open-app-log"]').addEventListener('click', () => openPath('app_log'));
  }
  async function runAction(fn) {
    if (state.busy) { toast(t('toast.busy'), 'warn'); return; }
    try {
      const r = await fn();
      if (!r || r.ok === false) {
        toast(r?.error || 'Gagal menjalankan aksi.', 'error');
        return r;
      }
      toast(t('toast.job_started', { name: r.name || 'Job' }), 'info');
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
          toast(ok
            ? t('toast.job_done', { name: payload.name || 'Job' })
            : t('toast.job_failed', { name: payload.name || 'Job', code: payload.exit_code }), ok ? 'success' : 'error');
          await refreshCurrent();
        }
      }
      if (wasBusy && !snap.busy && !events.some(e => e && e[0] === 'done')) {
        await refreshCurrent();
      }
    } catch (e) {
      // ignore transient polling errors during startup
    }
  }

  function bindGlobal() {
    $('theme-dark').addEventListener('click', async () => { setTheme('dark'); try { await apiCall('set_theme', 'dark'); } catch {} });
    $('theme-light').addEventListener('click', async () => { setTheme('light'); try { await apiCall('set_theme', 'light'); } catch {} });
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
        if (window.pywebview?.api) return true;
        await new Promise(r => setTimeout(r, 100));
      }
      return !!window.pywebview?.api;
    };
    const ok = await waitApi();
    if (!ok) {
      $('page-dashboard').innerHTML = panel('Error', null, `<p class="text-light-error dark:text-dark-error">${esc(t('toast.api_missing'))}</p>`);
      return;
    }
    try {
      state.boot = await apiCall('get_bootstrap');
      setTheme(state.boot.theme || 'dark');
      state.language = state.boot.language === 'id' ? 'id' : 'en';
      state.video_orientation = state.boot.video_orientation === 'horizontal' ? 'horizontal' : 'vertical';
      await setLanguage(state.language);
    } catch (e) {
      toast('Gagal memuat bootstrap.', 'error');
    }
    window.__romanOpenPreview = async (target) => {
      try {
        await apiCall('open_preview_window', target);
      } catch (e) {
        console.error(e);
      }
    };
    await goPage('dashboard');
    if (window.__romanBootPreview) {
      const target = window.__romanBootPreview;
      window.__romanBootPreview = null;
      window.__romanOpenPreview(target);
    }
    state.pollTimer = setInterval(pollJob, 1500);
  }

  window.addEventListener('DOMContentLoaded', boot);
})();
