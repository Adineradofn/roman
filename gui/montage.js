(() => {
  const D = window.romanDraw;
  const state = { data: null, target: null, bound: false, visible: false, selected: null, saving: Promise.resolve(true), saveTimer: 0, dirty: false, turn: 0, language: '', gains: {}, chosen: [], adding: false, dragged: null, deleteArmed: false, seeking: false };

  const i18n = {
    en: {
      'title': 'Montage',
      'empty': 'A montage joins clips from one or more streamers into one long video. Your clips are never changed.',
      'empty_clips': 'First add a few clips on the Add video page and process them. Then you can join them here.',
      'new': 'New montage',
      'choose': 'Montage',
      'count': '{count} clips · {time}',
      'add': 'Add clips',
      'add_title': 'Choose clips',
      'add_note': 'They are added in the order you tick them.',
      'add_search': 'Search by title or streamer',
      'add_start': 'Add {count} clips',
      'add_start_one': 'Add 1 clip',
      'add_none': 'No clip matches.',
      'cancel': 'Cancel',
      'make': 'Make montage',
      'make_again': 'Make it again',
      'audio': 'Music and voice',
      'delete': 'Delete',
      'delete_sure': 'Delete this montage?',
      'deleted': 'The montage was deleted. Your clips and finished videos are still there.',
      'name': 'Title',
      'shape': 'Shape',
      'shape_horizontal': 'Horizontal 16:9',
      'shape_vertical': 'Vertical 9:16',
      'labels': 'Show the streamer name at the start of each clip',
      'subtitles': 'Show subtitles',
      'height': 'Subtitle height',
      'look_note': 'Font, colors and background come from Preview. Hooks are for single clips and are not shown here.',
      'clips': 'Clips in order',
      'clips_note': 'Drag a clip to move it, or use the arrows.',
      'label': 'Text at the start',
      'label_auto': 'Automatic: {name}',
      'label_none': 'Automatic: no text',
      'up': 'Move up',
      'down': 'Move down',
      'remove': 'Remove from the montage',
      'gone': 'This clip was moved or deleted. Remove it from the list.',
      'play': 'Play',
      'pause': 'Pause',
      'mute': 'Mute',
      'unmute': 'Turn the sound on',
      'position': 'Position',
      'preview': 'Montage preview',
      'state_new': 'Not made yet',
      'state_finished': 'Finished',
      'state_changed': 'Changed after it was made',
      'saving': 'Saving...',
      'saved': 'Saved',
      'save_error': 'Your change could not be saved: {error}',
      'play_error': 'This clip can\'t be played: {error}',
      'load_error': 'The montage could not be opened: {error}',
      'untitled': 'Montage without a title',
      'first_title': 'My montage',
    },
    id: {
      'title': 'Montase',
      'empty': 'Montase menggabungkan clip dari satu atau beberapa streamer menjadi satu video panjang. Clipmu tidak pernah diubah.',
      'empty_clips': 'Tambahkan dulu beberapa clip di halaman Tambah video, lalu proses. Setelah itu kamu bisa menggabungkannya di sini.',
      'new': 'Montase baru',
      'choose': 'Montase',
      'count': '{count} clip · {time}',
      'add': 'Tambah clip',
      'add_title': 'Pilih clip',
      'add_note': 'Clip ditambahkan sesuai urutan kamu mencentangnya.',
      'add_search': 'Cari judul atau streamer',
      'add_start': 'Tambah {count} clip',
      'add_start_one': 'Tambah 1 clip',
      'add_none': 'Tidak ada clip yang cocok.',
      'cancel': 'Batal',
      'make': 'Buat montase',
      'make_again': 'Buat lagi',
      'audio': 'Musik dan suara',
      'delete': 'Hapus',
      'delete_sure': 'Hapus montase ini?',
      'deleted': 'Montasenya sudah dihapus. Clip dan video jadimu masih ada.',
      'name': 'Judul',
      'shape': 'Bentuk',
      'shape_horizontal': 'Mendatar 16:9',
      'shape_vertical': 'Tegak 9:16',
      'labels': 'Tampilkan nama streamer di awal setiap clip',
      'subtitles': 'Tampilkan subtitle',
      'height': 'Tinggi subtitle',
      'look_note': 'Font, warna, dan latar mengikuti Pratinjau. Hook hanya untuk clip satuan dan tidak tampil di sini.',
      'clips': 'Urutan clip',
      'clips_note': 'Geser clip untuk memindahkannya, atau pakai panah.',
      'label': 'Teks di awal',
      'label_auto': 'Otomatis: {name}',
      'label_none': 'Otomatis: tanpa teks',
      'up': 'Pindah ke atas',
      'down': 'Pindah ke bawah',
      'remove': 'Keluarkan dari montase',
      'gone': 'Clip ini sudah dipindah atau dihapus. Keluarkan dari daftar.',
      'play': 'Putar',
      'pause': 'Jeda',
      'mute': 'Matikan suara',
      'unmute': 'Nyalakan suara',
      'position': 'Posisi',
      'preview': 'Pratinjau montase',
      'state_new': 'Belum dibuat',
      'state_finished': 'Selesai',
      'state_changed': 'Berubah setelah dibuat',
      'saving': 'Menyimpan...',
      'saved': 'Tersimpan',
      'save_error': 'Perubahanmu tidak bisa disimpan: {error}',
      'play_error': 'Clip ini tidak bisa diputar: {error}',
      'load_error': 'Montasenya tidak bisa dibuka: {error}',
      'untitled': 'Montase tanpa judul',
      'first_title': 'Montaseku',
    },
  };

  const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  const icon = (name, size = 16) => `<span class="material-symbols-outlined text-[${size}px]" aria-hidden="true">${name}</span>`;
  const t = (key, vars = {}) => {
    let s = (i18n[state.language] || i18n.en)[key] || i18n.en[key] || key;
    for (const [k, v] of Object.entries(vars)) s = s.replaceAll(`{${k}}`, String(v));
    return s;
  };
  const $ = (id) => document.getElementById(id);
  const toast = (text, kind) => window.romanApp.toast(text, kind);
  const recipe = () => state.data?.recipe;
  const items = () => state.data?.timeline?.items || [];
  const shown = (key) => items().find((item) => item.key === key);
  let player = null;
  let editor = null;

  async function apiCall(name, ...args) {
    const r = await window.pywebview.api[name](...args);
    if (r?.ok === false) throw new Error(window.romanError(r.error || ''));
    return r;
  }

  function build() {
    $('page-montage').innerHTML = `
      <div class="panel preview-toolbar" hidden>
        <label for="montage-target" class="field-label mb-0 shrink-0" data-text="choose"></label>
        <select id="montage-target" class="select"></select>
        <span id="montage-state" class="status-chip chip-pending" role="status"></span>
        <button type="button" class="btn-ghost shrink-0" data-do="new">${icon('add')}<span data-text="new"></span></button>
        <button type="button" class="btn-ghost shrink-0" data-do="audio">${icon('music_note')}<span data-text="audio"></span></button>
        <button type="button" class="btn-primary shrink-0" data-do="make" data-busy-disable>${icon('movie', 18)}<span id="montage-make"></span></button>
      </div>
      <section id="montage-empty" class="panel studio-empty" hidden><p></p><button type="button" class="btn-primary" data-do="new">${icon('add', 18)}<span data-text="new"></span></button></section>
      <div id="montage-grid" class="studio-grid" hidden>
        <section class="panel studio-player" aria-label="">
          <div class="preview-stage" id="montage-stage"><canvas class="preview-canvas hidden"></canvas></div>
          <div class="preview-transport">
            <input id="montage-seek" type="range" min="0" max="0" step="0.01" value="0" class="slider">
            <div class="flex items-center gap-gutter-md">
              <button id="montage-play" type="button" class="btn-primary preview-play"></button>
              <span id="montage-time" class="small-note mono flex-1"></span>
              <button id="montage-mute" type="button" class="btn-ghost"></button>
            </div>
          </div>
          <div id="montage-editor" class="studio-editor"></div>
        </section>
        <div class="studio-side">
          <section class="panel">
            <div class="panel-header flex items-start justify-between gap-gutter-md">
              <div class="min-w-0"><h2 class="font-headline text-headline-sm" data-text="clips"></h2><p id="montage-count" class="mt-1 small-note" role="status"></p></div>
              <button type="button" class="btn-ghost shrink-0" data-do="add">${icon('add')}<span data-text="add"></span></button>
            </div>
            <ol id="montage-list" class="montage-list"></ol>
          </section>
          <section class="panel"><div class="panel-body preview-fields">
            <div><div class="field-row"><label class="field-label mb-0" for="montage-title" data-text="name"></label><span id="montage-note" class="small-note" role="status"></span></div><input id="montage-title" class="input" maxlength="100"></div>
            <div><span class="field-label" data-text="shape"></span><div class="preset-row outline-row" role="group">
              <button type="button" class="preset-btn" data-shape="horizontal"></button><button type="button" class="preset-btn" data-shape="vertical"></button></div></div>
            <label class="check-row"><input type="checkbox" id="montage-labels"><span data-text="labels"></span></label>
            <label class="check-row"><input type="checkbox" id="montage-subtitles"><span data-text="subtitles"></span></label>
            <div id="montage-height-wrap"><label class="field-label" for="montage-height" data-text="height"></label><input id="montage-height" type="range" step="20" class="slider"></div>
            <p class="small-note" data-text="look_note"></p>
            <button type="button" class="btn-ghost self-start" data-do="delete">${icon('delete')}<span id="montage-delete"></span></button>
          </div></section>
        </div>
      </div>`;
  }

  function labels() {
    $('montage-note').textContent = '';
    $('page-montage').querySelectorAll('[data-text]').forEach((el) => { el.textContent = t(el.dataset.text); });
    $('page-montage').querySelectorAll('[data-shape]').forEach((el) => { el.textContent = t(`shape_${el.dataset.shape}`); });
    $('montage-seek').setAttribute('aria-label', t('position'));
    $('page-montage').querySelector('.studio-player').setAttribute('aria-label', t('preview'));
    playState();
    muteState();
  }

  function playState() {
    const playing = !!player?.playing;
    $('montage-play').innerHTML = `${icon(playing ? 'pause' : 'play_arrow', 20)}<span>${esc(t(playing ? 'pause' : 'play'))}</span>`;
  }

  function muteState() {
    $('montage-mute').innerHTML = icon(player?.muted ? 'volume_off' : 'volume_up', 18);
    $('montage-mute').setAttribute('aria-label', t(player?.muted ? 'unmute' : 'mute'));
  }

  function showTime(time) {
    if (!state.seeking) $('montage-seek').value = String(time);
    $('montage-time').textContent = `${D.clock(time)} / ${D.clock(player.length)}`;
    const item = player.item;
    if (item && item.key === state.selected) editor.setTime(player.video.currentTime);
  }

  function sourceTime() {
    const item = player.item;
    return item ? D.clamp(player.sourceAt(item, player.time - player.offsets[player.index]), 0, item.duration) : 0;
  }

  function seekInClip(at) {
    const index = player.items.findIndex((item) => item.key === state.selected);
    if (index < 0) return;
    const item = player.items[index];
    player.pause();
    player.seek(player.offsets[index] + player.localAt(item, D.clamp(at, item.start, item.end - 0.02)));
    editor.setTime(at);
  }

  function select(key, go = true) {
    state.selected = key;
    editor.clear();
    renderList();
    editor.render();
    const index = player.items.findIndex((item) => item.key === key);
    if (go && index >= 0 && player.index !== index) { player.pause(); player.seek(player.offsets[index] + 0.01); }
  }

  function renderList() {
    const list = $('montage-list');
    const focused = document.activeElement?.closest?.('.montage-item') ? [document.activeElement.closest('.montage-item').dataset.key, document.activeElement.dataset.do, document.activeElement.tagName] : null;
    const typing = focused?.[2] === 'INPUT';
    if (typing && list.querySelector('.selected')?.dataset.key === state.selected && list.children.length === items().length) return;
    list.innerHTML = items().map((item, i) => `
      <li class="montage-item ${item.key === state.selected ? 'selected' : ''} ${item.missing ? 'has-problem' : ''}" data-key="${esc(item.key)}" draggable="true">
        <div class="montage-row">
          <span class="montage-number mono">${i + 1}</span>
          <button type="button" class="montage-name" data-do="select" aria-pressed="${item.key === state.selected}"><span class="block">${esc(item.name)}</span><span class="small-note block">${item.missing ? esc(t('gone')) : esc([item.streamer.replace(/^v\d+$/, ''), D.clock(item.kept_duration ?? (item.end - item.start))].filter(Boolean).join(' · '))}</span></button>
          <button type="button" class="icon-btn" data-do="up" ${i ? '' : 'disabled'} title="${esc(t('up'))}" aria-label="${esc(t('up'))}">${icon('arrow_upward')}</button>
          <button type="button" class="icon-btn" data-do="down" ${i < items().length - 1 ? '' : 'disabled'} title="${esc(t('down'))}" aria-label="${esc(t('down'))}">${icon('arrow_downward')}</button>
          <button type="button" class="icon-btn" data-do="remove" title="${esc(t('remove'))}" aria-label="${esc(t('remove'))}">${icon('close')}</button>
        </div>
        ${item.key === state.selected && !item.missing ? `<label class="montage-label"><span class="small-note shrink-0">${esc(t('label'))}</span><input class="input" maxlength="150" value="${esc(item.own_label ? item.label : '')}" placeholder="${esc(!item.own_label && item.label ? t('label_auto', { name: item.label }) : t('label_none'))}"></label>` : ''}
      </li>`).join('');
    if (focused) [...list.children].find((row) => row.dataset.key === focused[0])?.querySelector(`[data-do="${focused[1]}"]`)?.focus();
  }

  function renderSettings() {
    const { montages, target, margin_limits: limits } = state.data;
    const plan = recipe();
    $('montage-target').innerHTML = montages.map((m) => `<option value="${esc(m.id)}" ${m.id === target ? 'selected' : ''}>${esc(m.title || t('untitled'))}</option>`).join('');
    $('montage-empty').hidden = !!plan;
    $('montage-empty').firstElementChild.textContent = t(state.data.clips.length ? 'empty' : 'empty_clips');
    $('montage-empty').lastElementChild.hidden = !state.data.clips.length;
    $('montage-grid').hidden = !plan;
    $('page-montage').querySelector('.preview-toolbar').hidden = !plan;
    editor.render();
    if (!plan) return;
    const status = montages.find((m) => m.id === target).state;
    $('montage-state').className = `status-chip chip-${{ new: 'pending', finished: 'done', changed: 'running' }[status]}`;
    $('montage-state').textContent = t(`state_${status}`);
    $('montage-make').textContent = t(status === 'new' ? 'make' : 'make_again');
    if (document.activeElement !== $('montage-title')) $('montage-title').value = plan.title;
    $('montage-labels').checked = plan.labels;
    $('montage-subtitles').checked = plan.subtitles;
    $('montage-height-wrap').hidden = !plan.subtitles;
    [$('montage-height').min, $('montage-height').max] = limits;
    $('montage-height').value = String(state.data.timeline.margin_v);
    $('montage-delete').textContent = t(state.deleteArmed ? 'delete_sure' : 'delete');
    $('page-montage').querySelectorAll('[data-shape]').forEach((el) => {
      el.classList.toggle('active', el.dataset.shape === plan.orientation);
      el.setAttribute('aria-pressed', String(el.dataset.shape === plan.orientation));
    });
    count();
  }

  function count() {
    $('montage-count').textContent = `${t('count', { count: items().length, time: D.clock(player.length) })} · ${t('clips_note')}`;
    $('montage-seek').max = String(player.length);
  }

  function applyGains() {
    items().forEach((item) => { item.gain = state.gains[item.clip] ?? 0; });
  }

  function show(timeline, options = {}) {
    state.data.timeline = timeline;
    if (!shown(state.selected)) state.selected = items()[0]?.key || null;
    applyGains();
    player.load(timeline, state.data.sound, { ducking: state.data.ducking, files: state.data.sound_files, ...options });
    renderList();
    renderSettings();
    showTime(player.time);
    loadGains();
  }

  async function loadGains() {
    const wanted = [...new Set(items().filter((item) => !item.missing && !(item.clip in state.gains)).map((item) => item.clip))];
    if (!wanted.length) return;
    wanted.forEach((clip) => { state.gains[clip] = 0; });
    try {
      Object.assign(state.gains, (await apiCall('clip_gains', wanted)).gains);
      applyGains();
      player.measure();
      player.syncSound();
    } catch (e) { console.error(e); }
  }

  function save(delay = 0) {
    state.dirty = true;
    $('montage-note').textContent = t('saving');
    clearTimeout(state.saveTimer);
    state.saveTimer = setTimeout(flush, delay);
  }

  function flush() {
    clearTimeout(state.saveTimer);
    if (!state.dirty) return state.saving;
    state.dirty = false;
    const target = state.data.target;
    const plan = JSON.parse(JSON.stringify(recipe()));
    state.saving = state.saving.then(async () => {
      try {
        const r = await apiCall('save_montage', target, plan);
        if (state.data?.target !== target || state.dirty) return true;
        state.data.recipe = r.recipe;
        const listed = state.data.montages.find((m) => m.id === target);
        Object.assign(listed, { title: r.recipe.title, state: r.state });
        if (state.visible) show(r.timeline); else state.data.timeline = r.timeline;
        $('montage-note').textContent = t('saved');
        return true;
      } catch (e) {
        if (state.data?.target === target) state.dirty = true;
        $('montage-note').textContent = '';
        toast(t('save_error', { error: e.message || e }), 'error');
        return false;
      }
    });
    return state.saving;
  }

  function changeItems(change) {
    change(recipe().items);
    save();
  }

  function move(key, to) {
    changeItems((list) => {
      const from = list.findIndex((item) => item.key === key);
      if (from < 0 || to < 0 || to >= list.length) return;
      list.splice(to, 0, ...list.splice(from, 1));
      const order = list.map((item) => item.key);
      items().sort((a, b) => order.indexOf(a.key) - order.indexOf(b.key));
    });
    renderList();
  }

  function editClip(patch, done) {
    const item = shown(state.selected);
    const kept = recipe().items.find((entry) => entry.key === state.selected);
    if (!item || !kept) return;
    kept.length = item.duration;
    if (patch.trim) { kept.trim = patch.trim; Object.assign(item, patch.trim); delete item.kept; }
    if (patch.cuts) {
      if (patch.cuts.length) kept.cuts = patch.cuts; else delete kept.cuts;
      item.cuts = patch.cuts;
      delete item.kept;
      const keptList = player.keptOf(item);
      item.kept_duration = keptList.reduce((sum, [s, e]) => sum + (e - s), 0);
    }
    if (patch.zooms) { kept.zooms = patch.zooms; item.zooms = patch.zooms; }
    player.measure();
    player.draw();
    count();
    if (done) save(150);
  }

  function openAdd(asNew) {
    state.adding = asNew ? 'new' : 'more';
    state.chosen = [];
    $('clips-search').value = '';
    $('clips-title').textContent = t('add_title');
    $('clips-note').textContent = t('add_note');
    $('clips-search').placeholder = t('add_search');
    $('clips-search').setAttribute('aria-label', t('add_search'));
    $('clips-cancel').textContent = t('cancel');
    renderAdd();
    $('clips-dialog').showModal();
  }

  function renderAdd() {
    const word = $('clips-search').value.trim().toLowerCase();
    const clips = state.data.clips.filter((clip) => !word || `${clip.label} ${clip.streamer}`.toLowerCase().includes(word));
    $('clips-list').innerHTML = clips.map((clip) => `<li><label>
      <input type="checkbox" data-clip="${esc(clip.id)}" ${state.chosen.includes(clip.id) ? 'checked' : ''}>
      <span><span class="block font-semibold">${esc(clip.label)}</span><span class="small-note block">${esc([clip.streamer, D.clock(clip.seconds)].filter(Boolean).join(' · '))}</span></span>
      <span class="mono small-note ml-auto">${state.chosen.includes(clip.id) ? state.chosen.indexOf(clip.id) + 1 : ''}</span></label></li>`).join('') || `<li class="empty">${esc(t('add_none'))}</li>`;
    $('clips-start').textContent = state.chosen.length === 1 ? t('add_start_one') : t('add_start', { count: state.chosen.length });
    $('clips-start').disabled = !state.chosen.length;
  }

  async function addChosen() {
    $('clips-dialog').close();
    if (state.adding === 'new') {
      try {
        await flush();
        const r = await apiCall('create_montage', t('first_title'), state.chosen);
        await load(r.id);
      } catch (e) { toast(String(e.message || e), 'error'); }
      return;
    }
    changeItems((list) => list.push(...state.chosen.map((clip) => ({ clip }))));
  }

  const actions = {
    new: () => openAdd(true),
    add: () => openAdd(false),
    audio: async () => { await flush(); window.romanAudio.open(state.data.target); window.romanApp.goPage('audio'); },
    make: async () => {
      if (!(await flush())) return;
      player.pause();
      await window.romanApp.runAction(() => window.pywebview.api.make_montage(state.data.target).then((r) => ({ ...r, error: r.error && window.romanError(r.error) })));
    },
    delete: async () => {
      if (!state.deleteArmed) {
        state.deleteArmed = true;
        setTimeout(() => { state.deleteArmed = false; if (recipe()) $('montage-delete').textContent = t('delete'); }, 4000);
        renderSettings();
        return;
      }
      state.deleteArmed = false;
      try {
        await flush();
        await apiCall('delete_montage', state.data.target);
        toast(t('deleted'), 'success');
        await load(null);
      } catch (e) { toast(String(e.message || e), 'error'); }
    },
  };

  function bind() {
    build();
    player = new window.romanPlayer.RomanPlayer($('montage-stage'), {
      onTime: showTime,
      onState: playState,
      onItem: (item) => { if (item.key !== state.selected) { state.selected = item.key; editor.clear(); renderList(); editor.render(); } },
      onError: (error) => toast(t('play_error', { error }), 'error'),
    });
    editor = window.romanClipEditor.create($('montage-editor'), {
      getClip: () => {
        const item = shown(state.selected);
        if (!item || item.missing) return null;
        const { width, height, zoom_limits, trim_least } = state.data.timeline;
        return { ...item, zoom_limits, trim_least, faceOn: item.face.on && height > width, setFace: (face) => { items().filter((other) => other.streamer && other.streamer === item.streamer).forEach((other) => { if (!other.face.box) other.face = { ...face, on: false }; }); item.face = { ...item.face, box: face.box }; } };
      },
      change: editClip,
      seek: seekInClip,
      time: sourceTime,
      video: () => player.video,
      toast,
    });
    const page = $('page-montage');
    page.addEventListener('click', (e) => {
      const button = e.target.closest('[data-do]');
      const row = e.target.closest('.montage-item');
      const shape = e.target.closest('[data-shape]');
      if (shape) { recipe().orientation = shape.dataset.shape; recipe().margin_v = null; save(); return; }
      if (!button || e.target.closest('#montage-editor')) return;
      if (!row) { actions[button.dataset.do]?.(); return; }
      const index = items().findIndex((item) => item.key === row.dataset.key);
      const what = button.dataset.do;
      if (what === 'select') select(row.dataset.key);
      if (what === 'up') move(row.dataset.key, index - 1);
      if (what === 'down') move(row.dataset.key, index + 1);
      if (what === 'remove') {
        changeItems((list) => list.splice(list.findIndex((item) => item.key === row.dataset.key), 1));
        state.data.timeline.items = items().filter((item) => item.key !== row.dataset.key);
        show(state.data.timeline);
      }
    });
    const list = $('montage-list');
    list.addEventListener('dragstart', (e) => {
      if (e.target.tagName === 'INPUT') { e.preventDefault(); return; }
      state.dragged = e.target.closest('.montage-item')?.dataset.key || null;
      e.dataTransfer.effectAllowed = 'move';
      e.dataTransfer.setData('text/plain', state.dragged || '');
    });
    list.addEventListener('dragover', (e) => {
      if (!state.dragged) return;
      e.preventDefault();
      const row = e.target.closest('.montage-item');
      list.querySelectorAll('.drop').forEach((el) => el.classList.toggle('drop', el === row));
      row?.classList.add('drop');
    });
    list.addEventListener('drop', (e) => {
      e.preventDefault();
      const row = e.target.closest('.montage-item');
      if (row && state.dragged && row.dataset.key !== state.dragged) move(state.dragged, items().findIndex((item) => item.key === row.dataset.key));
      state.dragged = null;
    });
    list.addEventListener('dragend', () => { state.dragged = null; list.querySelectorAll('.drop').forEach((el) => el.classList.remove('drop')); });
    list.addEventListener('input', (e) => {
      const entry = recipe().items.find((item) => item.key === state.selected);
      if (e.target.value.trim()) entry.label = e.target.value; else delete entry.label;
      save(600);
    });
    $('montage-target').addEventListener('change', async (e) => { const next = e.target.value; await flush(); state.selected = null; load(next); });
    $('montage-title').addEventListener('input', (e) => { recipe().title = e.target.value; save(600); });
    $('montage-title').addEventListener('change', () => save());
    $('montage-labels').addEventListener('change', (e) => { recipe().labels = e.target.checked; save(); });
    $('montage-subtitles').addEventListener('change', (e) => { recipe().subtitles = e.target.checked; save(); });
    $('montage-height').addEventListener('input', (e) => { recipe().margin_v = Number(e.target.value); state.data.timeline.margin_v = Number(e.target.value); player.draw(); save(400); });
    $('montage-play').addEventListener('click', () => player.toggle());
    $('montage-stage').addEventListener('click', () => player.toggle());
    $('montage-mute').addEventListener('click', () => { player.setMuted(!player.muted); muteState(); });
    $('montage-seek').addEventListener('input', (e) => { state.seeking = true; player.seek(Number(e.target.value)); });
    $('montage-seek').addEventListener('change', () => { state.seeking = false; });
    $('clips-search').addEventListener('input', renderAdd);
    $('clips-list').addEventListener('change', (e) => {
      const { clip } = e.target.dataset;
      state.chosen = e.target.checked ? [...state.chosen, clip] : state.chosen.filter((id) => id !== clip);
      renderAdd();
      $('clips-list').querySelector(`[data-clip="${clip}"]`)?.focus();
    });
    $('clips-cancel').addEventListener('click', () => $('clips-dialog').close());
    $('clips-start').addEventListener('click', addChosen);
    document.addEventListener('keydown', (e) => {
      if (!state.visible || e.code !== 'Space' || ['BUTTON', 'SELECT', 'INPUT', 'TEXTAREA'].includes(e.target.tagName) || e.target.closest('.lane, dialog')) return;
      e.preventDefault();
      player.toggle();
    });
  }

  async function load(target = state.target) {
    const turn = ++state.turn;
    try {
      const d = await window.pywebview.api.get_montage_data(target);
      if (turn !== state.turn || !state.visible) return;
      if (!d?.ok) throw new Error(window.romanError(d?.error || ''));
      state.data = d;
      state.target = d.target;
      if (!d.timeline) { player.load(null, null); renderSettings(); return; }
      show(d.timeline);
      window.romanApp.refreshBusy();
    } catch (e) {
      toast(t('load_error', { error: e.message || e }), 'error');
    }
  }

  async function open(language) {
    const first = !state.bound;
    state.visible = true;
    if (first) { bind(); state.bound = true; }
    if (language !== state.language) { state.language = language; labels(); }
    if (player.playing) return;
    await flush();
    await load();
  }

  function leave() {
    if (!state.bound || !state.visible) return;
    state.visible = false;
    state.turn++;
    flush();
    player.unload();
  }

  window.romanMontage = { show: open, leave, choose: (target) => { state.target = target; state.selected = null; } };
})();
