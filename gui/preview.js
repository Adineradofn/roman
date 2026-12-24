(() => {
  const state = {
    data: null,
    target: '',
    margin: 680,
    background: 'blur',
    applying: false,
    seeking: false,
    loadSeq: 0,
    drawHandle: 0,
    language: 'en',
  };

  const i18n = {
    en: {
      'title': 'Preview',
      'idle': 'Idle',
      'running': 'Rendering...',
      'done': 'Done',
      'error': 'Error',
      'loading': 'Loading preview...',
      'refresh': 'Refresh',
      'play': 'Play',
      'pause': 'Pause',
      'mute': 'Mute',
      'unmute': 'Unmute',
      'apply': 'Apply / Render',
      'no_video': 'No video yet. Cut a clip on the Process page first.',
      'no_subs': 'This clip has no subtitles.',
      'cues': '{count} subtitle(s)',
      'rendered': 'Saved to videos/ready/.',
      'apply_error': 'Apply failed: {error}',
      'load_error': 'Could not load this video. {error}',
      'restart': 'Roman was updated while it was open. Close all Roman windows and open it again.',
      'play_error': 'Could not play this video: {error}',
      'look_title': 'Subtitle & Background',
      'look_note': 'Changes show right away. Apply creates the finished video in videos/ready/.',
      'locked_note': 'This is a finished video, so it can only be watched. To adjust it, select its raw clip on the Process page and run Process Selected.',
      'margin_title': 'Subtitle Position',
      'background_title': 'Background',
      'group_cut': 'Adjustable (cut)',
      'group_ready': 'Finished (ready)',
      'group_final': 'Finished (final)',
      'high': 'High',
      'middle': 'Middle',
      'low': 'Low',
      'default': 'Default (680)',
      'background_blur': 'Blurred bars',
      'background_keep': 'Black bars',
      'background_none': 'Crop to fill',
    },
    id: {
      'title': 'Pratinjau',
      'idle': 'Siaga',
      'running': 'Merender...',
      'done': 'Selesai',
      'error': 'Error',
      'loading': 'Memuat pratinjau...',
      'refresh': 'Segarkan',
      'play': 'Putar',
      'pause': 'Jeda',
      'mute': 'Bisukan',
      'unmute': 'Bunyikan',
      'apply': 'Terapkan / Render',
      'no_video': 'Belum ada video. Potong clip di halaman Proses dulu.',
      'no_subs': 'Clip ini tidak punya subtitle.',
      'cues': '{count} subtitle',
      'rendered': 'Disimpan ke videos/ready/.',
      'apply_error': 'Gagal menerapkan: {error}',
      'load_error': 'Video ini tidak bisa dimuat. {error}',
      'restart': 'Roman diperbarui saat masih terbuka. Tutup semua jendela Roman lalu buka lagi.',
      'play_error': 'Video ini tidak bisa diputar: {error}',
      'look_title': 'Subtitle & Latar Belakang',
      'look_note': 'Perubahan langsung terlihat. Terapkan membuat video jadi di videos/ready/.',
      'locked_note': 'Ini video jadi, hanya bisa ditonton. Untuk mengubahnya, pilih clip raw di halaman Proses lalu klik Proses Terpilih.',
      'margin_title': 'Posisi Subtitle',
      'background_title': 'Latar Belakang',
      'group_cut': 'Bisa diatur (cut)',
      'group_ready': 'Video jadi (ready)',
      'group_final': 'Video jadi (final)',
      'high': 'Atas',
      'middle': 'Tengah',
      'low': 'Bawah',
      'default': 'Default (680)',
      'background_blur': 'Bar blur',
      'background_keep': 'Bar hitam',
      'background_none': 'Potong penuh layar',
    },
  };

  const FRAME_HEIGHT = 1920;
  const ARIAL_LINE = (1854 + 434) / 2048;
  const ARIAL_DESCENT = 434 / 2048;

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  const t = (key, vars = {}) => {
    let s = (i18n[state.language] || i18n.en)[key] || i18n.en[key] || key;
    for (const [k, v] of Object.entries(vars)) s = s.replaceAll(`{${k}}`, String(v));
    return s;
  };
  const video = () => $('preview-video');

  function setStatus(text, kind = 'pending') {
    const el = $('preview-status');
    el.className = `status-chip chip-${kind}`;
    el.textContent = text;
  }

  function toast(msg, kind = 'info') {
    const el = document.createElement('div');
    el.className = `toast ${kind}`;
    el.textContent = msg;
    $('toast-wrap').appendChild(el);
    setTimeout(() => { el.style.opacity = '0'; setTimeout(() => el.remove(), 180); }, 3200);
  }

  async function apiCall(name, ...args) {
    const api = window.pywebview?.api;
    if (!api || typeof api[name] !== 'function') throw new Error('Python API belum siap.');
    return await api[name](...args);
  }

  function clock(seconds) {
    const total = Math.max(0, Math.floor(Number(seconds) || 0));
    return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, '0')}`;
  }

  function applyLabels() {
    $('preview-title').textContent = t('title');
    $('btn-refresh').innerHTML = `<span class="material-symbols-outlined text-[16px]">refresh</span>${esc(t('refresh'))}`;
    $('btn-apply').innerHTML = `<span class="material-symbols-outlined text-[18px]">check</span>${esc(t('apply'))}`;
    $('look-title').textContent = t('look_title');
    $('margin-title').textContent = t('margin_title');
    $('background-title').textContent = t('background_title');
    $('preview-background').innerHTML = ['blur', 'keep', 'none']
      .map((key) => `<option value="${key}">${esc(t(`background_${key}`))}</option>`).join('');
    for (const key of ['high', 'middle', 'low', 'default']) {
      document.querySelector(`[data-margin="preset-${key}"]`).textContent = t(key);
    }
    updatePlayButton();
    updateMuteButton();
  }

  function updatePlayButton() {
    const playing = !video().paused && !video().ended;
    $('btn-play').innerHTML = `<span class="material-symbols-outlined text-[20px]">${playing ? 'pause' : 'play_arrow'}</span><span>${esc(t(playing ? 'pause' : 'play'))}</span>`;
  }

  function updateMuteButton() {
    const muted = video().muted;
    $('btn-mute').innerHTML = `<span class="material-symbols-outlined text-[18px]">${muted ? 'volume_off' : 'volume_up'}</span>`;
    $('btn-mute').setAttribute('aria-label', t(muted ? 'unmute' : 'mute'));
  }

  function updateTime() {
    const v = video();
    const length = Number.isFinite(v.duration) ? v.duration : 0;
    if (!state.seeking) $('preview-seek').value = String(v.currentTime);
    $('preview-seek-label').textContent = `${clock(v.currentTime)} / ${clock(length)}`;
  }

  function drawSubtitle(ctx, scale, width, height) {
    const d = state.data;
    const now = video().currentTime;
    const burst = (d.bursts || []).find((b) => now >= b.start && now < b.end);
    if (!burst) return;
    const size = d.font_size * scale;
    const em = size / ARIAL_LINE;
    const margin = d.height === FRAME_HEIGHT ? state.margin : Math.max(40, Math.round(state.margin * d.height / FRAME_HEIGHT));
    ctx.font = `bold ${em}px Arial, sans-serif`;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'alphabetic';
    ctx.lineJoin = 'round';
    ctx.lineWidth = 4 * scale;
    ctx.strokeStyle = '#000';
    ctx.fillStyle = '#fff';
    const limit = width - 40 * scale;
    const words = String(burst.text).split(' ');
    let lines = [burst.text];
    if (words.length > 1 && ctx.measureText(burst.text).width > limit) {
      let best = Infinity;
      for (let i = 1; i < words.length; i++) {
        const pair = [words.slice(0, i).join(' '), words.slice(i).join(' ')];
        const widest = Math.max(...pair.map((line) => ctx.measureText(line).width));
        if (widest < best) { best = widest; lines = pair; }
      }
    }
    lines.forEach((line, i) => {
      const y = height - margin * scale - ARIAL_DESCENT * em - (lines.length - 1 - i) * size;
      ctx.strokeText(line, width / 2, y);
      ctx.fillText(line, width / 2, y);
    });
  }

  function draw() {
    const v = video();
    const d = state.data;
    if (!d || v.readyState < 2 || !v.videoWidth) return;
    const canvas = $('preview-canvas');
    const frameW = d.editable ? d.width : v.videoWidth;
    const frameH = d.editable ? d.height : v.videoHeight;
    const scale = Math.min(1, 960 / Math.max(frameW, frameH));
    const width = Math.round(frameW * scale);
    const height = Math.round(frameH * scale);
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }
    const ctx = canvas.getContext('2d');
    const place = (ratio, grow = 0) => {
      const w = v.videoWidth * ratio + grow * 2;
      const h = v.videoHeight * ratio + grow * 2;
      ctx.drawImage(v, (width - w) / 2, (height - h) / 2, w, h);
    };
    const fit = Math.min(width / v.videoWidth, height / v.videoHeight);
    const fill = Math.max(width / v.videoWidth, height / v.videoHeight);
    ctx.filter = 'none';
    ctx.fillStyle = '#000';
    ctx.fillRect(0, 0, width, height);
    if (!d.editable) {
      place(fit);
    } else if (state.background === 'none') {
      place(fill);
    } else {
      if (state.background === 'blur') {
        const blur = 20 * scale;
        ctx.filter = `blur(${blur}px)`;
        place(fill, blur * 2);
        ctx.filter = 'none';
      }
      place(fit);
    }
    if (d.editable) drawSubtitle(ctx, scale, width, height);
    canvas.classList.remove('hidden');
    $('preview-placeholder').classList.add('hidden');
  }

  function drawLoop() {
    cancelAnimationFrame(state.drawHandle);
    const step = () => {
      draw();
      updateTime();
      if (!video().paused && !video().ended) state.drawHandle = requestAnimationFrame(step);
    };
    step();
  }

  async function togglePlay() {
    const v = video();
    if ($('btn-play').disabled) return;
    if (!v.paused && !v.ended) { v.pause(); return; }
    try {
      await v.play();
    } catch (e) {
      if (e.name !== 'AbortError') toast(t('play_error', { error: e.message || e }), 'error');
    }
  }

  function setPlayable(enabled) {
    $('btn-play').disabled = !enabled;
    $('preview-seek').disabled = !enabled;
  }

  function showPlaceholder(text) {
    $('preview-canvas').classList.add('hidden');
    $('preview-placeholder').classList.remove('hidden');
    $('preview-placeholder').textContent = text;
  }

  function unloadVideo() {
    const v = video();
    v.pause();
    v.removeAttribute('src');
    v.load();
    setPlayable(false);
  }

  function loadVideo(url) {
    const v = video();
    const seq = ++state.loadSeq;
    v.pause();
    setPlayable(false);
    showPlaceholder(t('loading'));
    v.onloadeddata = () => {
      if (seq !== state.loadSeq) return;
      $('preview-seek').max = String(v.duration || 0);
      setPlayable(true);
      const first = state.data.bursts?.[0];
      if (first) v.currentTime = (first.start + first.end) / 2;
      draw();
      updateTime();
    };
    v.onerror = () => {
      if (seq !== state.loadSeq || !v.getAttribute('src')) return;
      showPlaceholder(t('load_error', { error: v.error?.message || '' }));
    };
    v.src = url;
    v.load();
  }

  function setControls() {
    const editable = !!state.data?.editable;
    const locked = !editable || state.applying;
    $('preview-margin').disabled = locked;
    $('preview-background').disabled = locked;
    $('btn-apply').disabled = locked;
    $('preview-target').disabled = state.applying;
    $('btn-refresh').disabled = state.applying;
    document.querySelectorAll('[data-margin]').forEach((btn) => { btn.disabled = locked; });
  }

  function setMargin(value) {
    state.margin = value;
    $('preview-margin').value = String(value);
    $('preview-margin-label').textContent = String(value);
    draw();
  }

  async function loadData(target = state.target, keepLook = false) {
    try {
      const boot = await apiCall('get_bootstrap');
      state.language = boot.language === 'id' ? 'id' : 'en';
      document.documentElement.lang = state.language;
      document.documentElement.classList.toggle('dark', boot.theme !== 'light');
      applyLabels();
      const d = await apiCall('get_preview_data', target);
      if (d?.ok === false) throw new Error(d.error || t('load_error', { error: '' }));
      if (d.clips?.length && !d.video_url) {
        state.data = null;
        state.loadSeq++;
        unloadVideo();
        setControls();
        showPlaceholder(t('restart'));
        setStatus(t('error'), 'failed');
        return;
      }
      state.data = d;
      if (!d.clips.length) {
        state.data = null;
        state.target = '';
        state.loadSeq++;
        unloadVideo();
        showPlaceholder(t('no_video'));
        $('preview-target').innerHTML = '<option value="">-</option>';
        $('preview-note').textContent = '';
        setControls();
        setStatus(t('idle'), 'pending');
        return;
      }
      state.target = d.target;
      $('preview-target').innerHTML = ['cut', 'ready', 'final'].map((folder) => {
        const items = d.clips.filter((c) => c.folder === folder);
        if (!items.length) return '';
        return `<optgroup label="${esc(t(`group_${folder}`))}">${items.map((c) => `<option value="${esc(c.id)}" ${c.id === d.target ? 'selected' : ''}>${esc(c.name)}</option>`).join('')}</optgroup>`;
      }).join('');
      $('preview-margin').min = d.margin_min;
      $('preview-margin').max = d.margin_max;
      if (!keepLook) {
        state.background = d.background;
        setMargin(d.margin_v);
      }
      $('preview-background').value = state.background;
      $('look-note').textContent = t(d.editable ? 'look_note' : 'locked_note');
      $('preview-note').textContent = !d.editable ? '' : d.bursts.length ? t('cues', { count: d.bursts.length }) : t('no_subs');
      setControls();
      setStatus(t('idle'), 'ready');
      loadVideo(d.video_url);
    } catch (e) {
      setStatus(t('error'), 'failed');
      toast(String(e.message || e), 'error');
    }
  }

  function marginPreset(kind) {
    const max = state.data?.margin_max || 1880;
    if (kind === 'preset-high') return Math.round(max * 0.62);
    if (kind === 'preset-middle') return Math.round(max * 0.42);
    if (kind === 'preset-low') return Math.round(max * 0.22);
    return 680;
  }

  async function applyLook() {
    if (state.applying || !state.data?.editable) return;
    state.applying = true;
    setControls();
    setStatus(t('running'), 'running');
    try {
      const r = await apiCall('apply_preview', state.target, state.margin, state.background);
      if (r?.ok === false) throw new Error(r.error || '');
      toast(t('rendered'), 'success');
      setStatus(t('done'), 'ready');
      state.applying = false;
      const d = await apiCall('get_preview_data', state.target);
      if (d?.ok && !d.clips.some((c) => c.id === r.output)) throw new Error(t('load_error', { error: '' }));
      const position = video().currentTime;
      const playing = !video().paused;
      await loadData(state.target, true);
      video().addEventListener('loadeddata', () => {
        video().currentTime = position;
        if (playing) video().play().catch(() => {});
      }, { once: true });
    } catch (e) {
      toast(t('apply_error', { error: e.message || e }), 'error');
      setStatus(t('error'), 'failed');
    } finally {
      state.applying = false;
      setControls();
    }
  }

  function bind() {
    const v = video();
    v.addEventListener('play', () => { updatePlayButton(); drawLoop(); });
    v.addEventListener('pause', () => { updatePlayButton(); draw(); updateTime(); });
    v.addEventListener('ended', updatePlayButton);
    v.addEventListener('seeked', () => { draw(); updateTime(); });
    v.addEventListener('volumechange', updateMuteButton);
    $('btn-play').addEventListener('click', togglePlay);
    $('preview-canvas').addEventListener('click', togglePlay);
    $('btn-mute').addEventListener('click', () => { v.muted = !v.muted; });
    $('btn-refresh').addEventListener('click', () => loadData());
    $('btn-apply').addEventListener('click', applyLook);
    $('preview-target').addEventListener('change', (e) => loadData(e.target.value, true));
    $('preview-seek').addEventListener('input', (e) => {
      state.seeking = true;
      v.currentTime = Number(e.target.value);
    });
    $('preview-seek').addEventListener('change', () => { state.seeking = false; });
    $('preview-margin').addEventListener('input', (e) => setMargin(Number(e.target.value)));
    $('preview-background').addEventListener('change', (e) => { state.background = e.target.value; draw(); });
    document.querySelectorAll('[data-margin]').forEach((btn) => btn.addEventListener('click', () => setMargin(marginPreset(btn.dataset.margin))));
    document.addEventListener('keydown', (e) => {
      if (e.code !== 'Space' || ['BUTTON', 'SELECT', 'INPUT'].includes(e.target.tagName)) return;
      e.preventDefault();
      togglePlay();
    });
  }

  async function boot() {
    bind();
    const waitApi = async () => {
      for (let i = 0; i < 50; i++) {
        if (window.pywebview?.api?.get_preview_data) return true;
        await new Promise((r) => setTimeout(r, 100));
      }
      return !!window.pywebview?.api?.get_preview_data;
    };
    if (!(await waitApi())) {
      $('preview-placeholder').textContent = 'Python API is not ready.';
      return;
    }
    await loadData(window.__romanPreviewTarget || '');
  }

  window.addEventListener('DOMContentLoaded', boot);
})();
