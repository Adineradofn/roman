(() => {
  const state = {
    data: null,
    target: '',
    margin: 680,
    background: 'blur',
    applying: false,
    seeking: false,
    loadSeq: 0,
    dataSeq: 0,
    bound: false,
    visible: false,
    lookReady: false,
    resumeAt: null,
    drawHandle: 0,
    language: '',
    captions: [],
    edited: false,
    activeCaption: -1,
    saveTimer: 0,
    resetTimer: 0,
    resetArmed: false,
    dirty: { captions: false, hook: false },
    hook: { text: '', top: 320, seconds: 0 },
    hookImage: null,
    hookDraw: 0,
    hookTimer: 0,
    drag: null,
    saving: Promise.resolve(true),
  };

  const i18n = {
    en: {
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
      'captions_title': 'Subtitles',
      'captions_hint': '{count} shown. Click a line to fix it.',
      'captions_saving': 'Saving...',
      'captions_saved': 'Saved. Apply puts it in the video.',
      'captions_failed': 'Not saved',
      'captions_reset': 'Reset',
      'captions_reset_confirm': 'Undo all edits?',
      'captions_reset_hint': 'Go back to the original transcription',
      'caption_text': 'Subtitle at {time}',
      'caption_jump': 'Go to {time}',
      'caption_remove': 'Remove this subtitle',
      'caption_restore': 'Restore this subtitle',
      'rendered': 'Saved {file}. It is now on the Ready to post page.',
      'apply_error': 'Apply failed: {error}',
      'load_error': 'Could not load this video. {error}',
      'play_error': 'Could not play this video: {error}',
      'look_title': 'Subtitle & Background',
      'look_note': 'Changes show right away. Apply creates the finished video in videos/final/.',
      'hook_title': 'Hook',
      'hook_hint': 'Optional text at the start of the video. Drag it up or down on the video to move it.',
      'hook_text': 'Hook text',
      'hook_placeholder': 'Write a short hook...',
      'hook_position': 'Hook position',
      'hook_time': 'Show the hook',
      'hook_always': 'Until the video ends',
      'hook_fade': 'Fade out after',
      'hook_unit': 'seconds',
      'hook_overlap': 'The hook overlaps the subtitles.',
      'saved': 'Saved',
      'edit_error': 'Your change was not saved: {error}',
      'locked_title': 'Finished video',
      'locked_note': 'You can only watch this one. To adjust it, select its raw clip on the Process page and run Process Selected.',
      'margin_title': 'Subtitle Position',
      'background_title': 'Background',
      'group_cut': 'Adjustable (cut)',
      'group_ready': 'Finished (ready)',
      'group_final': 'Finished (final)',
      'high': 'High',
      'middle': 'Middle',
      'low': 'Low',
      'default': 'Default',
      'background_blur': 'Blurred bars',
      'background_keep': 'Black bars',
      'background_none': 'Crop to fill',
    },
    id: {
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
      'captions_title': 'Subtitle',
      'captions_hint': '{count} tampil. Klik baris untuk memperbaiki.',
      'captions_saving': 'Menyimpan...',
      'captions_saved': 'Tersimpan. Terapkan untuk memasukkannya ke video.',
      'captions_failed': 'Belum tersimpan',
      'captions_reset': 'Reset',
      'captions_reset_confirm': 'Batalkan semua edit?',
      'captions_reset_hint': 'Kembali ke transkripsi asli',
      'caption_text': 'Subtitle di {time}',
      'caption_jump': 'Ke {time}',
      'caption_remove': 'Hapus subtitle ini',
      'caption_restore': 'Kembalikan subtitle ini',
      'rendered': '{file} tersimpan. Sekarang ada di halaman Siap Diposting.',
      'apply_error': 'Gagal menerapkan: {error}',
      'load_error': 'Video ini tidak bisa dimuat. {error}',
      'play_error': 'Video ini tidak bisa diputar: {error}',
      'look_title': 'Subtitle & Latar Belakang',
      'look_note': 'Perubahan langsung terlihat. Terapkan membuat video jadi di videos/final/.',
      'hook_title': 'Hook',
      'hook_hint': 'Teks opsional di awal video. Geser ke atas atau bawah langsung di video untuk memindahkannya.',
      'hook_text': 'Teks hook',
      'hook_placeholder': 'Tulis hook singkat...',
      'hook_position': 'Posisi hook',
      'hook_time': 'Tampilkan hook',
      'hook_always': 'Sampai video selesai',
      'hook_fade': 'Memudar setelah',
      'hook_unit': 'detik',
      'hook_overlap': 'Hook menutupi subtitle.',
      'saved': 'Tersimpan',
      'edit_error': 'Perubahan tidak tersimpan: {error}',
      'locked_title': 'Video jadi',
      'locked_note': 'Video ini hanya bisa ditonton. Untuk mengubahnya, pilih clip raw di halaman Proses lalu klik Proses Terpilih.',
      'margin_title': 'Posisi Subtitle',
      'background_title': 'Latar Belakang',
      'group_cut': 'Bisa diatur (cut)',
      'group_ready': 'Video jadi (ready)',
      'group_final': 'Video jadi (final)',
      'high': 'Atas',
      'middle': 'Tengah',
      'low': 'Bawah',
      'default': 'Default',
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
    el.hidden = kind === 'idle';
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
    $('btn-refresh').innerHTML = `<span class="material-symbols-outlined text-[16px]">refresh</span>${esc(t('refresh'))}`;
    $('btn-apply').innerHTML = `<span class="material-symbols-outlined text-[18px]">check</span>${esc(t('apply'))}`;
    $('look-title').textContent = t('look_title');
    $('look-note').textContent = t('look_note');
    $('locked-title').textContent = t('locked_title');
    $('locked-note').textContent = t('locked_note');
    $('captions-title').textContent = t('captions_title');
    $('hook-title').textContent = t('hook_title');
    $('hook-hint').textContent = t('hook_hint');
    $('hook-text-title').textContent = t('hook_text');
    $('hook-text').placeholder = t('hook_placeholder');
    $('hook-top-title').textContent = t('hook_position');
    $('hook-time-title').textContent = t('hook_time');
    $('hook-seconds-unit').textContent = t('hook_unit');
    $('hook-time').innerHTML = `<option value="always">${esc(t('hook_always'))}</option><option value="fade">${esc(t('hook_fade'))}</option>`;
    $('hook-time').value = state.hook.seconds ? 'fade' : 'always';
    armReset(false);
    $('btn-reset-captions').title = t('captions_reset_hint');
    $('margin-title').textContent = t('margin_title');
    $('background-title').textContent = t('background_title');
    $('preview-background').innerHTML = ['blur', 'keep', 'none']
      .map((key) => `<option value="${key}">${esc(t(`background_${key}`))}</option>`).join('');
    $('preview-background').value = state.background;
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
    markActiveCaption();
  }

  function captionAt(time) {
    return state.captions.findIndex((c) => !c.hidden && time >= c.start && time < c.end);
  }

  function markActiveCaption() {
    const index = captionAt(video().currentTime);
    if (index === state.activeCaption) return;
    state.activeCaption = index;
    const list = $('captions-list');
    [...list.children].forEach((row, i) => row.classList.toggle('active', i === index));
    const row = list.children[index];
    if (!row || list.contains(document.activeElement)) return;
    if (row.offsetTop < list.scrollTop || row.offsetTop + row.offsetHeight > list.scrollTop + list.clientHeight) {
      list.scrollTop = row.offsetTop - list.clientHeight / 3;
    }
  }

  function captionsNote(text) {
    const count = state.captions.filter((c) => !c.hidden).length;
    $('captions-note').textContent = text || (state.captions.length ? t('captions_hint', { count }) : t('no_subs'));
  }

  function updateCaptionRow(index) {
    const row = $('captions-list').children[index];
    const caption = state.captions[index];
    const button = row.querySelector('.caption-toggle');
    row.classList.toggle('removed', !!caption.hidden);
    button.innerHTML = `<span class="material-symbols-outlined text-[18px]">${caption.hidden ? 'undo' : 'delete'}</span>`;
    button.title = t(caption.hidden ? 'caption_restore' : 'caption_remove');
    button.setAttribute('aria-label', button.title);
  }

  function setLayout() {
    const d = state.data;
    const v = video();
    const wide = d?.editable ? d.width > d.height : v.videoWidth > v.videoHeight;
    $('preview-grid').classList.toggle('empty', !d);
    $('preview-grid').classList.toggle('wide', !!d && wide);
    $('preview-side').hidden = !d?.editable;
    $('preview-locked').hidden = !d || d.editable;
  }

  function renderClips() {
    const { clips, target } = state.data;
    $('preview-target').innerHTML = ['cut', 'ready', 'final'].map((folder) => {
      const items = clips.filter((c) => c.folder === folder);
      if (!items.length) return '';
      return `<optgroup label="${esc(t(`group_${folder}`))}">${items.map((c) => `<option value="${esc(c.id)}" ${c.id === target ? 'selected' : ''}>${esc(c.name)}</option>`).join('')}</optgroup>`;
    }).join('');
  }

  function renderCaptions() {
    setLayout();
    $('captions-list').innerHTML = state.captions.map((c, i) => {
      const time = clock(c.start);
      return `<li class="caption-row" data-index="${i}">
        <button type="button" class="caption-time" title="${esc(t('caption_jump', { time }))}">${time}</button>
        <input type="text" class="input" maxlength="80" spellcheck="false" autocomplete="off" aria-label="${esc(t('caption_text', { time }))}" value="${esc(c.text)}">
        <button type="button" class="caption-toggle"></button>
      </li>`;
    }).join('');
    state.captions.forEach((_, i) => updateCaptionRow(i));
    state.activeCaption = -1;
    captionsNote();
    markActiveCaption();
  }

  function goToCaption(index) {
    const v = video();
    const c = state.captions[index];
    if (!c || $('btn-play').disabled) return;
    v.pause();
    if (v.currentTime < c.start || v.currentTime >= c.end) v.currentTime = Math.min(c.start + 0.05, c.end);
  }

  function captionsChanged(delay = 0) {
    state.dirty.captions = true;
    captionsNote(t('captions_saving'));
    draw();
    queueSave(delay);
  }

  function queueSave(delay) {
    clearTimeout(state.saveTimer);
    state.saveTimer = setTimeout(saveEdits, delay);
  }

  function saveEdits() {
    clearTimeout(state.saveTimer);
    const dirty = state.dirty;
    if (!state.data || (!dirty.captions && !dirty.hook)) return state.saving;
    state.dirty = { captions: false, hook: false };
    const { target, version } = state.data;
    const jobs = [];
    if (dirty.captions) jobs.push(['captions', 'save_captions', state.captions.map((c) => ({ text: c.text, hidden: !!c.hidden }))]);
    if (dirty.hook) jobs.push(['hook', 'save_hook', { ...state.hook }]);
    state.saving = state.saving.then(async () => {
      let saved = true;
      for (const job of jobs) saved = (await saveEdit(target, version, ...job)) && saved;
      return saved;
    });
    return state.saving;
  }

  async function saveEdit(target, version, kind, method, value) {
    const note = kind === 'hook' ? (text) => { $('hook-note').textContent = text; } : captionsNote;
    let error = '';
    try {
      const r = await apiCall(method, target, version, value);
      if (r?.ok) {
        if (state.data?.target === target) {
          if (kind === 'captions') state.edited = r.edited;
          if (!state.dirty[kind]) note(t(kind === 'hook' ? 'saved' : 'captions_saved'));
          setControls();
        }
        return true;
      }
      error = r?.error || '';
    } catch (e) {
      error = String(e.message || e);
    }
    if (state.data?.target === target) {
      state.dirty[kind] = true;
      note(t('captions_failed'));
    }
    toast(t('edit_error', { error }), 'error');
    return false;
  }

  function hookAlpha(time) {
    const { seconds } = state.hook;
    if (!seconds || time < seconds) return 1;
    return Math.max(0, 1 - (time - seconds) / state.data.hook_fade);
  }

  function hookBox() {
    const image = state.hookImage;
    if (!image || !state.data?.editable) return null;
    const top = Math.round(state.hook.top * state.data.height / FRAME_HEIGHT) - image.pad;
    return { x: (state.data.width - image.img.width) / 2, y: top, w: image.img.width, h: image.img.height };
  }

  function drawHook(ctx, scale) {
    const box = hookBox();
    const alpha = box ? hookAlpha(video().currentTime) : 0;
    if (!alpha) return;
    ctx.globalAlpha = alpha;
    ctx.drawImage(state.hookImage.img, box.x * scale, box.y * scale, box.w * scale, box.h * scale);
    ctx.globalAlpha = 1;
  }

  function warnOverlap() {
    const box = hookBox();
    const d = state.data;
    let overlap = false;
    if (box && state.captions.some((c) => !c.hidden && (!state.hook.seconds || c.start < state.hook.seconds))) {
      const bottom = d.height - state.margin * d.height / FRAME_HEIGHT;
      overlap = box.y < bottom && box.y + box.h > bottom - d.font_size;
    }
    $('hook-warning').textContent = overlap ? t('hook_overlap') : '';
  }

  async function redrawHook() {
    const seq = ++state.hookDraw;
    let next = null;
    try {
      const r = await apiCall('draw_hook', state.hook.text);
      if (!r?.ok) throw new Error(r?.error || '');
      if (r.image) {
        const img = new Image();
        img.src = r.image;
        await img.decode();
        next = { img, pad: r.pad };
      }
    } catch (e) {
      if (seq === state.hookDraw) toast(String(e.message || e), 'error');
    }
    if (seq !== state.hookDraw) return;
    state.hookImage = next;
    draw();
    warnOverlap();
  }

  function showHookNow() {
    const v = video();
    if ($('btn-play').disabled || hookAlpha(v.currentTime) === 1) return;
    v.pause();
    v.currentTime = 0;
  }

  function hookChanged(delay = 0) {
    state.dirty.hook = true;
    $('hook-note').textContent = t('captions_saving');
    showHookNow();
    draw();
    warnOverlap();
    queueSave(delay);
  }

  function setHookTop(value) {
    const d = state.data;
    state.hook.top = Math.round(Math.max(d.hook_top_min, Math.min(d.hook_top_max, value)));
    $('hook-top').value = String(state.hook.top);
    hookChanged(400);
  }

  function renderHook() {
    const d = state.data;
    state.hook = { text: '', top: 320, seconds: 0, ...(d?.hook || {}) };
    if (d) {
      $('hook-top').min = d.hook_top_min;
      $('hook-top').max = d.hook_top_max;
    }
    $('hook-text').value = state.hook.text;
    $('hook-top').value = String(state.hook.top);
    $('hook-time').value = state.hook.seconds ? 'fade' : 'always';
    $('hook-seconds').value = String(state.hook.seconds || 2);
    $('hook-seconds-wrap').hidden = !state.hook.seconds;
    $('hook-note').textContent = '';
    $('hook-warning').textContent = '';
    state.hookImage = null;
    state.hookDraw++;
    if (state.hook.text && d?.editable) redrawHook();
  }

  function framePoint(e) {
    const canvas = $('preview-canvas');
    const rect = canvas.getBoundingClientRect();
    const fit = Math.min(rect.width / canvas.width, rect.height / canvas.height);
    const scale = fit * canvas.width / state.data.width;
    return {
      x: (e.clientX - rect.left - (rect.width - canvas.width * fit) / 2) / scale,
      y: (e.clientY - rect.top - (rect.height - canvas.height * fit) / 2) / scale,
    };
  }

  function onHook(point) {
    const box = hookBox();
    return !!box && !state.applying && hookAlpha(video().currentTime) > 0
      && point.x >= box.x - 20 && point.x <= box.x + box.w + 20 && point.y >= box.y - 20 && point.y <= box.y + box.h + 20;
  }

  function bindHook() {
    const canvas = $('preview-canvas');
    canvas.addEventListener('pointerdown', (e) => {
      state.dragged = false;
      if (e.button !== 0 || !state.data?.editable) return;
      const point = framePoint(e);
      if (!onHook(point)) return;
      state.drag = { from: point.y, top: state.hook.top };
      canvas.setPointerCapture(e.pointerId);
    });
    canvas.addEventListener('pointermove', (e) => {
      if (!state.data?.editable) return;
      const point = framePoint(e);
      canvas.classList.toggle('grab', onHook(point));
      if (!state.drag) return;
      const moved = point.y - state.drag.from;
      if (!state.dragged && Math.abs(moved) < 12) return;
      state.dragged = true;
      canvas.classList.add('dragging');
      setHookTop(state.drag.top + moved * FRAME_HEIGHT / state.data.height);
    });
    const release = () => { state.drag = null; canvas.classList.remove('dragging'); };
    canvas.addEventListener('pointerup', release);
    canvas.addEventListener('pointercancel', release);
    $('hook-text').addEventListener('input', (e) => {
      state.hook.text = e.target.value;
      clearTimeout(state.hookTimer);
      state.hookTimer = setTimeout(redrawHook, 120);
      hookChanged(600);
    });
    $('hook-text').addEventListener('change', () => hookChanged());
    $('hook-top').addEventListener('input', (e) => setHookTop(Number(e.target.value)));
    const setTime = () => {
      const fade = $('hook-time').value === 'fade';
      const value = Number($('hook-seconds').value);
      const seconds = Math.max(0.5, Math.min(600, Number.isFinite(value) && value > 0 ? value : 2));
      $('hook-seconds').value = String(seconds);
      $('hook-seconds-wrap').hidden = !fade;
      state.hook.seconds = fade ? seconds : 0;
      hookChanged();
    };
    $('hook-time').addEventListener('change', setTime);
    $('hook-seconds').addEventListener('change', setTime);
  }

  function armReset(armed) {
    clearTimeout(state.resetTimer);
    state.resetArmed = armed;
    $('btn-reset-captions').textContent = t(armed ? 'captions_reset_confirm' : 'captions_reset');
    if (armed) state.resetTimer = setTimeout(() => armReset(false), 4000);
  }

  async function resetCaptions() {
    if (!state.data?.editable) return;
    if (!state.resetArmed) {
      armReset(true);
      return;
    }
    armReset(false);
    clearTimeout(state.saveTimer);
    state.dirty.captions = false;
    await saveEdits();
    state.saving = Promise.resolve(true);
    try {
      const r = await apiCall('save_captions', state.data.target, state.data.version, null);
      if (!r?.ok) throw new Error(r?.error || '');
      state.captions = r.captions;
      state.edited = r.edited;
      renderCaptions();
      setControls();
      draw();
    } catch (e) {
      toast(t('edit_error', { error: e.message || e }), 'error');
    }
  }

  function bindCaptions() {
    const list = $('captions-list');
    const indexOf = (el) => Number(el.closest('.caption-row')?.dataset.index ?? -1);
    list.addEventListener('focusin', (e) => {
      if (e.target.matches('.input')) goToCaption(indexOf(e.target));
    });
    list.addEventListener('input', (e) => {
      const caption = state.captions[indexOf(e.target)];
      const text = e.target.value.replace(/[{}\\]/g, (ch) => ({ '{': '(', '}': ')' }[ch] || '/')).trim();
      if (!caption || !/[\p{L}\p{N}]/u.test(text)) return;
      caption.text = text;
      captionsChanged(600);
    });
    list.addEventListener('change', (e) => {
      const index = indexOf(e.target);
      const caption = state.captions[index];
      if (!caption) return;
      if (!/[\p{L}\p{N}]/u.test(e.target.value)) {
        caption.hidden = true;
        updateCaptionRow(index);
      }
      e.target.value = caption.text;
      captionsChanged();
    });
    list.addEventListener('keydown', (e) => {
      if (e.key !== 'Enter' || !e.target.matches('.input') || e.isComposing) return;
      e.preventDefault();
      const next = list.children[indexOf(e.target) + 1]?.querySelector('.input');
      if (next) next.focus(); else e.target.blur();
    });
    list.addEventListener('click', (e) => {
      const index = indexOf(e.target);
      if (e.target.closest('.caption-time')) goToCaption(index);
      if (!e.target.closest('.caption-toggle')) return;
      state.captions[index].hidden = !state.captions[index].hidden;
      updateCaptionRow(index);
      goToCaption(index);
      captionsChanged();
      markActiveCaption();
    });
    $('btn-reset-captions').addEventListener('click', resetCaptions);
  }

  function drawSubtitle(ctx, scale, width, height) {
    const d = state.data;
    const burst = state.captions[captionAt(video().currentTime)];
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
    if (d.editable) {
      drawSubtitle(ctx, scale, width, height);
      drawHook(ctx, scale);
    }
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
    if (!state.visible) return;
    const resumeAt = state.resumeAt;
    if (resumeAt === null) showPlaceholder(t('loading'));
    v.onloadeddata = () => {
      if (seq !== state.loadSeq) return;
      $('preview-seek').max = String(v.duration || 0);
      setPlayable(true);
      setLayout();
      state.resumeAt = null;
      const first = state.captions.find((c) => !c.hidden);
      if (resumeAt !== null) v.currentTime = resumeAt;
      else if (first) v.currentTime = (first.start + first.end) / 2;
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
    for (const id of ['hook-text', 'hook-top', 'hook-time', 'hook-seconds']) $(id).disabled = locked;
    $('btn-apply').disabled = locked;
    $('preview-target').disabled = state.applying;
    $('btn-refresh').disabled = state.applying;
    $('btn-reset-captions').disabled = locked || !state.edited;
    $('captions-list').querySelectorAll('input, button').forEach((el) => { el.disabled = locked; });
    document.querySelectorAll('[data-margin]').forEach((btn) => { btn.disabled = locked; });
  }

  function setMargin(value) {
    state.margin = value;
    $('preview-margin').value = String(value);
    $('preview-margin-label').textContent = String(value);
    document.querySelectorAll('[data-margin]').forEach((btn) => btn.classList.toggle('active', marginPreset(btn.dataset.margin) === value));
    draw();
    if (state.data) warnOverlap();
  }

  async function loadData(target = state.target, keepLook = false) {
    const seq = ++state.dataSeq;
    try {
      await saveEdits();
      state.dirty = { captions: false, hook: false };
      state.saving = Promise.resolve(true);
      const d = await apiCall('get_preview_data', target);
      if (seq !== state.dataSeq) return;
      if (d?.ok === false) throw new Error(d.error || t('load_error', { error: '' }));
      state.data = d;
      state.captions = d.captions || [];
      state.edited = !!d.edited;
      if (!d.clips.length) {
        state.data = null;
        renderCaptions();
        renderHook();
        state.target = '';
        state.loadSeq++;
        unloadVideo();
        showPlaceholder(t('no_video'));
        $('preview-target').innerHTML = '<option value="">-</option>';
        setControls();
        setStatus('', 'idle');
        return;
      }
      state.target = d.target;
      renderClips();
      $('preview-margin').min = d.margin_min;
      $('preview-margin').max = d.margin_max;
      if (!keepLook || !state.lookReady) {
        state.lookReady = true;
        state.background = d.background;
        setMargin(d.margin_v);
      }
      $('preview-background').value = state.background;
      renderCaptions();
      renderHook();
      setControls();
      setStatus('', 'idle');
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
      if (!(await saveEdits())) throw new Error(t('captions_failed'));
      const r = await apiCall('apply_preview', state.target, state.margin, state.background);
      if (r?.ok === false) throw new Error(r.error || '');
      toast(t('rendered', { file: r.output }), 'success');
      setStatus(t('done'), 'ready');
      state.applying = false;
      const d = await apiCall('get_preview_data', state.target);
      if (d?.ok && !d.clips.some((c) => c.id === r.output)) throw new Error(t('load_error', { error: '' }));
      const playing = !video().paused;
      if (state.visible) state.resumeAt = video().currentTime;
      await loadData(state.target, true);
      if (playing && state.visible) video().addEventListener('loadeddata', () => video().play().catch(() => {}), { once: true });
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
    bindCaptions();
    bindHook();
    v.addEventListener('play', () => { updatePlayButton(); drawLoop(); });
    v.addEventListener('pause', () => { updatePlayButton(); draw(); updateTime(); });
    v.addEventListener('ended', updatePlayButton);
    v.addEventListener('seeked', () => { draw(); updateTime(); });
    v.addEventListener('volumechange', updateMuteButton);
    $('btn-play').addEventListener('click', togglePlay);
    $('preview-canvas').addEventListener('click', () => {
      if (state.dragged) state.dragged = false; else togglePlay();
    });
    $('btn-mute').addEventListener('click', () => { v.muted = !v.muted; });
    $('btn-refresh').addEventListener('click', () => loadData());
    $('btn-apply').addEventListener('click', applyLook);
    $('preview-target').addEventListener('change', (e) => { state.resumeAt = null; loadData(e.target.value, true); });
    $('preview-seek').addEventListener('input', (e) => {
      state.seeking = true;
      v.currentTime = Number(e.target.value);
    });
    $('preview-seek').addEventListener('change', () => { state.seeking = false; });
    $('preview-margin').addEventListener('input', (e) => setMargin(Number(e.target.value)));
    $('preview-background').addEventListener('change', (e) => { state.background = e.target.value; draw(); });
    document.querySelectorAll('[data-margin]').forEach((btn) => btn.addEventListener('click', () => setMargin(marginPreset(btn.dataset.margin))));
    document.addEventListener('keydown', (e) => {
      if (!state.visible || e.code !== 'Space' || ['BUTTON', 'SELECT', 'INPUT', 'TEXTAREA'].includes(e.target.tagName)) return;
      e.preventDefault();
      togglePlay();
    });
  }

  async function show(language) {
    state.visible = true;
    if (!state.bound) {
      bind();
      state.bound = true;
    }
    if (language !== state.language) {
      state.language = language;
      applyLabels();
      if (state.data) {
        renderClips();
        renderCaptions();
        setControls();
        $('hook-note').textContent = '';
        warnOverlap();
      }
    }
    if (state.data && !video().getAttribute('src')) loadVideo(state.data.video_url);
    if (state.applying) return;
    if (!state.data) {
      await loadData();
      return;
    }
    const seq = ++state.dataSeq;
    try {
      const d = await apiCall('get_preview_data', state.target);
      if (seq !== state.dataSeq || state.applying) return;
      const same = ['target', 'video_url', 'version', 'width', 'height', 'font_size'].every((key) => d[key] === state.data[key]);
      if (!same) {
        state.resumeAt = null;
        await loadData(state.target, true);
        return;
      }
      state.data.clips = d.clips;
      renderClips();
    } catch (e) {
      toast(String(e.message || e), 'error');
    }
  }

  function leave() {
    state.visible = false;
    if (!state.bound) return;
    if (state.data && !$('btn-play').disabled) state.resumeAt = video().currentTime;
    state.loadSeq++;
    unloadVideo();
    saveEdits();
  }

  window.romanPreview = { show, leave };
})();
