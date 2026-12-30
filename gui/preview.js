(() => {
  const state = {
    data: null,
    target: '',
    margin: 680,
    background: 'blur',
    style: { font: '', hook_font: '', fall_in: 'none', fall_out: 'none', color: '#ffffff', outline: 'thin', highlight: '', size: 42, hook_size: 64, hook_color: '#ffffff' },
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
    deleteAllTimer: 0,
    deleteAllArmed: false,
    answerArmed: '',
    againArmed: false,
    recutting: false,
    making: false,
    makeClips: [],
    dirty: { captions: false, hook: false, face: false, trim: false, cuts: false, zooms: false, voices: false },
    trim: null,
    cuts: [],
    kept: [],
    activeVideo: null,
    bufferVideo: null,
    zooms: [],
    voices: null,
    listenBefore: false,
    face: { on: false, box: null, game: 50, split: null },
    faceBox: null,
    faceStart: null,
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
      'make_all': 'Make all videos',
      'make_title': 'Make several videos at once',
      'make_note': 'They all get the look you see now: font, size, colours, movement, subtitle position and background. Each video keeps its own subtitles and hook.',
      'make_new': 'Ready to make',
      'make_changed': 'You changed it after it was finished',
      'make_finished': 'Already finished. Tick it to make it again.',
      'make_silence': 'You still have to choose what to do with its silent parts',
      'make_select': 'Select all',
      'make_clear': 'Select none',
      'make_cancel': 'Cancel',
      'make_start': 'Make {count} videos',
      'make_start_one': 'Make 1 video',
      'making': 'Making your videos. You can watch the progress at the top.',
      'no_video': 'No video yet. Cut a clip on the Process page first.',
      'no_subs': 'This clip has no subtitles.',
      'no_speech': 'Little or no speech found, saved without subtitles.',
      'silence_ask': 'About {percent}% of this clip is silent. What do you want to do?',
      'silence_was_cut': 'The silent parts (about {percent}%) were cut out.',
      'silence_was_kept': 'You kept the whole clip. About {percent}% of it is silent.',
      'silence_note': 'Silent means almost no sound. Loud laughter, music and game sound always stay.',
      'silence_cut': 'Cut silent parts',
      'silence_keep': 'Keep whole clip',
      'silence_edits': 'This replaces your edited subtitles. Click the same button again to continue.',
      'recutting': 'Cutting this clip again. It comes back here when it is done.',
      'captions_title': 'Subtitles',
      'captions_hint': '{count} shown. Click a line to fix it.',
      'captions_saving': 'Saving...',
      'captions_saved': 'Saved. Apply puts it in the video.',
      'captions_failed': 'Not saved',
      'captions_reset': 'Reset',
      'captions_reset_confirm': 'Undo all edits?',
      'captions_reset_hint': 'Go back to the original transcription',
      'captions_delete_all': 'Delete all',
      'captions_delete_all_confirm': 'Delete all?',
      'captions_delete_all_hint': 'Remove all subtitles at once',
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
      'locked_note': 'You can only watch this one. To adjust it, choose it on the Process page and click Process this video.',
      'face_title': 'Face cam',
      'face_hint': 'For streams: the face on top, the game below. Only for this video.',
      'face_off': 'Off',
      'face_on': 'On',
      'face_choose': 'Choose the face',
      'face_change': 'Change the face',
      'face_game': 'Game: move left or right',
      'face_known': 'Roman remembers where the face of {name} is. Click On to use it.',
      'face_known_plain': 'Roman remembers where the face is in this stream. Click On to use it.',
      'face_vertical': 'This works only for vertical videos. You can change that on the Add video page.',
      'face_background': 'Not used while Face cam is on.',
      'face_dialog': 'Where is the face?',
      'face_dialog_note': 'Drag a box around the face cam. Everything inside the box goes on top of the video.',
      'face_seek': 'No face here? Go to another moment:',
      'face_cancel': 'Cancel',
      'face_use': 'Use this box',
      'face_covered': 'The hook covers the face. Drag it down.',
      'make_face': 'With face cam',
      'face_split': 'Size of the face part',
      'face_drag': 'Drag the yellow line on the video to make the face or the game bigger. Drag the game to move it.',
      'face_auto': 'Automatic size',
      'size_title': 'Text size',
      'standard_look': 'Standard look',
      'standard_note': 'Go back to the standard size, colour and font',
      'margin_title': 'Subtitle Position',
      'background_title': 'Background',
      'font_title': 'Subtitle font',
      'hook_font_title': 'Hook font',
      'font_standard': 'Standard (Arial Bold)',
      'font_add': 'Add your own font...',
      'font_added': 'Font added: {name}',
      'font_unsupported': 'This font file cannot be used. Pick a .ttf or .otf file.',
      'font_variable': 'This is a variable font, which Roman cannot use. Pick a file from the "static" folder of the same download, for example the one ending in -Bold.',
      'font_error': 'The font could not be loaded. {error}',
      'color_title': 'Text colour',
      'highlight_title': 'Highlight the spoken word',
      'highlight_off': 'Off',
      'outline_title': 'Black outline',
      'outline_thin': 'Thin',
      'outline_medium': 'Medium',
      'outline_thick': 'Thick',
      'color_white': 'White',
      'color_yellow': 'Yellow',
      'color_green': 'Green',
      'color_cyan': 'Light blue',
      'color_pink': 'Pink',
      'color_orange': 'Orange',
      'color_custom': 'Choose another colour',
      'highlight_old': 'This clip was processed before Roman could do this. Process it again to highlight its words.',
      'highlight_edits': 'This replaces your edited subtitles. Click again to continue.',
      'again': 'Process again',
      'make_no_words': 'No word highlight: open it in Preview and click Process again first.',
      'fall_in_title': 'Fall in',
      'fall_out_title': 'Fall off',
      'fall_none': 'Instant',
      'fall_fast': 'Fast',
      'fall_slow': 'Slow',
      'fall_hint': 'How each subtitle appears and disappears. Press Play to see it.',
      'group_cut': 'Ready to edit',
      'group_ready': 'Automatic versions (watch only)',
      'group_final': 'Finished (watch only)',
      'high': 'High',
      'middle': 'Middle',
      'low': 'Low',
      'default': 'Default',
      'background_blur': 'Blurred bars',
      'background_keep': 'Black bars',
      'background_none': 'Crop to fill',
      'sound_title': 'Sound',
      'sound_hint': 'For music, a recording or a typed voice-over, open the Audio page.',
      'sound_open': 'Open Audio',
      'voices_title': 'Keep mostly voices',
      'voices_off': 'Makes music quieter, and also the game sound. The first time, Roman downloads a tool of about 40 MB.',
      'voices_working': 'Finding the voices...',
      'voices_ready': 'Listen before and after. Singing stays, and it does not promise to avoid copyright claims.',
      'voices_missing': 'The voices were not found yet. Turn it off and on again.',
      'voices_strength': 'How much quieter',
      'listen_before': 'Before',
      'listen_after': 'After',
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
      'make_all': 'Buat semua video',
      'make_title': 'Buat beberapa video sekaligus',
      'make_note': 'Semuanya memakai tampilan yang kamu lihat sekarang: font, ukuran, warna, gerakan, posisi subtitle, dan latar. Subtitle dan hook tiap video tetap miliknya sendiri.',
      'make_new': 'Siap dibuat',
      'make_changed': 'Kamu mengubahnya setelah videonya jadi',
      'make_finished': 'Sudah jadi. Centang untuk membuatnya lagi.',
      'make_silence': 'Kamu belum memilih mau diapakan bagian heningnya',
      'make_select': 'Pilih semua',
      'make_clear': 'Jangan pilih semua',
      'make_cancel': 'Batal',
      'make_start': 'Buat {count} video',
      'make_start_one': 'Buat 1 video',
      'making': 'Videomu sedang dibuat. Kemajuannya terlihat di bagian atas.',
      'no_video': 'Belum ada video. Potong clip di halaman Proses dulu.',
      'no_subs': 'Clip ini tidak punya subtitle.',
      'no_speech': 'Hampir tidak ada ucapan, disimpan tanpa subtitle.',
      'silence_ask': 'Sekitar {percent}% dari clip ini sunyi. Mau diapakan?',
      'silence_was_cut': 'Bagian sunyi (sekitar {percent}%) sudah dipotong.',
      'silence_was_kept': 'Kamu menyimpan clip utuh. Sekitar {percent}% di antaranya sunyi.',
      'silence_note': 'Sunyi berarti hampir tanpa suara. Tawa keras, musik, dan suara game selalu tetap ada.',
      'silence_cut': 'Potong bagian sunyi',
      'silence_keep': 'Simpan clip utuh',
      'silence_edits': 'Ini mengganti subtitle yang sudah kamu edit. Klik tombol yang sama lagi untuk lanjut.',
      'recutting': 'Clip ini sedang dipotong ulang. Nanti muncul lagi di sini setelah selesai.',
      'captions_title': 'Subtitle',
      'captions_hint': '{count} tampil. Klik baris untuk memperbaiki.',
      'captions_saving': 'Menyimpan...',
      'captions_saved': 'Tersimpan. Terapkan untuk memasukkannya ke video.',
      'captions_failed': 'Belum tersimpan',
      'captions_reset': 'Reset',
      'captions_reset_confirm': 'Batalkan semua edit?',
      'captions_reset_hint': 'Kembali ke transkripsi asli',
      'captions_delete_all': 'Hapus semua',
      'captions_delete_all_confirm': 'Hapus semua?',
      'captions_delete_all_hint': 'Hapus semua subtitle sekaligus',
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
      'locked_note': 'Video ini hanya bisa ditonton. Untuk mengubahnya, pilih videonya di halaman Proses lalu klik Proses video ini.',
      'face_title': 'Kamera wajah',
      'face_hint': 'Untuk stream: wajah di atas, game di bawah. Hanya untuk video ini.',
      'face_off': 'Mati',
      'face_on': 'Nyala',
      'face_choose': 'Pilih wajahnya',
      'face_change': 'Ubah wajahnya',
      'face_game': 'Game: geser ke kiri atau kanan',
      'face_known': 'Roman ingat letak wajah {name}. Klik Nyala untuk memakainya.',
      'face_known_plain': 'Roman ingat letak wajah di stream ini. Klik Nyala untuk memakainya.',
      'face_vertical': 'Ini hanya bisa untuk video vertikal. Kamu bisa mengubahnya di halaman Tambah Video.',
      'face_background': 'Tidak dipakai selama Kamera wajah menyala.',
      'face_dialog': 'Di mana wajahnya?',
      'face_dialog_note': 'Tarik kotak di sekeliling kamera wajah. Semua di dalam kotak akan ada di bagian atas video.',
      'face_seek': 'Wajahnya tidak ada? Pindah ke bagian lain:',
      'face_cancel': 'Batal',
      'face_use': 'Pakai kotak ini',
      'face_covered': 'Hook menutupi wajah. Tarik hook ke bawah.',
      'make_face': 'Dengan kamera wajah',
      'face_split': 'Ukuran bagian wajah',
      'face_drag': 'Tarik garis kuning di video untuk memperbesar wajah atau game. Tarik gamenya untuk menggesernya.',
      'face_auto': 'Ukuran otomatis',
      'size_title': 'Ukuran teks',
      'standard_look': 'Tampilan standar',
      'standard_note': 'Kembali ke ukuran, warna, dan font standar',
      'margin_title': 'Posisi Subtitle',
      'background_title': 'Latar Belakang',
      'font_title': 'Font subtitle',
      'hook_font_title': 'Font hook',
      'font_standard': 'Standar (Arial Bold)',
      'font_add': 'Tambah font sendiri...',
      'font_added': 'Font ditambahkan: {name}',
      'font_unsupported': 'File font ini tidak bisa dipakai. Pilih file .ttf atau .otf.',
      'font_variable': 'Ini font variabel, yang tidak bisa dipakai Roman. Pilih file dari folder "static" di unduhan yang sama, misalnya yang berakhiran -Bold.',
      'font_error': 'Font tidak bisa dimuat. {error}',
      'color_title': 'Warna teks',
      'highlight_title': 'Sorot kata yang diucapkan',
      'highlight_off': 'Mati',
      'outline_title': 'Garis tepi hitam',
      'outline_thin': 'Tipis',
      'outline_medium': 'Sedang',
      'outline_thick': 'Tebal',
      'color_white': 'Putih',
      'color_yellow': 'Kuning',
      'color_green': 'Hijau',
      'color_cyan': 'Biru muda',
      'color_pink': 'Merah muda',
      'color_orange': 'Oranye',
      'color_custom': 'Pilih warna lain',
      'highlight_old': 'Clip ini diproses sebelum Roman punya fitur ini. Proses ulang supaya kata-katanya bisa disorot.',
      'highlight_edits': 'Ini mengganti subtitle yang sudah kamu ubah. Klik sekali lagi untuk lanjut.',
      'again': 'Proses ulang',
      'make_no_words': 'Tanpa sorotan kata: buka dulu di Pratinjau, lalu klik Proses ulang.',
      'fall_in_title': 'Jatuh masuk',
      'fall_out_title': 'Jatuh keluar',
      'fall_none': 'Langsung',
      'fall_fast': 'Cepat',
      'fall_slow': 'Lambat',
      'fall_hint': 'Cara setiap subtitle muncul dan hilang. Tekan Putar untuk melihatnya.',
      'group_cut': 'Siap diedit',
      'group_ready': 'Versi otomatis (hanya ditonton)',
      'group_final': 'Selesai (hanya ditonton)',
      'high': 'Atas',
      'middle': 'Tengah',
      'low': 'Bawah',
      'default': 'Default',
      'background_blur': 'Bar blur',
      'background_keep': 'Bar hitam',
      'background_none': 'Potong penuh layar',
      'sound_title': 'Suara',
      'sound_hint': 'Untuk musik, rekaman, atau suara yang diketik, buka halaman Audio.',
      'sound_open': 'Buka Audio',
      'voices_title': 'Utamakan suara orang',
      'voices_off': 'Mengecilkan musik, dan juga suara gamenya. Pertama kali, Roman mengunduh alat sekitar 40 MB.',
      'voices_working': 'Mencari suara orang...',
      'voices_ready': 'Dengarkan sebelum dan sesudahnya. Nyanyian tetap ada, dan ini tidak menjamin bebas klaim hak cipta.',
      'voices_missing': 'Suara orangnya belum ditemukan. Matikan lalu nyalakan lagi.',
      'voices_strength': 'Seberapa kecil',
      'listen_before': 'Sebelum',
      'listen_after': 'Sesudah',
    },
  };

  const FRAME_HEIGHT = 1920;
  const COLORS = { white: '#ffffff', yellow: '#fcee0a', green: '#39ff14', cyan: '#00e5ff', pink: '#ff4fa3', orange: '#ff8a00' };
  const D = window.romanDraw;

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  const t = (key, vars = {}) => {
    let s = (i18n[state.language] || i18n.en)[key] || i18n.en[key] || key;
    for (const [k, v] of Object.entries(vars)) s = s.replaceAll(`{${k}}`, String(v));
    return s;
  };
  const video = () => state.activeVideo || $('preview-video');

  function refreshKept() {
    if (!state.data?.duration) { state.kept = []; return; }
    const start = state.trim?.start || 0;
    const end = state.trim?.end ?? state.data.duration;
    state.kept = window.romanClipEditor.keptRanges(start, end, state.cuts);
    prepareCutBuffer();
  }

  function prepareCutBuffer() {
    const buf = state.bufferVideo;
    const v = video();
    if (!buf || state.kept.length <= 1 || !v.getAttribute('src')) return;
    const src = v.getAttribute('src');
    if (buf.getAttribute('src') !== src) { buf.src = src; buf.load(); }
    const next = state.kept.find(([s]) => s > v.currentTime + 0.05);
    if (next && Math.abs(buf.currentTime - next[0]) > 0.05) buf.currentTime = next[0];
  }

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
    if (!api || typeof api[name] !== 'function') throw new Error(window.romanError('Roman did not start completely. Close it and open it again.'));
    const result = await api[name](...args);
    if (result?.ok === false && result.error) result.error = window.romanError(result.error);
    return result;
  }

  function clock(seconds) {
    const total = Math.max(0, Math.floor(Number(seconds) || 0));
    return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, '0')}`;
  }

  function applyLabels() {
    $('btn-refresh').innerHTML = `<span class="material-symbols-outlined text-[16px]">refresh</span>${esc(t('refresh'))}`;
    $('btn-apply').innerHTML = `<span class="material-symbols-outlined text-[18px]">check</span>${esc(t('apply'))}`;
    $('btn-make-all').innerHTML = `<span class="material-symbols-outlined text-[18px]">movie</span>${esc(t('make_all'))}`;
    $('make-title').textContent = t('make_title');
    $('make-note').textContent = t('make_note');
    $('make-cancel').textContent = t('make_cancel');
    renderMakeList();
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
    armDeleteAll(false);
    $('btn-delete-all-captions').title = t('captions_delete_all_hint');
    $('margin-title').textContent = t('margin_title');
    $('font-title').textContent = t('font_title');
    $('hook-font-title').textContent = t('hook_font_title');
    $('fall-in-title').textContent = t('fall_in_title');
    $('fall-out-title').textContent = t('fall_out_title');
    $('fall-hint').textContent = t('fall_hint');
    document.querySelectorAll('[data-fall]').forEach((el) => {
      el.innerHTML = ['none', 'fast', 'slow'].map((key) => `<option value="${key}">${esc(t(`fall_${key}`))}</option>`).join('');
      el.value = state.style[el.dataset.fall];
    });
    renderFonts();
    $('color-title').textContent = t('color_title');
    $('hook-color-title').textContent = t('color_title');
    $('size-title').textContent = t('size_title');
    $('hook-size-title').textContent = t('size_title');
    document.querySelectorAll('[data-standard]').forEach((btn) => { btn.textContent = t('standard_look'); btn.title = t('standard_note'); });
    $('highlight-title').textContent = t('highlight_title');
    $('outline-title').textContent = t('outline_title');
    $('btn-again').textContent = t('again');
    document.querySelectorAll('[data-outline]').forEach((btn) => { btn.textContent = t(`outline_${btn.dataset.outline}`); });
    renderColors();
    $('face-title').textContent = t('face_title');
    $('face-hint').textContent = t('face_hint');
    $('face-split').setAttribute('aria-label', t('face_split'));
    $('face-drag').textContent = t('face_drag');
    $('btn-face-auto').textContent = t('face_auto');
    $('face-game-title').textContent = t('face_game');
    $('face-dialog-title').textContent = t('face_dialog');
    $('face-dialog-note').textContent = t('face_dialog_note');
    $('face-seek-title').textContent = t('face_seek');
    $('face-cancel').textContent = t('face_cancel');
    $('face-use').textContent = t('face_use');
    document.querySelectorAll('[data-face]').forEach((btn) => { btn.textContent = t(`face_${btn.dataset.face}`); });
    renderFace();
    $('sound-title').textContent = t('sound_title');
    $('sound-hint').textContent = t('sound_hint');
    $('voices-title').textContent = t('voices_title');
    $('voices-strength-title').textContent = t('voices_strength');
    $('btn-audio').textContent = t('sound_open');
    document.querySelectorAll('[data-listen]').forEach((btn) => { btn.textContent = t(`listen_${btn.dataset.listen}`); });
    renderVoices();
    editor?.render();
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

  function renderColors() {
    document.querySelectorAll('[data-color]').forEach((el) => {
      const key = el.dataset.color;
      const value = state.style[key];
      const names = Object.keys(COLORS).filter((name) => key !== 'highlight' || name !== 'white');
      const custom = value && !names.some((name) => COLORS[name] === value);
      el.innerHTML = (key === 'highlight' ? `<button type="button" class="swatch none ${value ? '' : 'active'}" data-value="" aria-pressed="${!value}">${esc(t('highlight_off'))}</button>` : '')
        + names.map((name) => `<button type="button" class="swatch ${COLORS[name] === value ? 'active' : ''}" style="--swatch:${COLORS[name]}" data-value="${COLORS[name]}" aria-pressed="${COLORS[name] === value}" title="${esc(t(`color_${name}`))}" aria-label="${esc(t(`color_${name}`))}"></button>`).join('')
        + `<span class="swatch custom ${custom ? 'active' : ''}" style="--swatch:${esc(value || '#ffffff')}" title="${esc(t('color_custom'))}"><span class="material-symbols-outlined text-[16px]" aria-hidden="true">add</span><input type="color" value="${esc(value || '#ffffff')}" aria-label="${esc(t('color_custom'))}"></span>`;
    });
    document.querySelectorAll('[data-outline]').forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.outline === state.style.outline);
      btn.setAttribute('aria-pressed', String(btn.dataset.outline === state.style.outline));
    });
  }

  function renderHighlightHelp() {
    const d = state.data;
    const old = !!d?.editable && !d.word_times && state.captions.length > 0 && !!state.style.highlight;
    $('highlight-help').hidden = !old;
    $('highlight-note').textContent = t(state.againArmed ? 'highlight_edits' : 'highlight_old');
  }

  function styleChanged() {
    renderColors();
    setControls();
    draw();
  }

  function renderSizes() {
    document.querySelectorAll('[data-size]').forEach((el) => {
      const { least, most } = state.data?.sizes?.[el.dataset.size] || { least: el.min, most: el.max };
      el.min = String(least);
      el.max = String(most);
      el.value = String(state.style[el.dataset.size]);
      document.querySelector(`[data-size-label="${el.dataset.size}"]`).textContent = String(state.style[el.dataset.size]);
    });
  }

  function hookStyleChanged() {
    if (!state.hook.text) return;
    clearTimeout(state.hookTimer);
    state.hookTimer = setTimeout(redrawHook, 60);
    showHookNow();
  }

  function setSize(kind, value) {
    state.style[kind] = value;
    renderSizes();
    setControls();
    if (kind === 'hook_size') {
      hookStyleChanged();
      return;
    }
    draw();
    warnOverlap();
  }

  function standardLook(part) {
    const { size, hook_size: hookSize } = state.data.sizes;
    return part === 'hook'
      ? { hook_size: hookSize.standard, hook_color: COLORS.white, hook_font: '' }
      : { size: size.standard, color: COLORS.white, font: '' };
  }

  function bindSizes() {
    document.querySelectorAll('[data-size]').forEach((el) => el.addEventListener('input', () => setSize(el.dataset.size, Number(el.value))));
    document.querySelectorAll('[data-standard]').forEach((btn) => btn.addEventListener('click', () => {
      const part = btn.dataset.standard;
      Object.assign(state.style, standardLook(part));
      renderSizes();
      renderFonts();
      styleChanged();
      if (part === 'hook') hookStyleChanged();
      else warnOverlap();
    }));
  }

  function bindColors() {
    document.querySelectorAll('[data-color]').forEach((el) => {
      const key = el.dataset.color;
      el.addEventListener('click', (e) => {
        const value = e.target.closest('button')?.dataset.value;
        if (value === undefined) return;
        state.style[key] = value;
        styleChanged();
        if (key === 'hook_color') hookStyleChanged();
        el.querySelector('button.active')?.focus();
      });
      el.addEventListener('input', (e) => {
        state.style[key] = e.target.value;
        e.target.parentElement.style.setProperty('--swatch', e.target.value);
        if (key === 'hook_color') hookStyleChanged();
        else draw();
      });
      el.addEventListener('change', styleChanged);
    });
    document.querySelectorAll('[data-outline]').forEach((btn) => btn.addEventListener('click', () => {
      state.style.outline = btn.dataset.outline;
      styleChanged();
    }));
    $('btn-again').addEventListener('click', processAgain);
  }

  async function processAgain() {
    const d = state.data;
    if (!d?.editable || state.applying || state.recutting || state.making) return;
    await saveEdits();
    if (state.edited && !state.againArmed) {
      state.againArmed = true;
      renderHighlightHelp();
      return;
    }
    state.againArmed = false;
    state.dataSeq++;
    state.recutting = true;
    state.loadSeq++;
    unloadVideo();
    showPlaceholder(t('recutting'));
    setControls();
    try {
      const r = await apiCall('process_again', d.target);
      if (!r?.ok) throw new Error(r?.error || '');
    } catch (e) {
      state.recutting = false;
      toast(String(e.message || e), 'error');
      if (state.visible) loadVideo(d.video_url);
      setControls();
    }
  }

  function renderFonts() {
    const fonts = state.data?.fonts || [];
    document.querySelectorAll('[data-font]').forEach((el) => {
      el.innerHTML = `<option value="">${esc(t('font_standard'))}</option>`
        + fonts.map((font) => `<option value="${esc(font.id)}">${esc(font.name)}</option>`).join('')
        + `<option value="add">${esc(t('font_add'))}</option>`;
      el.value = state.style[el.dataset.font];
    });
  }

  async function loadFont(id) {
    if (!id || D.fontFaces[id]) return;
    try {
      if (!(await D.loadFont(id))) return;
      draw();
      warnOverlap();
    } catch (e) {
      toast(t('font_error', { error: e.message || e }), 'error');
    }
  }

  function setFont(key, id) {
    state.style[key] = id;
    renderFonts();
    setControls();
    if (key === 'hook_font') {
      if (state.hook.text) redrawHook();
    } else {
      loadFont(id);
      draw();
      warnOverlap();
    }
  }

  async function pickFont(el) {
    const key = el.dataset.font;
    if (el.value !== 'add') {
      setFont(key, el.value);
      return;
    }
    el.value = state.style[key];
    try {
      const r = await apiCall('add_font');
      if (r?.cancelled) return;
      if (!r?.ok) {
        toast(r?.reason ? t(`font_${r.reason}`) : t('font_error', { error: r?.error || '' }), 'error');
        return;
      }
      if (state.data) state.data.fonts = r.fonts;
      setFont(key, r.id);
      toast(t('font_added', { name: r.fonts.find((font) => font.id === r.id)?.name || '' }), 'success');
    } catch (e) {
      toast(t('font_error', { error: e.message || e }), 'error');
    }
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
    editor?.setTime(v.currentTime);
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
    $('captions-note').textContent = text || (state.captions.length ? t('captions_hint', { count }) : t(state.data?.no_speech ? 'no_speech' : 'no_subs'));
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
      return `<optgroup label="${esc(t(`group_${folder}`))}">${items.map((c) => `<option value="${esc(c.id)}" ${c.id === target ? 'selected' : ''}>${esc(c.label || c.name)}</option>`).join('')}</optgroup>`;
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
    if (!state.data || !Object.values(dirty).some(Boolean)) return state.saving;
    state.dirty = { captions: false, hook: false, face: false, trim: false, cuts: false, zooms: false, voices: false };
    const { target, version } = state.data;
    const jobs = [];
    if (dirty.captions) jobs.push(['captions', 'save_captions', state.captions.map((c) => ({ text: c.text, hidden: !!c.hidden }))]);
    if (dirty.hook) jobs.push(['hook', 'save_hook', { ...state.hook }]);
    if (dirty.face) jobs.push(['face', 'save_face', { ...state.face }]);
    if (dirty.trim) jobs.push(['trim', 'save_trim', state.trim]);
    if (dirty.cuts) jobs.push(['cuts', 'save_cuts', state.cuts]);
    if (dirty.zooms) jobs.push(['zooms', 'save_zooms', state.zooms]);
    if (dirty.voices) jobs.push(['voices', 'save_voices', { on: state.voices.on, strength: state.voices.strength }]);
    state.saving = state.saving.then(async () => {
      let saved = true;
      for (const job of jobs) saved = (await saveEdit(target, version, ...job)) && saved;
      return saved;
    });
    return state.saving;
  }

  async function saveEdit(target, version, kind, method, value) {
    const note = kind === 'captions' ? captionsNote : (text) => { if (['hook', 'face'].includes(kind)) $(`${kind}-note`).textContent = text; };
    let error = '';
    try {
      const r = await apiCall(method, target, version, value);
      if (r?.ok) {
        if (state.data?.target === target) {
          if (kind === 'captions') {
            state.edited = r.edited;
            r.captions.forEach((c, i) => { if (state.captions[i]?.text === c.text) state.captions[i].words = c.words; });
            draw();
          }
          if (r.started) { state.voices.working = true; renderVoices(); }
          if (!state.dirty[kind]) note(t(kind === 'captions' ? 'captions_saved' : 'saved'));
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

  function keptTimeAt(srcTime) {
    const kept = state.kept.length ? state.kept : [[state.trim?.start || 0, state.trim?.end ?? (state.data?.duration || 0)]];
    let offset = 0;
    for (const [s, e] of kept) {
      if (srcTime < s) return offset;
      if (srcTime <= e) return offset + (srcTime - s);
      offset += e - s;
    }
    return offset;
  }

  function hookAlpha(time) {
    return D.hookAlpha(state.hook, keptTimeAt(time), state.data.hook_fade);
  }

  function hookBox() {
    return state.data?.editable ? D.hookBox(state.data, { ...state.hook, image: state.hookImage }) : null;
  }

  function faceUsable() {
    return !!state.data?.editable && state.data.height > state.data.width;
  }

  function faceLayout() {
    return state.data?.editable ? D.faceLayout(state.face, state.data, video().videoWidth, video().videoHeight) : null;
  }

  function renderFace() {
    const usable = faceUsable();
    const { on, box, game, split } = state.face;
    const name = state.data?.streamer || '';
    document.querySelectorAll('[data-face]').forEach((btn) => {
      const active = (btn.dataset.face === 'on') === (on && usable);
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-pressed', String(active));
    });
    $('btn-face').textContent = t(box ? 'face_change' : 'face_choose');
    $('btn-face').hidden = !on || !usable;
    $('face-game-wrap').hidden = !on || !usable;
    $('face-split-wrap').hidden = !on || !usable;
    $('btn-face-auto').hidden = !split;
    $('face-game').value = String(game);
    $('background-note').textContent = on && usable ? t('face_background') : '';
    $('face-note').textContent = !usable ? t('face_vertical') : box && !on ? t(/^v\d+$/.test(name) || !name ? 'face_known_plain' : 'face_known', { name }) : '';
  }

  function faceChanged(delay = 0) {
    state.dirty.face = true;
    renderFace();
    editor?.render();
    $('face-note').textContent = t('captions_saving');
    setControls();
    draw();
    warnOverlap();
    queueSave(delay);
  }

  function shownPicture() {
    const canvas = $('preview-canvas');
    const rect = canvas.getBoundingClientRect();
    const fit = Math.min(rect.width / canvas.width, rect.height / canvas.height);
    return {
      left: rect.left + (rect.width - canvas.width * fit) / 2,
      top: rect.top + (rect.height - canvas.height * fit) / 2,
      width: canvas.width * fit,
      scale: fit * canvas.width / state.data.width,
    };
  }

  function placeSplit() {
    const el = $('face-split');
    const layout = !state.applying && !state.recutting && !state.making && !$('preview-canvas').classList.contains('hidden') && faceLayout();
    el.hidden = !layout;
    if (!layout) return;
    const picture = shownPicture();
    const stage = el.parentElement.getBoundingClientRect();
    const share = layout.top / state.data.height;
    el.style.left = `${picture.left - stage.left}px`;
    el.style.width = `${picture.width}px`;
    el.style.top = `${picture.top - stage.top + layout.top * picture.scale}px`;
    el.setAttribute('aria-valuemin', String(Math.round(state.data.face_limits[3] * 100)));
    el.setAttribute('aria-valuemax', String(Math.round((1 - state.data.face_limits[3]) * 100)));
    el.setAttribute('aria-valuenow', String(Math.round(share * 100)));
    el.setAttribute('aria-valuetext', `${Math.round(share * 100)}%`);
  }

  function setSplit(share) {
    const least = state.data.face_limits[3];
    state.face.split = Math.round(Math.max(least, Math.min(1 - least, share)) * 10000) / 10000;
    faceChanged(400);
  }

  function gameRoom(layout) {
    return layout ? video().videoWidth - layout.game[2] : 0;
  }

  function onGame(point) {
    const layout = faceLayout();
    return gameRoom(layout) > 2 && !state.applying && !state.making && point.y > layout.top && point.y < state.data.height
      && point.x >= 0 && point.x <= state.data.width;
  }

  function bindSplit() {
    const el = $('face-split');
    let grip = null;
    el.addEventListener('pointerdown', (e) => {
      if (e.button !== 0) return;
      grip = framePoint(e).y - faceLayout().top;
      el.setPointerCapture(e.pointerId);
      el.classList.add('dragging');
    });
    el.addEventListener('pointermove', (e) => {
      if (grip !== null && !el.hidden) setSplit((framePoint(e).y - grip) / state.data.height);
    });
    const release = () => { grip = null; el.classList.remove('dragging'); };
    el.addEventListener('pointerup', release);
    el.addEventListener('pointercancel', release);
    el.addEventListener('keydown', (e) => {
      const step = { ArrowUp: -0.01, ArrowDown: 0.01, PageUp: -0.05, PageDown: 0.05 }[e.key];
      if (!step) return;
      e.preventDefault();
      setSplit(faceLayout().top / state.data.height + step);
    });
    $('btn-face-auto').addEventListener('click', () => {
      state.face.split = null;
      faceChanged();
    });
    new ResizeObserver(placeSplit).observe($('preview-canvas'));
  }

  function drawFaceDialog() {
    const v = video();
    const canvas = $('face-canvas');
    canvas.width = 960;
    canvas.height = Math.round(960 * v.videoHeight / v.videoWidth);
    const ctx = canvas.getContext('2d');
    ctx.drawImage(v, 0, 0, canvas.width, canvas.height);
    $('face-use').disabled = !state.faceBox;
    if (!state.faceBox) return;
    const [x, y, w, h] = state.faceBox.map((value, i) => value * (i % 2 ? canvas.height : canvas.width));
    ctx.fillStyle = 'rgb(0 0 0 / 0.55)';
    ctx.beginPath();
    ctx.rect(0, 0, canvas.width, canvas.height);
    ctx.rect(x, y, w, h);
    ctx.fill('evenodd');
    ctx.strokeStyle = '#fcee0a';
    ctx.lineWidth = 3;
    ctx.strokeRect(x, y, w, h);
  }

  function openFaceDialog() {
    const v = video();
    if ($('btn-play').disabled) return;
    v.pause();
    state.faceBox = state.face.box;
    state.faceStart = null;
    $('face-seek').max = String(v.duration || 0);
    $('face-seek').value = String(v.currentTime);
    drawFaceDialog();
    $('face-dialog').showModal();
  }

  function bindFace() {
    const canvas = $('face-canvas');
    const point = (e) => {
      const rect = canvas.getBoundingClientRect();
      return [(e.clientX - rect.left) / rect.width, (e.clientY - rect.top) / rect.height].map((value) => Math.max(0, Math.min(1, value)));
    };
    canvas.addEventListener('pointerdown', (e) => {
      if (e.button !== 0) return;
      state.faceStart = point(e);
      canvas.setPointerCapture(e.pointerId);
    });
    canvas.addEventListener('pointermove', (e) => {
      if (!state.faceStart) return;
      const [x, y] = point(e);
      const [fromX, fromY] = state.faceStart;
      const box = [Math.min(x, fromX), Math.min(y, fromY), Math.abs(x - fromX), Math.abs(y - fromY)];
      if (Math.min(box[2], box[3]) < state.data.face_limits[2]) return;
      state.faceBox = box;
      drawFaceDialog();
    });
    const release = () => { state.faceStart = null; };
    canvas.addEventListener('pointerup', release);
    canvas.addEventListener('pointercancel', release);
    $('face-seek').addEventListener('input', (e) => { video().currentTime = Number(e.target.value); });
    video().addEventListener('seeked', () => { if ($('face-dialog').open) drawFaceDialog(); });
    $('face-cancel').addEventListener('click', () => $('face-dialog').close());
    $('face-use').addEventListener('click', () => {
      state.face = { ...state.face, on: true, box: state.faceBox };
      $('face-dialog').close();
      faceChanged();
    });
    $('btn-face').addEventListener('click', openFaceDialog);
    $('face-game').addEventListener('input', (e) => {
      state.face.game = Number(e.target.value);
      faceChanged(400);
    });
    document.querySelectorAll('[data-face]').forEach((btn) => btn.addEventListener('click', () => {
      const on = btn.dataset.face === 'on';
      if (on === state.face.on) return;
      if (on && !state.face.box) {
        openFaceDialog();
        return;
      }
      state.face.on = on;
      faceChanged();
    }));
  }

  function warnOverlap() {
    const box = hookBox();
    const d = state.data;
    let overlap = false;
    if (box && state.captions.some((c) => !c.hidden && (!state.hook.seconds || c.start < state.hook.seconds))) {
      const bottom = d.height - state.margin * d.height / FRAME_HEIGHT;
      const ctx = $('preview-canvas').getContext('2d');
      const { css, size } = captionFont(1);
      ctx.save();
      ctx.font = css;
      const shown = state.captions.filter((c) => !c.hidden && (!state.hook.seconds || c.start < state.hook.seconds));
      const rows = Math.max(...shown.map((c) => wrapLines(ctx, c.text, d.width - 40).length));
      ctx.restore();
      overlap = box.y < bottom && box.y + box.h > bottom - rows * size;
    }
    const face = box && faceLayout();
    const covered = !!face && box.y < face.top && box.y + box.h > 0;
    $('hook-warning').textContent = overlap ? t('hook_overlap') : covered ? t('face_covered') : '';
  }

  async function redrawHook() {
    const seq = ++state.hookDraw;
    let next = null;
    try {
      const r = await apiCall('draw_hook', state.hook.text, state.style.hook_font, state.style.hook_size, state.style.hook_color);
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
    const { left, top, scale } = shownPicture();
    return { x: (e.clientX - left) / scale, y: (e.clientY - top) / scale };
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
      if (onHook(point)) state.drag = { from: point.y, top: state.hook.top };
      else if (onGame(point)) state.drag = { from: point.x, game: state.face.game };
      else return;
      canvas.setPointerCapture(e.pointerId);
    });
    canvas.addEventListener('pointermove', (e) => {
      if (!state.data?.editable) return;
      const point = framePoint(e);
      const moving = state.drag?.game !== undefined;
      canvas.classList.toggle('grab', !moving && onHook(point));
      canvas.classList.toggle('move-game', moving || (!state.drag && !onHook(point) && onGame(point)));
      if (!state.drag) return;
      const moved = (moving ? point.x : point.y) - state.drag.from;
      if (!state.dragged && Math.abs(moved) < 12) return;
      state.dragged = true;
      if (moving) {
        const layout = faceLayout();
        const change = moved * layout.game[2] / state.data.width / gameRoom(layout) * 100;
        state.face.game = Math.round(Math.max(0, Math.min(100, state.drag.game - change)) * 10) / 10;
        faceChanged(400);
        return;
      }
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

  function renderQuestion() {
    const silence = state.data?.editable ? state.data.silence : null;
    $('preview-question').hidden = !silence;
    if (!silence) return;
    const answer = silence.answer;
    $('preview-question').classList.toggle('answered', !!answer);
    $('question-text').textContent = t(!answer ? 'silence_ask' : answer === 'cut' ? 'silence_was_cut' : 'silence_was_kept', { percent: Math.round(silence.share * 100) });
    $('question-note').textContent = t(state.recutting ? 'recutting' : state.answerArmed ? 'silence_edits' : 'silence_note');
    for (const value of ['cut', 'keep']) {
      const button = $(`btn-silence-${value}`);
      button.textContent = t(`silence_${value}`);
      button.hidden = answer === value;
      button.disabled = state.applying || state.recutting || state.making;
    }
  }

  async function answerSilence(answer) {
    const d = state.data;
    if (!d?.silence || state.applying || state.recutting) return;
    const cutsAgain = (answer === 'cut') !== !!d.silence.cut;
    await saveEdits();
    if (cutsAgain && state.edited && state.answerArmed !== answer) {
      state.answerArmed = answer;
      renderQuestion();
      return;
    }
    state.answerArmed = '';
    const seq = ++state.dataSeq;
    if (cutsAgain) {
      state.recutting = true;
      state.loadSeq++;
      unloadVideo();
      showPlaceholder(t('recutting'));
    }
    setControls();
    try {
      const r = await apiCall('answer_silence', d.target, d.version, answer);
      if (!r?.ok) throw new Error(r?.error || '');
      if (!r.started) {
        state.recutting = false;
        if (seq === state.dataSeq) state.data.silence = r.silence;
      }
    } catch (e) {
      state.recutting = false;
      toast(t('edit_error', { error: e.message || e }), 'error');
      if (state.visible) loadVideo(d.video_url);
    }
    setControls();
  }

  function armReset(armed) {
    clearTimeout(state.resetTimer);
    state.resetArmed = armed;
    $('btn-reset-captions').textContent = t(armed ? 'captions_reset_confirm' : 'captions_reset');
    if (armed) state.resetTimer = setTimeout(() => armReset(false), 4000);
  }

  function armDeleteAll(armed) {
    clearTimeout(state.deleteAllTimer);
    state.deleteAllArmed = armed;
    $('btn-delete-all-captions').textContent = t(armed ? 'captions_delete_all_confirm' : 'captions_delete_all');
    if (armed) state.deleteAllTimer = setTimeout(() => armDeleteAll(false), 4000);
  }

  function deleteAllCaptions() {
    if (!state.data?.editable || !state.captions.some((c) => !c.hidden)) return;
    if (!state.deleteAllArmed) {
      armDeleteAll(true);
      return;
    }
    armDeleteAll(false);
    state.captions.forEach((c, i) => {
      c.hidden = true;
      updateCaptionRow(i);
    });
    captionsChanged();
    markActiveCaption();
    setControls();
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
    $('btn-delete-all-captions').addEventListener('click', deleteAllCaptions);
  }

  function captionFont(scale) {
    return D.captionFont({ style: state.style, fonts: state.data.fonts }, scale);
  }

  const { wrapLines } = D;

  function draw() {
    const v = video();
    const d = state.data;
    if (!d) return;
    const drawn = D.drawFrame($('preview-canvas'), v, {
      ...d, plain: !d.editable, margin: state.margin, background: state.background, style: state.style, captions: state.captions, face: state.face, zooms: state.zooms,
      time: v.currentTime, playing: !v.paused, hook: { ...state.hook, image: state.hookImage }, hookTime: keptTimeAt(v.currentTime),
    });
    if (!drawn) return;
    $('preview-canvas').classList.remove('hidden');
    $('preview-placeholder').classList.add('hidden');
    placeSplit();
  }

  let editor = null;
  const voiceSound = new Audio();

  function clipForEditor() {
    const d = state.data;
    if (!d?.editable || !d.duration) return null;
    return {
      ...d, clip: d.target.slice('cut/'.length).replace(/\.mp4$/, ''), start: state.trim?.start || 0, end: state.trim?.end ?? d.duration, cuts: state.cuts, zooms: state.zooms, face: state.face,
      faceOn: state.face.on && faceUsable(), setFace: (face) => { state.face = { ...state.face, box: face.box }; renderFace(); },
    };
  }

  function editClip(patch, done) {
    if (patch.trim) {
      const { start, end } = patch.trim;
      state.trim = start < 0.05 && end > state.data.duration - 0.05 ? null : { start, end };
      state.dirty.trim = true;
    }
    if (patch.cuts) { state.cuts = patch.cuts; state.dirty.cuts = true; }
    if (patch.trim || patch.cuts) refreshKept();
    if (patch.zooms) { state.zooms = patch.zooms; state.dirty.zooms = true; }
    draw();
    if (done) queueSave(150);
  }

  function renderVoices() {
    const v = state.voices || { on: false, strength: 80 };
    const ready = !!v.on && !!v.url;
    $('voices-on').checked = !!v.on;
    $('voices-wrap').hidden = !ready;
    $('voices-strength').value = String(v.strength);
    $('voices-strength-label').textContent = `${v.strength}%`;
    $('voices-note').textContent = t(!v.on ? 'voices_off' : ready ? 'voices_ready' : v.working || state.data?.job?.job_name === 'Find voices' && state.data.job.busy ? 'voices_working' : 'voices_missing');
    document.querySelectorAll('[data-listen]').forEach((btn) => {
      const active = (btn.dataset.listen === 'before') === state.listenBefore;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-pressed', String(active));
    });
    if (ready && voiceSound.dataset.url !== v.url) { voiceSound.dataset.url = v.url; voiceSound.src = v.url; }
    if (!ready && voiceSound.dataset.url) { delete voiceSound.dataset.url; voiceSound.removeAttribute('src'); voiceSound.load(); }
    playVoices();
  }

  function playVoices() {
    const v = video();
    const on = !!voiceSound.dataset.url && !state.listenBefore;
    const share = on ? state.voices.strength / 100 : 0;
    v.volume = 1 - share;
    voiceSound.volume = share;
    voiceSound.muted = v.muted;
    if (!on || v.paused || v.ended) { voiceSound.pause(); return; }
    if (Math.abs(voiceSound.currentTime - v.currentTime) > 0.15) voiceSound.currentTime = v.currentTime;
    if (voiceSound.paused) voiceSound.play().catch(() => {});
  }

  function keepInTrim() {
    const v = video();
    if ((!state.trim && !state.cuts.length) || v.paused || v.seeking) return;
    const kept = state.kept;
    if (!kept.length) return;
    const lastEnd = kept[kept.length - 1][1];
    if (v.currentTime >= lastEnd - 0.02) { v.pause(); v.currentTime = Math.max(kept[0][0], lastEnd - 0.02); return; }
    const now = v.currentTime;
    const inside = kept.some(([s, e]) => now >= s - 0.02 && now < e - 0.02);
    if (!inside) {
      const next = kept.find(([s]) => s > now - 0.02);
      if (!next) return;
      const buf = state.bufferVideo;
      if (buf && buf.getAttribute('src') === v.getAttribute('src') && buf.readyState >= 2 && !buf.seeking && Math.abs(buf.currentTime - next[0]) < 0.2) {
        buf.muted = v.muted;
        buf.volume = v.volume;
        v.pause();
        state.activeVideo = buf;
        state.bufferVideo = v;
        buf.play().catch(() => {});
        playVoices();
        prepareCutBuffer();
        return;
      }
      v.currentTime = next[0];
      prepareCutBuffer();
    }
  }

  function bindSound() {
    editor = window.romanClipEditor.create($('preview-editor'), {
      getClip: clipForEditor, change: editClip, toast, video,
      seek: (at) => { video().pause(); video().currentTime = at; },
      time: () => video().currentTime,
    });
    const changed = (delay) => { state.dirty.voices = true; renderVoices(); queueSave(delay); };
    $('voices-on').addEventListener('change', (e) => { state.voices.on = e.target.checked; state.listenBefore = false; changed(0); });
    $('voices-strength').addEventListener('input', (e) => { state.voices.strength = Number(e.target.value); changed(400); });
    document.querySelectorAll('[data-listen]').forEach((btn) => btn.addEventListener('click', () => { state.listenBefore = btn.dataset.listen === 'before'; renderVoices(); }));
    $('btn-audio').addEventListener('click', async () => {
      if (!(await saveEdits())) return;
      window.romanAudio.open(clipForEditor().clip);
      window.romanApp.goPage('audio');
    });
  }

  function drawLoop() {
    cancelAnimationFrame(state.drawHandle);
    const step = () => {
      keepInTrim();
      playVoices();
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
    if (state.trim || state.cuts.length) {
      const start = state.trim?.start || 0;
      const end = state.trim?.end ?? (state.data?.duration || 0);
      const kept = window.romanClipEditor.keptRanges(start, end, state.cuts);
      const inside = kept.some(([s, e]) => v.currentTime >= s - 0.05 && v.currentTime < e - 0.05);
      if (!inside) v.currentTime = kept[0][0];
    }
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
    placeSplit();
  }

  function unloadVideo() {
    [state.activeVideo || $('preview-video'), state.bufferVideo].filter(Boolean).forEach((el) => {
      el.pause();
      el.removeAttribute('src');
      el.load();
    });
    delete voiceSound.dataset.url;
    voiceSound.removeAttribute('src');
    voiceSound.load();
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
      renderVoices();
      setLayout();
      warnOverlap();
      state.resumeAt = null;
      const first = state.captions.find((c) => !c.hidden);
      if (resumeAt !== null) v.currentTime = resumeAt;
      else if (first) v.currentTime = (first.start + first.end) / 2;
      draw();
      updateTime();
      prepareCutBuffer();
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
    const waiting = state.applying || state.recutting || state.making;
    const locked = !editable || waiting;
    renderQuestion();
    renderHighlightHelp();
    editor?.setLocked(locked);
    $('voices-on').disabled = locked;
    $('voices-strength').disabled = locked;
    $('btn-audio').disabled = locked;
    $('btn-again').disabled = locked;
    document.querySelectorAll('[data-color] button, [data-color] input, [data-outline]').forEach((el) => { el.disabled = locked; });
    $('preview-margin').disabled = locked;
    $('preview-background').disabled = locked || (state.face.on && faceUsable());
    $('btn-face').disabled = locked;
    $('face-game').disabled = locked;
    $('btn-face-auto').disabled = locked;
    document.querySelectorAll('[data-size]').forEach((el) => { el.disabled = locked; });
    document.querySelectorAll('[data-standard]').forEach((btn) => {
      btn.disabled = locked || Object.entries(standardLook(btn.dataset.standard)).every(([key, value]) => state.style[key] === value);
    });
    placeSplit();
    document.querySelectorAll('[data-face]').forEach((btn) => { btn.disabled = locked || !faceUsable(); });
    document.querySelectorAll('[data-font], [data-fall]').forEach((el) => { el.disabled = locked; });
    for (const id of ['hook-text', 'hook-top', 'hook-time', 'hook-seconds']) $(id).disabled = locked;
    $('btn-apply').disabled = locked;
    $('preview-target').disabled = waiting;
    $('btn-refresh').disabled = waiting;
    $('btn-make-all').disabled = waiting || !state.data?.clips.some((c) => c.folder === 'cut');
    $('btn-reset-captions').disabled = locked || !state.edited;
    $('btn-delete-all-captions').disabled = locked || !state.captions.some((c) => !c.hidden);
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
      state.dirty = { captions: false, hook: false, face: false, trim: false, cuts: false, zooms: false, voices: false };
      state.saving = Promise.resolve(true);
      const d = await apiCall('get_preview_data', target);
      if (seq !== state.dataSeq) return;
      if (d?.ok === false) throw new Error(d.error || t('load_error', { error: '' }));
      state.data = d;
      state.captions = d.captions || [];
      state.edited = !!d.edited;
      state.answerArmed = '';
      state.againArmed = false;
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
        state.style = d.style;
        document.querySelectorAll('[data-fall]').forEach((el) => { el.value = state.style[el.dataset.fall]; });
        setMargin(d.margin_v);
      }
      renderFonts();
      renderSizes();
      renderColors();
      loadFont(state.style.font);
      $('preview-background').value = state.background;
      state.face = d.face;
      state.trim = d.trim;
      state.cuts = d.cuts || [];
      refreshKept();
      state.zooms = d.zooms || [];
      state.voices = d.voices;
      state.listenBefore = false;
      editor.clear();
      renderCaptions();
      renderHook();
      renderFace();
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
      const r = await apiCall('apply_preview', state.target, state.margin, state.background, state.style);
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

  function renderMakeList() {
    $('make-list').innerHTML = state.makeClips.map((c, i) => `<li><label>
      <input type="checkbox" data-index="${i}" ${c.chosen ? 'checked' : ''}>
      <span><span class="block font-semibold">${esc(c.label)}</span><span class="small-note block">${esc([t(`make_${c.state}`), c.face && t('make_face')].filter(Boolean).join(' · '))}</span>${c.no_words && state.style.highlight ? `<span class="small-note hook-warning block">${esc(t('make_no_words'))}</span>` : ''}</span>
    </label></li>`).join('');
    renderMakeButtons();
  }

  function renderMakeButtons() {
    const count = state.makeClips.filter((c) => c.chosen).length;
    $('make-start').textContent = count === 1 ? t('make_start_one') : t('make_start', { count });
    $('make-start').disabled = !count;
    $('make-toggle').textContent = t(count === state.makeClips.length ? 'make_clear' : 'make_select');
  }

  async function openMakeList() {
    try {
      if (!(await saveEdits())) throw new Error(t('captions_failed'));
      const r = await apiCall('get_finish_list');
      if (!r?.ok) throw new Error(r?.error || '');
      state.makeClips = r.clips.map((c) => ({ ...c, chosen: c.state === 'new' || c.state === 'changed' }));
      renderMakeList();
      $('make-dialog').showModal();
    } catch (e) {
      toast(String(e.message || e), 'error');
    }
  }

  async function makeVideos() {
    $('make-start').disabled = true;
    try {
      const r = await apiCall('finish_videos', state.makeClips.filter((c) => c.chosen).map((c) => c.id), state.margin, state.background, state.style);
      if (!r?.ok) throw new Error(r?.error || '');
      state.making = true;
      if (!state.data?.editable) {
        state.loadSeq++;
        unloadVideo();
        showPlaceholder(t('making'));
      }
      toast(t('making'), 'info');
    } catch (e) {
      toast(String(e.message || e), 'error');
    }
    $('make-dialog').close();
    setControls();
  }

  function bindMake() {
    $('btn-make-all').addEventListener('click', openMakeList);
    $('make-cancel').addEventListener('click', () => $('make-dialog').close());
    $('make-start').addEventListener('click', makeVideos);
    $('make-toggle').addEventListener('click', () => {
      const chosen = !state.makeClips.every((c) => c.chosen);
      state.makeClips.forEach((c) => { c.chosen = chosen; });
      renderMakeList();
    });
    $('make-list').addEventListener('change', (e) => {
      state.makeClips[Number(e.target.dataset.index)].chosen = e.target.checked;
      renderMakeButtons();
    });
  }

  function bind() {
    bindMake();
    bindSound();
    bindColors();
    bindFace();
    bindSplit();
    bindSizes();
    const primary = $('preview-video');
    const secondary = document.createElement('video');
    secondary.className = 'preview-source';
    secondary.playsInline = true;
    secondary.preload = 'auto';
    primary.parentElement.appendChild(secondary);
    state.activeVideo = primary;
    state.bufferVideo = secondary;
    bindCaptions();
    bindHook();
    const attachVideoEvents = (el) => {
      el.addEventListener('play', () => { if (el === video()) { updatePlayButton(); drawLoop(); } });
      el.addEventListener('pause', () => { if (el === video()) { updatePlayButton(); draw(); updateTime(); } });
      el.addEventListener('ended', () => { if (el === video()) updatePlayButton(); });
      el.addEventListener('seeked', () => { if (el === video()) { draw(); updateTime(); prepareCutBuffer(); } });
      el.addEventListener('volumechange', () => { if (el === video()) updateMuteButton(); });
      for (const name of ['pause', 'seeked', 'ended']) el.addEventListener(name, () => { if (el === video()) playVoices(); });
    };
    attachVideoEvents(primary);
    attachVideoEvents(secondary);
    $('btn-play').addEventListener('click', togglePlay);
    $('preview-canvas').addEventListener('click', () => {
      if (state.dragged) state.dragged = false; else togglePlay();
    });
    $('btn-mute').addEventListener('click', () => { const muted = !video().muted; primary.muted = muted; secondary.muted = muted; });
    $('btn-refresh').addEventListener('click', () => loadData());
    $('btn-apply').addEventListener('click', applyLook);
    $('btn-silence-cut').addEventListener('click', () => answerSilence('cut'));
    $('btn-silence-keep').addEventListener('click', () => answerSilence('keep'));
    $('preview-target').addEventListener('change', (e) => { state.resumeAt = null; loadData(e.target.value, true); });
    $('preview-seek').addEventListener('input', (e) => {
      state.seeking = true;
      video().currentTime = Number(e.target.value);
    });
    $('preview-seek').addEventListener('change', () => { state.seeking = false; });
    $('preview-margin').addEventListener('input', (e) => setMargin(Number(e.target.value)));
    $('preview-background').addEventListener('change', (e) => { state.background = e.target.value; draw(); });
    document.querySelectorAll('[data-font]').forEach((el) => el.addEventListener('change', () => pickFont(el)));
    document.querySelectorAll('[data-fall]').forEach((el) => el.addEventListener('change', () => { state.style[el.dataset.fall] = el.value; draw(); }));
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
    if (state.recutting || state.making) {
      const d = await apiCall('get_preview_data', state.target);
      if (d?.job?.busy) {
        if (state.making && state.data?.editable && !video().getAttribute('src')) loadVideo(state.data.video_url);
        return;
      }
      if (state.recutting) state.resumeAt = null;
      state.recutting = false;
      state.making = false;
      await loadData(state.target, true);
      return;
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
      const same = ['target', 'video_url', 'version', 'width', 'height'].every((key) => d[key] === state.data[key]);
      if (!same) {
        state.resumeAt = null;
        await loadData(state.target, true);
        return;
      }
      state.data.clips = d.clips;
      state.data.job = d.job;
      if (d.voices && state.voices && !state.dirty.voices) { state.voices = d.voices; renderVoices(); }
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

  function choose(target) {
    if (target === state.target) return;
    state.target = target;
    state.data = null;
    state.resumeAt = null;
  }

  window.romanPreview = { show, leave, choose };
})();
