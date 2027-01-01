(() => {
  const D = window.romanDraw;
  const COLORS = ['#ffffff', '#fcee0a', '#00d9e8', '#22c55e', '#ff5449', '#f97316', '#e879f9', '#101114'];
  const state = {
    data: null,
    target: null,
    selected: null,
    tab: 'text',
    bound: false,
    visible: false,
    language: '',
    saving: Promise.resolve(true),
    saveTimer: 0,
    dirty: false,
    turn: 0,
    gains: {},
    chosen: [],
    adding: false,
    dragged: null,
    deleteArmed: false,
    capEdits: {},
    capResetArmed: false,
    capDeleteAllArmed: false,
    soundSelected: null,
    recorder: null,
    trial: null,
    heard: '',
    editingVoice: null,
    voice: '',
    speed: 1,
    headphones: false,
    makeClips: [],
    addingMusic: false,
    musicUrl: '',
    downloadingMusic: false,
    addingVoice: false,
    addingImage: false,
    selectedImage: null,
    ttsText: '',
  };

  const i18n = {
    en: {
      'empty': 'Add a video on the Add video page and process it. Then you can edit, combine, add text, music and render here.',
      'choose': 'Video',
      'group_montage': 'Montages',
      'group_clip': 'Clips',
      'new_montage': 'New montage',
      'combine': 'Combine with more clips',
      'make_all': 'Make all',
      'render': 'Render',
      'render_again': 'Render again',
      'state_new': 'Not made yet',
      'state_finished': 'Finished',
      'state_changed': 'Changed after render',
      'state_silence': 'Choose silence',
      'shape_vertical': '9:16',
      'shape_horizontal': '16:9',
      'resolution': 'Resolution',
      'sub_redetect': 'Re-detect',
      'sub_preset_label': 'Game preset',
      'sub_preset_none': 'General',
      'sub_preset_valorant': 'FPS / Game',
      'sub_custom_words': 'Custom names / callouts (comma separated)',
      'sub_isolate_voice': 'Isolate voice before subtitles (noisy FPS)',
      'music_drag_hint': 'Library (drag onto timeline or click):',
      'music_on_timeline': 'On timeline',
      'text_align': 'Align',
      'align_left': 'Left',
      'align_center': 'Center',
      'align_right': 'Right',
      'text_outline': 'Outline',
      'outline_none': 'None',
      'text_bold': 'Bold',
      'text_box': 'Background box',
      'text_x': 'Horizontal position',
      'text_center': 'Center',
      'play': 'Play',
      'pause': 'Pause',
      'mute': 'Mute',
      'unmute': 'Turn the sound on',
      'now_playing': 'Clip {index} of {total} · {name}',
      'tab_text': 'Text',
      'tab_images': 'Images',
      'tab_subtitles': 'Subtitles',
      'tab_style': 'Style',
      'tab_audio': 'Audio',
      'tab_clips': 'Clips',
      'images_title': 'Images',
      'images_add': 'Add image',
      'images_adding': 'Adding image...',
      'images_none': 'No images yet.',
      'images_hint': 'Drag an image on the video to move it. Drag its bar on the timeline to change when it appears.',
      'images_size': 'Size',
      'images_width': 'Width',
      'images_height': 'Height',
      'images_auto': 'Auto',
      'images_reset_ratio': 'Reset ratio',
      'images_crop': 'Crop',
      'images_crop_l': 'Left',
      'images_crop_r': 'Right',
      'images_crop_t': 'Top',
      'images_crop_b': 'Bottom',
      'images_pos_x': 'Position X',
      'images_pos_y': 'Position Y',
      'images_center': 'Center',
      'images_rotate': 'Rotate',
      'text_rotate': 'Rotate',
      'reset_rotate': '0°',
      'tts_clear': 'Clear',
      'tts_american': 'American',
      'tts_british': 'British',
      'tts_sample': 'Sample',
      'tts_play': 'Play',
      'tts_stop': 'Stop',
      'tts_failed': 'Voice could not be made: {error}',
      'music_adding': 'Adding music...',
      'music_added': 'Music added.',
      'music_link_placeholder': 'Paste YouTube / SoundCloud music link...',
      'music_download': 'Download',
      'music_downloading': 'Downloading...',
      'music_library': 'Recent music...',
      'style_preset': 'Look preset',
      'style_preset_choose': 'Apply a preset...',
      'style_preset_save': 'Save preset',
      'style_preset_name': 'Preset name...',
      'style_preset_saved': 'Preset saved.',
      'style_preset_deleted': 'Preset removed.',
      'style_zoom_title': 'Video zoom & pan',
      'style_zoom_scale': 'Zoom',
      'style_zoom_x': 'Pan X',
      'style_zoom_y': 'Pan Y',
      'style_zoom_reset': '100%',
      'voice_adding': 'Adding voice...',
      'text_title': 'Add text',
      'text_hint': 'Add a hook or opening text to your video. Drag it up or down on the video to move it.',
      'text_label': 'Text',
      'text_placeholder': 'Write a short hook or title...',
      'text_font': 'Font',
      'text_size': 'Text size',
      'text_color': 'Color',
      'text_top': 'Position',
      'text_time': 'Show text',
      'text_always': 'Until the video ends',
      'text_fade': 'Fade out after',
      'text_unit': 'seconds',
      'text_overlap': 'This text overlaps the subtitles.',
      'standard_look': 'Standard look',
      'font_standard': 'Standard (Arial Bold)',
      'font_add': 'Add your own font...',
      'font_added': 'Font added: {name}',
      'font_unsupported': 'This font file cannot be used. Pick a .ttf or .otf file.',
      'font_variable': 'Variable fonts cannot be used. Pick a static .ttf or .otf file.',
      'sub_title': 'Subtitles',
      'sub_show': 'Show subtitles in montage',
      'sub_hint': '{count} shown. Fixes apply to this clip everywhere.',
      'sub_none': 'This clip has no subtitles.',
      'sub_no_speech': 'Little or no speech found, saved without subtitles.',
      'sub_reset': 'Reset',
      'sub_reset_confirm': 'Undo edits?',
      'sub_delete_all': 'Delete all',
      'sub_delete_all_confirm': 'Delete all?',
      'silence_ask': 'About {percent}% of this clip is silent.',
      'silence_cut': 'Cut silent parts',
      'silence_keep': 'Keep whole clip',
      'style_title': 'Subtitle & Background',
      'style_font': 'Subtitle font',
      'style_size': 'Text size',
      'style_color': 'Text color',
      'style_highlight': 'Highlight spoken word',
      'style_highlight_off': 'Off',
      'style_outline': 'Black outline',
      'outline_thin': 'Thin',
      'outline_medium': 'Medium',
      'outline_thick': 'Thick',
      'style_caption_style': 'Caption style',
      'caption_classic': 'Classic',
      'caption_pop': 'Word pop',
      'caption_box': 'Pill box',
      'style_fall_in': 'Fall in',
      'style_fall_out': 'Fall off',
      'fall_none': 'Instant',
      'fall_fast': 'Fast',
      'fall_slow': 'Slow',
      'style_margin': 'Subtitle height',
      'style_background': 'Background',
      'bg_blur': 'Blur',
      'bg_black': 'Black bars',
      'bg_none': 'Crop to fill',
      'face_title': 'Face cam (9:16)',
      'face_off': 'Off',
      'face_on': 'On',
      'face_choose': 'Choose face',
      'face_game': 'Game: left / right',
      'face_vertical': 'Face cam works only in 9:16 vertical mode.',
      'audio_clip_volume': 'Video volume',
      'audio_quieter': 'Lower music when someone speaks',
      'voices_on': 'Keep mostly voices',
      'voices_strength': 'Strength',
      'music': 'Music',
      'music_add': 'Add music',
      'music_none': 'No music yet.',
      'volume': 'Volume',
      'music_start': 'Start at',
      'fade_in': 'Fade in',
      'fade_out': 'Fade out',
      'seconds': '{count} s',
      'loop': 'Repeat until end',
      'remove': 'Remove',
      'voice': 'Voice-over',
      'voice_add': 'Add recording',
      'voice_none': 'No voice-over yet.',
      'record': 'Record',
      'record_stop': 'Stop',
      'headphones': 'I use headphones',
      'record_blocked': 'Microphone is blocked. Allow it in Windows settings.',
      'record_empty': 'Nothing was recorded.',
      'type': 'Type a voice-over',
      'type_placeholder': 'Number one: watch what happens next...',
      'type_voice': 'Voice',
      'type_speed': 'Speed',
      'type_make': 'Listen',
      'type_empty': 'Type something for the voice to say first.',
      'trial_add': 'Add to video',
      'trial_replace': 'Replace',
      'trial_discard': 'Discard',
      'trial_added': 'Voice added at {time}.',
      'trial_replaced': 'Voice replaced.',
      'clips_title': 'Clips in order',
      'clips_add': 'Add clips',
      'clips_add_title': 'Choose clips',
      'clips_add_note': 'Added in the order you tick them.',
      'clips_add_search': 'Search by title or streamer',
      'clips_add_start': 'Add {count} clips',
      'clips_add_start_one': 'Add 1 clip',
      'clips_add_none': 'No clip matches.',
      'clips_restore_backup': 'Restore backup',
      'clips_backup_restored': 'Montage backup restored.',
      'clips_backup_none': 'No backups yet.',
      'cancel': 'Cancel',
      'montage_name': 'Montage title',
      'montage_labels': 'Show streamer name at the start of each clip',
      'label': 'Text at start',
      'label_auto': 'Auto: {name}',
      'label_none': 'Auto: none',
      'up': 'Move up',
      'down': 'Move down',
      'delete': 'Delete montage',
      'delete_sure': 'Delete? Click again',
      'deleted': 'Montage deleted. Your clips stay safe.',
      'gone': 'Clip missing. Remove it.',
      'saving': 'Saving...',
      'saved': 'Saved',
      'rendered': 'Saved {file}. It is now on Ready to post.',
      'first_title': 'My montage',
      'untitled': 'Montage without a title',
      'load_error': 'Could not open editor: {error}',
      'save_error': 'Could not save: {error}',
      'play_error': 'Cannot play: {error}',
      'make_title': 'Make several videos at once',
      'make_note': 'Each video keeps its own subtitles and text, using the current style.',
      'make_select': 'Select all',
      'make_clear': 'Select none',
      'make_start': 'Make {count} videos',
      'make_start_one': 'Make 1 video',
      'making': 'Making your videos...',
      'single_note': 'Editing a single clip. Combine it with more clips to build a montage.',
      'at': 'Starts at {time}',
      'listen': 'Listen',
    },
    id: {
      'empty': 'Tambahkan video di halaman Tambah Video lalu proses. Setelah itu kamu bisa edit, gabungkan, tambah teks, musik, dan render di sini.',
      'choose': 'Video',
      'group_montage': 'Montase',
      'group_clip': 'Clip',
      'new_montage': 'Montase baru',
      'combine': 'Gabungkan dengan clip lain',
      'make_all': 'Buat semua',
      'render': 'Render',
      'render_again': 'Render lagi',
      'state_new': 'Belum dibuat',
      'state_finished': 'Selesai',
      'state_changed': 'Berubah setelah render',
      'state_silence': 'Pilih bagian sunyi',
      'shape_vertical': '9:16',
      'shape_horizontal': '16:9',
      'resolution': 'Resolusi',
      'sub_redetect': 'Deteksi ulang',
      'sub_preset_label': 'Preset game',
      'sub_preset_none': 'Umum',
      'sub_preset_valorant': 'FPS / Game',
      'sub_custom_words': 'Nama / callout khusus (pisahkan koma)',
      'sub_isolate_voice': 'Pisahkan suara dari SFX game sebelum subtitle',
      'music_drag_hint': 'Pustaka musik (seret ke timeline atau klik):',
      'music_on_timeline': 'Di timeline',
      'text_align': 'Perataan',
      'align_left': 'Kiri',
      'align_center': 'Tengah',
      'align_right': 'Kanan',
      'text_outline': 'Garis luar',
      'outline_none': 'Tidak ada',
      'text_bold': 'Tebal',
      'text_box': 'Kotak latar',
      'text_x': 'Posisi kiri / kanan',
      'text_center': 'Tengah',
      'play': 'Putar',
      'pause': 'Jeda',
      'mute': 'Matikan suara',
      'unmute': 'Nyalakan suara',
      'now_playing': 'Clip {index} dari {total} · {name}',
      'tab_text': 'Teks',
      'tab_images': 'Gambar',
      'tab_subtitles': 'Subtitle',
      'tab_style': 'Gaya',
      'tab_audio': 'Audio',
      'tab_clips': 'Clip',
      'images_title': 'Gambar',
      'images_add': 'Tambah gambar',
      'images_adding': 'Menambahkan gambar...',
      'images_none': 'Belum ada gambar.',
      'images_hint': 'Geser gambar di video untuk memindahkannya. Geser baloknya di timeline untuk mengatur waktunya.',
      'images_size': 'Ukuran',
      'images_width': 'Lebar',
      'images_height': 'Tinggi',
      'images_auto': 'Otomatis',
      'images_reset_ratio': 'Reset rasio',
      'images_crop': 'Potong (Crop)',
      'images_crop_l': 'Kiri',
      'images_crop_r': 'Kanan',
      'images_crop_t': 'Atas',
      'images_crop_b': 'Bawah',
      'images_pos_x': 'Posisi X',
      'images_pos_y': 'Posisi Y',
      'images_center': 'Tengah',
      'images_rotate': 'Putar',
      'text_rotate': 'Putar',
      'reset_rotate': '0°',
      'tts_clear': 'Hapus',
      'tts_american': 'Amerika',
      'tts_british': 'Inggris',
      'tts_sample': 'Contoh',
      'tts_play': 'Putar',
      'tts_stop': 'Stop',
      'tts_failed': 'Suara tidak bisa dibuat: {error}',
      'music_adding': 'Menambahkan musik...',
      'music_added': 'Musik ditambahkan.',
      'music_link_placeholder': 'Tempel link musik YouTube / SoundCloud...',
      'music_download': 'Unduh',
      'music_downloading': 'Mengunduh...',
      'music_library': 'Musik sebelumnya...',
      'style_preset': 'Preset tampilan',
      'style_preset_choose': 'Terapkan preset...',
      'style_preset_save': 'Simpan preset',
      'style_preset_name': 'Nama preset...',
      'style_preset_saved': 'Preset disimpan.',
      'style_preset_deleted': 'Preset dihapus.',
      'style_zoom_title': 'Zoom & geser video',
      'style_zoom_scale': 'Zoom',
      'style_zoom_x': 'Geser X',
      'style_zoom_y': 'Geser Y',
      'style_zoom_reset': '100%',
      'voice_adding': 'Menambahkan suara...',
      'text_title': 'Tambah teks',
      'text_hint': 'Tambahkan hook atau teks pembuka di videomu. Geser ke atas atau bawah di video untuk memindahkannya.',
      'text_label': 'Teks',
      'text_placeholder': 'Tulis hook atau judul singkat...',
      'text_font': 'Font',
      'text_size': 'Ukuran teks',
      'text_color': 'Warna',
      'text_top': 'Posisi',
      'text_time': 'Tampilkan teks',
      'text_always': 'Sampai video selesai',
      'text_fade': 'Hilang setelah',
      'text_unit': 'detik',
      'text_overlap': 'Teks ini menumpuk dengan subtitle.',
      'standard_look': 'Tampilan standar',
      'font_standard': 'Standar (Arial Bold)',
      'font_add': 'Tambah font sendiri...',
      'font_added': 'Font ditambahkan: {name}',
      'font_unsupported': 'File font ini tidak bisa dipakai. Pilih file .ttf atau .otf.',
      'font_variable': 'Font variabel tidak didukung. Pilih file statis .ttf atau .otf.',
      'sub_title': 'Subtitle',
      'sub_show': 'Tampilkan subtitle di montase',
      'sub_hint': '{count} tampil. Perbaikan berlaku untuk clip ini di mana saja.',
      'sub_none': 'Clip ini tidak punya subtitle.',
      'sub_no_speech': 'Hampir tidak ada ucapan, disimpan tanpa subtitle.',
      'sub_reset': 'Reset',
      'sub_reset_confirm': 'Batalkan edit?',
      'sub_delete_all': 'Hapus semua',
      'sub_delete_all_confirm': 'Hapus semua?',
      'silence_ask': 'Sekitar {percent}% clip ini sunyi.',
      'silence_cut': 'Potong bagian sunyi',
      'silence_keep': 'Simpan utuh',
      'style_title': 'Subtitle & Latar',
      'style_font': 'Font subtitle',
      'style_size': 'Ukuran teks',
      'style_color': 'Warna teks',
      'style_highlight': 'Sorot kata yang diucapkan',
      'style_highlight_off': 'Mati',
      'style_outline': 'Garis tepi hitam',
      'outline_thin': 'Tipis',
      'outline_medium': 'Sedang',
      'outline_thick': 'Tebal',
      'style_caption_style': 'Gaya caption',
      'caption_classic': 'Klasik',
      'caption_pop': 'Pop kata',
      'caption_box': 'Kotak pil',
      'style_fall_in': 'Masuk',
      'style_fall_out': 'Keluar',
      'fall_none': 'Langsung',
      'fall_fast': 'Cepat',
      'fall_slow': 'Lambat',
      'style_margin': 'Tinggi subtitle',
      'style_background': 'Latar',
      'bg_blur': 'Buram',
      'bg_black': 'Hitam',
      'bg_none': 'Penuh',
      'face_title': 'Face cam (9:16)',
      'face_off': 'Mati',
      'face_on': 'Nyala',
      'face_choose': 'Pilih wajah',
      'face_game': 'Game: kiri / kanan',
      'face_vertical': 'Face cam hanya bekerja di mode vertikal 9:16.',
      'audio_clip_volume': 'Suara video',
      'audio_quieter': 'Kecilkan musik saat ada yang bicara',
      'voices_on': 'Utamakan suara orang',
      'voices_strength': 'Kekuatan',
      'music': 'Musik',
      'music_add': 'Tambah musik',
      'music_none': 'Belum ada musik.',
      'volume': 'Volume',
      'music_start': 'Mulai di',
      'fade_in': 'Masuk pelan',
      'fade_out': 'Keluar pelan',
      'seconds': '{count} dtk',
      'loop': 'Ulangi sampai akhir',
      'remove': 'Hapus',
      'voice': 'Suara rekaman',
      'voice_add': 'Tambah rekaman',
      'voice_none': 'Belum ada suara rekaman.',
      'record': 'Rekam',
      'record_stop': 'Berhenti',
      'headphones': 'Aku pakai headphone',
      'record_blocked': 'Mikrofon diblokir. Izinkan di pengaturan Windows.',
      'record_empty': 'Tidak ada yang terekam.',
      'type': 'Ketik suara',
      'type_placeholder': 'Number one: watch what happens next...',
      'type_voice': 'Suara',
      'type_speed': 'Kecepatan',
      'type_make': 'Dengarkan',
      'type_empty': 'Ketik dulu sesuatu untuk dibacakan.',
      'trial_add': 'Tambah ke video',
      'trial_replace': 'Ganti',
      'trial_discard': 'Buang',
      'trial_added': 'Suara ditambahkan di {time}.',
      'trial_replaced': 'Suara diganti.',
      'clips_title': 'Urutan clip',
      'clips_add': 'Tambah clip',
      'clips_add_title': 'Pilih clip',
      'clips_add_note': 'Ditambahkan sesuai urutan kamu mencentang.',
      'clips_add_search': 'Cari judul atau streamer',
      'clips_add_start': 'Tambah {count} clip',
      'clips_add_start_one': 'Tambah 1 clip',
      'clips_add_none': 'Tidak ada clip yang cocok.',
      'clips_restore_backup': 'Pulihkan cadangan',
      'clips_backup_restored': 'Cadangan montase dipulihkan.',
      'clips_backup_none': 'Belum ada cadangan.',
      'cancel': 'Batal',
      'montage_name': 'Judul montase',
      'montage_labels': 'Tampilkan nama streamer di awal setiap clip',
      'label': 'Teks di awal',
      'label_auto': 'Otomatis: {name}',
      'label_none': 'Otomatis: tanpa teks',
      'up': 'Naik',
      'down': 'Turun',
      'delete': 'Hapus montase',
      'delete_sure': 'Hapus? Klik lagi',
      'deleted': 'Montase dihapus. Clipmu tetap aman.',
      'gone': 'Clip hilang. Hapus dari daftar.',
      'saving': 'Menyimpan...',
      'saved': 'Tersimpan',
      'rendered': 'Tersimpan {file}. Sudah ada di Siap Diposting.',
      'first_title': 'Montaseku',
      'untitled': 'Montase tanpa judul',
      'load_error': 'Editor tidak bisa dibuka: {error}',
      'save_error': 'Tidak bisa disimpan: {error}',
      'play_error': 'Tidak bisa diputar: {error}',
      'make_title': 'Buat beberapa video sekaligus',
      'make_note': 'Setiap video memakai subtitle dan teksnya sendiri dengan gaya sekarang.',
      'make_select': 'Pilih semua',
      'make_clear': 'Kosongkan',
      'make_start': 'Buat {count} video',
      'make_start_one': 'Buat 1 video',
      'making': 'Membuat videomu...',
      'single_note': 'Sedang mengedit satu clip. Gabungkan dengan clip lain untuk membuat montase.',
      'at': 'Mulai di {time}',
      'listen': 'Dengarkan',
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
  const isMontage = () => state.data?.kind === 'montage';
  const recipe = () => state.data?.recipe;
  const tl = () => state.data?.timeline;
  const items = () => tl()?.items || [];
  const activeItem = () => items().find((it) => it.key === state.selected) || items().find((it) => !it.missing) || null;
  const snd = () => {
    if (!state.data) return { clip_volume: 100, quieter: true, music: [], voices: [] };
    if (!state.data.sound) state.data.sound = { clip_volume: 100, quieter: true, music: [], voices: [] };
    return state.data.sound;
  };
  const insertAudioAt = (kind, item, atTime) => {
    if (!item || !state.data) return;
    const total = Math.max(0, player?.length || 0);
    const at = Number(D.clamp(atTime ?? player?.time ?? 0, 0, Math.max(0, total - 0.25)).toFixed(2));
    timeline.pushUndo();
    const list = snd()[kind];
    list.push({ ...item, at });
    player.setSound(snd());
    timeline.selectAudio(kind, list.length - 1);
    saveSound();
    renderTabs();
  };
  const voiceSound = new Audio();
  let player = null;
  let timeline = null;

  async function apiCall(name, ...args) {
    const r = await window.pywebview.api[name](...args);
    if (r?.ok === false) throw new Error(window.romanError(r.error || ''));
    return r;
  }

  function currentHook() {
    if (isMontage()) return tl()?.montage_hook || { text: '', top: 320, seconds: 0, rotate: 0 };
    return activeItem()?.hook || { text: '', top: 320, seconds: 0, rotate: 0 };
  }

  function build() {
    $('page-edit').innerHTML = `
      <div class="panel preview-toolbar" id="edit-toolbar" hidden>
        <label for="edit-target" class="field-label mb-0 shrink-0" data-text="choose"></label>
        <select id="edit-target" class="select"></select>
        <span id="edit-state" class="status-chip chip-pending" role="status"></span>
        <div class="edit-format-group" role="group">
          <button type="button" class="preset-btn" data-shape="vertical" data-text="shape_vertical"></button>
          <button type="button" class="preset-btn" data-shape="horizontal" data-text="shape_horizontal"></button>
        </div>
        <select id="edit-resolution" class="select shrink-0" style="flex:0 0 auto;width:auto">
          <option value="720p">720p</option>
          <option value="1080p">1080p</option>
          <option value="1440p">1440p</option>
          <option value="4k">4K</option>
        </select>
        <button type="button" class="btn-ghost shrink-0" data-do="add-clip-top">${icon('add')}<span data-text="clips_add"></span></button>
        <button type="button" class="btn-ghost shrink-0" data-do="make-all" data-busy-disable><span data-text="make_all"></span></button>
        <button type="button" class="btn-primary shrink-0" data-do="render" data-busy-disable>${icon('movie', 18)}<span id="edit-render-label"></span></button>
      </div>
      <section id="edit-empty" class="panel studio-empty" hidden><p data-text="empty"></p></section>
      <div id="edit-grid" class="studio-grid" hidden>
        <section class="panel studio-player">
          <div class="preview-stage" id="edit-stage"><canvas class="preview-canvas hidden"></canvas><div id="edit-face-split" class="edit-stage-split" hidden></div></div>
          <div class="preview-transport">
            <div class="flex items-center gap-gutter-md">
              <button id="edit-play" type="button" class="btn-primary preview-play"></button>
              <span id="edit-time" class="small-note mono shrink-0"></span>
              <span id="edit-now" class="small-note flex-1 truncate"></span>
              <div id="edit-vzoom" class="flex items-center gap-1 shrink-0" role="group" aria-label="Video zoom">
                <button id="edit-vz-out" type="button" class="icon-btn" title="Zoom out">−</button>
                <button id="edit-vz-val" type="button" class="btn-ghost mono text-xs px-2 py-1" title="Reset zoom">100%</button>
                <button id="edit-vz-in" type="button" class="icon-btn" title="Zoom in">+</button>
              </div>
              <button id="edit-mute" type="button" class="btn-ghost"></button>
            </div>
          </div>
          <div id="edit-timeline" class="studio-editor"></div>
        </section>
        <div class="studio-side">
          <section class="panel edit-inspector">
            <div class="edit-tabs" role="tablist">
              ${['text', 'images', 'subtitles', 'style', 'audio', 'clips'].map((name) => `<button type="button" class="edit-tab" role="tab" data-tab="${name}" data-text="tab_${name}"></button>`).join('')}
            </div>
            <div class="panel-body preview-fields" id="edit-tab-body"></div>
          </section>
        </div>
      </div>`;
  }

  function playState() {
    const playing = !!player?.playing;
    $('edit-play').innerHTML = `${icon(playing ? 'pause' : 'play_arrow', 20)}<span>${esc(t(playing ? 'pause' : 'play'))}</span>`;
  }

  function muteState() {
    $('edit-mute').innerHTML = icon(player?.muted ? 'volume_off' : 'volume_up', 18);
    $('edit-mute').setAttribute('aria-label', t(player?.muted ? 'unmute' : 'mute'));
  }

  function showTime(time) {
    $('edit-time').textContent = `${D.clock(time)} / ${D.clock(player.length)}`;
    const item = player.item;
    if (item) {
      $('edit-now').textContent = player.items.length > 1 ? t('now_playing', { index: player.index + 1, total: player.items.length, name: item.name }) : item.name;
      timeline.setTime(player.video.currentTime);
    } else {
      $('edit-now').textContent = '';
    }
  }

  function renderToolbar() {
    const d = state.data;
    const has = !!d?.timeline;
    $('edit-toolbar').hidden = !has;
    $('edit-empty').hidden = has;
    $('edit-grid').hidden = !has;
    if (!has) return;
    const mOpts = d.montages.map((m) => `<option value="${esc(m.id)}" ${m.id === d.target ? 'selected' : ''}>${esc(m.title || t('untitled'))}</option>`).join('');
    const cOpts = d.clips.map((c) => `<option value="${esc(c.id)}" ${c.id === d.target ? 'selected' : ''}>${esc(c.label)}</option>`).join('');
    $('edit-target').innerHTML = `${mOpts ? `<optgroup label="${esc(t('group_montage'))}">${mOpts}</optgroup>` : ''}${cOpts ? `<optgroup label="${esc(t('group_clip'))}">${cOpts}</optgroup>` : ''}`;
    const entry = isMontage() ? d.montages.find((m) => m.id === d.target) : d.clips.find((c) => c.id === d.target);
    const st = entry?.state || 'new';
    $('edit-state').className = `status-chip chip-${{ new: 'pending', finished: 'done', changed: 'running', silence: 'running' }[st] || 'pending'}`;
    $('edit-state').textContent = t(`state_${st}`);
    $('edit-render-label').textContent = t(st === 'new' ? 'render' : 'render_again');
    const shape = isMontage() ? recipe().orientation : tl().orientation;
    $('page-edit').querySelectorAll('[data-shape]').forEach((el) => {
      const on = el.dataset.shape === shape;
      el.classList.toggle('active', on);
      el.setAttribute('aria-pressed', String(on));
    });
    const resEl = $('edit-resolution');
    if (resEl) {
      resEl.setAttribute('aria-label', t('resolution'));
      resEl.value = (isMontage() ? (recipe().resolution || tl().resolution) : tl().resolution) || '1080p';
    }
  }

  function renderTabs() {
    $('page-edit').querySelectorAll('.edit-tab').forEach((btn) => {
      const active = btn.dataset.tab === state.tab;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-selected', String(active));
    });
    timeline?.setAudioVisible(state.tab === 'audio');
    timeline?.setImageVisible(state.tab === 'images');
    timeline?.setTextVisible(state.tab === 'text');
    const body = $('edit-tab-body');
    if (!tl()) { body.innerHTML = ''; return; }
    if (state.tab === 'text') renderTextTab(body);
    else if (state.tab === 'images') renderImagesTab(body);
    else if (state.tab === 'subtitles') renderSubtitlesTab(body);
    else if (state.tab === 'style') renderStyleTab(body);
    else if (state.tab === 'audio') renderAudioTab(body);
    else if (state.tab === 'clips') renderClipsTab(body);
    updateSplitBar();
    updateVZoom();
  }

  function updateVZoom() {
    const valBtn = $('edit-vz-val');
    const outBtn = $('edit-vz-out');
    const inBtn = $('edit-vz-in');
    if (!valBtn || !outBtn || !inBtn) return;
    const it = activeItem();
    const scale = D.clamp(Number(it?.frame_zoom?.scale || 1), 1, 3);
    valBtn.textContent = `${Math.round(scale * 100)}%`;
    valBtn.disabled = !it;
    outBtn.disabled = !it || scale <= 1.005;
    inBtn.disabled = !it || scale >= 2.995;
  }

  function canvasContentRect(canvas) {
    const box = canvas?.getBoundingClientRect();
    if (!box || !box.width || !box.height || !canvas.width || !canvas.height) return null;
    const ratio = canvas.width / canvas.height;
    const boxRatio = box.width / box.height;
    const width = boxRatio > ratio ? box.height * ratio : box.width;
    const height = boxRatio > ratio ? box.height : box.width / ratio;
    const left = box.left + (box.width - width) / 2;
    const top = box.top + (box.height - height) / 2;
    return { left, top, width, height };
  }

  function updateSplitBar() {
    const bar = $('edit-face-split');
    const canvas = $('edit-stage')?.querySelector('canvas');
    const it = activeItem();
    if (!bar || !canvas || !tl() || !it?.face?.on || tl().height <= tl().width || !canvas.clientHeight) {
      if (bar) bar.hidden = true;
      return;
    }
    const split = it.face.split || 0.4;
    const rect = canvasContentRect(canvas);
    const stageRect = $('edit-stage').getBoundingClientRect();
    if (!rect) { bar.hidden = true; return; }
    bar.style.top = `${rect.top - stageRect.top + split * rect.height}px`;
    bar.style.left = `${rect.left - stageRect.left}px`;
    bar.style.width = `${rect.width}px`;
    bar.hidden = false;
  }

  function renderImagesTab(body) {
    const list = tl().images || [];
    if (state.selectedImage !== null && !list[state.selectedImage]) { state.selectedImage = null; player.setSelectedImage(null); }
    const sel = state.selectedImage !== null ? list[state.selectedImage] : null;
    body.innerHTML = `
      <div class="flex items-start justify-between gap-2">
        <div><h2 class="font-headline text-headline-sm">${esc(t('images_title'))}</h2><p class="small-note mt-1">${esc(t('images_hint'))}</p></div>
        <button type="button" class="btn-primary shrink-0" data-do="add-image" ${state.addingImage ? 'disabled' : ''}>${icon('add_photo_alternate')}${esc(t(state.addingImage ? 'images_adding' : 'images_add'))}</button>
      </div>
      <ul class="sound-list">${list.map((im, i) => `
        <li class="${state.selectedImage === i ? 'selected' : ''}" data-sel-img="${i}" style="cursor:pointer">
          <div class="sound-name"><span class="min-w-0 flex-1"><span class="block font-semibold">${esc(im.name)}</span><span class="small-note">${D.clock(im.start, true)} – ${D.clock(im.end, true)}</span></span><button type="button" class="icon-btn" data-do="img-rm" data-idx="${i}">${icon('delete')}</button></div>
        </li>`).join('') || `<li class="small-note">${esc(t('images_none'))}</li>`}</ul>
      ${sel ? `
      <div class="pt-2 border-t border-light-outline dark:border-dark-outline flex flex-col gap-2">
        <label class="sound-slider"><span class="small-note">${esc(t('images_size'))}</span><input type="range" class="slider" data-img-size min="0.08" max="1" step="0.01" value="${sel.scale}"><span class="mono small-note">${Math.round(sel.scale * 100)}%</span></label>
        <div class="flex flex-wrap gap-1">${[0.25, 0.5, 0.75, 1].map((p) => `<button type="button" class="preset-btn py-1 px-2 text-xs" data-img-preset="${p}">${Math.round(p * 100)}%</button>`).join('')}</div>
        <label class="sound-slider"><span class="small-note">${esc(t('images_width'))}</span><input type="range" class="slider" data-img-prop="scale" min="0.08" max="1" step="0.02" value="${sel.scale}"><span class="mono small-note">${Math.round(sel.scale * 100)}%</span></label>
        <div class="flex items-center gap-2">
          <label class="sound-slider flex-1"><span class="small-note">${esc(t('images_height'))}</span><input type="range" class="slider" data-img-prop="scale_y" min="0.08" max="1" step="0.02" value="${sel.scale_y || 0.35}"><span class="mono small-note">${sel.scale_y > 0 ? Math.round(sel.scale_y * 100) + '%' : esc(t('images_auto'))}</span></label>
          <button type="button" class="btn-ghost py-1 px-2 text-xs shrink-0" data-do="img-reset-ratio">${esc(t('images_reset_ratio'))}</button>
        </div>
        <div class="flex items-center gap-2">
          <div class="flex-1 flex flex-col gap-2">
            <label class="sound-slider"><span class="small-note">${esc(t('images_pos_x'))}</span><input type="range" class="slider" data-img-prop="x" min="0.05" max="0.95" step="0.01" value="${sel.x}"><span class="mono small-note">${Math.round(sel.x * 100)}%</span></label>
            <label class="sound-slider"><span class="small-note">${esc(t('images_pos_y'))}</span><input type="range" class="slider" data-img-prop="y" min="0.05" max="0.95" step="0.01" value="${sel.y}"><span class="mono small-note">${Math.round(sel.y * 100)}%</span></label>
          </div>
          <button type="button" class="btn-ghost py-1 px-2 text-xs shrink-0" data-do="img-center">${esc(t('images_center'))}</button>
        </div>
        <div class="flex items-center gap-2">
          <label class="sound-slider flex-1"><span class="small-note">${esc(t('images_rotate'))}</span><input type="range" class="slider" data-img-prop="rotate" min="-180" max="180" step="1" value="${sel.rotate || 0}"><span class="mono small-note">${Math.round(sel.rotate || 0)}°</span></label>
          <button type="button" class="btn-ghost py-1 px-2 text-xs shrink-0" data-do="img-reset-rotate">${esc(t('reset_rotate'))}</button>
        </div>
        <span class="field-label mb-0 mt-1">${esc(t('images_crop'))}</span>
        ${[['crop_l', 'images_crop_l'], ['crop_r', 'images_crop_r'], ['crop_t', 'images_crop_t'], ['crop_b', 'images_crop_b']].map(([prop, lbl]) => `
        <label class="sound-slider"><span class="small-note">${esc(t(lbl))}</span><input type="range" class="slider" data-img-prop="${prop}" min="0" max="0.45" step="0.01" value="${sel[prop] || 0}"><span class="mono small-note">${Math.round((sel[prop] || 0) * 100)}%</span></label>`).join('')}
      </div>` : ''}`;
    body.querySelectorAll('[data-sel-img]').forEach((li) => li.addEventListener('click', (e) => {
      if (e.target.closest('button')) return;
      const idx = Number(li.dataset.selImg);
      state.selectedImage = idx;
      player.setSelectedImage(idx);
      timeline.selectImage(idx);
      renderImagesTab(body);
    }));
    const applyProportionalSize = (next) => {
      if (!sel) return;
      const prev = Math.max(0.05, sel.scale || 0.35);
      sel.scale = Number(D.clamp(next, 0.08, 1).toFixed(3));
      if (sel.scale_y > 0) sel.scale_y = Number(D.clamp(sel.scale_y * (sel.scale / prev), 0.08, 1).toFixed(3));
    };
    const sizeInp = body.querySelector('[data-img-size]');
    if (sizeInp) sizeInp.addEventListener('input', () => {
      applyProportionalSize(Number(sizeInp.value));
      if (sizeInp.nextElementSibling) sizeInp.nextElementSibling.textContent = `${Math.round(sel.scale * 100)}%`;
      const wInp = body.querySelector('[data-img-prop="scale"]');
      if (wInp) { wInp.value = String(sel.scale); if (wInp.nextElementSibling) wInp.nextElementSibling.textContent = `${Math.round(sel.scale * 100)}%`; }
      const hInp = body.querySelector('[data-img-prop="scale_y"]');
      if (hInp && sel.scale_y > 0) { hInp.value = String(sel.scale_y); if (hInp.nextElementSibling) hInp.nextElementSibling.textContent = `${Math.round(sel.scale_y * 100)}%`; }
      player.draw();
      saveImages();
    });
    body.querySelectorAll('[data-img-preset]').forEach((btn) => btn.addEventListener('click', () => {
      if (!sel) return;
      timeline.pushUndo();
      applyProportionalSize(Number(btn.dataset.imgPreset));
      player.draw();
      saveImages();
      renderImagesTab(body);
    }));
    body.querySelectorAll('[data-img-prop]').forEach((inp) => inp.addEventListener('input', () => {
      if (!sel) return;
      const prop = inp.dataset.imgProp;
      sel[prop] = Number(inp.value);
      const valEl = inp.nextElementSibling;
      if (valEl) valEl.textContent = prop === 'rotate' ? `${Math.round(sel.rotate)}°` : `${Math.round(sel[prop] * 100)}%`;
      if (prop === 'scale' && sizeInp) {
        sizeInp.value = String(sel.scale);
        if (sizeInp.nextElementSibling) sizeInp.nextElementSibling.textContent = `${Math.round(sel.scale * 100)}%`;
      }
      player.draw();
      saveImages();
    }));
  }

  let imgTimer = 0;
  function saveImages() {
    clearTimeout(imgTimer);
    imgTimer = setTimeout(() => {
      if (isMontage()) { recipe().images = tl().images; save(0); }
      else { const it = activeItem(); if (it) apiCall('save_images', `cut/${it.clip}.mp4`, it.version, tl().images).catch(() => {}); }
    }, 250);
  }

  function fontOptions(selected) {
    const list = tl()?.fonts || [];
    return `<option value="">${esc(t('font_standard'))}</option>` + list.map((f) => `<option value="${esc(f.id)}" ${f.id === selected ? 'selected' : ''}>${esc(f.name)}</option>`).join('') + `<option value="__add__">${esc(t('font_add'))}</option>`;
  }

  function swatches(key, selected, allowOff = false) {
    const offBtn = allowOff ? `<button type="button" class="swatch swatch-off ${!selected ? 'active' : ''}" data-color-key="${key}" data-color-val="" title="${esc(t('style_highlight_off'))}">✕</button>` : '';
    return offBtn + COLORS.map((hex) => `<button type="button" class="swatch ${selected === hex ? 'active' : ''}" data-color-key="${key}" data-color-val="${hex}" style="background:${hex}" aria-label="${hex}"></button>`).join('');
  }

  function renderTextTab(body) {
    const h = currentHook();
    const style = tl().style;
    const minTop = state.data.hook_top_min || 40;
    const maxTop = state.data.hook_top_max || 1700;
    body.innerHTML = `
      <div class="flex items-start justify-between gap-2">
        <div><h2 class="font-headline text-headline-sm">${esc(t('text_title'))}</h2><p class="small-note mt-1">${esc(t('text_hint'))}</p></div>
        <button type="button" class="btn-ghost shrink-0" data-do="std-text">${esc(t('standard_look'))}</button>
      </div>
      <div><label class="field-label" for="ed-hook-text">${esc(t('text_label'))}</label><textarea id="ed-hook-text" class="textarea hook-text" rows="2" maxlength="150" placeholder="${esc(t('text_placeholder'))}">${esc(h.text || '')}</textarea></div>
      <div><label class="field-label" for="ed-hook-font">${esc(t('text_font'))}</label><select id="ed-hook-font" class="select">${fontOptions(style.hook_font)}</select></div>
      <div><div class="field-row"><label class="field-label mb-0" for="ed-hook-size">${esc(t('text_size'))}</label><span class="mono small-note" id="ed-hook-size-val">${style.hook_size}px</span></div><input id="ed-hook-size" type="range" min="32" max="160" step="2" value="${style.hook_size}" class="slider"></div>
      <div><span class="field-label">${esc(t('text_color'))}</span><div class="swatches">${swatches('hook_color', style.hook_color)}</div></div>
      <div><span class="field-label">${esc(t('text_align'))}</span><div class="preset-row outline-row">${['left', 'center', 'right'].map((k) => `<button type="button" class="preset-btn ${(h.align || 'center') === k ? 'active' : ''}" data-halign="${k}">${esc(t(`align_${k}`))}</button>`).join('')}</div></div>
      <div><span class="field-label">${esc(t('text_outline'))}</span><div class="preset-row outline-row">${['none', 'thin', 'medium', 'thick'].map((k) => `<button type="button" class="preset-btn ${(h.outline || 'medium') === k ? 'active' : ''}" data-houtline="${k}">${esc(t(`outline_${k}`))}</button>`).join('')}</div></div>
      <div class="flex items-center gap-4">
        <label class="check-row"><input type="checkbox" id="ed-hook-bold" ${h.bold !== false ? 'checked' : ''}><span>${esc(t('text_bold'))}</span></label>
        <label class="check-row"><input type="checkbox" id="ed-hook-box" ${h.box ? 'checked' : ''}><span>${esc(t('text_box'))}</span></label>
      </div>
      <div><div class="field-row"><label class="field-label mb-0" for="ed-hook-x">${esc(t('text_x'))}</label><span class="mono small-note" id="ed-hook-x-val">${Math.round((h.x ?? 0.5) * 100)}%</span></div><div class="flex items-center gap-2"><input id="ed-hook-x" type="range" min="0.05" max="0.95" step="0.01" value="${h.x ?? 0.5}" class="slider flex-1"><button type="button" class="btn-ghost py-1 px-2 text-xs shrink-0" id="ed-hook-center">${esc(t('text_center'))}</button></div></div>
      <div><div class="field-row"><label class="field-label mb-0" for="ed-hook-top">${esc(t('text_top'))}</label><span class="mono small-note" id="ed-hook-top-val">${h.top}</span></div><input id="ed-hook-top" type="range" min="${minTop}" max="${maxTop}" step="10" value="${h.top}" class="slider"></div>
      <div><div class="field-row"><label class="field-label mb-0" for="ed-hook-rotate">${esc(t('text_rotate'))}</label><span class="mono small-note" id="ed-hook-rotate-val">${Math.round(h.rotate || 0)}°</span></div><div class="flex items-center gap-2"><input id="ed-hook-rotate" type="range" min="-180" max="180" step="1" value="${h.rotate || 0}" class="slider flex-1"><button type="button" class="btn-ghost py-1 px-2 text-xs shrink-0" id="ed-hook-rotate-reset">${esc(t('reset_rotate'))}</button></div></div>
      <div><label class="field-label" for="ed-hook-mode">${esc(t('text_time'))}</label>
        <div class="flex items-center gap-2">
          <select id="ed-hook-mode" class="select flex-1"><option value="always" ${!h.seconds ? 'selected' : ''}>${esc(t('text_always'))}</option><option value="fade" ${h.seconds ? 'selected' : ''}>${esc(t('text_fade'))}</option></select>
          <input id="ed-hook-sec" type="number" min="0.5" max="600" step="0.5" value="${h.seconds || 3}" class="input w-20" ${h.seconds ? '' : 'hidden'}>
          <span id="ed-hook-unit" class="small-note" ${h.seconds ? '' : 'hidden'}>${esc(t('text_unit'))}</span>
        </div>
      </div>`;

    const applyHook = (patch, saveNow = false) => {
      const next = { ...currentHook(), ...patch };
      if (isMontage()) {
        recipe().hook = next;
        tl().montage_hook = next;
        player.refreshMontageHook();
        timeline?.render();
        save(saveNow ? 0 : 250);
      } else {
        const it = activeItem();
        if (!it) return;
        it.hook = next;
        player.loadLabel(it);
        player.draw();
        timeline?.render();
        clearTimeout(state.saveTimer);
        state.saveTimer = setTimeout(() => {
          apiCall('save_hook', `cut/${it.clip}.mp4`, it.version, next).catch((e) => toast(e.message, 'error'));
        }, saveNow ? 0 : 300);
      }
    };

    $('ed-hook-text').addEventListener('input', (e) => applyHook({ text: e.target.value }));
    body.querySelectorAll('[data-halign]').forEach((btn) => btn.addEventListener('click', () => {
      body.querySelectorAll('[data-halign]').forEach((other) => other.classList.toggle('active', other === btn));
      applyHook({ align: btn.dataset.halign }, true);
    }));
    body.querySelectorAll('[data-houtline]').forEach((btn) => btn.addEventListener('click', () => {
      body.querySelectorAll('[data-houtline]').forEach((other) => other.classList.toggle('active', other === btn));
      applyHook({ outline: btn.dataset.houtline }, true);
    }));
    $('ed-hook-bold')?.addEventListener('change', (e) => applyHook({ bold: e.target.checked }, true));
    $('ed-hook-box')?.addEventListener('change', (e) => applyHook({ box: e.target.checked }, true));
    $('ed-hook-x')?.addEventListener('input', (e) => {
      const xv = Number(e.target.value);
      $('ed-hook-x-val').textContent = `${Math.round(xv * 100)}%`;
      applyHook({ x: xv });
    });
    $('ed-hook-center')?.addEventListener('click', () => {
      $('ed-hook-x').value = '0.5';
      $('ed-hook-x-val').textContent = '50%';
      applyHook({ x: 0.5 }, true);
    });
    $('ed-hook-top').addEventListener('input', (e) => { $('ed-hook-top-val').textContent = e.target.value; applyHook({ top: Number(e.target.value) }); });
    $('ed-hook-rotate').addEventListener('input', (e) => { $('ed-hook-rotate-val').textContent = `${e.target.value}°`; applyHook({ rotate: Number(e.target.value) }); });
    $('ed-hook-rotate-reset').addEventListener('click', () => { $('ed-hook-rotate').value = '0'; $('ed-hook-rotate-val').textContent = '0°'; applyHook({ rotate: 0 }, true); });
    $('ed-hook-mode').addEventListener('change', (e) => {
      const fade = e.target.value === 'fade';
      $('ed-hook-sec').hidden = !fade;
      $('ed-hook-unit').hidden = !fade;
      applyHook({ seconds: fade ? Number($('ed-hook-sec').value) || 3 : 0 }, true);
    });
    $('ed-hook-sec').addEventListener('input', (e) => applyHook({ seconds: Math.max(0.5, Number(e.target.value) || 0.5) }));
    $('ed-hook-font').addEventListener('change', async (e) => {
      if (e.target.value === '__add__') { await addCustomFont('hook_font'); return; }
      tl().style.hook_font = e.target.value;
      saveLook();
      player.refreshLook();
    });
    $('ed-hook-size').addEventListener('input', (e) => {
      tl().style.hook_size = Number(e.target.value);
      $('ed-hook-size-val').textContent = `${e.target.value}px`;
      player.refreshLook();
      saveLook(300);
    });
  }

  function renderSubtitlesTab(body) {
    const it = activeItem();
    const caps = it?.all_captions || [];
    const shownCount = caps.filter((c) => !c.hidden).length;
    const silenceHtml = it?.silence && !it.silence.answer ? `<div class="panel panel-body preview-question mb-2"><span class="small-note flex-1">${esc(t('silence_ask', { percent: Math.round(it.silence.share * 100) }))}</span><button type="button" class="btn-ghost" data-do="sil-cut">${esc(t('silence_cut'))}</button><button type="button" class="btn-ghost" data-do="sil-keep">${esc(t('silence_keep'))}</button></div>` : '';
    body.innerHTML = `
      ${isMontage() ? `<label class="check-row"><input type="checkbox" id="ed-sub-toggle" ${recipe().subtitles ? 'checked' : ''}><span>${esc(t('sub_show'))}</span></label>` : ''}
      ${silenceHtml}
      <div class="flex items-start justify-between gap-2">
        <div><h2 class="font-headline text-headline-sm">${esc(t('sub_title'))}</h2><p class="small-note">${esc(it?.no_speech ? t('sub_no_speech') : caps.length ? t('sub_hint', { count: shownCount }) : t('sub_none'))}</p></div>
        <div class="flex gap-1 shrink-0">
          <button type="button" class="btn-ghost" data-do="cap-redetect" data-busy-disable ${it ? '' : 'disabled'}>${icon('refresh')}${esc(t('sub_redetect'))}</button>
          <button type="button" class="btn-ghost" data-do="cap-delete-all" ${caps.length ? '' : 'disabled'}>${esc(t(state.capDeleteAllArmed ? 'sub_delete_all_confirm' : 'sub_delete_all'))}</button>
          <button type="button" class="btn-ghost" data-do="cap-reset" ${it?.edited ? '' : 'disabled'}>${esc(t(state.capResetArmed ? 'sub_reset_confirm' : 'sub_reset'))}</button>
        </div>
      </div>
      <div class="grid grid-cols-2 gap-2 pt-2 border-t border-light-outline dark:border-dark-outline">
        <div>
          <label class="field-label" for="ed-sub-preset">${esc(t('sub_preset_label'))}</label>
          <select id="ed-sub-preset" class="select">
            <option value="none" ${(state.subPreset || 'none') === 'none' ? 'selected' : ''}>${esc(t('sub_preset_none'))}</option>
            <option value="fps" ${state.subPreset === 'fps' || state.subPreset === 'valorant' ? 'selected' : ''}>${esc(t('sub_preset_valorant'))}</option>
          </select>
        </div>
        <div>
          <label class="field-label" for="ed-sub-words">${esc(t('sub_custom_words'))}</label>
          <input id="ed-sub-words" type="text" class="input" maxlength="300" value="${esc(state.subWords || '')}" placeholder="Your name, teammates, callouts...">
        </div>
      </div>
      <label class="check-row"><input type="checkbox" id="ed-sub-isolate" ${state.subIsolate ? 'checked' : ''}><span>${esc(t('sub_isolate_voice'))}</span></label>
      <ol class="captions-list" id="ed-cap-list">${caps.map((c, i) => `
        <li class="caption-row ${c.hidden ? 'is-hidden' : ''}">
          <button type="button" class="caption-time mono" data-cap-jump="${c.start}">${D.clock(c.start, true)}</button>
          <input type="text" class="input caption-input" data-cap-idx="${i}" value="${esc(c.text)}" ${c.hidden ? 'disabled' : ''}>
          <button type="button" class="icon-btn" data-cap-toggle="${i}">${icon(c.hidden ? 'visibility' : 'visibility_off')}</button>
        </li>`).join('')}</ol>`;

    $('ed-sub-toggle')?.addEventListener('change', (e) => { recipe().subtitles = e.target.checked; save(); });
    $('ed-sub-preset')?.addEventListener('change', (e) => {
      state.subPreset = e.target.value;
      apiCall('set_cut_option', 'subtitle_preset', e.target.value).catch(() => {});
    });
    $('ed-sub-words')?.addEventListener('change', (e) => {
      state.subWords = e.target.value;
      apiCall('set_subtitle_custom_words', e.target.value).catch(() => {});
    });
    $('ed-sub-isolate')?.addEventListener('change', (e) => {
      state.subIsolate = e.target.checked;
      apiCall('set_cut_option', 'isolate_voice_subs', e.target.checked ? 'on' : 'off').catch(() => {});
    });
    body.querySelectorAll('[data-cap-jump]').forEach((btn) => btn.addEventListener('click', () => {
      const idx = player.items.findIndex((p) => p.key === it.key);
      if (idx >= 0) { player.pause(); player.seek(player.offsets[idx] + player.localAt(it, Number(btn.dataset.capJump))); }
    }));
    body.querySelectorAll('[data-cap-idx]').forEach((inp) => inp.addEventListener('input', () => {
      const i = Number(inp.dataset.capIdx);
      caps[i].text = inp.value;
      it.captions = caps.filter((c) => !c.hidden);
      it.edited = true;
      player.draw();
      queueSaveCaptions(it);
    }));
    body.querySelectorAll('[data-cap-toggle]').forEach((btn) => btn.addEventListener('click', () => {
      const i = Number(btn.dataset.capToggle);
      caps[i].hidden = !caps[i].hidden;
      it.captions = caps.filter((c) => !c.hidden);
      it.edited = true;
      player.draw();
      queueSaveCaptions(it);
      renderSubtitlesTab(body);
    }));
  }

  function queueSaveCaptions(it) {
    clearTimeout(state.saveTimer);
    state.saveTimer = setTimeout(async () => {
      try {
        const edits = it.all_captions.map((c) => ({ start: c.start, end: c.end, text: c.text, hidden: !!c.hidden }));
        await apiCall('save_captions', `cut/${it.clip}.mp4`, it.version, edits);
      } catch (e) { toast(e.message, 'error'); }
    }, 350);
  }

  function renderStyleTab(body) {
    const s = tl().style;
    const it = activeItem();
    const isVert = tl().height > tl().width;
    const face = it?.face || { on: false, box: null, game: 50, split: null };
    const [mMin, mMax] = state.data.margin_limits;
    const presets = state.data.look_presets || [];
    body.innerHTML = `
      <div class="flex items-start justify-between gap-2">
        <h2 class="font-headline text-headline-sm">${esc(t('style_title'))}</h2>
        <button type="button" class="btn-ghost shrink-0" data-do="std-style">${esc(t('standard_look'))}</button>
      </div>
      <div class="flex flex-col gap-2 pb-2 border-b border-light-outline dark:border-dark-outline">
        <span class="field-label mb-0">${esc(t('style_preset'))}</span>
        <div class="flex items-center gap-2">
          <select id="ed-preset-sel" class="select flex-1"><option value="">${esc(t('style_preset_choose'))}</option>${presets.map((pr) => `<option value="${esc(pr.id)}">${esc(pr.name)}${pr.builtin ? '' : ' ★'}</option>`).join('')}</select>
          <button type="button" class="icon-btn" id="ed-preset-del" title="${esc(t('remove'))}" hidden>${icon('delete')}</button>
        </div>
        <div class="flex items-center gap-2">
          <input id="ed-preset-name" type="text" class="input flex-1" maxlength="40" placeholder="${esc(t('style_preset_name'))}">
          <button type="button" class="btn-ghost shrink-0" data-do="save-preset">${esc(t('style_preset_save'))}</button>
        </div>
      </div>
      <div><label class="field-label" for="ed-sub-font">${esc(t('style_font'))}</label><select id="ed-sub-font" class="select">${fontOptions(s.font)}</select></div>
      <div><div class="field-row"><label class="field-label mb-0" for="ed-sub-size">${esc(t('style_size'))}</label><span class="mono small-note" id="ed-sub-size-val">${s.size}px</span></div><input id="ed-sub-size" type="range" min="24" max="120" step="2" value="${s.size}" class="slider"></div>
      <div><span class="field-label">${esc(t('style_color'))}</span><div class="swatches">${swatches('color', s.color)}</div></div>
      <div><span class="field-label">${esc(t('style_highlight'))}</span><div class="swatches">${swatches('highlight', s.highlight, true)}</div></div>
      <div><span class="field-label">${esc(t('style_outline'))}</span><div class="preset-row outline-row">${['thin', 'medium', 'thick'].map((k) => `<button type="button" class="preset-btn ${s.outline === k ? 'active' : ''}" data-outline="${k}">${esc(t(`outline_${k}`))}</button>`).join('')}</div></div>
      <div><span class="field-label">${esc(t('style_caption_style'))}</span><div class="preset-row outline-row">${['classic', 'pop', 'box'].map((k) => `<button type="button" class="preset-btn ${(s.caption_style || 'classic') === k ? 'active' : ''}" data-cstyle="${k}">${esc(t(`caption_${k}`))}</button>`).join('')}</div></div>
      <div class="fall-row">
        <div><label class="field-label" for="ed-fall-in">${esc(t('style_fall_in'))}</label><select id="ed-fall-in" class="select">${['none', 'fast', 'slow'].map((k) => `<option value="${k}" ${s.fall_in === k ? 'selected' : ''}>${esc(t(`fall_${k}`))}</option>`).join('')}</select></div>
        <div><label class="field-label" for="ed-fall-out">${esc(t('style_fall_out'))}</label><select id="ed-fall-out" class="select">${['none', 'fast', 'slow'].map((k) => `<option value="${k}" ${s.fall_out === k ? 'selected' : ''}>${esc(t(`fall_${k}`))}</option>`).join('')}</select></div>
      </div>
      <div><div class="field-row"><label class="field-label mb-0" for="ed-margin">${esc(t('style_margin'))}</label><span class="mono small-note" id="ed-margin-val">${tl().margin_v}</span></div><input id="ed-margin" type="range" min="${mMin}" max="${mMax}" step="20" value="${tl().margin_v}" class="slider"></div>
      <div><label class="field-label" for="ed-bg">${esc(t('style_background'))}</label><select id="ed-bg" class="select"><option value="blur" ${tl().background === 'blur' ? 'selected' : ''}>${esc(t('bg_blur'))}</option><option value="keep" ${tl().background === 'keep' ? 'selected' : ''}>${esc(t('bg_black'))}</option><option value="none" ${tl().background === 'none' ? 'selected' : ''}>${esc(t('bg_none'))}</option></select></div>
      <div class="pt-3 border-t border-light-outline dark:border-dark-outline">
        <span class="field-label">${esc(t('face_title'))}</span>
        ${isVert && it ? `
          <div class="flex items-center gap-2">
            <div class="preset-row outline-row flex-1">
              <button type="button" class="preset-btn ${!face.on ? 'active' : ''}" data-face="off">${esc(t('face_off'))}</button>
              <button type="button" class="preset-btn ${face.on ? 'active' : ''}" data-face="on">${esc(t('face_on'))}</button>
            </div>
            <button type="button" class="btn-ghost" data-do="pick-face">${esc(t('face_choose'))}</button>
          </div>
          ${face.on ? `<div class="mt-2"><label class="field-label" for="ed-face-game">${esc(t('face_game'))}</label><input id="ed-face-game" type="range" min="0" max="100" step="1" value="${face.game}" class="slider"></div>` : ''}
        ` : `<p class="small-note">${esc(t('face_vertical'))}</p>`}
      </div>`;

    $('ed-sub-font').addEventListener('change', async (e) => { if (e.target.value === '__add__') { await addCustomFont('font'); return; } s.font = e.target.value; saveLook(); player.refreshLook(); });
    const presetSel = $('ed-preset-sel');
    const presetDel = $('ed-preset-del');
    presetSel?.addEventListener('change', () => {
      const chosen = presets.find((pr) => pr.id === presetSel.value);
      presetDel.hidden = !chosen || !!chosen.builtin;
      if (!chosen) return;
      Object.assign(tl().style, chosen.style);
      tl().background = chosen.background;
      tl().margin_v = chosen.margin_v;
      if (isMontage()) { recipe().margin_v = chosen.margin_v; save(150); }
      saveLook();
      player.refreshLook();
      renderStyleTab(body);
    });
    presetDel?.addEventListener('click', async () => {
      const id = presetSel.value;
      if (!id) return;
      const r = await apiCall('delete_look_preset', id);
      state.data.look_presets = r.presets || [];
      toast(t('style_preset_deleted'), 'info');
      renderStyleTab(body);
    });
    $('ed-sub-size').addEventListener('input', (e) => { s.size = Number(e.target.value); $('ed-sub-size-val').textContent = `${e.target.value}px`; player.draw(); saveLook(300); });
    $('ed-fall-in').addEventListener('change', (e) => { s.fall_in = e.target.value; saveLook(); player.draw(); });
    $('ed-fall-out').addEventListener('change', (e) => { s.fall_out = e.target.value; saveLook(); player.draw(); });
    $('ed-margin').addEventListener('input', (e) => {
      const v = Number(e.target.value);
      tl().margin_v = v;
      $('ed-margin-val').textContent = String(v);
      if (isMontage()) { recipe().margin_v = v; save(300); } else saveLook(300);
      player.draw();
    });
    $('ed-bg').addEventListener('change', (e) => { tl().background = e.target.value; saveLook(); player.draw(); });
    body.querySelectorAll('[data-cstyle]').forEach((btn) => btn.addEventListener('click', () => {
      s.caption_style = btn.dataset.cstyle;
      body.querySelectorAll('[data-cstyle]').forEach((other) => other.classList.toggle('active', other === btn));
      saveLook();
      player.draw();
    }));
    $('ed-face-game')?.addEventListener('input', (e) => {
      it.face.game = Number(e.target.value);
      player.draw();
      saveFace(it);
    });
  }

  function renderAudioTab(body) {
    const s = snd();
    const it = activeItem();
    const v = it?.voices || { on: false, strength: 80 };
    const voices = state.data.voices || [];
    if (!state.voice) state.voice = state.data.standard_voice || voices[0]?.id || '';
    const [spMin, spMax] = state.data.speeds || [0.7, 1.4];
    body.innerHTML = `
      <div><div class="field-row"><label class="field-label mb-0" for="ed-clip-vol">${esc(t('audio_clip_volume'))}</label><span class="mono small-note" id="ed-clip-vol-val">${s.clip_volume}%</span></div><input id="ed-clip-vol" type="range" min="0" max="100" step="1" value="${s.clip_volume}" class="slider"></div>
      <label class="check-row"><input type="checkbox" id="ed-quieter" ${s.quieter ? 'checked' : ''}><span>${esc(t('audio_quieter'))}</span></label>
      ${it ? `<div class="pt-2 border-t border-light-outline dark:border-dark-outline"><label class="check-row"><input type="checkbox" id="ed-voices-on" ${v.on ? 'checked' : ''}><span>${esc(t('voices_on'))}</span></label>${v.on ? `<div class="mt-2"><div class="field-row"><label class="field-label mb-0" for="ed-voices-str">${esc(t('voices_strength'))}</label><span class="mono small-note">${v.strength}%</span></div><input id="ed-voices-str" type="range" min="0" max="100" step="5" value="${v.strength}" class="slider"></div>` : ''}</div>` : ''}
      <div class="pt-2 border-t border-light-outline dark:border-dark-outline flex flex-col gap-2">
        <span class="field-label mb-0">${esc(t('voice'))}</span>
        <div class="flex flex-wrap gap-2">
          <button type="button" class="btn-ghost ${state.recorder ? 'recording' : ''}" data-do="record">${icon(state.recorder ? 'stop_circle' : 'mic')}${esc(t(state.recorder ? 'record_stop' : 'record'))}</button>
          <button type="button" class="btn-ghost" data-do="add-voice">${icon('upload_file')}${esc(t('voice_add'))}</button>
        </div>
        <label class="check-row"><input type="checkbox" id="ed-headphones" ${state.headphones ? 'checked' : ''}><span>${esc(t('headphones'))}</span></label>
        <ul class="sound-list">${(s.voices || []).map((item, i) => `<li><div class="sound-name"><span class="min-w-0 flex-1"><span class="block font-semibold">${esc(item.name)}</span><span class="small-note">${esc(t('at', { time: D.clock(item.at, true) }))}</span></span><button type="button" class="icon-btn" data-do="snd-rm" data-kind="voices" data-idx="${i}">${icon('delete')}</button></div><label class="sound-slider"><span class="small-note">${esc(t('volume'))}</span><input type="range" class="slider" data-skind="voices" data-sidx="${i}" data-skey="volume" min="0" max="100" value="${item.volume}"><span class="mono small-note">${Math.round(item.volume)}%</span></label></li>`).join('') || `<li class="small-note">${esc(t('voice_none'))}</li>`}</ul>
      </div>
      <div class="pt-2 border-t border-light-outline dark:border-dark-outline flex flex-col gap-2">
        <span class="field-label mb-0">${esc(t('type'))}</span>
        <textarea id="ed-tts-text" class="textarea voice-text" rows="2" placeholder="${esc(t('type_placeholder'))}">${esc(state.ttsText)}</textarea>
        <div class="fall-row">
          <div class="flex items-center gap-1">
            <select id="ed-tts-voice" class="select flex-1">
              <optgroup label="${esc(t('tts_american'))}">${voices.filter((vc) => vc.accent === 'american').map((vc) => `<option value="${esc(vc.id)}" ${vc.id === state.voice ? 'selected' : ''}>${esc(vc.name)} (${esc(vc.kind)})</option>`).join('')}</optgroup>
              <optgroup label="${esc(t('tts_british'))}">${voices.filter((vc) => vc.accent === 'british').map((vc) => `<option value="${esc(vc.id)}" ${vc.id === state.voice ? 'selected' : ''}>${esc(vc.name)} (${esc(vc.kind)})</option>`).join('')}</optgroup>
            </select>
            <button type="button" class="btn-ghost py-1.5 px-2 shrink-0" data-do="tts-sample" title="${esc(t('tts_sample'))}">${icon('volume_up')}</button>
          </div>
          <div class="flex items-center gap-2"><input id="ed-tts-speed" type="range" min="${spMin}" max="${spMax}" step="0.05" value="${state.speed}" class="slider flex-1"><span class="mono small-note" id="ed-tts-speed-val">${state.speed.toFixed(2)}x</span></div>
        </div>
        <div class="flex items-center gap-2"><button type="button" class="btn-primary self-start" data-do="tts-make" data-busy-disable>${icon('hearing', 18)}${esc(t('type_make'))}</button><button type="button" class="btn-ghost" data-do="tts-clear">${esc(t('tts_clear'))}</button></div>
        ${state.trial ? `<div class="voice-trial" draggable="true" data-drag-kind="trial"><p class="font-semibold">${esc(state.trial.name)}</p><div class="flex flex-wrap gap-2"><button type="button" class="btn-ghost" data-do="trial-play">${icon('play_arrow')}${esc(t('tts_play'))}</button><button type="button" class="btn-primary" data-do="trial-add">${esc(t('trial_add'))}</button><button type="button" class="btn-ghost" data-do="trial-discard">${esc(t('trial_discard'))}</button></div></div>` : ''}
      </div>
      <div class="pt-2 border-t border-light-outline dark:border-dark-outline flex flex-col gap-2">
        <div class="flex items-center justify-between"><span class="field-label mb-0">${esc(t('music'))}</span><button type="button" class="btn-ghost" data-do="add-music" ${state.addingMusic ? 'disabled' : ''}>${icon(state.addingMusic ? 'hourglass_top' : 'add')}${esc(t(state.addingMusic ? 'music_adding' : 'music_add'))}</button></div>
        <div class="flex items-center gap-2"><input id="ed-music-url" type="url" class="input flex-1" placeholder="${esc(t('music_link_placeholder'))}" value="${esc(state.musicUrl)}"><button type="button" class="btn-ghost shrink-0" data-do="download-music" ${state.downloadingMusic ? 'disabled' : ''}>${icon(state.downloadingMusic ? 'hourglass_top' : 'download')}${esc(t(state.downloadingMusic ? 'music_downloading' : 'music_download'))}</button></div>
        ${(state.data.music_library || []).length ? `<p class="small-note">${esc(t('music_drag_hint'))}</p><div class="flex flex-wrap gap-1">${state.data.music_library.slice(0, 6).map((lib) => `<button type="button" class="audio-drag-chip" draggable="true" data-drag-kind="music-lib" data-lib-file="${esc(lib.file)}">${icon('drag_indicator', 14)}<span>${esc(lib.name)}</span></button>`).join('')}</div>` : ''}
        <span class="small-note mt-1">${esc(t('music_on_timeline'))}</span>
        <ul class="sound-list">${(s.music || []).map((item, i) => `<li><div class="sound-name"><span class="min-w-0 flex-1 font-semibold">${esc(item.name)}</span><button type="button" class="icon-btn" data-do="snd-rm" data-kind="music" data-idx="${i}">${icon('delete')}</button></div><label class="sound-slider"><span class="small-note">${esc(t('volume'))}</span><input type="range" class="slider" data-skind="music" data-sidx="${i}" data-skey="volume" min="0" max="100" value="${item.volume}"><span class="mono small-note">${Math.round(item.volume)}%</span></label><label class="check-row"><input type="checkbox" data-skind="music" data-sidx="${i}" data-skey="loop" ${item.loop ? 'checked' : ''}><span>${esc(t('loop'))}</span></label></li>`).join('') || `<li class="small-note">${esc(t('music_none'))}</li>`}</ul>
      </div>`;

    $('ed-music-url')?.addEventListener('input', (e) => { state.musicUrl = e.target.value; });
    body.querySelectorAll('[data-drag-kind="music-lib"]').forEach((chip) => {
      chip.addEventListener('click', () => {
        const lib = (state.data.music_library || []).find((x) => x.file === chip.dataset.libFile);
        if (!lib) return;
        const existingIdx = snd().music.findIndex((m) => m.file === lib.file);
        if (existingIdx >= 0) { timeline.selectAudio('music', existingIdx); return; }
        insertAudioAt('music', { ...lib, start: 0, duration: 0, fade_in: 1, fade_out: 2, loop: false, volume: 40 });
        toast(t('music_added'), 'success');
      });
      chip.addEventListener('dragstart', (e) => {
        const lib = (state.data.music_library || []).find((x) => x.file === chip.dataset.libFile);
        if (!lib) return;
        e.dataTransfer.setData('application/x-roman-audio', JSON.stringify({ kind: 'music', item: { ...lib, start: 0, duration: 0, fade_in: 1, fade_out: 2, loop: false, volume: 40 } }));
        e.dataTransfer.effectAllowed = 'copy';
      });
    });
    body.querySelector('[data-drag-kind="trial"]')?.addEventListener('dragstart', (e) => {
      if (!state.trial) return;
      e.dataTransfer.setData('application/x-roman-audio', JSON.stringify({ kind: 'trial' }));
      e.dataTransfer.effectAllowed = 'copy';
    });

    $('ed-clip-vol').addEventListener('input', (e) => { s.clip_volume = Number(e.target.value); $('ed-clip-vol-val').textContent = `${s.clip_volume}%`; player.updateVolumes(); saveSound(); });
    $('ed-quieter').addEventListener('change', (e) => { s.quieter = e.target.checked; player.setSound(s); saveSound(); });
    $('ed-headphones').addEventListener('change', (e) => { state.headphones = e.target.checked; });
    $('ed-tts-text').addEventListener('input', (e) => { state.ttsText = e.target.value; });
    $('ed-tts-voice').addEventListener('change', (e) => { state.voice = e.target.value; });
    $('ed-tts-speed').addEventListener('input', (e) => { state.speed = Number(e.target.value); $('ed-tts-speed-val').textContent = `${state.speed.toFixed(2)}x`; });
    $('ed-voices-on')?.addEventListener('change', async (e) => {
      it.voices.on = e.target.checked;
      const r = await window.pywebview.api.save_voices(`cut/${it.clip}.mp4`, it.version, { on: it.voices.on, strength: it.voices.strength });
      if (r?.started) window.romanApp.refreshBusy();
      renderAudioTab(body);
    });
    $('ed-voices-str')?.addEventListener('input', (e) => {
      it.voices.strength = Number(e.target.value);
      const lbl = e.target.previousElementSibling?.querySelector('.mono');
      if (lbl) lbl.textContent = `${it.voices.strength}%`;
      player.updateVolumes();
      clearTimeout(state.saveTimer);
      state.saveTimer = setTimeout(() => apiCall('save_voices', `cut/${it.clip}.mp4`, it.version, { on: it.voices.on, strength: it.voices.strength }).catch(() => {}), 300);
    });
    body.querySelectorAll('[data-skind]').forEach((el) => {
      const handler = () => {
        const { skind, sidx, skey } = el.dataset;
        const item = s[skind][Number(sidx)];
        if (skey === 'volume') {
          item.volume = Number(el.value);
          const valEl = el.nextElementSibling;
          if (valEl) valEl.textContent = `${Math.round(item.volume)}%`;
          player.updateVolumes();
          saveSound();
        } else {
          item[skey] = el.type === 'checkbox' ? el.checked : Number(el.value);
          player.setSound(s);
          timeline.render();
          saveSound();
        }
      };
      el.addEventListener(el.type === 'checkbox' ? 'change' : 'input', handler);
    });
  }

  function renderClipsTab(body) {
    if (!isMontage()) {
      const it = activeItem();
      body.innerHTML = `
        <p class="small-note">${esc(t('single_note'))}</p>
        ${it ? `<div class="montage-item selected"><div class="montage-row"><span class="montage-number mono">1</span><span class="montage-name">${esc(it.name)}</span></div></div>` : ''}
        <button type="button" class="btn-primary self-start" data-do="combine">${icon('add')}${esc(t('combine'))}</button>`;
      return;
    }
    const r = recipe();
    body.innerHTML = `
      <div><label class="field-label" for="ed-m-title">${esc(t('montage_name'))}</label><input id="ed-m-title" class="input" maxlength="100" value="${esc(r.title)}"></div>
      <div class="flex items-center justify-between"><h2 class="font-headline text-headline-sm">${esc(t('clips_title'))}</h2><button type="button" class="btn-ghost" data-do="add-clips">${icon('add')}${esc(t('clips_add'))}</button></div>
      <ol id="ed-m-list" class="montage-list">${items().map((item, i) => `
        <li class="montage-item ${item.key === state.selected ? 'selected' : ''} ${item.missing ? 'has-problem' : ''}" data-key="${esc(item.key)}" draggable="true">
          <div class="montage-row">
            <span class="montage-grip opacity-50" aria-hidden="true">${icon('drag_indicator')}</span>
            <span class="montage-number mono">${i + 1}</span>
            <button type="button" class="montage-name" data-do="select-clip"><span class="block">${esc(item.name)}</span><span class="small-note block">${item.missing ? esc(t('gone')) : esc([item.streamer.replace(/^v\d+$/, ''), D.clock(item.kept_duration ?? (item.end - item.start))].filter(Boolean).join(' · '))}</span></button>
            <button type="button" class="icon-btn" data-do="up" ${i ? '' : 'disabled'}>${icon('arrow_upward')}</button>
            <button type="button" class="icon-btn" data-do="down" ${i < items().length - 1 ? '' : 'disabled'}>${icon('arrow_downward')}</button>
            <button type="button" class="icon-btn" data-do="rm-clip">${icon('close')}</button>
          </div>
        </li>`).join('')}</ol>
      <button type="button" class="btn-ghost self-start post-delete-btn" data-do="delete-montage">${icon('delete')}${esc(t(state.deleteArmed ? 'delete_sure' : 'delete'))}</button>
      <div id="ed-m-backup-box" class="pt-3 border-t border-light-outline dark:border-dark-outline flex items-center gap-2" hidden>
        <select id="ed-m-backup-sel" class="select flex-1"></select>
        <button type="button" class="btn-ghost shrink-0" id="ed-m-backup-btn">${esc(t('clips_restore_backup'))}</button>
      </div>`;
    $('ed-m-title').addEventListener('input', (e) => { r.title = e.target.value; save(500); });
    const backupBox = $('ed-m-backup-box');
    const backupSel = $('ed-m-backup-sel');
    const backupBtn = $('ed-m-backup-btn');
    apiCall('list_montage_backups', state.target).then((res) => {
      const list = res?.backups || [];
      if (!list.length || !backupBox) return;
      backupSel.innerHTML = list.map((b) => `<option value="${esc(b.id)}">${esc(b.label)}</option>`).join('');
      backupBox.hidden = false;
    }).catch(() => {});
    backupBtn?.addEventListener('click', async () => {
      if (!backupSel.value) return;
      const res = await apiCall('restore_montage_backup', state.target, backupSel.value);
      if (res?.ok) { toast(t('clips_backup_restored'), 'success'); load(state.target); }
    });
    const listEl = $('ed-m-list');
    listEl?.addEventListener('dragstart', (e) => {
      const row = e.target.closest('.montage-item');
      if (!row) return;
      state.dragged = row.dataset.key;
      e.dataTransfer.effectAllowed = 'move';
      e.dataTransfer.setData('text/plain', state.dragged);
    });
    listEl?.addEventListener('dragover', (e) => {
      const row = e.target.closest('.montage-item');
      if (!row || !state.dragged) return;
      e.preventDefault();
      listEl.querySelectorAll('.montage-item.drop').forEach((el) => el.classList.remove('drop'));
      if (row.dataset.key !== state.dragged) row.classList.add('drop');
    });
    listEl?.addEventListener('dragleave', (e) => {
      const row = e.target.closest('.montage-item');
      if (row && !row.contains(e.relatedTarget)) row.classList.remove('drop');
    });
    listEl?.addEventListener('drop', (e) => {
      const row = e.target.closest('.montage-item');
      if (!row || !state.dragged) return;
      e.preventDefault();
      listEl.querySelectorAll('.montage-item.drop').forEach((el) => el.classList.remove('drop'));
      const fromKey = state.dragged;
      const toIdx = items().findIndex((x) => x.key === row.dataset.key);
      state.dragged = null;
      if (toIdx >= 0 && row.dataset.key !== fromKey) moveClip(fromKey, toIdx);
    });
    listEl?.addEventListener('dragend', () => {
      state.dragged = null;
      listEl.querySelectorAll('.montage-item.drop').forEach((el) => el.classList.remove('drop'));
    });
  }

  function applyGains() {
    items().forEach((it) => { it.gain = state.gains[it.clip] ?? 0; });
  }

  async function loadGains() {
    const wanted = [...new Set(items().filter((it) => !it.missing && !(it.clip in state.gains)).map((it) => it.clip))];
    if (!wanted.length) return;
    wanted.forEach((c) => { state.gains[c] = 0; });
    try {
      Object.assign(state.gains, (await apiCall('clip_gains', wanted)).gains);
      applyGains();
      player.measure();
      player.syncSound();
    } catch {}
  }

  function showTimeline(tData) {
    state.data.timeline = tData;
    if (!items().some((it) => it.key === state.selected)) state.selected = items().find((it) => !it.missing)?.key || items()[0]?.key || null;
    applyGains();
    player.load(tData, state.data.sound, { ducking: state.data.ducking, files: state.data.sound_files });
    renderToolbar();
    timeline.render();
    renderTabs();
    showTime(player.time);
    loadGains();
  }

  function save(delay = 0) {
    if (!isMontage()) return;
    state.dirty = true;
    clearTimeout(state.saveTimer);
    state.saveTimer = setTimeout(flush, delay);
  }

  function flush() {
    clearTimeout(state.saveTimer);
    if (!state.dirty || !isMontage()) return state.saving;
    state.dirty = false;
    const target = state.data.target;
    const plan = JSON.parse(JSON.stringify(recipe()));
    state.saving = state.saving.then(async () => {
      try {
        const r = await apiCall('save_montage', target, plan);
        if (state.data?.target !== target || state.dirty) return true;
        state.data.recipe = r.recipe;
        const listed = state.data.montages.find((m) => m.id === target);
        if (listed) Object.assign(listed, { title: r.recipe.title, state: r.state });
        if (state.visible) {
          state.data.timeline = r.timeline;
          applyGains();
          player.load(r.timeline, state.data.sound, { ducking: state.data.ducking, files: state.data.sound_files });
          renderToolbar();
          timeline.render();
          if (state.tab === 'clips') renderTabs();
        }
        return true;
      } catch (e) {
        if (state.data?.target === target) state.dirty = true;
        toast(t('save_error', { error: e.message || e }), 'error');
        return false;
      }
    });
    return state.saving;
  }

  let lookTimer = 0;
  function saveLook(delay = 0) {
    clearTimeout(lookTimer);
    lookTimer = setTimeout(async () => {
      try {
        const tData = tl();
        await apiCall('save_look', tData.margin_v, tData.background, tData.style, isMontage() ? null : tData.orientation, isMontage() ? null : tData.resolution);
      } catch (e) { toast(e.message, 'error'); }
    }, delay);
  }

  let soundTimer = 0;
  function saveSound() {
    clearTimeout(soundTimer);
    soundTimer = setTimeout(async () => {
      try { await apiCall('save_sound', state.data.target, state.data.sound); } catch (e) { toast(e.message, 'error'); }
    }, 300);
  }

  let faceTimer = 0;
  function saveFace(it) {
    clearTimeout(faceTimer);
    faceTimer = setTimeout(async () => {
      try { await apiCall('save_face', `cut/${it.clip}.mp4`, it.version, it.face); } catch (e) { toast(e.message, 'error'); }
    }, 250);
  }

  async function addCustomFont(key) {
    try {
      const r = await apiCall('add_font');
      if (r.cancelled) { renderTabs(); return; }
      if (!r.ok) { toast(t(`font_${r.reason}`), 'warn'); renderTabs(); return; }
      tl().fonts = r.fonts;
      tl().style[key] = r.id;
      saveLook();
      player.refreshLook();
      renderTabs();
      toast(t('font_added', { name: r.fonts.find((f) => f.id === r.id)?.name || r.id }), 'success');
    } catch (e) { toast(e.message, 'error'); }
  }

  function editClipByKey(key, patch, done) {
    const item = items().find((it) => it.key === key);
    if (!item) return;
    if (isMontage()) {
      const kept = recipe().items.find((e) => e.key === key);
      if (!kept) return;
      kept.length = item.duration;
      if (patch.trim) { kept.trim = patch.trim; Object.assign(item, patch.trim); delete item.kept; }
      if (patch.cuts !== undefined) {
        if (patch.cuts.length) kept.cuts = patch.cuts; else delete kept.cuts;
        item.cuts = patch.cuts;
        delete item.kept;
        item.kept_duration = player.keptOf(item).reduce((s, [a, b]) => s + (b - a), 0);
      }
      if (patch.zooms) { kept.zooms = patch.zooms; item.zooms = patch.zooms; }
      player.measure();
      player.draw();
      if (done) save(150);
    } else {
      if (patch.trim) { Object.assign(item, patch.trim); delete item.kept; }
      if (patch.cuts !== undefined) { item.cuts = patch.cuts; delete item.kept; }
      if (patch.zooms) item.zooms = patch.zooms;
      player.measure();
      player.draw();
      if (done) {
        if (patch.trim) apiCall('save_trim', `cut/${item.clip}.mp4`, item.version, patch.trim).catch(() => {});
        if (patch.cuts !== undefined) apiCall('save_cuts', `cut/${item.clip}.mp4`, item.version, patch.cuts).catch(() => {});
        if (patch.zooms) apiCall('save_zooms', `cut/${item.clip}.mp4`, item.version, patch.zooms).catch(() => {});
      }
    }
  }

  function openAddDialog(mode) {
    state.adding = mode;
    state.chosen = mode === 'combine' && activeItem() ? [activeItem().clip] : [];
    $('clips-search').value = '';
    $('clips-title').textContent = t('clips_add_title');
    $('clips-note').textContent = t('clips_add_note');
    $('clips-search').placeholder = t('clips_add_search');
    $('clips-cancel').textContent = t('cancel');
    renderAddDialog();
    $('clips-dialog').showModal();
  }

  function renderAddDialog() {
    const word = $('clips-search').value.trim().toLowerCase();
    const list = state.data.clips.filter((c) => !word || `${c.label} ${c.streamer}`.toLowerCase().includes(word));
    $('clips-list').innerHTML = list.map((c) => `<li><label><input type="checkbox" data-clip="${esc(c.id)}" ${state.chosen.includes(c.id) ? 'checked' : ''}><span><span class="block font-semibold">${esc(c.label)}</span><span class="small-note block">${esc([c.streamer, D.clock(c.seconds)].filter(Boolean).join(' · '))}</span></span><span class="mono small-note ml-auto">${state.chosen.includes(c.id) ? state.chosen.indexOf(c.id) + 1 : ''}</span></label></li>`).join('') || `<li class="empty">${esc(t('clips_add_none'))}</li>`;
    $('clips-start').textContent = state.chosen.length === 1 ? t('clips_add_start_one') : t('clips_add_start', { count: state.chosen.length });
    $('clips-start').disabled = !state.chosen.length;
  }

  async function confirmAddDialog() {
    $('clips-dialog').close();
    if (!state.chosen.length) return;
    if (state.adding === 'new' || state.adding === 'combine') {
      await flush();
      const r = await apiCall('create_montage', t('first_title'), state.chosen);
      timeline.resetHistory();
      await load(r.id);
    } else {
      recipe().items.push(...state.chosen.map((clip) => ({ clip })));
      save();
    }
  }

  async function toggleRecord() {
    if (state.recorder) { state.recorder.rec.stop(); return; }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const rec = new MediaRecorder(stream);
      const chunks = [];
      rec.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
      rec.onstop = async () => {
        stream.getTracks().forEach((tr) => tr.stop());
        state.recorder = null;
        if (!chunks.length) { toast(t('record_empty'), 'warn'); renderTabs(); return; }
        const blob = new Blob(chunks, { type: 'audio/webm' });
        const reader = new FileReader();
        reader.onloadend = async () => {
          const b64 = String(reader.result).split(',')[1] || '';
          const r = await apiCall('add_recording', b64, `Recording ${(snd().voices.length || 0) + 1}`);
          snd().voices.push({ ...r.item, at: Number(player.time.toFixed(2)), volume: 100 });
          player.setSound(snd());
          timeline.render();
          saveSound();
          renderTabs();
        };
        reader.readAsDataURL(blob);
      };
      rec.start();
      state.recorder = { rec };
      if (!state.headphones) player.setMuted(true);
      renderTabs();
    } catch { toast(t('record_blocked'), 'error'); }
  }

  function voiceMade(snap) {
    if (snap?.stopped) { renderTabs(); return; }
    const res = (snap?.results || [])[0];
    if (res?.status === 'spoken' && res.detail?.file) {
      state.trial = res.detail;
      if (state.data?.sound_files) {
        voiceSound.src = `${state.data.sound_files}/${encodeURIComponent(res.detail.file)}`;
        voiceSound.play().catch(() => {});
      }
      renderTabs();
    } else if (res?.status === 'unspoken' || res?.status === 'sound_tool') {
      toast(t('tts_failed', { error: window.romanError(res.detail || res.reason || '') }), 'error');
      renderTabs();
    }
  }

  function selectClip(key, go = true) {
    state.selected = key;
    const idx = player.items.findIndex((it) => it.key === key);
    if (go && idx >= 0 && player.index !== idx) { player.pause(); player.seek(player.offsets[idx] + 0.01); }
    renderTabs();
  }

  function moveClip(key, to) {
    const list = recipe().items;
    const from = list.findIndex((x) => x.key === key);
    if (from < 0 || to < 0 || to >= list.length || from === to) return;
    list.splice(to, 0, ...list.splice(from, 1));
    const tList = tl()?.items;
    if (Array.isArray(tList)) {
      const tFrom = tList.findIndex((x) => x.key === key);
      if (tFrom >= 0 && to < tList.length) tList.splice(to, 0, ...tList.splice(tFrom, 1));
    }
    player.items = items().filter((it) => !it.missing);
    player.measure();
    player.draw();
    timeline.render();
    renderTabs();
    save(150);
  }

  function bind() {
    build();
    player = new window.romanPlayer.RomanPlayer($('edit-stage'), {
      onTime: showTime,
      onState: playState,
      onItem: (item) => {
        if (item.key !== state.selected) {
          state.selected = item.key;
          if (state.tab === 'subtitles' || state.tab === 'clips') renderTabs();
        }
      },
      onError: (err) => toast(t('play_error', { error: err }), 'error'),
      onDraw: () => updateSplitBar(),
    });
    if (window.ResizeObserver) {
      const splitObs = new ResizeObserver(() => updateSplitBar());
      splitObs.observe($('edit-stage'));
      const stageCanvas = $('edit-stage').querySelector('canvas');
      if (stageCanvas) splitObs.observe(stageCanvas);
    }
    window.addEventListener('resize', updateSplitBar);
    timeline = window.romanMontageTimeline.create($('edit-timeline'), {
      getItems: () => items(),
      getPlayer: () => player,
      getSelectedKey: () => state.selected,
      onSelectClip: selectClip,
      onMoveClip: (fromKey, toIdx) => { if (isMontage()) moveClip(fromKey, toIdx); },
      editClipByKey,
      getMeta: () => tl() || { width: 1920, height: 1080, zoom_limits: { least: 1.2, most: 4, standard: 1.5, soft: 2.5, seconds: 0.5, count: 12 }, trim_least: 1 },
      isVisible: () => state.visible,
      getSound: () => snd(),
      onSoundChange: (skind, sidx, patch, done) => {
        const list = snd()[skind];
        if (!list?.[sidx]) return;
        if (typeof patch === 'number') list[sidx].at = patch;
        else Object.assign(list[sidx], patch);
        player.setSound(snd());
        if (done) { saveSound(); if (state.tab === 'audio') renderTabs(); }
      },
      onSoundDelete: (skind, sidx) => {
        snd()[skind].splice(sidx, 1);
        player.setSound(snd());
        saveSound();
        if (state.tab === 'audio') renderTabs();
      },
      onSoundSplit: (kind, sidx, firstPatch, secondItem) => {
        const list = snd()[kind];
        if (!list?.[sidx]) return;
        Object.assign(list[sidx], firstPatch);
        list.splice(sidx + 1, 0, secondItem);
        player.setSound(snd());
        saveSound();
        if (state.tab === 'audio') renderTabs();
      },
      onDropAudio: async (payload, dropTime) => {
        if (payload?.kind === 'music' && payload.item) {
          const existingIdx = snd().music.findIndex((m) => m.file === payload.item.file);
          if (existingIdx >= 0) {
            timeline.pushUndo();
            snd().music[existingIdx].at = Number(D.clamp(dropTime, 0, Math.max(0, (player?.length || 0) - 0.25)).toFixed(2));
            player.setSound(snd());
            timeline.selectAudio('music', existingIdx);
            saveSound();
            if (state.tab === 'audio') renderTabs();
            return;
          }
          insertAudioAt('music', payload.item, dropTime);
          toast(t('music_added'), 'success');
        } else if (payload?.kind === 'trial' && state.trial) {
          const r = await apiCall('keep_voice', state.trial.file);
          const item = { file: r.file, name: state.trial.name, seconds: state.trial.seconds, volume: 100 };
          state.trial = null;
          insertAudioAt('voices', item, dropTime);
          toast(t('trial_added', { time: D.clock(dropTime, true) }), 'success');
        }
      },
      getImages: () => tl()?.images || [],
      onSelectImage: (idx) => {
        state.selectedImage = idx;
        player.setSelectedImage(idx);
        if (state.tab === 'images') renderTabs();
      },
      onImageChange: (idx, patch, done) => {
        const im = (tl()?.images || [])[idx];
        if (!im) return;
        Object.assign(im, patch);
        player.draw();
        if (done) { saveImages(); if (state.tab === 'images') renderTabs(); }
      },
      onImageDelete: (idx) => {
        tl().images.splice(idx, 1);
        state.selectedImage = null;
        player.setSelectedImage(null);
        player.draw();
        saveImages();
        if (state.tab === 'images') renderTabs();
      },
      getHook: () => currentHook(),
      onSelectHook: (on) => {
        state.selectedHook = !!on;
        player.setSelectedHook(!!on);
        if (on) {
          state.selectedImage = null;
          player.setSelectedImage(null);
          if (state.tab === 'text') renderTabs();
        }
      },
      onHookChange: (patch, done) => {
        const next = { ...currentHook(), ...patch };
        if (isMontage()) {
          recipe().hook = next;
          tl().montage_hook = next;
          player.draw();
          if (done) save(150);
        } else {
          const it = activeItem();
          if (!it) return;
          it.hook = next;
          player.draw();
          if (done) apiCall('save_hook', `cut/${it.clip}.mp4`, it.version, next).catch(() => {});
        }
      },
      onHookDelete: () => {
        const cleared = { ...currentHook(), text: '' };
        if (isMontage()) {
          recipe().hook = cleared;
          tl().montage_hook = cleared;
          player.draw();
          save(0);
        } else {
          const it = activeItem();
          if (!it) return;
          it.hook = cleared;
          player.draw();
          apiCall('save_hook', `cut/${it.clip}.mp4`, it.version, cleared).catch(() => {});
        }
        state.selectedHook = false;
        player.setSelectedHook(false);
        if (state.tab === 'text') renderTabs();
      },
      onImageSplit: (idx, at) => {
        const list = tl().images;
        const im = list?.[idx];
        if (!im) return;
        const second = { ...im, start: at };
        im.end = at;
        list.splice(idx + 1, 0, second);
        player.draw();
        saveImages();
        if (state.tab === 'images') renderTabs();
      },
      onRestoreAll: ({ sound, images }) => {
        if (sound) {
          state.data.sound = JSON.parse(JSON.stringify(sound));
          player.setSound(state.data.sound);
          saveSound();
        }
        if (images && tl()) {
          tl().images = JSON.parse(JSON.stringify(images));
          state.selectedImage = null;
          player.setSelectedImage(null);
          player.loadImages();
          player.draw();
          saveImages();
        }
        if (state.tab === 'audio' || state.tab === 'images') renderTabs();
      },
      toast,
    });
    const page = $('page-edit');
    page.addEventListener('click', async (e) => {
      const tabBtn = e.target.closest('.edit-tab');
      if (tabBtn) { state.tab = tabBtn.dataset.tab; renderTabs(); return; }
      const shapeBtn = e.target.closest('[data-shape]');
      if (shapeBtn) {
        const next = shapeBtn.dataset.shape;
        if (isMontage()) { recipe().orientation = next; recipe().margin_v = null; save(); }
        else { tl().orientation = next; [tl().width, tl().height] = next === 'horizontal' ? [1920, 1080] : [1080, 1920]; saveLook(); player.refreshLook(); renderToolbar(); renderTabs(); }
        return;
      }
      const colorBtn = e.target.closest('[data-color-key]');
      if (colorBtn) {
        tl().style[colorBtn.dataset.colorKey] = colorBtn.dataset.colorVal;
        saveLook();
        player.refreshLook();
        renderTabs();
        return;
      }
      const outBtn = e.target.closest('[data-outline]');
      if (outBtn) { tl().style.outline = outBtn.dataset.outline; saveLook(); player.draw(); renderTabs(); return; }
      const faceBtn = e.target.closest('[data-face]');
      if (faceBtn) {
        const it = activeItem();
        if (!it) return;
        it.face.on = faceBtn.dataset.face === 'on';
        saveFace(it);
        player.draw();
        renderTabs();
        return;
      }
      const doBtn = e.target.closest('[data-do]');
      if (!doBtn) return;
      const act = doBtn.dataset.do;
      const row = e.target.closest('.montage-item');
      if (act === 'add-clip-top') openAddDialog(isMontage() ? 'more' : 'combine');
      else if (act === 'combine') openAddDialog('combine');
      else if (act === 'add-clips') openAddDialog('more');
      else if (act === 'pick-face') {
        const it = activeItem();
        if (!it || !player.video?.videoWidth) return;
        const chosen = await window.romanClipEditor.chooseSpot(player.video, 'face', it.face.box);
        if (!chosen) return;
        const r = await apiCall('remember_face', it.clip, chosen);
        it.face = { ...it.face, box: r.face.box, on: true };
        saveFace(it);
        player.draw();
        renderTabs();
      }
      else if (act === 'select-clip' && row) selectClip(row.dataset.key);
      else if (act === 'up' && row) moveClip(row.dataset.key, items().findIndex((x) => x.key === row.dataset.key) - 1);
      else if (act === 'down' && row) moveClip(row.dataset.key, items().findIndex((x) => x.key === row.dataset.key) + 1);
      else if (act === 'rm-clip' && row) {
        recipe().items.splice(recipe().items.findIndex((x) => x.key === row.dataset.key), 1);
        save();
      } else if (act === 'delete-montage') {
        if (!state.deleteArmed) { state.deleteArmed = true; renderTabs(); return; }
        state.deleteArmed = false;
        await flush();
        await apiCall('delete_montage', state.data.target);
        toast(t('deleted'), 'success');
        timeline.resetHistory();
        await load(null);
      } else if (act === 'render') {
        player.pause();
        if (isMontage()) {
          if (!(await flush())) return;
          await window.romanApp.runAction(() => window.pywebview.api.make_montage(state.data.target).then((r) => ({ ...r, error: r.error && window.romanError(r.error) })));
        } else {
          const it = activeItem();
          if (!it) return;
          const r = await apiCall('apply_preview', `cut/${it.clip}.mp4`, tl().margin_v, tl().background, tl().style, tl().resolution);
          toast(t('rendered', { file: r.output }), 'success');
          await load(state.data.target);
        }
      } else if (act === 'make-all') {
        const r = await apiCall('get_finish_list');
        state.makeClips = (r.clips || []).map((c) => ({ ...c, chosen: c.state !== 'finished' }));
        $('make-title').textContent = t('make_title');
        $('make-note').textContent = t('make_note');
        $('make-cancel').textContent = t('cancel');
        renderMakeDialog();
        $('make-dialog').showModal();
      } else if (act === 'std-text') {
        Object.assign(tl().style, { hook_font: '', hook_size: 64, hook_color: '#ffffff' });
        saveLook();
        player.refreshLook();
        renderTabs();
      } else if (act === 'std-style') {
        Object.assign(tl().style, { font: '', size: 42, color: '#ffffff', highlight: '', outline: 'thin', fall_in: 'none', fall_out: 'none' });
        saveLook();
        player.refreshLook();
        renderTabs();
      } else if (act === 'cap-redetect') {
        const it = activeItem();
        if (!it) return;
        await window.romanApp.runAction(() => apiCall('redetect_subtitles', it.clip));
      } else if (act === 'cap-reset') {
        const it = activeItem();
        if (!it) return;
        if (!state.capResetArmed) { state.capResetArmed = true; renderTabs(); return; }
        state.capResetArmed = false;
        const r = await apiCall('save_captions', `cut/${it.clip}.mp4`, it.version, null);
        it.all_captions = r.captions;
        it.captions = r.captions.filter((c) => !c.hidden);
        it.edited = r.edited;
        player.draw();
        renderTabs();
      } else if (act === 'cap-delete-all') {
        const it = activeItem();
        if (!it) return;
        if (!state.capDeleteAllArmed) { state.capDeleteAllArmed = true; renderTabs(); return; }
        state.capDeleteAllArmed = false;
        it.all_captions.forEach((c) => { c.hidden = true; });
        it.captions = [];
        it.edited = true;
        player.draw();
        queueSaveCaptions(it);
        renderTabs();
      } else if (act === 'sil-cut' || act === 'sil-keep') {
        const it = activeItem();
        if (!it) return;
        const r = await apiCall('answer_silence', `cut/${it.clip}.mp4`, it.version, act === 'sil-cut' ? 'cut' : 'keep');
        if (r.started) window.romanApp.refreshBusy();
        await load(state.data.target);
      } else if (act === 'add-image') {
        state.addingImage = true;
        renderTabs();
        try {
          const r = await apiCall('add_image');
          if (!r.cancelled && r.item) {
            const at = Number(player.time.toFixed(2));
            const end = Number(Math.min(Math.max(at + 1, player.length || 4), at + 4).toFixed(2));
            tl().images = tl().images || [];
            timeline.pushUndo();
            tl().images.push({ ...r.item, start: at, end, x: 0.5, y: 0.4, scale: 0.35, scale_y: 0, crop_l: 0, crop_r: 0, crop_t: 0, crop_b: 0, rotate: 0 });
            state.selectedImage = tl().images.length - 1;
            player.setSelectedImage(state.selectedImage);
            timeline.selectImage(state.selectedImage);
            player.loadImages();
            player.draw();
            timeline.render();
            saveImages();
          }
        } catch (e) { toast(e.message, 'error'); }
        finally { state.addingImage = false; renderTabs(); }
      } else if (act === 'img-reset-ratio') {
        const im = state.selectedImage !== null && (tl().images || [])[state.selectedImage];
        if (im) { timeline.pushUndo(); im.scale_y = 0; player.draw(); saveImages(); renderTabs(); }
      } else if (act === 'img-center') {
        const im = state.selectedImage !== null && (tl().images || [])[state.selectedImage];
        if (im) { timeline.pushUndo(); im.x = 0.5; im.y = 0.5; player.draw(); saveImages(); renderTabs(); }
      } else if (act === 'img-reset-rotate') {
        const im = state.selectedImage !== null && (tl().images || [])[state.selectedImage];
        if (im) { timeline.pushUndo(); im.rotate = 0; player.draw(); saveImages(); renderTabs(); }
      } else if (act === 'img-rm') {
        timeline.pushUndo();
        tl().images.splice(Number(doBtn.dataset.idx), 1);
        state.selectedImage = null;
        player.setSelectedImage(null);
        timeline.selectImage(null);
        player.draw();
        timeline.render();
        saveImages();
        renderTabs();
      } else if (act === 'save-preset') {
        const name = $('ed-preset-name')?.value?.trim() || 'Custom preset';
        const r = await apiCall('save_look_preset', name, tl().margin_v, tl().background, tl().style);
        state.data.look_presets = r.presets || [];
        toast(t('style_preset_saved'), 'success');
        renderTabs();
      } else if (act === 'download-music') {
        const url = state.musicUrl.trim();
        state.downloadingMusic = true;
        renderTabs();
        try {
          const r = await apiCall('download_music', url);
          if (r.item) {
            if (r.library) state.data.music_library = r.library;
            state.musicUrl = '';
            insertAudioAt('music', { ...r.item, start: 0, duration: 0, fade_in: 1, fade_out: 2, loop: false, volume: 40 });
            toast(t('music_added'), 'success');
          }
        } catch (e) { toast(e.message, 'error'); }
        finally { state.downloadingMusic = false; renderTabs(); }
      } else if (act === 'add-music') {
        state.addingMusic = true;
        renderTabs();
        try {
          const r = await apiCall('add_sound', 'music');
          if (!r.cancelled && r.item) {
            insertAudioAt('music', { ...r.item, start: 0, duration: 0, fade_in: 0, fade_out: 0, loop: false, volume: 40 });
            toast(t('music_added'), 'success');
          }
        } catch (e) { toast(e.message, 'error'); }
        finally { state.addingMusic = false; renderTabs(); }
      } else if (act === 'add-voice') {
        const r = await apiCall('add_sound', 'voice');
        if (!r.cancelled && r.item) insertAudioAt('voices', { ...r.item, volume: 100 });
      } else if (act === 'snd-rm') {
        timeline.pushUndo();
        snd()[doBtn.dataset.kind].splice(Number(doBtn.dataset.idx), 1);
        player.setSound(snd());
        timeline.render();
        saveSound();
        renderTabs();
      } else if (act === 'record') {
        toggleRecord();
      } else if (act === 'tts-sample') {
        voiceSound.src = `./voices/${encodeURIComponent(state.voice)}.m4a`;
        voiceSound.play().catch(() => {});
      } else if (act === 'trial-play' && state.trial && state.data?.sound_files) {
        voiceSound.src = `${state.data.sound_files}/${encodeURIComponent(state.trial.file)}`;
        voiceSound.play().catch(() => {});
      } else if (act === 'tts-clear') {
        state.ttsText = '';
        const box = $('ed-tts-text');
        if (box) { box.value = ''; box.focus(); }
      } else if (act === 'tts-make') {
        const txt = $('ed-tts-text')?.value?.trim();
        if (!txt) { toast(t('type_empty'), 'warn'); return; }
        await window.romanApp.runAction(() => window.pywebview.api.make_voice(txt, state.voice, state.speed).then((r) => ({ ...r, error: r.error && window.romanError(r.error) })));
      } else if (act === 'trial-add' && state.trial) {
        const r = await apiCall('keep_voice', state.trial.file);
        const at = Number(player.time.toFixed(2));
        snd().voices.push({ file: r.file, name: state.trial.name, seconds: state.trial.seconds, at, volume: 100 });
        state.trial = null;
        player.setSound(snd());
        timeline.render();
        saveSound();
        renderTabs();
        toast(t('trial_added', { time: D.clock(at, true) }), 'success');
      } else if (act === 'trial-discard' && state.trial) {
        await apiCall('discard_voice', state.trial.file);
        state.trial = null;
        renderTabs();
      }
    });
    $('edit-target').addEventListener('change', async (e) => { const next = e.target.value; await flush(); state.selected = null; timeline.resetHistory(); load(next); });
    $('edit-resolution').addEventListener('change', (e) => {
      const res = e.target.value;
      if (isMontage()) { recipe().resolution = res; tl().resolution = res; save(); }
      else { tl().resolution = res; saveLook(); }
    });
    $('edit-play').addEventListener('click', () => player.toggle());
    const setVZoom = (nextScale) => {
      const it = activeItem();
      if (!it) return;
      const scale = Math.round(D.clamp(nextScale, 1, 3) * 100) / 100;
      it.frame_zoom = { ...(it.frame_zoom || { scale: 1, x: 0.5, y: 0.5 }), scale };
      player.draw();
      updateVZoom();
      clearTimeout(state.saveTimer);
      state.saveTimer = setTimeout(() => apiCall('save_frame_zoom', `cut/${it.clip}.mp4`, it.version, it.frame_zoom).catch(() => {}), 250);
    };
    $('edit-vz-out').addEventListener('click', () => setVZoom(Number(activeItem()?.frame_zoom?.scale || 1) - 0.15));
    $('edit-vz-in').addEventListener('click', () => setVZoom(Number(activeItem()?.frame_zoom?.scale || 1) + 0.15));
    $('edit-vz-val').addEventListener('click', () => setVZoom(1));
    let stageDrag = null;
    const stageEl = $('edit-stage');
    stageEl.addEventListener('pointerdown', (e) => {
      if (e.button !== 0 || !tl()) return;
      const rect = canvasContentRect(stageEl.querySelector('canvas'));
      if (!rect || !rect.height) return;
      const yPart = D.clamp((e.clientY - rect.top) / rect.height, 0, 1);
      const it = activeItem();
      const faceOn = it?.face?.on && tl().height > tl().width;
      const hook = currentHook();
      if (faceOn) {
        const split = it.face.split || 0.4;
        if (e.target.id === 'edit-face-split' || Math.abs(yPart - split) < 0.08) {
          stageDrag = { kind: 'split', startY: e.clientY, rect, moved: false };
          stageEl.setPointerCapture(e.pointerId);
          return;
        }
        if (yPart > split) {
          stageDrag = { kind: 'game', startX: e.clientX, startY: e.clientY, origGame: it.face.game ?? 50, rect, moved: false };
          stageEl.setPointerCapture(e.pointerId);
          return;
        }
      }
      const xPart = D.clamp((e.clientX - rect.left) / rect.width, 0, 1);
      const hitImg = (tl().images || []).findIndex((im) => player.time >= im.start && player.time <= im.end && Math.abs(xPart - im.x) < (im.scale || 0.35) / 2 + 0.04 && Math.abs(yPart - im.y) < ((im.scale_y || 0.25) / 2) + 0.04);
      if (hitImg >= 0) {
        const im = tl().images[hitImg];
        state.selectedImage = hitImg;
        player.setSelectedImage(hitImg);
        timeline.selectImage(hitImg);
        if (state.tab === 'images') renderTabs();
        const halfW = (im.scale || 0.35) / 2;
        const halfH = (im.scale_y > 0 ? im.scale_y : 0.25) / 2;
        const nearR = Math.abs(xPart - (im.x + halfW)) < 0.04;
        const nearL = Math.abs(xPart - (im.x - halfW)) < 0.04;
        const nearB = Math.abs(yPart - (im.y + halfH)) < 0.04;
        const nearT = Math.abs(yPart - (im.y - halfH)) < 0.04;
        const mode = (nearR || nearL) ? 'img-w' : (nearB || nearT) ? 'img-h' : 'image';
        stageDrag = { kind: mode, idx: hitImg, signX: nearL ? -1 : 1, signY: nearT ? -1 : 1, startX: e.clientX, startY: e.clientY, origX: im.x, origY: im.y, origScale: im.scale, origScaleY: im.scale_y || 0.25, rect, moved: false };
        stageEl.setPointerCapture(e.pointerId);
        return;
      }
      if (state.selectedImage !== null) {
        state.selectedImage = null;
        player.setSelectedImage(null);
        timeline.selectImage(null);
        if (state.tab === 'images') renderTabs();
      }
      const hImg = hook.text ? player.hookImage?.() : null;
      const hBox = hImg ? D.hookBox(tl(), { ...hook, image: hImg }) : null;
      if (hBox) {
        const hx = hBox.x / tl().width;
        const hy = hBox.y / tl().height;
        const hw = hBox.w / tl().width;
        const hh = hBox.h / tl().height;
        const inHook = xPart >= hx - 0.03 && xPart <= hx + hw + 0.03 && yPart >= hy - 0.03 && yPart <= hy + hh + 0.03;
        if (inHook) {
          state.selectedHook = true;
          player.setSelectedHook(true);
          timeline.selectHook(true);
          const nearCorner = (Math.abs(xPart - hx) < 0.05 || Math.abs(xPart - (hx + hw)) < 0.05) && (Math.abs(yPart - hy) < 0.05 || Math.abs(yPart - (hy + hh)) < 0.05);
          if (nearCorner) {
            stageDrag = { kind: 'hook-resize', startX: e.clientX, startY: e.clientY, origSize: tl().style.hook_size || 64, rect, moved: false };
          } else {
            stageDrag = { kind: 'hook', startX: e.clientX, startY: e.clientY, origX: hook.x ?? 0.5, origTop: hook.top, rect, moved: false };
          }
          stageEl.setPointerCapture(e.pointerId);
          return;
        }
      }
      if (state.selectedHook) {
        state.selectedHook = false;
        player.setSelectedHook(false);
        timeline.selectHook(false);
      }
      stageDrag = { kind: hook.text ? 'hook' : 'click', startX: e.clientX, startY: e.clientY, origX: hook.x ?? 0.5, origTop: hook.top, rect, moved: false };
      stageEl.setPointerCapture(e.pointerId);
    });
    stageEl.addEventListener('pointermove', (e) => {
      if (!stageDrag) return;
      if (!stageDrag.moved && Math.abs(e.clientY - stageDrag.startY) < 4 && Math.abs(e.clientX - (stageDrag.startX ?? e.clientX)) < 4) return;
      stageDrag.moved = true;
      if (stageDrag.kind === 'split') {
        const it = activeItem();
        if (!it) return;
        it.face.split = Number(D.clamp((e.clientY - stageDrag.rect.top) / stageDrag.rect.height, 0.2, 0.7).toFixed(3));
        player.draw();
        updateSplitBar();
      } else if (stageDrag.kind === 'game') {
        const it = activeItem();
        if (!it) return;
        const dx = ((e.clientX - stageDrag.startX) / stageDrag.rect.width) * 100;
        it.face.game = Math.round(D.clamp(stageDrag.origGame - dx, 0, 100));
        const slider = $('ed-face-game');
        if (slider) slider.value = String(it.face.game);
        player.draw();
      } else if (stageDrag.kind === 'img-w') {
        const im = (tl().images || [])[stageDrag.idx];
        if (!im) return;
        if (!stageDrag.pushed) { stageDrag.pushed = true; timeline.pushUndo(); }
        const dw = ((e.clientX - stageDrag.startX) / stageDrag.rect.width) * 2 * stageDrag.signX;
        im.scale = Number(D.clamp(stageDrag.origScale + dw, 0.08, 1.0).toFixed(3));
        player.draw();
      } else if (stageDrag.kind === 'img-h') {
        const im = (tl().images || [])[stageDrag.idx];
        if (!im) return;
        if (!stageDrag.pushed) { stageDrag.pushed = true; timeline.pushUndo(); }
        const dh = ((e.clientY - stageDrag.startY) / stageDrag.rect.height) * 2 * stageDrag.signY;
        im.scale_y = Number(D.clamp(stageDrag.origScaleY + dh, 0.08, 1.0).toFixed(3));
        player.draw();
      } else if (stageDrag.kind === 'image') {
        const im = (tl().images || [])[stageDrag.idx];
        if (!im) return;
        if (!stageDrag.pushed) { stageDrag.pushed = true; timeline.pushUndo(); }
        im.x = Number(D.clamp(stageDrag.origX + (e.clientX - stageDrag.startX) / stageDrag.rect.width, 0.05, 0.95).toFixed(3));
        im.y = Number(D.clamp(stageDrag.origY + (e.clientY - stageDrag.startY) / stageDrag.rect.height, 0.05, 0.95).toFixed(3));
        player.draw();
      } else if (stageDrag.kind === 'hook-resize') {
        const delta = ((e.clientX - stageDrag.startX) / stageDrag.rect.width) * 140;
        const nextSize = Math.round(D.clamp(stageDrag.origSize + delta, 32, 160) / 2) * 2;
        tl().style.hook_size = nextSize;
        const sInp = $('ed-hook-size');
        if (sInp) { sInp.value = String(nextSize); const sLbl = $('ed-hook-size-val'); if (sLbl) sLbl.textContent = `${nextSize}px`; }
        player.refreshLook();
      } else if (stageDrag.kind === 'hook') {
        const dy = ((e.clientY - stageDrag.startY) / stageDrag.rect.height) * 1920;
        const dx = (e.clientX - stageDrag.startX) / stageDrag.rect.width;
        const nextTop = Math.round(D.clamp(stageDrag.origTop + dy, state.data.hook_top_min || 40, state.data.hook_top_max || 1700) / 10) * 10;
        let nextX = D.clamp(stageDrag.origX + dx, 0.05, 0.95);
        if (Math.abs(nextX - 0.5) < 0.025) nextX = 0.5;
        nextX = Number(nextX.toFixed(3));
        if (isMontage()) { recipe().hook = { ...currentHook(), top: nextTop, x: nextX }; tl().montage_hook = recipe().hook; player.draw(); }
        else { const it = activeItem(); if (it) { it.hook = { ...it.hook, top: nextTop, x: nextX }; player.draw(); } }
        const slider = $('ed-hook-top');
        if (slider) { slider.value = String(nextTop); const lbl = $('ed-hook-top-val'); if (lbl) lbl.textContent = String(nextTop); }
        const xSlider = $('ed-hook-x');
        if (xSlider) { xSlider.value = String(nextX); const xLbl = $('ed-hook-x-val'); if (xLbl) xLbl.textContent = `${Math.round(nextX * 100)}%`; }
      }
    });
    stageEl.addEventListener('pointerup', () => {
      const done = stageDrag;
      stageDrag = null;
      if (!done) return;
      if (!done.moved) { player.toggle(); return; }
      if (done.kind === 'split' || done.kind === 'game') { const it = activeItem(); if (it) saveFace(it); }
      else if (done.kind === 'image' || done.kind === 'img-w' || done.kind === 'img-h') { saveImages(); if (state.tab === 'images') renderTabs(); }
      else if (done.kind === 'hook-resize') { saveLook(); player.refreshLook(); }
      else if (done.kind === 'hook') {
        if (isMontage()) save(200);
        else { const it = activeItem(); if (it) apiCall('save_hook', `cut/${it.clip}.mp4`, it.version, it.hook).catch(() => {}); }
      }
    });
    stageEl.addEventListener('pointercancel', () => { stageDrag = null; });
    $('edit-mute').addEventListener('click', () => { player.setMuted(!player.muted); muteState(); });
    $('clips-search').addEventListener('input', renderAddDialog);
    $('clips-list').addEventListener('change', (e) => {
      const { clip } = e.target.dataset;
      state.chosen = e.target.checked ? [...state.chosen, clip] : state.chosen.filter((id) => id !== clip);
      renderAddDialog();
    });
    $('clips-cancel').addEventListener('click', () => $('clips-dialog').close());
    $('clips-start').addEventListener('click', confirmAddDialog);
    $('make-cancel').addEventListener('click', () => $('make-dialog').close());
    $('make-toggle').addEventListener('click', () => {
      const all = state.makeClips.every((c) => c.chosen);
      state.makeClips.forEach((c) => { c.chosen = !all; });
      renderMakeDialog();
    });
    $('make-start').addEventListener('click', async () => {
      $('make-dialog').close();
      const ids = state.makeClips.filter((c) => c.chosen).map((c) => c.id);
      if (!ids.length) return;
      await window.romanApp.runAction(() => apiCall('finish_videos', ids, tl().margin_v, tl().background, tl().style));
      toast(t('making'), 'info');
    });
    document.addEventListener('keydown', (e) => {
      if (!state.visible || ['BUTTON', 'SELECT', 'INPUT', 'TEXTAREA'].includes(e.target.tagName) || e.target.closest('dialog')) return;
      if (e.code === 'Space') { e.preventDefault(); player.toggle(); }
      else if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
        e.preventDefault();
        player.pause();
        const step = e.shiftKey ? 0.1 : 0.5;
        player.seek(D.clamp(player.time + (e.key === 'ArrowLeft' ? -step : step), 0, player.length));
      }
    });
  }

  function renderMakeDialog() {
    const count = state.makeClips.filter((c) => c.chosen).length;
    $('make-list').innerHTML = state.makeClips.map((c, i) => `<li><label><input type="checkbox" data-mi="${i}" ${c.chosen ? 'checked' : ''}><span>${esc(c.label)}</span></label></li>`).join('');
    $('make-list').querySelectorAll('[data-mi]').forEach((inp) => inp.addEventListener('change', () => { state.makeClips[Number(inp.dataset.mi)].chosen = inp.checked; renderMakeDialog(); }));
    $('make-toggle').textContent = t(state.makeClips.every((c) => c.chosen) ? 'make_clear' : 'make_select');
    $('make-start').textContent = count === 1 ? t('make_start_one') : t('make_start', { count });
    $('make-start').disabled = !count;
  }

  async function load(target = state.target) {
    const turn = ++state.turn;
    try {
      const d = await window.pywebview.api.get_edit_data(target);
      if (turn !== state.turn || !state.visible) return;
      if (!d?.ok) throw new Error(window.romanError(d?.error || ''));
      state.data = d;
      state.target = d.target;
      state.subPreset = d.subtitle_preset === 'valorant' ? 'fps' : (d.subtitle_preset || 'none');
      state.subWords = d.subtitle_custom_words || '';
      state.subIsolate = d.isolate_voice_subs === 'on';
      if (!d.timeline) { player.load(null, null); renderToolbar(); return; }
      showTimeline(d.timeline);
      window.romanApp.refreshBusy();
    } catch (e) {
      toast(t('load_error', { error: e.message || e }), 'error');
    }
  }

  async function show(language) {
    const first = !state.bound;
    state.visible = true;
    if (first) { bind(); state.bound = true; }
    if (language !== state.language) {
      state.language = language;
      $('page-edit').querySelectorAll('[data-text]').forEach((el) => { el.textContent = t(el.dataset.text); });
      playState();
      muteState();
    }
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

  function choose(target) {
    const clean = String(target || '').replace(/^cut\//, '').replace(/\.mp4$/i, '');
    state.target = clean || null;
    state.selected = null;
  }

  window.romanEdit = { show, leave, choose, voiceMade };
})();
