(() => {
  const state = {
    page: 'dashboard',
    theme: 'dark',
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

  const navItems = [
    { key: 'dashboard', label: 'Dashboard', icon: 'dashboard' },
    { key: 'fetch', label: 'Fetch', icon: 'download' },
    { key: 'process', label: 'Process', icon: 'subtitles' },
    { key: 'hook', label: 'Hook', icon: 'title' },
    { key: 'upload', label: 'Upload', icon: 'upload', badge: 'OPT' },
    { key: 'logs', label: 'Logs & Status', icon: 'terminal', sep: true },
    { key: 'settings', label: 'Settings / Paths', icon: 'folder_open' },
  ];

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
      const badgeHtml = item.badge ? `<span class="font-mono text-mono-sm text-light-on-surface-muted dark:text-dark-on-surface-muted">${esc(item.badge)}</span>` : '';
      const right = item.badge ? `<span class="flex items-center gap-gutter-md"><span class="material-symbols-outlined text-title-md ${active ? 'text-light-secondary dark:text-dark-secondary' : ''}" aria-hidden="true">${item.icon}</span><span>${esc(item.label)}</span></span>${badgeHtml}` : `<span class="material-symbols-outlined text-title-md ${active ? 'text-light-secondary dark:text-dark-secondary' : ''}" aria-hidden="true">${item.icon}</span><span>${esc(item.label)}</span>`;
      const inner = item.badge ? `<span class="flex items-center justify-between gap-gutter-sm w-full">${right}</span>` : right;
      return `${sep}<button type="button" data-nav="${item.key}" class="${cls}">${inner}</button>`;
    }).join('');
    nav.querySelectorAll('[data-nav]').forEach((btn) => btn.addEventListener('click', () => goPage(btn.dataset.nav)));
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
    text.textContent = state.busy ? `Running: ${state.job.job_name || 'job'}` : 'Idle';
    document.querySelectorAll('[data-busy-disable]').forEach((el) => { el.disabled = state.busy; });
  }

  async function refreshCurrent() {
    try {
      if (state.page === 'dashboard') await loadDashboard();
      else if (state.page === 'fetch') await loadFetch();
      else if (state.page === 'process') await loadProcess();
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
    $('page-title').textContent = item ? item.label : key;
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
      || '<div class="small-note">Belum ada aktivitas.</div>';
    $('page-dashboard').innerHTML = `
      <div class="flex items-end justify-between gap-4 mb-6">
        <div>
          <p class="font-display text-display-md text-light-on-surface dark:text-dark-on-surface">Pipeline Dashboard</p>
          <p class="mt-1 font-body text-body-md text-light-on-surface-muted dark:text-dark-on-surface-muted">Local clip automation: fetch → process → hook → (upload optional)</p>
        </div>
        <button class="btn-ghost" data-action="refresh-dashboard"><span class="material-symbols-outlined text-[16px]">refresh</span>Refresh</button>
      </div>

      <div class="grid grid-cols-4 gap-4 mb-4">
        ${statCard('Raw Clips', c.raw ?? 0, 'Fetched videos in raw folder')}
        ${statCard('Ready Clips', c.ready ?? 0, 'Processed & waiting for hook', 'text-light-secondary dark:text-dark-secondary')}
        ${statCard('Final Clips', c.final ?? 0, 'Hooked & ready for review', 'text-light-primary dark:text-dark-primary')}
        ${statCard('Uploaded', c.uploaded ?? 0, 'Local upload records')}
      </div>

      <div class="grid grid-cols-12 gap-4">
        <div class="col-span-7">
          ${panel('Recent Activity', 'Ringkasan event terbaru dari logs/pipeline.log.', `<div class="scroll-log max-h-[360px] overflow-auto">${recent}</div>`)}
        </div>
        <div class="col-span-5 flex flex-col gap-4">
          ${panel('Quick Actions', 'Aksi pipeline utama.', `
            <div class="flex flex-col gap-2">
              <button class="btn-primary justify-center" data-busy-disable data-action="run-fetch"><span class="material-symbols-outlined text-[18px]">download</span>Fetch New Clips</button>
              <button class="btn-ghost justify-center" data-busy-disable data-action="run-process"><span class="material-symbols-outlined text-[18px]">subtitles</span>Process Pending Raw</button>
              <button class="btn-ghost justify-center" data-action="open-ready"><span class="material-symbols-outlined text-[18px]">folder_open</span>Open Ready Folder</button>
            </div>
            <div class="mt-4 pt-4 border-t border-light-outline dark:border-dark-outline small-note">
              <div>Pending raw (belum ada ready): <span class="font-semibold text-light-on-surface dark:text-dark-on-surface">${esc(c.pending ?? 0)}</span></div>
              <div class="mt-1">Last upload: <span class="mono">${esc(fmtAgo(d.last_upload_at))}</span></div>
              <div class="mt-1">Upload bersifat opsional. Cooldown 3 jam dikelola upload.py.</div>
            </div>
          `)}
          ${panel('Pipeline Status', 'Status tahap berdasarkan file/state lokal.', `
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
      </tr>`).join('') || `<tr><td colspan="4" class="empty">Belum ada file di videos/raw/.</td></tr>`;

    $('page-fetch').innerHTML = `
      <div class="flex items-end justify-between gap-4 mb-6">
        <div>
          <p class="font-display text-display-md">Fetch</p>
          <p class="mt-1 font-body text-body-md text-light-on-surface-muted dark:text-dark-on-surface-muted">Ambil clip/VOD ke <span class="mono">videos/raw/</span>. Sumber manual paling aman (TwitchTracker bisa 403).</p>
        </div>
        <button class="btn-ghost" data-action="open-raw"><span class="material-symbols-outlined text-[16px]">folder_open</span>Open raw folder</button>
      </div>

      <div class="grid grid-cols-12 gap-4">
        <div class="col-span-7">
          ${panel('Manual Fetch', 'Paste satu/lebih URL (clip/VOD/YouTube). Satu per baris. Tersimpan ke config/manual_urls.txt.', `
            <label class="field-label" for="manual-urls">Video URL / Links (one per line)</label>
            <textarea id="manual-urls" class="textarea mono" placeholder="https://www.twitch.tv/.../clip/...\nhttps://www.twitch.tv/videos/...">${esc(d.manual_urls || '')}</textarea>
            <p class="small-note mt-2">Mendukung Twitch clip, Twitch VOD, dan YouTube URL. VOD diproses segment-only (tanpa download full) sesuai pipeline.</p>
            <div class="flex flex-wrap gap-2 mt-4">
              <button class="btn-primary" data-busy-disable data-action="fetch-links"><span class="material-symbols-outlined text-[18px]">download</span>Fetch Links</button>
              <button class="btn-ghost" data-action="save-urls"><span class="material-symbols-outlined text-[16px]">save</span>Save to manual_urls.txt</button>
              <button class="btn-ghost" data-action="reload-urls"><span class="material-symbols-outlined text-[16px]">refresh</span>Reload file</button>
            </div>
          `)}
        </div>
        <div class="col-span-5 flex flex-col gap-4">
          ${panel('Actions', 'Aksi fetch/scan otomatis.', `
            <div class="flex flex-col gap-2">
              <button class="btn-ghost justify-center" data-busy-disable data-action="scan-channel"><span class="material-symbols-outlined text-[16px]">travel_explore</span>Scan Channel (fetch.py)</button>
              <button class="btn-ghost justify-center" data-busy-disable data-action="find-moments"><span class="material-symbols-outlined text-[16px]">auto_awesome</span>Find Moments (first URL)</button>
              <button class="btn-ghost justify-center" data-action="open-manual"><span class="material-symbols-outlined text-[16px]">description</span>Open config folder</button>
            </div>
          `)}
          ${panel('Quick Note', null, `
            <ul class="text-body-sm text-light-on-surface-muted dark:text-dark-on-surface-muted space-y-2 list-disc pl-5">
              <li>Scrape TwitchTracker bisa HTTP 403; fallback manual_urls.txt.</li>
              <li>Fetch menyimpan ke <span class="mono">videos/raw/</span> dan update state.</li>
              <li>Duplikat URL/clip yang sudah ada akan dilewati.</li>
            </ul>
          `)}
        </div>
        <div class="col-span-12">
          ${panel('Raw Clips', `File di videos/raw/ (${(d.raw_files||[]).length})`, `
            <div class="table-wrap max-h-[360px] overflow-auto border border-light-outline dark:border-dark-outline rounded">
              <table class="w-full text-left text-body-sm">
                <thead class="sticky-th bg-light-surface-elevated dark:bg-dark-surface-elevated text-light-on-surface-muted dark:text-dark-on-surface-muted">
                  <tr>
                    <th class="px-3 py-2 font-semibold">File</th>
                    <th class="px-3 py-2 font-semibold">Size</th>
                    <th class="px-3 py-2 font-semibold">Modified</th>
                    <th class="px-3 py-2 font-semibold">Status</th>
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
    p.querySelector('[data-action="open-raw"]').addEventListener('click', () => openPath('raw'));
    p.querySelector('[data-action="open-manual"]').addEventListener('click', () => openPath('config'));
    p.querySelector('[data-action="save-urls"]').addEventListener('click', async () => {
      try {
        const r = await apiCall('save_manual_urls', $('manual-urls').value);
        toast(`Tersimpan (${r.count} URL).`, 'success');
      } catch (e) { toast(String(e.message || e), 'error'); }
    });
    p.querySelector('[data-action="reload-urls"]').addEventListener('click', async () => {
      try {
        const r = await apiCall('load_manual_urls');
        if (r.ok) { $('manual-urls').value = r.text || ''; toast('manual_urls.txt dimuat.', 'success'); }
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
      if (!first) { toast('Tempel URL dulu (baris pertama dipakai).', 'warn'); return; }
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
      </tr>`).join('') || `<tr><td colspan="4" class="empty">Tidak ada file di videos/raw/.</td></tr>`;
    const options = ['<option value="all">Semua raw pending</option>']
      .concat((d.rows || []).map(r => `<option value="${esc(r.name)}">${esc(r.name)} (${esc(r.status)})</option>`)).join('');
    const c = d.counts || {};
    $('page-process').innerHTML = `
      <div class="flex items-end justify-between gap-4 mb-6">
        <div>
          <p class="font-display text-display-md">Process</p>
          <p class="mt-1 font-body text-body-md text-light-on-surface-muted dark:text-dark-on-surface-muted">Decode audio ffmpeg → transcribe/translate faster-whisper → render 1080x1920 + ASS burst subtitles.</p>
        </div>
        <div class="flex gap-2">
          <button class="btn-ghost" data-action="open-raw"><span class="material-symbols-outlined text-[16px]">folder_open</span>Raw</button>
          <button class="btn-ghost" data-action="open-ready"><span class="material-symbols-outlined text-[16px]">folder_open</span>Ready</button>
        </div>
      </div>

      <div class="grid grid-cols-12 gap-4">
        <div class="col-span-4">
          ${panel('Processing Status', 'Raw/ready queue overview.', `
            <div class="space-y-2">
              <div class="flex items-center justify-between"><span class="small-note">Pending (raw belum ready)</span><span class="font-semibold text-light-on-surface dark:text-dark-on-surface">${esc(c.pending ?? 0)}</span></div>
              <div class="flex items-center justify-between"><span class="small-note">Ready</span><span class="font-semibold text-light-secondary dark:text-dark-secondary">${esc(c.ready ?? 0)}</span></div>
              <div class="flex items-center justify-between"><span class="small-note">Raw total</span><span class="font-semibold">${esc(c.raw ?? 0)}</span></div>
            </div>
            <p class="small-note mt-4">Idempotent: clip dianggap siap hanya jika <span class="mono">videos/ready/&lt;id&gt;.mp4</span> ada & size &gt; 0.</p>
          `)}
        </div>
        <div class="col-span-8">
          ${panel('Actions', 'Proses clip raw menjadi video vertikal siap hook.', `
            <div class="flex flex-col gap-3">
              <div class="flex gap-2">
                <button class="btn-primary" data-busy-disable data-action="process-all"><span class="material-symbols-outlined text-[18px]">subtitles</span>Process All Pending</button>
                <button class="btn-ghost" data-action="refresh-process"><span class="material-symbols-outlined text-[16px]">refresh</span>Refresh</button>
              </div>
              <div>
                <label class="field-label" for="process-target">Target Raw File</label>
                <div class="flex gap-2">
                  <select id="process-target" class="select mono">${options}</select>
                  <button class="btn-ghost" data-busy-disable data-action="process-selected"><span class="material-symbols-outlined text-[16px]">play_arrow</span>Process Selected</button>
                </div>
              </div>
            </div>
          `)}
        </div>
        <div class="col-span-12">
          ${panel('Raw Queue', 'Status dibandingkan dengan file di videos/ready/.', `
            <div class="table-wrap max-h-[420px] overflow-auto border border-light-outline dark:border-dark-outline rounded">
              <table class="w-full text-left text-body-sm">
                <thead class="sticky-th bg-light-surface-elevated dark:bg-dark-surface-elevated text-light-on-surface-muted dark:text-dark-on-surface-muted">
                  <tr><th class="px-3 py-2">Status</th><th class="px-3 py-2">File</th><th class="px-3 py-2">Size</th><th class="px-3 py-2">Modified</th></tr>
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
          <p class="font-display text-display-md">Hook</p>
          <p class="mt-1 font-body text-body-md text-light-on-surface-muted dark:text-dark-on-surface-muted">Burn teks hook ke video ready dan simpan ke <span class="mono">videos/final/</span>.</p>
        </div>
        <div class="flex gap-2">
          <button class="btn-ghost" data-action="open-ready"><span class="material-symbols-outlined text-[16px]">folder_open</span>Ready</button>
          <button class="btn-ghost" data-action="open-final"><span class="material-symbols-outlined text-[16px]">folder_open</span>Final</button>
        </div>
      </div>

      <div class="grid grid-cols-12 gap-4">
        <div class="col-span-7">
          ${panel('Hook Editor', 'Pilih video ready, tulis hook text, lalu render.', `
            <div class="space-y-4">
              <div>
                <label class="field-label" for="hook-target">Target Ready Video</label>
                <div class="flex gap-2">
                  <select id="hook-target" class="select mono">${options}</select>
                  <button class="btn-ghost" data-action="refresh-hook"><span class="material-symbols-outlined text-[16px]">refresh</span>Refresh</button>
                </div>
              </div>
              <div>
                <label class="field-label" for="hook-text">Hook Text</label>
                <textarea id="hook-text" class="textarea" placeholder="Tulis hook singkat..."></textarea>
                <p class="small-note mt-2">Tip: singkat, kontras, aman di area atas. Emoji didukung (render PNG overlay).</p>
              </div>
              <div class="flex gap-2">
                <button class="btn-primary" data-busy-disable data-action="apply-hook"><span class="material-symbols-outlined text-[18px]">title</span>Apply Hook / Render</button>
                <button class="btn-ghost" data-action="open-final2"><span class="material-symbols-outlined text-[16px]">folder_open</span>Open final folder</button>
              </div>
            </div>
          `)}
        </div>
        <div class="col-span-5">
          ${panel('Ready Videos', 'Status hook berdasarkan keberadaan file di videos/final/.', `
            <div class="table-wrap max-h-[420px] overflow-auto border border-light-outline dark:border-dark-outline rounded">
              <table class="w-full text-left text-body-sm">
                <thead class="sticky-th bg-light-surface-elevated dark:bg-dark-surface-elevated text-light-on-surface-muted dark:text-dark-on-surface-muted">
                  <tr><th class="px-3 py-2">Status</th><th class="px-3 py-2">File</th><th class="px-3 py-2">Size</th><th class="px-3 py-2">Modified</th></tr>
                </thead>
                <tbody class="bg-light-surface dark:bg-dark-surface">${readyRows}</tbody>
              </table>
            </div>
          `)}
        </div>
        <div class="col-span-12">
          ${panel('Final Outputs', 'Hasil hook di videos/final/.', `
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
      if (!target) { toast('Pilih video ready dulu.', 'warn'); return; }
      if (!text.trim()) { toast('Hook text kosong.', 'warn'); return; }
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
          <p class="font-display text-display-md">Upload (Optional)</p>
          <p class="mt-1 font-body text-body-md text-light-on-surface-muted dark:text-dark-on-surface-muted">Upload ke YouTube. Default aman: opsional, cooldown 3 jam dikelola upload.py.</p>
        </div>
        <div class="flex gap-2">
          <button class="btn-ghost" data-action="open-final"><span class="material-symbols-outlined text-[16px]">folder_open</span>Final</button>
          <button class="btn-ghost" data-action="open-ready"><span class="material-symbols-outlined text-[16px]">folder_open</span>Ready</button>
        </div>
      </div>

      <div class="grid grid-cols-12 gap-4">
        <div class="col-span-7">
          ${panel('Upload Control', 'Pilih target final/ready lalu upload. Metadata/title detail ada di flow CLI upload.py bila dibutuhkan.', `
            <div class="space-y-4">
              <div class="rounded border border-light-warning/40 dark:border-dark-warning/40 bg-light-warning/5 dark:bg-dark-warning/5 px-3 py-2 text-body-sm text-light-warning dark:text-dark-warning">
                <span class="font-semibold">Optional.</span> 3-hour cooldown antar upload (kecuali override).
              </div>
              <div>
                <label class="field-label" for="upload-target">Target Video</label>
                <select id="upload-target" class="select mono">${options}</select>
              </div>
              <label class="inline-flex items-center gap-2 text-body-sm text-light-on-surface dark:text-dark-on-surface">
                <input id="upload-no-cooldown" type="checkbox" class="w-4 h-4">
                Override cooldown (<span class="mono">--no-cooldown</span>)
              </label>
              <div class="flex gap-2">
                <button class="btn-primary" data-busy-disable data-action="run-upload"><span class="material-symbols-outlined text-[18px]">upload</span>Upload Selected/Next</button>
                <button class="btn-ghost" data-action="refresh-upload"><span class="material-symbols-outlined text-[16px]">refresh</span>Refresh</button>
              </div>
              <p class="small-note">Butuh OAuth YouTube di <span class="mono">config/</span> (client_secret/token). Jangan commit rahasia. Riwayat "uploaded" di sini berdasarkan state lokal.</p>
            </div>
          `)}
        </div>
        <div class="col-span-5">
          ${panel('Status', 'Ringkasan upload lokal.', `
            <div class="space-y-2 text-body-sm">
              <div class="flex justify-between"><span class="small-note">Final clips</span><span class="font-semibold">${esc((d.counts||{}).final ?? 0)}</span></div>
              <div class="flex justify-between"><span class="small-note">Ready clips</span><span class="font-semibold">${esc((d.counts||{}).ready ?? 0)}</span></div>
              <div class="flex justify-between"><span class="small-note">Local uploaded records</span><span class="font-semibold">${esc((d.counts||{}).uploaded ?? 0)}</span></div>
              <div class="flex justify-between gap-4"><span class="small-note">Last upload (state)</span><span class="mono text-right">${esc(fmtAgo(d.last_upload_at))}</span></div>
            </div>
          `)}
        </div>
        <div class="col-span-12">
          ${panel('Final/Ready Targets', 'File yang bisa dipilih untuk upload.', `
            <div class="table-wrap max-h-[340px] overflow-auto border border-light-outline dark:border-dark-outline rounded">
              <table class="w-full text-left text-body-sm">
                <thead class="sticky-th bg-light-surface-elevated dark:bg-dark-surface-elevated text-light-on-surface-muted dark:text-dark-on-surface-muted">
                  <tr><th class="px-3 py-2">Status</th><th class="px-3 py-2">Target</th><th class="px-3 py-2">Size</th><th class="px-3 py-2">Modified</th><th class="px-3 py-2">Uploaded At</th></tr>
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
          <p class="font-display text-display-md">Logs & Status</p>
          <p class="mt-1 font-body text-body-md text-light-on-surface-muted dark:text-dark-on-surface-muted">Tail log pipeline lokal. Filter hanya tampilan (tidak mengubah file log).</p>
        </div>
        <div class="flex gap-2">
          <button class="btn-ghost" data-action="refresh-logs"><span class="material-symbols-outlined text-[16px]">refresh</span>Refresh</button>
          <button class="btn-ghost" data-action="open-log"><span class="material-symbols-outlined text-[16px]">description</span>Open log file</button>
          <button class="btn-ghost" data-action="open-logs-folder"><span class="material-symbols-outlined text-[16px]">folder_open</span>Logs folder</button>
        </div>
      </div>
      <div class="grid grid-cols-12 gap-4">
        <div class="col-span-12">
          ${panel('Pipeline Log', `<span class="mono">${esc(d.log_path || '')}</span>`, `
            <div class="flex flex-wrap items-center gap-2 mb-3">
              <span class="small-note mr-2">Filter:</span>
              <button class="btn-ghost" data-log-filter="all">All</button>
              <button class="btn-ghost" data-log-filter="error">Error</button>
              <button class="btn-ghost" data-log-filter="warn">Warning</button>
              <button class="btn-ghost" data-log-filter="info">Info</button>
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
          <p class="font-display text-display-md">Settings / Paths</p>
          <p class="mt-1 font-body text-body-md text-light-on-surface-muted dark:text-dark-on-surface-muted">Ringkasan konfigurasi & path lokal. Read-only (tanpa ubah logika pipeline).</p>
        </div>
        <button class="btn-ghost" data-action="refresh-settings"><span class="material-symbols-outlined text-[16px]">refresh</span>Refresh</button>
      </div>

      <div class="grid grid-cols-12 gap-4">
        <div class="col-span-7">
          ${panel('Paths', 'Lokasi file/folder penting.', `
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
          ${panel('Environment', 'Status runtime lokal.', `
            <div class="space-y-2 text-body-sm">
              <div class="flex justify-between gap-4"><span class="small-note">Python venv</span><span class="font-semibold ${d.python_exists ? 'text-light-success dark:text-dark-success' : 'text-light-error dark:text-dark-error'}">${d.python_exists ? 'Found' : 'Missing'}</span></div>
              <div class="mono text-[11px] break-all muted-cell">${esc(d.python_path || '')}</div>
              <div class="flex justify-between gap-4"><span class="small-note">config/config.json</span><span class="font-semibold">${d.config_exists ? 'Present' : 'Missing'}</span></div>
              <div class="flex justify-between gap-4"><span class="small-note">config/manual_urls.txt</span><span class="font-semibold">${d.manual_urls_exists ? 'Present' : 'Missing'}</span></div>
              ${d.config_error ? `<div class="text-light-error dark:text-dark-error">config error: ${esc(d.config_error)}</div>` : ''}
              ${d.state_error ? `<div class="text-light-error dark:text-dark-error">state error: ${esc(d.state_error)}</div>` : ''}
            </div>
            <div class="mt-4 flex flex-col gap-2">
              <button class="btn-ghost" data-action="open-config"><span class="material-symbols-outlined text-[16px]">folder_open</span>Open config folder</button>
              <button class="btn-ghost" data-action="open-base"><span class="material-symbols-outlined text-[16px]">folder_open</span>Open project folder</button>
              <button class="btn-ghost" data-action="open-app-log"><span class="material-symbols-outlined text-[16px]">description</span>Open app log</button>
            </div>
          `)}
          ${panel('Config Preview (secrets masked)', null, cfgPreview)}
        </div>
      </div>`;
    bindSettingsActions();
  }

  function bindSettingsActions() {
    const p = $('page-settings');
    p.querySelector('[data-action="refresh-settings"]').addEventListener('click', loadSettings);
    p.querySelector('[data-action="open-config"]').addEventListener('click', () => openPath('config'));
    p.querySelector('[data-action="open-base"]').addEventListener('click', () => openPath('base'));
    p.querySelector('[data-action="open-app-log"]').addEventListener('click', () => openPath('app_log'));
  }
  async function runAction(fn) {
    if (state.busy) { toast('Masih ada proses yang berjalan.', 'warn'); return; }
    try {
      const r = await fn();
      if (!r || r.ok === false) {
        toast(r?.error || 'Gagal menjalankan aksi.', 'error');
        return r;
      }
      toast(`${r.name || 'Job'} dimulai.`, 'info');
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
          toast(`${payload.name || 'Job'} ${ok ? 'selesai' : `gagal (exit ${payload.exit_code})`}`, ok ? 'success' : 'error');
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
      $('page-dashboard').innerHTML = panel('Error', null, '<p class="text-light-error dark:text-dark-error">pywebview API tidak tersedia.</p>');
      return;
    }
    try {
      state.boot = await apiCall('get_bootstrap');
      setTheme(state.boot.theme || 'dark');
    } catch (e) {
      toast('Gagal memuat bootstrap.', 'error');
    }
    await goPage('dashboard');
    state.pollTimer = setInterval(pollJob, 1500);
  }

  window.addEventListener('DOMContentLoaded', boot);
})();
