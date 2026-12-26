(() => {
  const D = window.romanDraw;
  const state = { data: null, target: null, bound: false, visible: false, language: '', saving: Promise.resolve(true), saveTimer: 0, dirty: false, turn: 0, selected: null, seeking: false, recorder: null, making: null, trial: null, adding: false, heard: '', editing: null, voice: '', speed: 1, headphones: false, gains: {} };

  const i18n = {
    en: {
      'choose': 'Video',
      'group_montage': 'Montages',
      'group_clip': 'Clips',
      'empty': 'Add music or a voice-over to a montage or a clip. First add a video and process it.',
      'saving': 'Saving...',
      'saved': 'Saved',
      'back_montage': 'Back to Montage',
      'back_clip': 'Back to Preview',
      'after_montage': 'When it sounds right, go back to Montage and click Make montage.',
      'after_clip': 'When it sounds right, go back to Preview and click Apply.',
      'lane_music': 'Music',
      'lane_voice': 'Voice',
      'clip_volume': 'Sound of the video',
      'quieter': 'Lower the music when someone speaks',
      'quieter_note': 'The video also gets quieter during your voice-over.',
      'music': 'Music',
      'music_note': 'Use music you are allowed to use. Platforms can block a video or its earnings because of the music in it.',
      'music_add': 'Add music',
      'music_none': 'No music yet.',
      'volume': 'Volume',
      'music_start': 'Start the song at',
      'fade_in': 'Fade in',
      'fade_out': 'Fade out',
      'seconds': '{count} s',
      'loop': 'Repeat until the end',
      'remove': 'Remove',
      'voice': 'Voice-over',
      'voice_note': 'It starts where the video is paused. Drag it on the bar to move it.',
      'voice_none': 'No voice-over yet.',
      'voice_add': 'Add recording',
      'record': 'Record',
      'record_stop': 'Stop recording',
      'recording': 'Recording {time}',
      'headphones': 'I use headphones (keep the sound on while I record)',
      'record_name': 'Recording {number}',
      'record_blocked': 'Roman can\'t use the microphone. Allow it when Windows asks, or add a recording made in another app.',
      'record_empty': 'Nothing was recorded.',
      'type': 'Type a voice-over',
      'type_note': 'In English. A computer voice reads your text.',
      'type_first': 'The first time, Roman downloads the voices (about 115 MB).',
      'type_text': 'Text',
      'type_placeholder': 'Number one: watch what happens next...',
      'type_voice': 'Voice',
      'type_speed': 'Speed',
      'type_make': 'Listen',
      'type_empty': 'Type something for the voice to say first.',
      'trial_note': '{seconds} long. Pause the video where it should start, then add it.',
      'trial_replace_note': '{seconds} long. It takes the place of the voice you are editing.',
      'trial_old': 'You changed something. Click Listen to hear it again.',
      'trial_play': 'Play again',
      'trial_stop': 'Stop',
      'trial_add': 'Add to video',
      'trial_replace': 'Replace',
      'trial_discard': 'Discard',
      'trial_added': 'Added at {time}.',
      'trial_replaced': 'The voice was replaced.',
      'trial_error': 'This voice can\'t be played.',
      'sample': 'Hear an example of this voice',
      'type_new': 'New text',
      'type_edit': 'Edit text',
      'type_making': 'Making the voice...',
      'american': 'American',
      'british': 'British',
      'female': 'female',
      'male': 'male',
      'words': 'How to say difficult words',
      'words_note': 'If a name sounds wrong, write how it should sound. For example: aceu = ace you.',
      'words_word': 'Word',
      'words_sound': 'Sounds like',
      'words_add': 'Add word',
      'at': 'Starts at {time}',
      'listen': 'Listen',
      'play': 'Play',
      'pause': 'Pause',
      'mute': 'Mute',
      'unmute': 'Turn the sound on',
      'position': 'Position',
      'sound_internet': 'The voices could not be downloaded. Check your internet, then try again.',
      'sound_space': 'There is not enough free space on the drive for the voices.',
      'voice_failed': 'The voice could not be made: {error}',
      'save_error': 'Your change could not be saved: {error}',
      'load_error': 'The sound could not be opened: {error}',
      'play_error': 'This video can\'t be played: {error}',
    },
    id: {
      'choose': 'Video',
      'group_montage': 'Montase',
      'group_clip': 'Clip',
      'empty': 'Tambahkan musik atau suara ke montase atau clip. Tambahkan dulu sebuah video, lalu proses.',
      'saving': 'Menyimpan...',
      'saved': 'Tersimpan',
      'back_montage': 'Kembali ke Montase',
      'back_clip': 'Kembali ke Pratinjau',
      'after_montage': 'Kalau suaranya sudah pas, kembali ke Montase dan klik Buat montase.',
      'after_clip': 'Kalau suaranya sudah pas, kembali ke Pratinjau dan klik Terapkan.',
      'lane_music': 'Musik',
      'lane_voice': 'Suara',
      'clip_volume': 'Suara video',
      'quieter': 'Kecilkan musik saat ada yang bicara',
      'quieter_note': 'Suara video juga mengecil saat suara rekamanmu berbunyi.',
      'music': 'Musik',
      'music_note': 'Pakai musik yang boleh kamu gunakan. Platform bisa memblokir video atau penghasilannya karena musik di dalamnya.',
      'music_add': 'Tambah musik',
      'music_none': 'Belum ada musik.',
      'volume': 'Volume',
      'music_start': 'Mulai lagu dari',
      'fade_in': 'Masuk perlahan',
      'fade_out': 'Hilang perlahan',
      'seconds': '{count} dtk',
      'loop': 'Ulangi sampai akhir',
      'remove': 'Hapus',
      'voice': 'Suara rekaman',
      'voice_note': 'Mulai di tempat video dijeda. Geser di bilah untuk memindahkannya.',
      'voice_none': 'Belum ada suara rekaman.',
      'voice_add': 'Tambah rekaman',
      'record': 'Rekam',
      'record_stop': 'Selesai merekam',
      'recording': 'Merekam {time}',
      'headphones': 'Aku pakai headphone (suara tetap menyala saat merekam)',
      'record_name': 'Rekaman {number}',
      'record_blocked': 'Roman tidak bisa memakai mikrofon. Izinkan saat Windows bertanya, atau tambahkan rekaman dari aplikasi lain.',
      'record_empty': 'Tidak ada yang terekam.',
      'type': 'Ketik suara',
      'type_note': 'Dalam bahasa Inggris. Suara komputer membacakan teksmu.',
      'type_first': 'Pertama kali, Roman mengunduh suaranya (sekitar 115 MB).',
      'type_text': 'Teks',
      'type_placeholder': 'Number one: watch what happens next...',
      'type_voice': 'Suara',
      'type_speed': 'Kecepatan',
      'type_make': 'Dengarkan',
      'type_empty': 'Ketik dulu sesuatu untuk dibacakan.',
      'trial_note': 'Panjangnya {seconds}. Jeda video di tempat suara harus mulai, lalu tambahkan.',
      'trial_replace_note': 'Panjangnya {seconds}. Ini menggantikan suara yang sedang kamu ubah.',
      'trial_old': 'Ada yang kamu ubah. Klik Dengarkan untuk mendengarnya lagi.',
      'trial_play': 'Putar lagi',
      'trial_stop': 'Berhenti',
      'trial_add': 'Tambahkan ke video',
      'trial_replace': 'Ganti',
      'trial_discard': 'Buang',
      'trial_added': 'Ditambahkan di {time}.',
      'trial_replaced': 'Suaranya sudah diganti.',
      'trial_error': 'Suara ini tidak bisa diputar.',
      'sample': 'Dengarkan contoh suara ini',
      'type_new': 'Teks baru',
      'type_edit': 'Ubah teks',
      'type_making': 'Membuat suara...',
      'american': 'Amerika',
      'british': 'Inggris',
      'female': 'perempuan',
      'male': 'laki-laki',
      'words': 'Cara mengucapkan kata sulit',
      'words_note': 'Kalau sebuah nama terdengar salah, tulis bunyi yang benar. Contoh: aceu = ace you.',
      'words_word': 'Kata',
      'words_sound': 'Dibaca seperti',
      'words_add': 'Tambah kata',
      'at': 'Mulai di {time}',
      'listen': 'Dengarkan',
      'play': 'Putar',
      'pause': 'Jeda',
      'mute': 'Matikan suara',
      'unmute': 'Nyalakan suara',
      'position': 'Posisi',
      'sound_internet': 'Suaranya tidak bisa diunduh. Periksa internetmu, lalu coba lagi.',
      'sound_space': 'Ruang kosong di drive tidak cukup untuk suaranya.',
      'voice_failed': 'Suaranya tidak bisa dibuat: {error}',
      'save_error': 'Perubahanmu tidak bisa disimpan: {error}',
      'load_error': 'Suaranya tidak bisa dibuka: {error}',
      'play_error': 'Video ini tidak bisa diputar: {error}',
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
  const sound = () => state.data?.sound;
  const voiceSound = new Audio();
  let player = null;
  let lanes = null;

  async function apiCall(name, ...args) {
    const r = await window.pywebview.api[name](...args);
    if (r?.ok === false) throw new Error(window.romanError(r.error || ''));
    return r;
  }

  function build() {
    $('page-audio').innerHTML = `
      <div class="panel preview-toolbar" hidden>
        <label for="audio-target" class="field-label mb-0 shrink-0" data-text="choose"></label>
        <select id="audio-target" class="select"></select>
        <span id="audio-note" class="small-note shrink-0" role="status"></span>
        <button type="button" class="btn-ghost shrink-0" data-do="back">${icon('arrow_back')}<span id="audio-back"></span></button>
      </div>
      <section id="audio-empty" class="panel studio-empty" hidden><p data-text="empty"></p></section>
      <div id="audio-grid" class="studio-grid" hidden>
        <section class="panel studio-player">
          <div class="preview-stage" id="audio-stage"><canvas class="preview-canvas hidden"></canvas></div>
          <div class="preview-transport">
            <input id="audio-seek" type="range" min="0" max="0" step="0.01" value="0" class="slider">
            <div class="flex items-center gap-gutter-md">
              <button id="audio-play" type="button" class="btn-primary preview-play"></button>
              <span id="audio-time" class="small-note mono flex-1"></span>
              <button id="audio-mute" type="button" class="btn-ghost"></button>
            </div>
          </div>
          <div class="studio-editor clip-editor">
            <div class="lane-row"><span class="field-label" data-text="lane_music"></span><div id="lane-music"></div></div>
            <div class="lane-row"><span class="field-label" data-text="lane_voice"></span><div id="lane-voice"></div></div>
            <p id="audio-after" class="small-note"></p>
          </div>
        </section>
        <div class="studio-side">
          <section class="panel"><div class="panel-body preview-fields">
            <div><div class="field-row"><label class="field-label mb-0" for="audio-clip-volume" data-text="clip_volume"></label><span id="audio-clip-value" class="mono text-body-sm"></span></div><input id="audio-clip-volume" type="range" min="0" max="100" step="1" class="slider"></div>
            <div><label class="check-row"><input type="checkbox" id="audio-quieter"><span data-text="quieter"></span></label><p class="small-note" data-text="quieter_note"></p></div>
          </div></section>
          <section class="panel">
            <div class="panel-header flex items-start justify-between gap-gutter-md"><div class="min-w-0"><h2 class="font-headline text-headline-sm" data-text="voice"></h2><p class="mt-1 small-note" data-text="voice_note"></p></div></div>
            <div class="panel-body preview-fields">
              <div class="flex flex-wrap gap-2"><button type="button" class="btn-ghost" data-do="record"></button><button type="button" class="btn-ghost" data-do="add-voice">${icon('upload_file')}<span data-text="voice_add"></span></button></div>
              <label class="check-row"><input type="checkbox" id="audio-headphones"><span data-text="headphones"></span></label>
              <ul id="voice-list" class="sound-list"></ul>
            </div>
          </section>
          <section class="panel">
            <div class="panel-header"><h2 class="font-headline text-headline-sm" data-text="type"></h2><p id="type-note" class="mt-1 small-note"></p></div>
            <div class="panel-body preview-fields">
              <div><label class="field-label" for="voice-text" data-text="type_text"></label><textarea id="voice-text" class="textarea voice-text" rows="3"></textarea></div>
              <div class="fall-row">
                <div><label class="field-label" for="voice-voice" data-text="type_voice"></label><div class="voice-choice"><select id="voice-voice" class="select"></select><button type="button" class="icon-btn" id="voice-sample" data-do="sample"></button></div></div>
                <div><div class="field-row"><label class="field-label mb-0" for="voice-speed" data-text="type_speed"></label><span id="voice-speed-value" class="mono text-body-sm"></span></div><input id="voice-speed" type="range" step="0.05" class="slider"></div>
              </div>
              <div class="flex flex-wrap gap-2"><button type="button" class="btn-primary" data-do="speak" data-busy-disable>${icon('hearing', 18)}<span id="voice-make"></span></button><button type="button" class="btn-ghost" data-do="new-text" id="voice-new" data-text="type_new"></button></div>
              <div id="voice-trial" class="voice-trial" role="status" hidden>
                <p id="trial-name" class="font-semibold"></p>
                <p id="trial-note" class="small-note"></p>
                <div class="flex flex-wrap gap-2"><button type="button" class="btn-ghost" data-do="trial-play" id="trial-play"></button><button type="button" class="btn-primary" data-do="trial-add" id="trial-add"></button><button type="button" class="btn-ghost" data-do="trial-discard" data-text="trial_discard"></button></div>
              </div>
              <details class="say-words"><summary data-text="words"></summary><p class="small-note" data-text="words_note"></p><div id="say-list"></div><button type="button" class="btn-ghost" data-do="add-word">${icon('add')}<span data-text="words_add"></span></button></details>
            </div>
          </section>
          <section class="panel">
            <div class="panel-header flex items-start justify-between gap-gutter-md"><div class="min-w-0"><h2 class="font-headline text-headline-sm" data-text="music"></h2><p class="mt-1 small-note" data-text="music_note"></p></div><button type="button" class="btn-ghost shrink-0" data-do="add-music">${icon('add')}<span data-text="music_add"></span></button></div>
            <div class="panel-body"><ul id="music-list" class="sound-list"></ul></div>
          </section>
        </div>
      </div>`;
  }

  function labels() {
    const page = $('page-audio');
    $('audio-note').textContent = '';
    page.querySelectorAll('[data-text]').forEach((el) => { el.textContent = t(el.dataset.text); });
    $('voice-text').placeholder = t('type_placeholder');
    $('audio-seek').setAttribute('aria-label', t('position'));
    playState();
    muteState();
    recordState();
    renderHeard();
  }

  function playState() {
    const playing = !!player?.playing;
    $('audio-play').innerHTML = `${icon(playing ? 'pause' : 'play_arrow', 20)}<span>${esc(t(playing ? 'pause' : 'play'))}</span>`;
  }

  function muteState() {
    $('audio-mute').innerHTML = icon(player?.muted ? 'volume_off' : 'volume_up', 18);
    $('audio-mute').setAttribute('aria-label', t(player?.muted ? 'unmute' : 'mute'));
  }

  function recordState() {
    const button = $('page-audio').querySelector('[data-do="record"]');
    const time = state.recorder ? D.clock((performance.now() - state.recorder.since) / 1000) : '';
    button.innerHTML = state.recorder ? `${icon('stop_circle')}<span>${esc(t('record_stop'))} · ${esc(time)}</span>` : `${icon('mic')}<span>${esc(t('record'))}</span>`;
    button.classList.toggle('recording', !!state.recorder);
  }

  function showTime(time) {
    if (!state.seeking) $('audio-seek').value = String(time);
    $('audio-time').textContent = `${D.clock(time)} / ${D.clock(player.length)}`;
    lanes.music.setTime(time);
    lanes.voices.setTime(time);
    if (state.recorder) recordState();
  }

  const musicEnd = (item) => (item.loop ? player.length : Math.min(player.length, item.at + item.seconds - item.start));

  function renderLanes() {
    lanes.music.render(sound().music.map((item, i) => ({ id: i, start: item.at, end: Math.max(item.at + 0.1, musicEnd(item)), label: item.name, kind: 'music', open: true })), player.length, state.selected?.kind === 'music' ? state.selected.index : null);
    lanes.voices.render(sound().voices.map((item, i) => ({ id: i, start: item.at, end: item.at + item.seconds, label: item.name, kind: 'voice', open: true })), player.length, state.selected?.kind === 'voices' ? state.selected.index : null);
  }

  function slider(kind, i, key, value, least, most, step, text) {
    return `<label class="sound-slider"><span class="small-note">${esc(t(key === 'start' ? 'music_start' : key))}</span><input type="range" class="slider" data-kind="${kind}" data-index="${i}" data-key="${key}" min="${least}" max="${most}" step="${step}" value="${value}"><span class="mono small-note" data-value>${esc(text(value))}</span></label>`;
  }

  const shownValue = { volume: (v) => `${Math.round(v)}%`, start: (v) => D.clock(v), fade_in: (v) => t('seconds', { count: v }), fade_out: (v) => t('seconds', { count: v }) };

  function renderLists() {
    const chosen = (kind, i) => (state.selected?.kind === kind && state.selected.index === i ? 'selected' : '');
    $('music-list').innerHTML = sound().music.map((item, i) => `<li class="${chosen('music', i)}">
      <div class="sound-name"><span class="min-w-0 flex-1 font-semibold">${esc(item.name)}</span><button type="button" class="icon-btn" data-do="remove" data-kind="music" data-index="${i}" title="${esc(t('remove'))}" aria-label="${esc(t('remove'))}">${icon('delete')}</button></div>
      ${slider('music', i, 'volume', item.volume, 0, 100, 1, shownValue.volume)}
      ${slider('music', i, 'start', item.start, 0, Math.max(0, Math.floor(item.seconds - 1)), 1, shownValue.start)}
      ${slider('music', i, 'fade_in', item.fade_in, 0, 10, 0.5, shownValue.fade_in)}
      ${slider('music', i, 'fade_out', item.fade_out, 0, 10, 0.5, shownValue.fade_out)}
      <label class="check-row"><input type="checkbox" data-kind="music" data-index="${i}" data-key="loop" ${item.loop ? 'checked' : ''}><span>${esc(t('loop'))}</span></label></li>`).join('') || `<li class="small-note">${esc(t('music_none'))}</li>`;
    $('voice-list').innerHTML = sound().voices.map((item, i) => `<li class="${chosen('voices', i)}">
      <div class="sound-name"><span class="min-w-0 flex-1"><span class="block font-semibold">${esc(item.name)}</span><span class="small-note block">${esc(t('at', { time: D.clock(item.at, true) }))} · ${esc(D.clock(item.seconds, true))}</span></span>
      <button type="button" class="btn-ghost" data-do="listen" data-index="${i}">${icon('play_arrow')}${esc(t('listen'))}</button>
      ${item.text ? `<button type="button" class="btn-ghost" data-do="edit" data-index="${i}">${esc(t('type_edit'))}</button>` : ''}
      <button type="button" class="icon-btn" data-do="remove" data-kind="voices" data-index="${i}" title="${esc(t('remove'))}" aria-label="${esc(t('remove'))}">${icon('delete')}</button></div>
      ${slider('voices', i, 'volume', item.volume, 0, 100, 1, shownValue.volume)}</li>`).join('') || `<li class="small-note">${esc(t('voice_none'))}</li>`;
  }

  function renderWords() {
    const words = Object.entries(state.data.say_words);
    $('say-list').innerHTML = [...words, ...(state.newWord ? [['', '']] : [])].map(([word, says]) => `<div class="say-row"><input class="input" maxlength="60" value="${esc(word)}" placeholder="${esc(t('words_word'))}" aria-label="${esc(t('words_word'))}"><span aria-hidden="true">=</span><input class="input" maxlength="60" value="${esc(says)}" placeholder="${esc(t('words_sound'))}" aria-label="${esc(t('words_sound'))}"><button type="button" class="icon-btn" data-do="remove-word" title="${esc(t('remove'))}" aria-label="${esc(t('remove'))}">${icon('close')}</button></div>`).join('');
  }

  async function saveWords() {
    const words = Object.fromEntries([...$('say-list').children].map((row) => [...row.querySelectorAll('input')].map((input) => input.value.trim())).filter(([word, says]) => word && says));
    try { state.data.say_words = (await apiCall('save_say_words', words)).words; renderTrial(); } catch (e) { toast(t('save_error', { error: e.message || e }), 'error'); }
  }

  function renderType() {
    const d = state.data;
    const voice = state.voice || d.standard_voice;
    $('type-note').textContent = [t('type_note'), d.voice_ready ? '' : t('type_first')].filter(Boolean).join(' ');
    $('voice-voice').innerHTML = ['american', 'british'].map((accent) => `<optgroup label="${esc(t(accent))}">${d.voices.filter((v) => v.accent === accent).map((v) => `<option value="${v.id}" ${v.id === voice ? 'selected' : ''}>${esc(v.name)} (${esc(t(v.kind))})</option>`).join('')}</optgroup>`).join('');
    [$('voice-speed').min, $('voice-speed').max] = d.speeds;
    $('voice-speed').value = String(state.speed);
    $('voice-speed-value').textContent = `${state.speed.toFixed(2)}x`;
    $('voice-text').maxLength = d.text_limit;
    $('voice-make').textContent = t(state.making ? 'type_making' : 'type_make');
    $('voice-new').hidden = !edited();
    renderTrial();
  }

  function render() {
    const d = state.data;
    $('audio-empty').hidden = !!d.target;
    $('audio-grid').hidden = !d.target;
    $('page-audio').querySelector('.preview-toolbar').hidden = !d.target;
    if (!d.target) return;
    const kind = d.targets.find((item) => item.id === d.target).kind;
    $('audio-target').innerHTML = ['montage', 'clip'].map((group) => {
      const found = d.targets.filter((item) => item.kind === group);
      return found.length ? `<optgroup label="${esc(t(`group_${group}`))}">${found.map((item) => `<option value="${esc(item.id)}" ${item.id === d.target ? 'selected' : ''}>${esc(item.label)}</option>`).join('')}</optgroup>` : '';
    }).join('');
    $('audio-back').textContent = t(`back_${kind}`);
    $('audio-after').textContent = t(`after_${kind}`);
    $('audio-clip-volume').value = String(sound().clip_volume);
    $('audio-clip-value').textContent = `${Math.round(sound().clip_volume)}%`;
    $('audio-quieter').checked = sound().quieter;
    $('audio-headphones').checked = state.headphones;
    $('audio-seek').max = String(player.length);
    renderLanes();
    renderLists();
    renderType();
    renderWords();
    window.romanApp.refreshBusy();
  }

  function changed(delay = 0, all = true) {
    player.setSound(sound());
    if (all) { renderLanes(); renderLists(); }
    state.dirty = true;
    $('audio-note').textContent = t('saving');
    clearTimeout(state.saveTimer);
    state.saveTimer = setTimeout(flush, delay);
  }

  function flush() {
    clearTimeout(state.saveTimer);
    if (!state.dirty) return state.saving;
    state.dirty = false;
    const { target } = state.data;
    const choices = JSON.parse(JSON.stringify(sound()));
    state.saving = state.saving.then(async () => {
      try {
        await apiCall('save_sound', target, choices);
        if (!state.dirty) $('audio-note').textContent = t('saved');
        return true;
      } catch (e) {
        if (state.data?.target === target) state.dirty = true;
        toast(t('save_error', { error: e.message || e }), 'error');
        return false;
      }
    });
    return state.saving;
  }

  function addVoice(item, at) {
    sound().voices.push({ volume: 100, ...item, at });
    sound().voices.sort((a, b) => a.at - b.at);
    state.selected = { kind: 'voices', index: sound().voices.findIndex((voice) => voice.file === item.file) };
    changed();
  }

  async function addFile(kind) {
    try {
      const r = await apiCall('add_sound', kind);
      if (r.cancelled) return;
      if (kind === 'music') {
        const last = sound().music[sound().music.length - 1];
        const at = last && !last.loop ? Math.min(musicEnd(last), player.length - 1) : 0;
        sound().music.push({ ...r.item, at: Math.max(0, at), volume: 25, start: 0, loop: true, fade_in: 1, fade_out: 2 });
        state.selected = { kind: 'music', index: sound().music.length - 1 };
        changed();
      } else addVoice(r.item, player.time);
    } catch (e) { toast(String(e.message || e), 'error'); }
  }

  async function record() {
    if (state.recorder) { state.recorder.stop(); return; }
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
    } catch (e) { toast(t('record_blocked'), 'error'); return; }
    if (player.time >= player.length - 0.1) await player.seek(0);
    const parts = [];
    const recorder = new MediaRecorder(stream);
    const wasMuted = player.muted;
    const { target } = state.data;
    const at = player.time;
    const stop = () => {
      if (recorder.state !== 'inactive') recorder.stop();
      player.pause();
    };
    recorder.ondataavailable = (e) => { if (e.data.size) parts.push(e.data); };
    recorder.onstop = async () => {
      stream.getTracks().forEach((track) => track.stop());
      state.recorder = null;
      player.setMuted(wasMuted);
      muteState();
      recordState();
      if (!parts.length) { toast(t('record_empty'), 'warn'); return; }
      const bytes = new Uint8Array(await new Blob(parts).arrayBuffer());
      let text = '';
      for (let i = 0; i < bytes.length; i += 32768) text += String.fromCharCode(...bytes.subarray(i, i + 32768));
      try {
        const name = t('record_name', { number: sound().voices.length + 1 });
        const r = await apiCall('add_recording', btoa(text), name);
        if (state.data.target === target) addVoice(r.item, at);
      } catch (e) { toast(String(e.message || e), 'error'); }
    };
    recorder.onstart = () => {
      state.recorder = { stop, since: performance.now() };
      if (!state.headphones) { player.setMuted(true); muteState(); }
      recordState();
      player.play();
    };
    recorder.start(1000);
  }

  const wanted = () => ({ text: $('voice-text').value.trim(), voice: $('voice-voice').value, speed: state.speed, words: JSON.stringify(state.data.say_words) });
  const edited = () => sound()?.voices.find((voice) => voice.file === state.editing);

  function hear(url, kind) {
    const same = state.heard === kind && !voiceSound.paused;
    hush();
    if (same) return;
    player.pause();
    state.heard = kind;
    voiceSound.src = url;
    voiceSound.play().catch((e) => { if (e.name !== 'AbortError') toast(t('trial_error'), 'error'); hush(); });
    renderHeard();
  }

  function hush() {
    voiceSound.pause();
    state.heard = '';
    renderHeard();
  }

  function renderHeard() {
    if (!state.bound) return;
    const button = (el, on, text) => { el.innerHTML = `${icon(on ? 'stop' : 'play_arrow')}<span>${esc(text)}</span>`; };
    button($('trial-play'), state.heard === 'trial', t(state.heard === 'trial' ? 'trial_stop' : 'trial_play'));
    const sample = $('voice-sample');
    const on = state.heard === 'sample';
    sample.innerHTML = icon(on ? 'stop' : 'play_arrow', 18);
    sample.title = t(on ? 'trial_stop' : 'sample');
    sample.setAttribute('aria-label', sample.title);
  }

  function renderTrial() {
    const trial = state.trial;
    $('voice-trial').hidden = !trial;
    if (!trial) return;
    const now = wanted();
    const old = Object.keys(now).some((key) => now[key] !== trial[key]);
    $('trial-name').textContent = trial.item.name;
    $('trial-note').textContent = old ? t('trial_old') : t(edited() ? 'trial_replace_note' : 'trial_note', { seconds: t('seconds', { count: trial.item.seconds.toFixed(1) }) });
    $('trial-add').textContent = t(edited() ? 'trial_replace' : 'trial_add');
    $('trial-add').disabled = old || state.adding;
    renderHeard();
  }

  const forget = (file) => window.pywebview.api.discard_voice(file).catch(() => {});

  function discardTrial() {
    if (!state.trial) return;
    if (state.heard === 'trial') hush();
    forget(state.trial.item.file);
    state.trial = null;
    renderTrial();
  }

  async function speak() {
    if (!wanted().text) { toast(t('type_empty'), 'warn'); $('voice-text').focus(); return; }
    await saveWords();
    const request = wanted();
    hush();
    player.pause();
    const r = await window.romanApp.runAction(() => window.pywebview.api.make_voice(request.text, request.voice, request.speed).then((answer) => ({ ...answer, error: answer.error && window.romanError(answer.error) })));
    if (!r?.ok) return;
    state.making = request;
    renderType();
  }

  function voiceMade(job) {
    const request = state.making;
    const result = (job.results || [])[0];
    state.making = null;
    if (state.data?.target) renderType();
    if (!request || job.stopped) return;
    if (result?.status !== 'spoken') {
      const reason = result?.status === 'sound_tool' ? t(`sound_${result.reason === 'space' ? 'space' : 'internet'}`) : t('voice_failed', { error: window.romanError(result?.detail || '') });
      toast(reason, 'error');
      return;
    }
    discardTrial();
    state.trial = { ...request, item: result.detail };
    state.data.voice_ready = true;
    renderType();
    if (state.visible && !state.recorder) {
      $('voice-trial').scrollIntoView({ block: 'nearest' });
      hear(`${state.data.sound_files}/${encodeURIComponent(result.detail.file)}`, 'trial');
    }
  }

  async function addTrial() {
    const { trial } = state;
    if (!trial || state.adding) return;
    const { target } = state.data;
    const old = edited();
    const at = old ? old.at : Math.max(0, Math.min(player.time, player.length - 0.1));
    hush();
    state.adding = true;
    renderTrial();
    try {
      const { file } = await apiCall('keep_voice', trial.item.file);
      state.trial = null;
      if (state.data.target !== target) return;
      if (old) sound().voices = sound().voices.filter((voice) => voice.file !== old.file);
      addVoice({ ...trial.item, file, text: trial.text, voice: trial.voice, speed: trial.speed, volume: old?.volume ?? 100 }, at);
      state.editing = null;
      $('voice-text').value = '';
      toast(t(old ? 'trial_replaced' : 'trial_added', { time: D.clock(at, true) }), 'success');
      if ((await flush()) && old) forget(old.file);
    } catch (e) {
      state.trial = null;
      toast(String(e.message || e), 'error');
    } finally {
      state.adding = false;
      renderType();
    }
  }

  async function listen(index) {
    const item = sound().voices[index];
    if (!item) return;
    state.selected = { kind: 'voices', index };
    player.pause();
    await player.seek(Math.max(0, item.at - 0.5));
    player.play();
  }

  const actions = {
    back: async () => {
      await flush();
      const montage = state.data.targets.find((item) => item.id === state.data.target).kind === 'montage';
      if (montage) window.romanMontage.choose(state.data.target); else window.romanPreview.choose(`cut/${state.data.target}.mp4`);
      window.romanApp.goPage(montage ? 'montage' : 'preview');
    },
    'add-music': () => addFile('music'),
    'add-voice': () => addFile('voice'),
    record,
    speak,
    sample: () => hear(`./voices/${$('voice-voice').value}.m4a`, 'sample'),
    'trial-play': () => hear(`${state.data.sound_files}/${encodeURIComponent(state.trial.item.file)}`, 'trial'),
    'trial-add': addTrial,
    'trial-discard': discardTrial,
    'new-text': () => { state.editing = null; $('voice-text').value = ''; renderType(); },
    'add-word': () => { state.newWord = true; renderWords(); state.newWord = false; $('say-list').lastElementChild.querySelector('input').focus(); },
    'remove-word': (button) => { button.closest('.say-row').remove(); saveWords(); },
    listen: (button) => listen(Number(button.dataset.index)),
    edit: (button) => {
      const item = sound().voices[Number(button.dataset.index)];
      state.editing = item.file;
      Object.assign(state, { voice: item.voice, speed: item.speed || 1 });
      $('voice-text').value = item.text;
      renderType();
      $('voice-text').focus();
    },
    remove: (button) => {
      sound()[button.dataset.kind].splice(Number(button.dataset.index), 1);
      state.selected = null;
      state.editing = null;
      renderType();
      changed();
    },
  };

  function bind() {
    build();
    player = new window.romanPlayer.RomanPlayer($('audio-stage'), {
      onTime: showTime, onState: (playing) => { playState(); if (playing && state.heard) hush(); if (!playing && state.recorder) state.recorder.stop(); }, onError: (error) => toast(t('play_error', { error }), 'error'),
    });
    const lane = (id, kind) => D.createLane($(id), {
      onSeek: (at) => player.seek(at),
      onSelect: (index) => { state.selected = { kind, index: Number(index) }; renderLanes(); renderLists(); },
      onChange: (index, { start }, done) => {
        sound()[kind][Number(index)].at = Math.round(start * 100) / 100;
        if (done) changed(); else player.setSound(sound());
      },
      onDelete: (index) => { sound()[kind].splice(Number(index), 1); state.selected = null; changed(); },
    });
    lanes = { music: lane('lane-music', 'music'), voices: lane('lane-voice', 'voices') };
    const page = $('page-audio');
    page.addEventListener('click', (e) => { const button = e.target.closest('[data-do]'); if (button) actions[button.dataset.do]?.(button); });
    page.addEventListener('input', (e) => {
      const { kind, index, key } = e.target.dataset;
      if (!kind || e.target.type !== 'range') return;
      sound()[kind][Number(index)][key] = Number(e.target.value);
      e.target.parentElement.querySelector('[data-value]').textContent = shownValue[key](Number(e.target.value));
      renderLanes();
      changed(400, false);
    });
    page.addEventListener('change', (e) => {
      const { kind, index, key } = e.target.dataset;
      if (kind && key === 'loop') { sound()[kind][Number(index)].loop = e.target.checked; changed(); }
      if (e.target.closest('#say-list')) saveWords();
    });
    $('audio-target').addEventListener('change', async (e) => { const next = e.target.value; await flush(); Object.assign(state, { selected: null, editing: null }); load(next); });
    $('audio-clip-volume').addEventListener('input', (e) => { sound().clip_volume = Number(e.target.value); $('audio-clip-value').textContent = `${e.target.value}%`; changed(400, false); });
    $('audio-quieter').addEventListener('change', (e) => { sound().quieter = e.target.checked; changed(); });
    $('audio-headphones').addEventListener('change', (e) => { state.headphones = e.target.checked; });
    $('voice-voice').addEventListener('change', (e) => { state.voice = e.target.value; if (state.heard === 'sample') hush(); renderTrial(); });
    $('voice-text').addEventListener('input', renderTrial);
    voiceSound.addEventListener('ended', hush);
    $('voice-speed').addEventListener('input', (e) => { state.speed = Number(e.target.value); $('voice-speed-value').textContent = `${state.speed.toFixed(2)}x`; renderTrial(); });
    $('audio-play').addEventListener('click', () => player.toggle());
    $('audio-stage').addEventListener('click', () => player.toggle());
    $('audio-mute').addEventListener('click', () => { player.setMuted(!player.muted); muteState(); });
    $('audio-seek').addEventListener('input', (e) => { state.seeking = true; player.seek(Number(e.target.value)); });
    $('audio-seek').addEventListener('change', () => { state.seeking = false; });
    document.addEventListener('keydown', (e) => {
      if (!state.visible || e.code !== 'Space' || ['BUTTON', 'SELECT', 'INPUT', 'TEXTAREA', 'SUMMARY'].includes(e.target.tagName) || e.target.closest('.lane, dialog')) return;
      e.preventDefault();
      player.toggle();
    });
  }

  async function load(target = state.target) {
    const turn = ++state.turn;
    try {
      const d = await window.pywebview.api.get_audio_data(target);
      if (turn !== state.turn || !state.visible) return;
      if (!d?.ok) throw new Error(window.romanError(d?.error || ''));
      const same = state.data?.target === d.target;
      state.data = d;
      state.target = d.target;
      const montage = d.targets.find((item) => item.id === d.target)?.kind === 'montage';
      const gains = () => (d.timeline?.items || []).forEach((item) => { item.gain = montage ? state.gains[item.clip] ?? 0 : 0; });
      gains();
      player.load(d.timeline, d.sound, { ducking: d.ducking, files: d.sound_files, ...(same ? {} : { time: 0 }) });
      render();
      showTime(player.time);
      const missing = montage ? [...new Set(d.timeline.items.map((item) => item.clip))].filter((clip) => !(clip in state.gains)) : [];
      if (!missing.length) return;
      Object.assign(state.gains, (await apiCall('clip_gains', missing)).gains);
      gains();
      player.measure();
      player.syncSound();
    } catch (e) {
      toast(t('load_error', { error: e.message || e }), 'error');
    }
  }

  async function show(language) {
    state.visible = true;
    if (!state.bound) { bind(); state.bound = true; }
    if (language !== state.language) { state.language = language; labels(); }
    if (player.playing || state.recorder) return;
    await flush();
    await load();
  }

  function leave() {
    if (!state.bound || !state.visible) return;
    state.recorder?.stop();
    hush();
    state.visible = false;
    state.turn++;
    flush();
    player.unload();
  }

  window.romanAudio = { show, leave, voiceMade, open: (target) => { if (target !== state.target) Object.assign(state, { target, selected: null, editing: null }); } };
})();
