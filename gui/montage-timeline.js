(() => {
  const D = window.romanDraw;
  const CE = window.romanClipEditor;
  const ZOOM_SECONDS = 3;
  const SPOT_SIZE = 0.12;

  const i18n = {
    en: {
      'split': 'Split',
      'cut_part': 'Cut part',
      'restore_part': 'Restore',
      'show_cuts': 'Show cut parts',
      'show_cuts_count': 'Show cut parts ({count})',
      'undo': 'Undo',
      'redo': 'Redo',
      'reset_clip': 'Reset clip',
      'track_clips': 'Clips',
      'track_zoom': 'Zoom',
      'track_music': 'Music',
      'track_voice': 'Voice',
      'track_images': 'Images',
      'track_text': 'Text',
      'fit': 'Fit',
      'zoom_in_tl': 'Zoom in timeline',
      'zoom_out_tl': 'Zoom out timeline',
      'zoom_face': 'Zoom on face',
      'zoom_spot': 'Zoom on spot',
      'zoom_suggest': 'Suggest zooms',
      'zoom_clear': 'Clear zooms',
      'zoom_amount': 'Strength',
      'zoom_smooth': 'Smooth',
      'zoom_instant': 'Instant',
      'zoom_in_kind': 'Zoom in',
      'zoom_out_kind': 'Zoom out',
      'zoom_move': 'Change spot',
      'zoom_delete': 'Delete zoom',
      'zoom_soft': 'This strong, the picture looks soft.',
      'zoom_here': 'There is already a zoom here.',
      'zoom_no_room': 'There is no room for a zoom here. Go to another time first.',
      'zoom_no_speech': 'Roman found no speech in this clip, so there is nothing to suggest.',
      'zoom_suggested': '{count} zooms added. Check them: Roman hears that someone talks, not who.',
      'zoom_layout': 'Zoom is off for this clip because its face cam layout already shows the face big.',
      'split_edge': 'Move the playhead away from the edge of a clip, then split.',
      'cut_too_short': 'Keep at least 1 second of this clip.',
      'hint_default': 'Drag on the ruler or clips to scrub. Press S or Split to cut at the playhead.',
      'hint_seg': 'Selected {name} ({range}). Click Cut part or press Delete to remove it.',
      'hint_cut': 'Removed part ({range}). Click Restore to bring it back.',
      'hint_seam': 'Cut removed {length}. Click Restore to bring it back, or turn on Show cut parts.',
      'hint_zoom': 'Drag the zoom to move it, or drag its ends to change its length.',
      'empty': 'Add a clip on the right to start editing.',
      'cut_seam_title': 'Cut here — click to restore',
    },
    id: {
      'split': 'Pisah',
      'cut_part': 'Potong bagian',
      'restore_part': 'Kembalikan',
      'show_cuts': 'Tampilkan potongan',
      'show_cuts_count': 'Tampilkan potongan ({count})',
      'undo': 'Urungkan',
      'redo': 'Ulangi',
      'reset_clip': 'Reset clip',
      'track_clips': 'Clip',
      'track_zoom': 'Zoom',
      'track_music': 'Musik',
      'track_voice': 'Suara',
      'track_images': 'Gambar',
      'track_text': 'Teks',
      'fit': 'Pas',
      'zoom_in_tl': 'Perbesar timeline',
      'zoom_out_tl': 'Perkecil timeline',
      'zoom_face': 'Zoom ke wajah',
      'zoom_spot': 'Zoom ke titik lain',
      'zoom_suggest': 'Sarankan zoom',
      'zoom_clear': 'Hapus semua zoom',
      'zoom_amount': 'Kekuatan',
      'zoom_smooth': 'Halus',
      'zoom_instant': 'Langsung',
      'zoom_in_kind': 'Zoom masuk',
      'zoom_out_kind': 'Zoom keluar',
      'zoom_move': 'Ubah titik',
      'zoom_delete': 'Hapus zoom',
      'zoom_soft': 'Sekuat ini, gambarnya terlihat kurang tajam.',
      'zoom_here': 'Sudah ada zoom di sini.',
      'zoom_no_room': 'Tidak ada tempat untuk zoom di sini. Pindah ke waktu lain dulu.',
      'zoom_no_speech': 'Roman tidak menemukan suara orang di clip ini, jadi tidak ada yang disarankan.',
      'zoom_suggested': '{count} zoom ditambahkan. Periksa dulu: Roman mendengar ada yang bicara, bukan siapa.',
      'zoom_layout': 'Zoom mati untuk clip ini karena tata letak face cam sudah menampilkan wajahnya besar.',
      'split_edge': 'Geser garis waktu menjauh dari ujung clip, lalu pisah.',
      'cut_too_short': 'Sisakan minimal 1 detik dari clip ini.',
      'hint_default': 'Geser penggaris atau clip untuk memutar. Tekan S atau Pisah untuk memotong di posisi sekarang.',
      'hint_seg': 'Dipilih {name} ({range}). Klik Potong bagian atau tekan Delete untuk menghapusnya.',
      'hint_cut': 'Bagian yang dihapus ({range}). Klik Kembalikan untuk memulihkannya.',
      'hint_seam': 'Bagian sepanjang {length} dihapus. Klik Kembalikan, atau nyalakan Tampilkan potongan.',
      'hint_zoom': 'Geser zoom untuk memindahkannya, atau geser ujungnya untuk mengubah panjangnya.',
      'empty': 'Tambahkan clip di sebelah kanan untuk mulai mengedit.',
      'cut_seam_title': 'Ada potongan — klik untuk mengembalikan',
    },
  };

  const t = (key, vars = {}) => {
    let s = (i18n[window.romanApp?.language()] || i18n.en)[key] || i18n.en[key] || key;
    for (const [k, v] of Object.entries(vars)) s = s.replaceAll(`{${k}}`, String(v));
    return s;
  };
  const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  const icon = (name, size = 16) => `<span class="material-symbols-outlined text-[${size}px]" aria-hidden="true">${name}</span>`;

  function create(root, { getItems, getPlayer, getSelectedKey, onSelectClip, onMoveClip, editClipByKey, getMeta, isVisible, toast, getSound, onSoundChange, onSoundDelete, onSoundSplit, onDropAudio, getImages, onImageChange, onImageDelete, onImageSplit, onSelectImage, getHook, onHookChange, onHookDelete, onSelectHook, onRestoreAll }) {
    let selectedSeg = null;
    let selectedSeam = null;
    let selectedZoom = null;
    let selectedAudio = null;
    let selectedImage = null;
    let selectedHook = false;
    let audioTabOn = false;
    let imageTabOn = false;
    let textTabOn = false;
    let showCuts = false;
    let zoomScale = 1;
    let splitsByKey = new Map();
    let undoStack = [];
    let redoStack = [];
    let drag = null;
    let lastLayout = { length: 0, segs: [], seams: [], zooms: [], clipRanges: [] };
    let currentTime = 0;

    root.classList.add('mt-editor');
    root.innerHTML = `
      <div class="mt-toolbar">
        <div class="mt-tool-group">
          <button type="button" class="btn-ghost" data-mt="split">${icon('content_cut')}<span data-text="split"></span><kbd class="kbd-hint">S</kbd></button>
          <button type="button" class="btn-ghost" data-mt="cut" hidden>${icon('delete')}<span data-text="cut_part"></span></button>
          <button type="button" class="btn-ghost" data-mt="restore" hidden>${icon('restore')}<span data-text="restore_part"></span></button>
          <button type="button" class="btn-ghost" data-mt="toggle-cuts" aria-pressed="false">${icon('visibility')}<span id="mt-show-cuts"></span></button>
          <button type="button" class="btn-ghost" data-mt="undo">${icon('undo')}<span data-text="undo"></span></button>
          <button type="button" class="btn-ghost" data-mt="redo">${icon('redo')}<span data-text="redo"></span></button>
          <button type="button" class="btn-ghost" data-mt="reset-clip" hidden>${icon('restart_alt')}<span data-text="reset_clip"></span></button>
        </div>
        <div class="mt-tool-group">
          <button type="button" class="icon-btn" data-mt="tl-out" title="">${icon('remove')}</button>
          <button type="button" class="btn-ghost mt-fit" data-mt="tl-fit" data-text="fit"></button>
          <button type="button" class="icon-btn" data-mt="tl-in" title="">${icon('add')}</button>
        </div>
      </div>
      <div class="mt-body">
        <div class="mt-labels">
          <div class="mt-ruler-label"></div>
          <div class="mt-track-label" data-text="track_clips"></div>
          <div class="mt-track-label" data-text="track_zoom"></div>
          <div class="mt-track-label mt-audio-row" data-text="track_music" hidden></div>
          <div class="mt-track-label mt-audio-row" data-text="track_voice" hidden></div>
          <div class="mt-track-label mt-image-row" data-text="track_images" hidden></div>
          <div class="mt-track-label mt-text-row" data-text="track_text" hidden></div>
        </div>
        <div class="mt-viewport">
          <div class="mt-canvas">
            <div class="mt-ruler" data-mt-scrub></div>
            <div class="mt-track mt-clips-track" data-mt-scrub></div>
            <div class="mt-track mt-zoom-track" data-mt-scrub></div>
            <div class="mt-track mt-music-track mt-audio-row" data-mt-scrub hidden></div>
            <div class="mt-track mt-voice-track mt-audio-row" data-mt-scrub hidden></div>
            <div class="mt-track mt-images-track mt-image-row" data-mt-scrub hidden></div>
            <div class="mt-track mt-text-track mt-text-row" data-mt-scrub hidden></div>
            <div class="mt-playhead" aria-hidden="true"></div>
          </div>
        </div>
      </div>
      <div class="mt-zoom-bar">
        <button type="button" class="btn-ghost" data-mt="z-face">${icon('center_focus_strong')}<span data-text="zoom_face"></span></button>
        <button type="button" class="btn-ghost" data-mt="z-spot">${icon('zoom_in')}<span data-text="zoom_spot"></span></button>
        <button type="button" class="btn-ghost" data-mt="z-suggest">${icon('auto_awesome')}<span data-text="zoom_suggest"></span></button>
        <button type="button" class="btn-ghost" data-mt="z-clear" hidden><span data-text="zoom_clear"></span></button>
      </div>
      <div class="zoom-chosen mt-zoom-chosen" hidden>
        <label class="zoom-amount"><span class="field-label mb-0" data-text="zoom_amount"></span><input type="range" class="slider" step="0.05"><span class="mono text-body-sm" data-value></span></label>
        <div class="preset-row outline-row" role="group"><button type="button" class="preset-btn" data-zkind="in"></button><button type="button" class="preset-btn" data-zkind="out"></button></div>
        <div class="preset-row outline-row" role="group"><button type="button" class="preset-btn" data-smooth="1"></button><button type="button" class="preset-btn" data-smooth=""></button></div>
        <button type="button" class="btn-ghost" data-mt="z-move"></button>
        <button type="button" class="btn-ghost" data-mt="z-delete"></button>
      </div>
      <p class="small-note mt-hint" role="status"></p>`;

    const find = (sel) => root.querySelector(sel);
    const viewport = find('.mt-viewport');
    const canvas = find('.mt-canvas');
    const ruler = find('.mt-ruler');
    const clipsTrack = find('.mt-clips-track');
    const zoomTrack = find('.mt-zoom-track');
    const musicTrack = find('.mt-music-track');
    const voiceTrack = find('.mt-voice-track');
    const imagesTrack = find('.mt-images-track');
    const textTrack = find('.mt-text-track');
    const playhead = find('.mt-playhead');

    function activeItems() {
      return (getItems() || []).filter((item) => !item.missing);
    }

    function countAllCuts(items) {
      let total = 0;
      for (const item of items) {
        total += (item.cuts || []).length;
        if (item.start > 0.05) total += 1;
        if (item.end < item.duration - 0.05) total += 1;
      }
      return total;
    }

    function clipSplits(item) {
      return splitsByKey.get(item.key) || [];
    }

    function clipSegments(item, includeTrimmed) {
      const lo = includeTrimmed ? 0 : item.start;
      const hi = includeTrimmed ? item.duration : item.end;
      const cuts = CE.mergeCuts(item.cuts || []);
      const pts = new Set([lo, hi]);
      if (includeTrimmed) {
        pts.add(D.clamp(item.start, 0, item.duration));
        pts.add(D.clamp(item.end, 0, item.duration));
      }
      for (const c of cuts) {
        if (c.end > lo && c.start < hi) {
          pts.add(D.clamp(c.start, lo, hi));
          pts.add(D.clamp(c.end, lo, hi));
        }
      }
      for (const s of clipSplits(item)) {
        if (s > lo + 0.05 && s < hi - 0.05) pts.add(s);
      }
      const marks = [...pts].sort((a, b) => a - b);
      const list = [];
      for (let i = 0; i < marks.length - 1; i++) {
        const start = marks[i];
        const end = marks[i + 1];
        if (end - start < 0.04) continue;
        const mid = (start + end) / 2;
        const trimmed = includeTrimmed && (mid < item.start - 0.001 || mid > item.end + 0.001);
        const cutMatch = cuts.find((c) => mid >= c.start && mid <= c.end) || null;
        list.push({ start, end, removed: trimmed || !!cutMatch, trimmed, cutMatch });
      }
      return list;
    }

    function buildLayout(items) {
      const segs = [];
      const seams = [];
      const zooms = [];
      const clipRanges = [];
      let cursor = 0;
      const player = getPlayer();

      items.forEach((item, clipIndex) => {
        const colorIdx = clipIndex % 4;
        const segList = clipSegments(item, showCuts);
        const rawSegs = showCuts ? segList : segList.filter((s) => !s.removed);
        const clipStartX = cursor;
        const keptForItem = player.keptOf(item);
        const cuts = CE.mergeCuts(item.cuts || []);

        const pushed = [];
        rawSegs.forEach((seg, localIdx) => {
          const len = seg.end - seg.start;
          const xStart = cursor;
          const xEnd = cursor + len;
          const entry = {
            id: `${item.key}:${localIdx}:${seg.start.toFixed(2)}`,
            clipKey: item.key,
            clipIndex,
            name: item.name,
            colorIdx,
            srcStart: seg.start,
            srcEnd: seg.end,
            xStart,
            xEnd,
            removed: seg.removed,
            trimmed: seg.trimmed,
            isFirstInClip: localIdx === 0,
            isLastInClip: localIdx === rawSegs.length - 1,
            canTrimStart: false,
            canTrimEnd: false,
          };
          pushed.push(entry);
          segs.push(entry);
          cursor = xEnd;
        });

        const activeSegs = pushed.filter((s) => !s.removed);
        if (activeSegs.length) {
          activeSegs[0].canTrimStart = true;
          activeSegs[activeSegs.length - 1].canTrimEnd = true;
        }

        if (!showCuts) {
          for (const c of cuts) {
            if (c.end <= item.start + 0.01 || c.start >= item.end - 0.01) continue;
            const cStart = Math.max(c.start, item.start);
            const cEnd = Math.min(c.end, item.end);
            const localX = player.localAt(item, cStart);
            seams.push({
              id: `seam:${item.key}:${c.start.toFixed(2)}`,
              clipKey: item.key,
              xTime: clipStartX + localX,
              cutStart: c.start,
              cutEnd: c.end,
              length: cEnd - cStart,
            });
          }
        }

        const itemZooms = item.zooms || [];
        itemZooms.forEach((zoom, zIdx) => {
          const mapSeg = (s, e) => {
            for (const seg of pushed) {
              if (seg.removed && !showCuts) continue;
              const os = Math.max(s, seg.srcStart);
              const oe = Math.min(e, seg.srcEnd);
              if (oe - os < 0.05) continue;
              zooms.push({
                id: `z:${item.key}:${zIdx}:${seg.srcStart.toFixed(2)}`,
                clipKey: item.key,
                clipIndex,
                index: zIdx,
                amount: zoom.amount,
                xStart: seg.xStart + (os - seg.srcStart),
                xEnd: seg.xStart + (oe - seg.srcStart),
                srcStart: zoom.start,
                srcEnd: zoom.end,
              });
            }
          };
          if (showCuts) {
            zooms.push({
              id: `z:${item.key}:${zIdx}`,
              clipKey: item.key,
              clipIndex,
              index: zIdx,
              amount: zoom.amount,
              xStart: clipStartX + zoom.start,
              xEnd: clipStartX + zoom.end,
              srcStart: zoom.start,
              srcEnd: zoom.end,
            });
          } else {
            mapSeg(zoom.start, zoom.end);
          }
        });

        clipRanges.push({
          clipKey: item.key,
          clipIndex,
          xStart: clipStartX,
          xEnd: cursor,
          keptCount: keptForItem.length,
        });
      });

      return { length: Math.max(0.1, cursor), segs, seams, zooms, clipRanges };
    }

    function srcToTimeline(clipKey, srcTime) {
      const range = lastLayout.clipRanges.find((r) => r.clipKey === clipKey);
      if (!range) return 0;
      if (showCuts) return D.clamp(range.xStart + srcTime, range.xStart, range.xEnd);
      const item = activeItems().find((it) => it.key === clipKey);
      if (!item) return range.xStart;
      return range.xStart + getPlayer().localAt(item, srcTime);
    }

    function timelineToTarget(xTime) {
      const clamped = D.clamp(xTime, 0, lastLayout.length);
      for (const seg of lastLayout.segs) {
        if (clamped >= seg.xStart - 0.001 && clamped <= seg.xEnd + 0.001) {
          const srcTime = D.clamp(seg.srcStart + (clamped - seg.xStart), seg.srcStart, seg.srcEnd);
          return { clipKey: seg.clipKey, clipIndex: seg.clipIndex, srcTime, removed: seg.removed, seg };
        }
      }
      const last = lastLayout.segs[lastLayout.segs.length - 1];
      if (!last) return null;
      return { clipKey: last.clipKey, clipIndex: last.clipIndex, srcTime: last.srcEnd, removed: last.removed, seg: last };
    }

    function seekTimeline(xTime) {
      const target = timelineToTarget(xTime);
      if (!target) return;
      const player = getPlayer();
      const item = player.items[target.clipIndex];
      if (!item) return;
      if (!showCuts) {
        player.seek(D.clamp(xTime, 0, player.length));
      } else {
        const clamped = D.clamp(target.srcTime, item.start, Math.max(item.start, item.end - 0.02));
        player.seek(player.offsets[target.clipIndex] + player.localAt(item, clamped));
      }
      currentTime = target.srcTime;
      updatePlayhead();
    }

    function xFromEvent(e) {
      const rect = canvas.getBoundingClientRect();
      return D.clamp((e.clientX - rect.left) / Math.max(1, rect.width), 0, 1) * lastLayout.length;
    }

    function snapshot() {
      const clips = {};
      for (const item of activeItems()) {
        clips[item.key] = {
          trim: { start: item.start, end: item.end },
          cuts: (item.cuts || []).map((c) => ({ start: c.start, end: c.end })),
          length: item.duration,
        };
      }
      const splits = {};
      for (const [key, list] of splitsByKey.entries()) {
        if (list.length) splits[key] = [...list];
      }
      const sound = getSound ? JSON.parse(JSON.stringify(getSound())) : null;
      const images = getImages ? JSON.parse(JSON.stringify(getImages())) : null;
      return { clips, splits, sound, images };
    }

    function pushUndo(snap = snapshot()) {
      undoStack.push(snap);
      if (undoStack.length > 60) undoStack.shift();
      redoStack = [];
    }

    function applySnap(snap) {
      splitsByKey = new Map(Object.entries(snap.splits || {}).map(([k, v]) => [k, [...v]]));
      selectedSeg = null;
      selectedSeam = null;
      selectedAudio = null;
      selectedImage = null;
      const keys = Object.keys(snap.clips || {});
      keys.forEach((key, idx) => {
        const data = snap.clips[key];
        editClipByKey(key, { trim: { ...data.trim }, cuts: data.cuts.map((c) => ({ ...c })) }, idx === keys.length - 1, true);
      });
      onRestoreAll?.({ sound: snap.sound, images: snap.images });
      render();
    }

    function keptSeconds(item, start, end, cuts) {
      return CE.keptRanges(start, end, cuts).reduce((sum, [s, e]) => sum + (e - s), 0);
    }

    function currentPlayheadTarget() {
      const player = getPlayer();
      const item = player.item;
      if (!item) return null;
      const src = D.clamp(player.sourceAt(item, player.time - player.offsets[player.index]), 0, item.duration);
      return { clipKey: item.key, clipIndex: player.index, srcTime: src, item };
    }

    function splitAtPlayhead() {
      const target = currentPlayheadTarget();
      if (!target) return;
      const { item, srcTime } = target;
      const at = Number(srcTime.toFixed(2));
      const segs = clipSegments(item, false);
      const inside = segs.find((s) => at > s.start + 0.25 && at < s.end - 0.25);
      if (!inside) { toast(t('split_edge'), 'info'); return; }
      pushUndo();
      const existing = splitsByKey.get(item.key) || [];
      splitsByKey.set(item.key, [...new Set([...existing, at])].sort((a, b) => a - b));
      selectedSeg = null;
      selectedSeam = null;
      selectedZoom = null;
      render();
    }

    function cutSelected() {
      if (!selectedSeg) return;
      const item = activeItems().find((it) => it.key === selectedSeg.clipKey);
      if (!item) return;
      const next = CE.mergeCuts([...(item.cuts || []), { start: selectedSeg.srcStart, end: selectedSeg.srcEnd }]);
      const least = Math.min(getMeta().trim_least || 1, item.duration);
      if (keptSeconds(item, item.start, item.end, next) < least) {
        toast(t('cut_too_short'), 'warn');
        return;
      }
      pushUndo();
      const oldClip = item.key;
      selectedSeg = null;
      selectedSeam = null;
      editClipByKey(oldClip, { cuts: next }, true);
      render();
    }

    function restoreSelected() {
      const target = selectedSeam || (selectedSeg?.removed ? { clipKey: selectedSeg.clipKey, cutStart: selectedSeg.srcStart, cutEnd: selectedSeg.srcEnd, trimmed: selectedSeg.trimmed } : null);
      if (!target) return;
      const item = activeItems().find((it) => it.key === target.clipKey);
      if (!item) return;
      pushUndo();
      if (target.trimmed) {
        const nextTrim = { start: target.cutStart < item.start ? target.cutStart : item.start, end: target.cutEnd > item.end ? target.cutEnd : item.end };
        selectedSeg = null;
        selectedSeam = null;
        editClipByKey(item.key, { trim: nextTrim }, true);
      } else {
        const nextCuts = CE.mergeCuts((item.cuts || []).filter((c) => !(c.start < target.cutEnd - 0.02 && c.end > target.cutStart + 0.02)));
        selectedSeg = null;
        selectedSeam = null;
        editClipByKey(item.key, { cuts: nextCuts }, true);
      }
      render();
    }

    function resetSelectedClip() {
      const key = selectedSeg?.clipKey || selectedSeam?.clipKey || getSelectedKey();
      const item = activeItems().find((it) => it.key === key);
      if (!item) return;
      pushUndo();
      splitsByKey.delete(item.key);
      selectedSeg = null;
      selectedSeam = null;
      editClipByKey(item.key, { trim: { start: 0, end: item.duration }, cuts: [] }, true);
      render();
    }

    function activeClipItem() {
      const key = selectedZoom?.clipKey || selectedSeg?.clipKey || selectedSeam?.clipKey || getPlayer().item?.key || getSelectedKey();
      return activeItems().find((it) => it.key === key) || null;
    }

    function faceOnFor(item) {
      return false;
    }

    async function spotFor(item, kind, box = null) {
      const video = getPlayer().video;
      if (!video?.videoWidth) return null;
      const chosen = await CE.chooseSpot(video, kind, box);
      if (!chosen) return null;
      if (kind === 'face') {
        const r = await window.pywebview.api.remember_face(item.clip, chosen);
        if (r?.ok) {
          activeItems().filter((other) => other.streamer && other.streamer === item.streamer).forEach((other) => {
            if (!other.face.box) other.face = { ...r.face, on: false };
          });
          item.face = { ...item.face, box: r.face.box };
        }
      }
      return { x: chosen[0] + chosen[2] / 2, y: chosen[1] + chosen[3] / 2 };
    }

    async function faceSpot(item) {
      const box = item.face?.box;
      return box ? { x: box[0] + box[2] / 2, y: box[1] + box[3] / 2 } : spotFor(item, 'face');
    }

    function addZoom(item, spot) {
      const meta = getMeta();
      const player = getPlayer();
      const idx = player.items.findIndex((it) => it.key === item.key);
      if (idx < 0) return;
      const at = player.index === idx ? player.sourceAt(item, player.time - player.offsets[idx]) : item.start;
      const here = item.zooms.findIndex((z) => at >= z.start && at < z.end);
      if (here >= 0) { selectedZoom = { clipKey: item.key, index: here }; render(); toast(t('zoom_here'), 'info'); return; }
      const end = Math.min(at + ZOOM_SECONDS, item.end, ...item.zooms.filter((z) => z.start > at).map((z) => z.start));
      if (end - at < meta.zoom_limits.seconds || item.zooms.length >= meta.zoom_limits.count) { toast(t('zoom_no_room'), 'warn'); return; }
      const zoom = { ...spot, start: Number(at.toFixed(2)), end: Number(end.toFixed(2)), amount: meta.zoom_limits.standard, smooth: true };
      const zooms = [...item.zooms, zoom].sort((a, b) => a.start - b.start);
      selectedZoom = { clipKey: item.key, index: zooms.indexOf(zoom) };
      selectedSeg = null;
      selectedSeam = null;
      editClipByKey(item.key, { zooms }, true);
      render();
    }

    function setZoom(clipKey, index, patch, done = true) {
      const item = activeItems().find((it) => it.key === clipKey);
      if (!item || !item.zooms[index]) return;
      const zooms = item.zooms.map((z, i) => (i === index ? { ...z, ...patch } : z));
      editClipByKey(clipKey, { zooms }, done);
      if (!drag) render(); else renderZoomChosen();
    }

    function removeZoom(clipKey, index) {
      const item = activeItems().find((it) => it.key === clipKey);
      if (!item) return;
      selectedZoom = null;
      editClipByKey(clipKey, { zooms: item.zooms.filter((_, i) => i !== index) }, true);
      render();
    }

    function renderRuler() {
      const total = lastLayout.length;
      const widthPx = Math.max(400, canvas.clientWidth || viewport.clientWidth || 700);
      const roughStep = (total * 80) / widthPx;
      const choices = [1, 2, 5, 10, 15, 30, 60, 120, 300];
      const step = choices.find((c) => c >= roughStep) || 600;
      let html = '';
      for (let sec = 0; sec <= total; sec += step) {
        const left = (sec / total) * 100;
        html += `<span class="mt-tick" style="left:${left}%"><span>${D.clock(sec)}</span></span>`;
      }
      ruler.innerHTML = html;
    }

    function renderTracks() {
      const total = lastLayout.length;
      const pct = (val) => `${(100 * val) / total}%`;
      const widthPct = (s, e) => `${(100 * Math.max(0, e - s)) / total}%`;

      let clipsHtml = '';
      lastLayout.segs.forEach((seg) => {
        const isSel = selectedSeg && selectedSeg.id === seg.id;
        const firstLabel = seg.isFirstInClip ? `${seg.clipIndex + 1} · ${seg.name}` : D.clock(seg.srcEnd - seg.srcStart, true);
        const cls = `mt-seg mt-clip-${seg.colorIdx}${seg.removed ? ' removed' : ''}${isSel ? ' selected' : ''}`;
        const startHandle = seg.canTrimStart ? '<i class="mt-edge" data-edge="start"></i>' : '';
        const endHandle = seg.canTrimEnd ? '<i class="mt-edge" data-edge="end"></i>' : '';
        clipsHtml += `<div class="${cls}" data-seg="${esc(seg.id)}" style="left:${pct(seg.xStart)};width:${widthPct(seg.xStart, seg.xEnd)}" title="${esc(seg.name)}">${startHandle}<span>${esc(seg.removed ? '✕' : firstLabel)}</span>${endHandle}</div>`;
      });
      lastLayout.seams.forEach((seam) => {
        const isSel = selectedSeam && selectedSeam.id === seam.id;
        clipsHtml += `<button type="button" class="mt-seam${isSel ? ' selected' : ''}" data-seam="${esc(seam.id)}" style="left:${pct(seam.xTime)}" title="${esc(t('cut_seam_title'))}" aria-label="${esc(t('cut_seam_title'))}"></button>`;
      });
      clipsTrack.innerHTML = clipsHtml;

      let zoomHtml = '';
      lastLayout.zooms.forEach((z) => {
        const isSel = selectedZoom && selectedZoom.clipKey === z.clipKey && selectedZoom.index === z.index;
        zoomHtml += `<div class="mt-zoom-block${isSel ? ' selected' : ''}" data-zkey="${esc(z.clipKey)}" data-zidx="${z.index}" style="left:${pct(z.xStart)};width:${widthPct(z.xStart, z.xEnd)}"><i class="mt-edge" data-edge="start"></i><span>${z.amount.toFixed(1)}x</span><i class="mt-edge" data-edge="end"></i></div>`;
      });
      zoomTrack.innerHTML = zoomHtml;

      const snd = getSound?.();
      const showAudio = !!(audioTabOn || snd?.music?.length || snd?.voices?.length);
      root.querySelectorAll('.mt-audio-row').forEach((el) => { el.hidden = !showAudio; });
      if (showAudio && snd) {
        const musicEnd = (m) => (m.duration > 0 ? Math.min(total, m.at + m.duration) : m.loop ? total : Math.min(total, m.at + m.seconds - (m.start || 0)));
        musicTrack.innerHTML = (snd.music || []).map((m, i) => {
          const isSel = selectedAudio && selectedAudio.skind === 'music' && selectedAudio.sidx === i;
          return `<div class="mt-audio-block mt-music-block${isSel ? ' selected' : ''}" data-skind="music" data-sidx="${i}" style="left:${pct(m.at)};width:${widthPct(m.at, Math.max(m.at + 0.1, musicEnd(m)))}"><i class="mt-edge" data-edge="start"></i><span>${esc(m.name)}</span><i class="mt-edge" data-edge="end"></i></div>`;
        }).join('');
        voiceTrack.innerHTML = (snd.voices || []).map((v, i) => {
          const isSel = selectedAudio && selectedAudio.skind === 'voices' && selectedAudio.sidx === i;
          const vEnd = v.duration > 0 ? Math.min(total, v.at + v.duration) : Math.min(total, v.at + Math.max(0.1, v.seconds - (v.start || 0)));
          return `<div class="mt-audio-block mt-voice-block${isSel ? ' selected' : ''}" data-skind="voices" data-sidx="${i}" style="left:${pct(v.at)};width:${widthPct(v.at, Math.max(v.at + 0.1, vEnd))}"><i class="mt-edge" data-edge="start"></i><span>${esc(v.name)}</span><i class="mt-edge" data-edge="end"></i></div>`;
        }).join('');
      }
      const imgs = getImages?.() || [];
      const showImgs = !!(imageTabOn || imgs.length);
      root.querySelectorAll('.mt-image-row').forEach((el) => { el.hidden = !showImgs; });
      if (showImgs) {
        imagesTrack.innerHTML = imgs.map((im, i) => `<div class="mt-audio-block mt-image-block${selectedImage === i ? ' selected' : ''}" data-img-idx="${i}" style="left:${pct(im.start)};width:${widthPct(im.start, Math.max(im.start + 0.1, im.end))}"><i class="mt-edge" data-edge="start"></i><span>${esc(im.name)}</span><i class="mt-edge" data-edge="end"></i></div>`).join('');
      }
      const hook = getHook?.();
      const showText = !!(textTabOn || hook?.text);
      root.querySelectorAll('.mt-text-row').forEach((el) => { el.hidden = !showText; });
      if (showText && textTrack) {
        if (hook?.text) {
          const hs = Number(hook.start || 0);
          const he = hook.seconds > 0 ? Math.min(total, hs + Number(hook.seconds)) : total;
          textTrack.innerHTML = `<div class="mt-audio-block mt-text-block${selectedHook ? ' selected' : ''}" data-hook-block="1" style="left:${pct(hs)};width:${widthPct(hs, Math.max(hs + 0.1, he))}"><i class="mt-edge" data-edge="start"></i><span>${esc(hook.text)}</span><i class="mt-edge" data-edge="end"></i></div>`;
        } else {
          textTrack.innerHTML = '';
        }
      }
    }

    function renderZoomChosen() {
      const box = find('.mt-zoom-chosen');
      const item = activeClipItem();
      const meta = getMeta();
      const zoomItem = selectedZoom && activeItems().find((it) => it.key === selectedZoom.clipKey);
      const zoom = zoomItem?.zooms?.[selectedZoom.index];
      const off = item ? faceOnFor(item) : false;
      box.hidden = !zoom || (zoomItem && faceOnFor(zoomItem));
      const amount = find('.zoom-amount input');
      let note = t('hint_default');
      if (selectedSeg) {
        const range = `${D.clock(selectedSeg.srcStart, true)} – ${D.clock(selectedSeg.srcEnd, true)}`;
        note = selectedSeg.removed ? t('hint_cut', { range }) : t('hint_seg', { name: selectedSeg.name, range });
      } else if (selectedSeam) {
        note = t('hint_seam', { length: D.clock(selectedSeam.length, true) });
      } else if (zoom && !box.hidden) {
        amount.min = meta.zoom_limits.least;
        amount.max = meta.zoom_limits.most;
        amount.value = zoom.amount;
        find('[data-value]').textContent = `${zoom.amount.toFixed(2)}x`;
        note = zoom.amount > meta.zoom_limits.soft ? t('zoom_soft') : t('hint_zoom');
        root.querySelectorAll('[data-zkind]').forEach((btn) => {
          const active = btn.dataset.zkind === (zoom.kind === 'out' ? 'out' : 'in');
          btn.classList.toggle('active', active);
          btn.setAttribute('aria-pressed', String(active));
        });
        root.querySelectorAll('[data-smooth]').forEach((btn) => {
          const active = !!btn.dataset.smooth === zoom.smooth;
          btn.classList.toggle('active', active);
          btn.setAttribute('aria-pressed', String(active));
        });
      } else if (off) {
        note = t('zoom_layout');
      }
      find('.mt-hint').textContent = note;
    }

    function updatePlayhead() {
      const player = getPlayer();
      const item = player.item;
      if (!item || !lastLayout.length) { playhead.style.left = '0%'; return; }
      const x = showCuts ? srcToTimeline(item.key, currentTime) : player.time;
      const pct = D.clamp(x / lastLayout.length, 0, 1) * 100;
      playhead.style.left = `${pct}%`;
    }

    function render() {
      const items = activeItems();
      root.hidden = !items.length;
      if (!items.length) return;
      root.querySelectorAll('[data-text]').forEach((el) => { el.textContent = t(el.dataset.text); });
      find('[data-mt="tl-in"]').title = t('zoom_in_tl');
      find('[data-mt="tl-out"]').title = t('zoom_out_tl');
      find('[data-mt="z-move"]').textContent = t('zoom_move');
      find('[data-mt="z-delete"]').textContent = t('zoom_delete');
      find('[data-smooth="1"]').textContent = t('zoom_smooth');
      find('[data-smooth=""]').textContent = t('zoom_instant');
      find('[data-zkind="in"]').textContent = t('zoom_in_kind');
      find('[data-zkind="out"]').textContent = t('zoom_out_kind');

      lastLayout = buildLayout(items);
      if (selectedSeg && !lastLayout.segs.some((s) => s.id === selectedSeg.id)) selectedSeg = null;
      if (selectedSeam && !lastLayout.seams.some((s) => s.id === selectedSeam.id)) selectedSeam = null;
      if (selectedZoom) {
        const zItem = items.find((it) => it.key === selectedZoom.clipKey);
        if (!zItem || !zItem.zooms[selectedZoom.index]) selectedZoom = null;
      }

      canvas.style.width = `${zoomScale * 100}%`;
      renderRuler();
      renderTracks();

      const cutCount = countAllCuts(items);
      const toggleBtn = find('[data-mt="toggle-cuts"]');
      toggleBtn.setAttribute('aria-pressed', String(showCuts));
      toggleBtn.classList.toggle('active', showCuts);
      find('#mt-show-cuts').textContent = cutCount ? t('show_cuts_count', { count: cutCount }) : t('show_cuts');

      const segCanCut = (selectedSeg && !selectedSeg.removed) || selectedAudio !== null || selectedImage !== null || selectedHook;
      const canRestore = !!selectedSeam || !!selectedSeg?.removed;
      find('[data-mt="cut"]').hidden = !segCanCut;
      find('[data-mt="restore"]').hidden = !canRestore;
      find('[data-mt="undo"]').disabled = !undoStack.length;
      find('[data-mt="redo"]').disabled = !redoStack.length;

      const curItem = activeClipItem();
      const curDirty = curItem && (curItem.start > 0.05 || curItem.end < curItem.duration - 0.05 || (curItem.cuts && curItem.cuts.length) || clipSplits(curItem).length);
      find('[data-mt="reset-clip"]').hidden = !curDirty;

      const zOff = curItem ? faceOnFor(curItem) : false;
      ['z-face', 'z-spot', 'z-suggest'].forEach((name) => { find(`[data-mt="${name}"]`).hidden = zOff; });
      find('[data-mt="z-clear"]').hidden = zOff || !curItem?.zooms?.length;

      renderZoomChosen();
      updatePlayhead();
    }

    const actions = {
      split: () => {
        if (selectedAudio?.skind === 'music' || selectedAudio?.skind === 'voices') {
          const kind = selectedAudio.skind;
          const item = getSound?.()?.[kind]?.[selectedAudio.sidx];
          const at = getPlayer().time;
          if (!item) return;
          const total = item.duration > 0 ? item.duration : item.loop ? lastLayout.length - item.at : Math.max(0, item.seconds - (item.start || 0));
          const end = item.at + total;
          if (at <= item.at + 0.25 || at >= end - 0.25) { toast(t('split_edge'), 'info'); return; }
          const firstDur = Number((at - item.at).toFixed(2));
          const secondDur = Number((end - at).toFixed(2));
          const firstPatch = kind === 'music' ? { duration: firstDur, loop: false } : { duration: firstDur };
          const second = { ...item, at: Number(at.toFixed(2)), start: Number(((item.start || 0) + firstDur).toFixed(2)), duration: secondDur, ...(kind === 'music' ? { loop: false } : {}) };
          pushUndo();
          onSoundSplit?.(kind, selectedAudio.sidx, firstPatch, second);
          render();
          return;
        }
        if (selectedImage !== null) {
          const im = (getImages?.() || [])[selectedImage];
          const at = getPlayer().time;
          if (!im) return;
          if (at <= im.start + 0.25 || at >= im.end - 0.25) { toast(t('split_edge'), 'info'); return; }
          pushUndo();
          onImageSplit?.(selectedImage, Number(at.toFixed(2)));
          render();
          return;
        }
        splitAtPlayhead();
      },
      cut: () => {
        if (selectedHook) { pushUndo(); onHookDelete?.(); selectedHook = false; onSelectHook?.(false); render(); return; }
        if (selectedAudio) { pushUndo(); onSoundDelete?.(selectedAudio.skind, selectedAudio.sidx); selectedAudio = null; render(); return; }
        if (selectedImage !== null) { pushUndo(); onImageDelete?.(selectedImage); selectedImage = null; onSelectImage?.(null); render(); return; }
        cutSelected();
      },
      restore: restoreSelected,
      'toggle-cuts': () => { showCuts = !showCuts; selectedSeam = null; selectedSeg = null; render(); },
      undo: () => { if (!undoStack.length) return; redoStack.push(snapshot()); applySnap(undoStack.pop()); },
      redo: () => { if (!redoStack.length) return; undoStack.push(snapshot()); applySnap(redoStack.pop()); },
      'reset-clip': resetSelectedClip,
      'tl-in': () => { zoomScale = Math.min(6, Number((zoomScale * 1.5).toFixed(2))); render(); },
      'tl-out': () => { zoomScale = Math.max(1, Number((zoomScale / 1.5).toFixed(2))); render(); },
      'tl-fit': () => { zoomScale = 1; viewport.scrollLeft = 0; render(); },
      'z-face': async () => { const item = activeClipItem(); if (!item) return; const spot = await faceSpot(item); if (spot) addZoom(item, spot); },
      'z-spot': async () => { const item = activeClipItem(); if (!item) return; const spot = await spotFor(item, 'other'); if (spot) addZoom(item, spot); },
      'z-suggest': async () => {
        const item = activeClipItem();
        if (!item) return;
        const spot = await faceSpot(item);
        if (!spot) return;
        const r = await window.pywebview.api.suggest_zooms(item.clip, spot.x, spot.y);
        if (!r?.ok) { toast(window.romanError(r?.error || ''), 'error'); return; }
        const fresh = r.zooms.filter((z) => z.start < item.end - 1 && z.end > item.start + 1 && !item.zooms.some((other) => other.start < z.end && other.end > z.start));
        if (!fresh.length) { toast(t('zoom_no_speech'), 'info'); return; }
        selectedZoom = null;
        editClipByKey(item.key, { zooms: [...item.zooms, ...fresh].sort((a, b) => a.start - b.start) }, true);
        render();
        toast(t('zoom_suggested', { count: fresh.length }), 'success');
      },
      'z-clear': () => { const item = activeClipItem(); if (!item) return; selectedZoom = null; editClipByKey(item.key, { zooms: [] }, true); render(); },
      'z-move': async () => {
        if (!selectedZoom) return;
        const item = activeItems().find((it) => it.key === selectedZoom.clipKey);
        const z = item?.zooms?.[selectedZoom.index];
        if (!item || !z) return;
        const spot = await spotFor(item, 'other', [D.clamp(z.x - SPOT_SIZE / 2, 0, 1 - SPOT_SIZE), D.clamp(z.y - SPOT_SIZE / 2, 0, 1 - SPOT_SIZE), SPOT_SIZE, SPOT_SIZE]);
        if (spot) setZoom(item.key, selectedZoom.index, spot, true);
      },
      'z-delete': () => { if (selectedZoom) removeZoom(selectedZoom.clipKey, selectedZoom.index); },
    };

    root.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-mt]');
      if (btn) actions[btn.dataset.mt]?.();
      const smooth = e.target.closest('[data-smooth]');
      if (smooth && selectedZoom) setZoom(selectedZoom.clipKey, selectedZoom.index, { smooth: !!smooth.dataset.smooth }, true);
      const zkind = e.target.closest('[data-zkind]');
      if (zkind && selectedZoom) setZoom(selectedZoom.clipKey, selectedZoom.index, { kind: zkind.dataset.zkind === 'out' ? 'out' : 'in' }, true);
    });

    const amountInput = find('.zoom-amount input');
    amountInput.addEventListener('input', () => {
      if (selectedZoom) setZoom(selectedZoom.clipKey, selectedZoom.index, { amount: Number(amountInput.value) }, false);
    });
    amountInput.addEventListener('change', () => {
      if (selectedZoom) setZoom(selectedZoom.clipKey, selectedZoom.index, { amount: Number(amountInput.value) }, true);
    });

    canvas.addEventListener('pointerdown', (e) => {
      if (e.button !== 0) return;
      const seamBtn = e.target.closest('[data-seam]');
      if (seamBtn) {
        const seam = lastLayout.seams.find((s) => s.id === seamBtn.dataset.seam);
        if (seam) {
          selectedSeam = seam;
          selectedSeg = null;
          selectedZoom = null;
          onSelectClip(seam.clipKey, false);
          render();
        }
        return;
      }

      const hookNode = e.target.closest('[data-hook-block]');
      if (hookNode) {
        const hook = getHook?.();
        if (hook?.text) {
          selectedHook = true;
          selectedImage = null;
          selectedAudio = null;
          selectedSeg = null;
          selectedSeam = null;
          selectedZoom = null;
          onSelectHook?.(true);
          onSelectImage?.(null);
          const hs = Number(hook.start || 0);
          const hd = hook.seconds > 0 ? Number(hook.seconds) : Math.max(0.5, lastLayout.length - hs);
          drag = { kind: 'hook', edge: e.target.dataset.edge || 'all', fromX: xFromEvent(e), origStart: hs, origDur: hd, origSeconds: Number(hook.seconds || 0), moved: false };
          canvas.setPointerCapture(e.pointerId);
          render();
        }
        return;
      }

      const imgNode = e.target.closest('[data-img-idx]');
      if (imgNode) {
        const idx = Number(imgNode.dataset.imgIdx);
        const im = (getImages?.() || [])[idx];
        if (im) {
          selectedImage = idx;
          selectedAudio = null;
          selectedSeg = null;
          selectedSeam = null;
          selectedZoom = null;
          onSelectImage?.(idx);
          drag = { kind: 'image', idx, edge: e.target.dataset.edge || 'all', fromX: xFromEvent(e), origStart: im.start, origEnd: im.end, snap: snapshot(), moved: false };
          canvas.setPointerCapture(e.pointerId);
          render();
        }
        return;
      }

      const aNode = e.target.closest('.mt-audio-block');
      if (aNode) {
        const skind = aNode.dataset.skind;
        const sidx = Number(aNode.dataset.sidx);
        const snd = getSound?.();
        const item = snd?.[skind]?.[sidx];
        if (item) {
          selectedAudio = { skind, sidx };
          selectedImage = null;
          selectedSeg = null;
          selectedSeam = null;
          selectedZoom = null;
          onSelectImage?.(null);
          const origDur = item.duration > 0 ? item.duration : item.loop ? lastLayout.length - item.at : Math.max(0.2, item.seconds - (item.start || 0));
          drag = { kind: 'audio', skind, sidx, edge: e.target.dataset.edge || 'all', fromX: xFromEvent(e), origAt: item.at || 0, origStart: item.start || 0, origDur, origSeconds: item.seconds || 0, origLoop: !!item.loop, snap: snapshot(), moved: false };
          canvas.setPointerCapture(e.pointerId);
          render();
        }
        return;
      }

      const zNode = e.target.closest('.mt-zoom-block');
      if (zNode) {
        const clipKey = zNode.dataset.zkey;
        const zIdx = Number(zNode.dataset.zidx);
        const item = activeItems().find((it) => it.key === clipKey);
        const zoom = item?.zooms?.[zIdx];
        if (!item || !zoom) return;
        selectedZoom = { clipKey, index: zIdx };
        selectedSeg = null;
        selectedSeam = null;
        onSelectClip(clipKey, false);
        drag = { kind: 'zoom', clipKey, zIdx, edge: e.target.dataset.edge || 'all', fromX: xFromEvent(e), start: zoom.start, end: zoom.end, moved: false };
        canvas.setPointerCapture(e.pointerId);
        renderTracks();
        renderZoomChosen();
        return;
      }

      const segNode = e.target.closest('.mt-seg');
      if (segNode && e.target.dataset.edge) {
        const seg = lastLayout.segs.find((s) => s.id === segNode.dataset.seg);
        const item = seg && activeItems().find((it) => it.key === seg.clipKey);
        if (!seg || !item) return;
        drag = { kind: 'trim', clipKey: seg.clipKey, edge: e.target.dataset.edge, fromX: xFromEvent(e), origStart: item.start, origEnd: item.end, snap: snapshot(), moved: false };
        canvas.setPointerCapture(e.pointerId);
        return;
      }

      const x = xFromEvent(e);
      if (segNode) {
        const seg = lastLayout.segs.find((s) => s.id === segNode.dataset.seg);
        if (seg) {
          selectedSeg = seg;
          selectedSeam = null;
          selectedZoom = null;
          selectedAudio = null;
          selectedImage = null;
          onSelectClip(seg.clipKey, false);
          if (onMoveClip && activeItems().length > 1) {
            drag = { kind: 'reorder-clip', clipKey: seg.clipKey, clipIndex: seg.clipIndex, fromX: x, moved: false, targetIndex: seg.clipIndex };
            canvas.setPointerCapture(e.pointerId);
            renderTracks();
            renderZoomChosen();
            return;
          }
        }
      } else {
        selectedSeg = null;
        selectedSeam = null;
        selectedZoom = null;
      }
      getPlayer().pause();
      seekTimeline(x);
      drag = { kind: 'scrub' };
      canvas.setPointerCapture(e.pointerId);
      renderTracks();
      renderZoomChosen();
      const segCanCut = (selectedSeg && !selectedSeg.removed) || selectedAudio !== null || selectedImage !== null || selectedHook;
      const canRestore = !!selectedSeam || !!selectedSeg?.removed;
      find('[data-mt="cut"]').hidden = !segCanCut;
      find('[data-mt="restore"]').hidden = !canRestore;
    });

    canvas.addEventListener('pointermove', (e) => {
      if (!drag) return;
      const x = xFromEvent(e);
      if (drag.kind === 'scrub') {
        seekTimeline(x);
        return;
      }
      const delta = x - drag.fromX;
      if (!drag.moved && Math.abs(delta) < 0.03) return;
      drag.moved = true;

      if (drag.kind === 'trim') {
        const item = activeItems().find((it) => it.key === drag.clipKey);
        if (!item) return;
        const least = Math.min(getMeta().trim_least || 1, item.duration);
        let nextStart = drag.origStart;
        let nextEnd = drag.origEnd;
        if (drag.edge === 'start') nextStart = D.clamp(drag.origStart + delta, 0, drag.origEnd - 0.1);
        else nextEnd = D.clamp(drag.origEnd + delta, drag.origStart + 0.1, item.duration);
        const cuts = CE.mergeCuts((item.cuts || []).filter((c) => c.end > nextStart && c.start < nextEnd).map((c) => ({ start: Math.max(nextStart, c.start), end: Math.min(nextEnd, c.end) })));
        if (keptSeconds(item, nextStart, nextEnd, cuts) < least) return;
        editClipByKey(item.key, { trim: { start: Number(nextStart.toFixed(2)), end: Number(nextEnd.toFixed(2)) }, cuts }, false);
        lastLayout = buildLayout(activeItems());
        renderTracks();
        updatePlayhead();
        return;
      }

      if (drag.kind === 'hook') {
        if (drag.edge === 'end') {
          const nextDur = D.clamp(drag.origDur + delta, 0.5, Math.max(0.5, lastLayout.length - drag.origStart));
          onHookChange?.({ seconds: Number(nextDur.toFixed(2)) }, false);
        } else if (drag.edge === 'start') {
          const clamped = D.clamp(delta, -drag.origStart, drag.origDur - 0.5);
          const nextStart = Number(Math.max(0, drag.origStart + clamped).toFixed(2));
          const nextDur = Number(Math.max(0.5, drag.origDur - clamped).toFixed(2));
          onHookChange?.({ start: nextStart, seconds: drag.origSeconds > 0 ? nextDur : 0 }, false);
        } else {
          const nextStart = Number(D.clamp(drag.origStart + delta, 0, Math.max(0, lastLayout.length - 0.5)).toFixed(2));
          onHookChange?.({ start: nextStart }, false);
        }
        renderTracks();
        return;
      }

      if (drag.kind === 'image') {
        const dur = drag.origEnd - drag.origStart;
        let nextS = drag.origStart;
        let nextE = drag.origEnd;
        if (drag.edge === 'start') nextS = D.clamp(drag.origStart + delta, 0, drag.origEnd - 0.2);
        else if (drag.edge === 'end') nextE = D.clamp(drag.origEnd + delta, drag.origStart + 0.2, lastLayout.length);
        else { nextS = D.clamp(drag.origStart + delta, 0, Math.max(0, lastLayout.length - dur)); nextE = nextS + dur; }
        onImageChange?.(drag.idx, { start: Number(nextS.toFixed(2)), end: Number(nextE.toFixed(2)) }, false);
        renderTracks();
        return;
      }

      if (drag.kind === 'audio') {
        if (drag.edge === 'end') {
          const maxDur = drag.skind === 'music' && drag.origLoop ? Math.max(0.2, lastLayout.length - drag.origAt) : Math.max(0.2, (drag.origSeconds || lastLayout.length) - drag.origStart);
          const nextDur = D.clamp(drag.origDur + delta, 0.2, Math.max(0.2, maxDur));
          onSoundChange?.(drag.skind, drag.sidx, { duration: Number(nextDur.toFixed(2)), ...(drag.skind === 'music' ? { loop: false } : {}) }, false);
        } else if (drag.edge === 'start') {
          const clamped = D.clamp(delta, -drag.origAt, drag.origDur - 0.2);
          onSoundChange?.(drag.skind, drag.sidx, { at: Number((drag.origAt + clamped).toFixed(2)), start: Number(Math.max(0, drag.origStart + clamped).toFixed(2)), duration: Number((drag.origDur - clamped).toFixed(2)), ...(drag.skind === 'music' ? { loop: false } : {}) }, false);
        } else {
          const nextAt = D.clamp(drag.origAt + delta, 0, Math.max(0, lastLayout.length - 0.1));
          onSoundChange?.(drag.skind, drag.sidx, { at: Number(nextAt.toFixed(2)) }, false);
        }
        renderTracks();
        return;
      }

      if (drag.kind === 'reorder-clip') {
        const ranges = lastLayout.clipRanges || [];
        let bestIdx = drag.clipIndex;
        let dropX = x;
        if (ranges.length) {
          let bestDist = Infinity;
          ranges.forEach((cr, idx) => {
            const distStart = Math.abs(x - cr.xStart);
            const distEnd = Math.abs(x - cr.xEnd);
            if (distStart < bestDist) { bestDist = distStart; bestIdx = idx; dropX = cr.xStart; }
            if (distEnd < bestDist) { bestDist = distEnd; bestIdx = Math.min(ranges.length - 1, idx); dropX = cr.xEnd; }
          });
        }
        drag.targetIndex = bestIdx;
        showDropLine(dropX, `${bestIdx + 1}`);
        return;
      }

      if (drag.kind === 'zoom') {
        const item = activeItems().find((it) => it.key === drag.clipKey);
        const meta = getMeta();
        if (!item) return;
        const least = meta.zoom_limits.seconds;
        const others = item.zooms.filter((_, i) => i !== drag.zIdx);
        const floor = Math.max(0, ...others.filter((o) => o.end <= drag.start + 0.001).map((o) => o.end));
        const roof = Math.min(item.duration, ...others.filter((o) => o.start >= drag.end - 0.001).map((o) => o.start));
        let start = drag.start;
        let end = drag.end;
        if (drag.edge === 'start') start = D.clamp(drag.start + delta, floor, drag.end - least);
        else if (drag.edge === 'end') end = D.clamp(drag.end + delta, drag.start + least, roof);
        else {
          const size = drag.end - drag.start;
          start = D.clamp(drag.start + delta, floor, Math.max(floor, roof - size));
          end = start + size;
        }
        setZoom(drag.clipKey, drag.zIdx, { start: Number(start.toFixed(2)), end: Number(end.toFixed(2)) }, false);
        lastLayout = buildLayout(activeItems());
        renderTracks();
      }
    });

    const showDropLine = (x, label) => {
      if (!lastLayout.length) return;
      let line = canvas.querySelector('.mt-drop-line');
      if (!line) {
        line = document.createElement('div');
        line.className = 'mt-drop-line';
        line.innerHTML = '<span class="mt-drop-badge mono"></span>';
        canvas.appendChild(line);
      }
      line.style.left = `${D.clamp(x / lastLayout.length, 0, 1) * 100}%`;
      line.querySelector('.mt-drop-badge').textContent = label || D.clock(x, true);
    };
    const clearDropLine = () => {
      canvas.querySelector('.mt-drop-line')?.remove();
      musicTrack.classList.remove('drag-over');
      voiceTrack.classList.remove('drag-over');
    };

    canvas.addEventListener('dragover', (e) => {
      if (!e.dataTransfer?.types?.includes('application/x-roman-audio')) return;
      e.preventDefault();
      e.dataTransfer.dropEffect = 'copy';
      root.querySelectorAll('.mt-audio-row').forEach((el) => { el.hidden = false; });
      const x = xFromEvent(e);
      showDropLine(x, D.clock(x, true));
      musicTrack.classList.toggle('drag-over', !!e.target.closest('.mt-music-track'));
      voiceTrack.classList.toggle('drag-over', !!e.target.closest('.mt-voice-track'));
    });
    canvas.addEventListener('dragleave', (e) => {
      if (!canvas.contains(e.relatedTarget)) clearDropLine();
    });
    canvas.addEventListener('drop', (e) => {
      const raw = e.dataTransfer?.getData('application/x-roman-audio');
      clearDropLine();
      if (!raw) return;
      e.preventDefault();
      try {
        const payload = JSON.parse(raw);
        const dropTime = Number(D.clamp(xFromEvent(e), 0, Math.max(0, lastLayout.length - 0.1)).toFixed(2));
        onDropAudio?.(payload, dropTime);
      } catch {}
    });

    const release = () => {
      if (!drag) return;
      const done = drag;
      drag = null;
      clearDropLine();
      if (done.kind === 'reorder-clip') {
        if (done.moved && done.targetIndex !== done.clipIndex) {
          onMoveClip?.(done.clipKey, done.targetIndex);
        } else {
          getPlayer().pause();
          seekTimeline(done.fromX);
          renderTracks();
          renderZoomChosen();
        }
        return;
      }
      if (done.kind === 'trim' && done.moved) {
        const item = activeItems().find((it) => it.key === done.clipKey);
        pushUndo(done.snap);
        if (item) editClipByKey(done.clipKey, { trim: { start: item.start, end: item.end }, cuts: item.cuts || [] }, true);
        render();
      } else if (done.kind === 'hook' && done.moved) {
        const hook = getHook?.();
        if (hook) onHookChange?.({ start: Number(hook.start || 0), seconds: Number(hook.seconds || 0) }, true);
        render();
      } else if (done.kind === 'image' && done.moved) {
        const im = (getImages?.() || [])[done.idx];
        pushUndo(done.snap);
        if (im) onImageChange?.(done.idx, { start: im.start, end: im.end }, true);
        render();
      } else if (done.kind === 'audio' && done.moved) {
        const snd = getSound?.();
        const item = snd?.[done.skind]?.[done.sidx];
        pushUndo(done.snap);
        if (item) onSoundChange?.(done.skind, done.sidx, { at: item.at, start: item.start, duration: item.duration, loop: item.loop }, true);
        render();
      } else if (done.kind === 'zoom' && done.moved) {
        const item = activeItems().find((it) => it.key === done.clipKey);
        const z = item?.zooms?.[done.zIdx];
        if (z) setZoom(done.clipKey, done.zIdx, { start: z.start, end: z.end }, true);
        render();
      }
    };
    canvas.addEventListener('pointerup', release);
    canvas.addEventListener('pointercancel', release);

    document.addEventListener('keydown', (e) => {
      if (!isVisible()) return;
      if (['BUTTON', 'SELECT', 'INPUT', 'TEXTAREA'].includes(e.target.tagName) || e.target.closest('dialog')) return;
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z' && !e.shiftKey) {
        e.preventDefault();
        actions.undo();
      } else if ((e.ctrlKey || e.metaKey) && (e.key.toLowerCase() === 'y' || (e.key.toLowerCase() === 'z' && e.shiftKey))) {
        e.preventDefault();
        actions.redo();
      } else if (!e.ctrlKey && !e.metaKey && !e.altKey && e.key.toLowerCase() === 's') {
        e.preventDefault();
        actions.split();
      } else if (e.key === 'Delete' || e.key === 'Backspace') {
        if (selectedHook || selectedAudio || selectedImage !== null) { e.preventDefault(); actions.cut(); }
        else if (selectedZoom) { e.preventDefault(); actions['z-delete'](); }
        else if (selectedSeg && !selectedSeg.removed) { e.preventDefault(); actions.cut(); }
        else if (selectedSeam || selectedSeg?.removed) { e.preventDefault(); actions.restore(); }
      }
    });

    return {
      render,
      setTime: (srcTime) => { currentTime = srcTime; updatePlayhead(); },
      setAudioVisible: (on) => { audioTabOn = !!on; render(); },
      setImageVisible: (on) => { imageTabOn = !!on; render(); },
      setTextVisible: (on) => { textTabOn = !!on; render(); },
      selectImage: (idx) => { selectedImage = idx; if (idx !== null) { selectedAudio = null; selectedHook = false; selectedSeg = null; selectedZoom = null; } render(); },
      selectHook: (on) => { selectedHook = !!on; if (on) { selectedAudio = null; selectedImage = null; selectedSeg = null; selectedZoom = null; } render(); },
      selectAudio: (skind, sidx) => { selectedAudio = { skind, sidx }; selectedImage = null; selectedHook = false; selectedSeg = null; selectedSeam = null; selectedZoom = null; render(); },
      pushUndo: () => { pushUndo(); render(); },
      resetHistory: () => {
        selectedSeg = null;
        selectedSeam = null;
        selectedZoom = null;
        selectedAudio = null;
        selectedImage = null;
        splitsByKey = new Map();
        undoStack = [];
        redoStack = [];
        drag = null;
      },
    };
  }

  window.romanMontageTimeline = { create };
})();
