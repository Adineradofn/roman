(() => {
  const D = window.romanDraw;
  const ZOOM_SECONDS = 3;
  const SPOT_SIZE = 0.12;

  const i18n = {
    en: {
      'trim': 'Length',
      'trim_note': 'Drag the ends to shorten the clip, or press Split to cut parts out.',
      'trim_reset': 'Use the whole clip',
      'split': 'Split',
      'cut_part': 'Cut part',
      'restore_part': 'Restore part',
      'undo_cut': 'Uncut',
      'redo_cut': 'Redo',
      'split_edge': 'Move away from the edge first, then split.',
      'cut_too_short': 'Keep at least 1 second of the clip.',
      'cut_selected': 'Click Cut part to remove this section, or press Delete.',
      'cut_removed_selected': 'This part will be cut out. Click Restore part to keep it.',
      'zoom': 'Zoom',
      'zoom_face': 'Zoom on face',
      'zoom_spot': 'Zoom on another spot',
      'zoom_suggest': 'Suggest zooms',
      'zoom_none': 'Pause where you want it, then click Zoom on face. Suggest zooms puts them where there is speech.',
      'zoom_selected': 'Drag the zoom to move it, or drag its ends to change its length.',
      'zoom_layout': 'Zoom is off, because the face cam layout already shows the face big.',
      'zoom_amount': 'Strength',
      'zoom_soft': 'This strong, the picture looks soft.',
      'zoom_smooth': 'Smooth',
      'zoom_instant': 'Instant',
      'zoom_move': 'Change spot',
      'zoom_delete': 'Delete zoom',
      'zoom_clear': 'Delete all zooms',
      'zoom_here': 'There is already a zoom here.',
      'zoom_no_room': 'There is no room for a zoom here. Go to another time first.',
      'zoom_no_speech': 'Roman found no speech in this clip, so there is nothing to suggest.',
      'zoom_suggested': '{count} zooms added. Check them: Roman hears that someone talks, not who.',
      'spot_face': 'Where is the face?',
      'spot_face_note': 'Drag a box around the face. Roman remembers it for this streamer.',
      'spot_other': 'Where should Roman zoom in?',
      'spot_other_note': 'Click the spot, or drag a box around it.',
      'spot_cancel': 'Cancel',
      'spot_use': 'Use this spot',
    },
    id: {
      'trim': 'Panjang',
      'trim_note': 'Geser ujungnya untuk memendekkan clip, atau tekan Pisah untuk memotong bagian.',
      'trim_reset': 'Pakai seluruh clip',
      'split': 'Pisah',
      'cut_part': 'Potong bagian',
      'restore_part': 'Kembalikan bagian',
      'undo_cut': 'Batal potong',
      'redo_cut': 'Ulangi',
      'split_edge': 'Geser menjauh dari ujung dulu, lalu pisah.',
      'cut_too_short': 'Sisakan minimal 1 detik dari clip.',
      'cut_selected': 'Klik Potong bagian untuk menghapus bagian ini, atau tekan Delete.',
      'cut_removed_selected': 'Bagian ini akan dipotong. Klik Kembalikan bagian untuk menyimpannya.',
      'zoom': 'Zoom',
      'zoom_face': 'Zoom ke wajah',
      'zoom_spot': 'Zoom ke titik lain',
      'zoom_suggest': 'Sarankan zoom',
      'zoom_none': 'Jeda di tempat yang kamu mau, lalu klik Zoom ke wajah. Sarankan zoom menaruhnya di bagian yang ada suara orang.',
      'zoom_selected': 'Geser zoom untuk memindahkannya, atau geser ujungnya untuk mengubah panjangnya.',
      'zoom_layout': 'Zoom mati, karena tata letak face cam sudah menampilkan wajahnya besar.',
      'zoom_amount': 'Kekuatan',
      'zoom_soft': 'Sekuat ini, gambarnya terlihat kurang tajam.',
      'zoom_smooth': 'Halus',
      'zoom_instant': 'Langsung',
      'zoom_move': 'Ubah titik',
      'zoom_delete': 'Hapus zoom',
      'zoom_clear': 'Hapus semua zoom',
      'zoom_here': 'Sudah ada zoom di sini.',
      'zoom_no_room': 'Tidak ada tempat untuk zoom di sini. Pindah ke waktu lain dulu.',
      'zoom_no_speech': 'Roman tidak menemukan suara orang di clip ini, jadi tidak ada yang disarankan.',
      'zoom_suggested': '{count} zoom ditambahkan. Periksa dulu: Roman mendengar ada yang bicara, bukan siapa.',
      'spot_face': 'Di mana wajahnya?',
      'spot_face_note': 'Tarik kotak di sekitar wajah. Roman mengingatnya untuk streamer ini.',
      'spot_other': 'Roman harus zoom ke mana?',
      'spot_other_note': 'Klik titiknya, atau tarik kotak di sekitarnya.',
      'spot_cancel': 'Batal',
      'spot_use': 'Pakai titik ini',
    },
  };

  const t = (key, vars = {}) => {
    let s = (i18n[window.romanApp?.language()] || i18n.en)[key] || i18n.en[key] || key;
    for (const [k, v] of Object.entries(vars)) s = s.replaceAll(`{${k}}`, String(v));
    return s;
  };

  function chooseSpot(video, kind, box) {
    const dialog = document.getElementById('spot-dialog');
    const canvas = dialog.querySelector('canvas');
    const use = dialog.querySelector('[data-spot="use"]');
    dialog.querySelector('h2').textContent = t(`spot_${kind}`);
    dialog.querySelector('p').textContent = t(`spot_${kind}_note`);
    dialog.querySelector('[data-spot="cancel"]').textContent = t('spot_cancel');
    use.textContent = t('spot_use');
    canvas.width = 960;
    canvas.height = Math.round(960 * video.videoHeight / video.videoWidth);
    const still = document.createElement('canvas');
    still.width = canvas.width;
    still.height = canvas.height;
    still.getContext('2d').drawImage(video, 0, 0, still.width, still.height);
    let from = null;
    const draw = () => {
      const ctx = canvas.getContext('2d');
      ctx.drawImage(still, 0, 0);
      use.disabled = !box;
      if (!box) return;
      const [x, y, w, h] = box.map((value, i) => value * (i % 2 ? canvas.height : canvas.width));
      ctx.fillStyle = 'rgb(0 0 0 / 0.55)';
      ctx.beginPath();
      ctx.rect(0, 0, canvas.width, canvas.height);
      ctx.rect(x, y, w, h);
      ctx.fill('evenodd');
      ctx.strokeStyle = '#fcee0a';
      ctx.lineWidth = 3;
      ctx.strokeRect(x, y, w, h);
    };
    const point = (e) => {
      const rect = canvas.getBoundingClientRect();
      return [(e.clientX - rect.left) / rect.width, (e.clientY - rect.top) / rect.height].map((value) => D.clamp(value, 0, 1));
    };
    canvas.onpointerdown = (e) => {
      if (e.button !== 0) return;
      from = point(e);
      if (kind === 'other') box = from.map((value) => D.clamp(value - SPOT_SIZE / 2, 0, 1 - SPOT_SIZE)).concat([SPOT_SIZE, SPOT_SIZE]);
      canvas.setPointerCapture(e.pointerId);
      draw();
    };
    canvas.onpointermove = (e) => {
      if (!from) return;
      const to = point(e);
      const next = [Math.min(to[0], from[0]), Math.min(to[1], from[1]), Math.abs(to[0] - from[0]), Math.abs(to[1] - from[1])];
      if (Math.min(next[2], next[3]) < 0.03) return;
      box = next;
      draw();
    };
    canvas.onpointerup = canvas.onpointercancel = () => { from = null; };
    draw();
    dialog.showModal();
    return new Promise((resolve) => {
      let answer = null;
      use.onclick = () => { answer = box; dialog.close(); };
      dialog.querySelector('[data-spot="cancel"]').onclick = () => dialog.close();
      dialog.onclose = () => resolve(answer);
    });
  }

  function keptRanges(start, end, cuts) {
    const result = [];
    let cursor = start;
    for (const item of [...(cuts || [])].sort((a, b) => a.start - b.start)) {
      if (item.end <= cursor || item.start >= end) continue;
      if (item.start - cursor >= 0.05) result.push([cursor, Math.min(item.start, end)]);
      cursor = Math.max(cursor, item.end);
    }
    if (end - cursor >= 0.05) result.push([cursor, end]);
    return result.length ? result : [[start, end]];
  }

  function mergeCuts(cuts) {
    const merged = [];
    for (const item of [...(cuts || [])].filter((c) => c.end - c.start >= 0.05).sort((a, b) => a.start - b.start)) {
      const last = merged[merged.length - 1];
      if (last && item.start <= last.end + 0.01) last.end = Math.max(last.end, item.end);
      else merged.push({ start: Number(item.start.toFixed(2)), end: Number(item.end.toFixed(2)) });
    }
    return merged;
  }

  function create(root, { getClip, change, seek, time, video, toast }) {
    let selected = null;
    let selectedSeg = null;
    let splits = [];
    let undoStack = [];
    let redoStack = [];
    let dragSnap = null;
    let lastClipKey = null;
    let locked = false;
    root.classList.add('clip-editor');
    root.innerHTML = `
      <div class="lane-row"><span class="field-label" data-text="trim"></span><div data-lane="trim"></div></div>
      <div class="zoom-actions cut-actions">
        <button type="button" class="btn-ghost" data-do="split"><span class="material-symbols-outlined text-[16px]">content_cut</span><span data-text="split"></span></button>
        <button type="button" class="btn-ghost" data-do="cut-part" hidden><span class="material-symbols-outlined text-[16px]">delete</span><span data-text="cut_part"></span></button>
        <button type="button" class="btn-ghost" data-do="restore-part" hidden><span class="material-symbols-outlined text-[16px]">restore</span><span data-text="restore_part"></span></button>
        <button type="button" class="btn-ghost" data-do="undo"><span class="material-symbols-outlined text-[16px]">undo</span><span data-text="undo_cut"></span></button>
        <button type="button" class="btn-ghost" data-do="redo"><span class="material-symbols-outlined text-[16px]">redo</span><span data-text="redo_cut"></span></button>
        <button type="button" class="btn-ghost" data-do="reset" data-text="trim_reset"></button>
      </div>
      <div class="lane-row"><span class="field-label" data-text="zoom"></span><div data-lane="zoom"></div></div>
      <div class="zoom-actions">
        <button type="button" class="btn-ghost" data-do="face"><span class="material-symbols-outlined text-[16px]">center_focus_strong</span><span data-text="zoom_face"></span></button>
        <button type="button" class="btn-ghost" data-do="spot"><span class="material-symbols-outlined text-[16px]">zoom_in</span><span data-text="zoom_spot"></span></button>
        <button type="button" class="btn-ghost" data-do="suggest"><span class="material-symbols-outlined text-[16px]">auto_awesome</span><span data-text="zoom_suggest"></span></button>
        <button type="button" class="btn-ghost" data-do="clear" data-text="zoom_clear"></button>
      </div>
      <div class="zoom-chosen" hidden>
        <label class="zoom-amount"><span class="field-label mb-0" data-text="zoom_amount"></span><input type="range" class="slider" step="0.05"><span class="mono text-body-sm" data-value></span></label>
        <div class="preset-row outline-row" role="group"><button type="button" class="preset-btn" data-smooth="1"></button><button type="button" class="preset-btn" data-smooth=""></button></div>
        <button type="button" class="btn-ghost" data-do="move"></button>
        <button type="button" class="btn-ghost" data-do="delete"></button>
      </div>
      <p class="small-note" data-note role="status"></p>`;
    const find = (selector) => root.querySelector(selector);

    function segmentsOf(clip) {
      const cuts = mergeCuts(clip.cuts).filter((c) => c.end > clip.start && c.start < clip.end);
      const pts = new Set([clip.start, clip.end]);
      for (const c of cuts) {
        pts.add(D.clamp(c.start, clip.start, clip.end));
        pts.add(D.clamp(c.end, clip.start, clip.end));
      }
      for (const s of splits) {
        if (s > clip.start + 0.05 && s < clip.end - 0.05) pts.add(s);
      }
      const marks = [...pts].sort((a, b) => a - b);
      const list = [];
      for (let i = 0; i < marks.length - 1; i++) {
        const start = marks[i];
        const end = marks[i + 1];
        if (end - start < 0.04) continue;
        const mid = (start + end) / 2;
        const removed = cuts.some((c) => mid >= c.start && mid <= c.end);
        list.push({ id: `seg-${i}`, start, end, removed });
      }
      return list;
    }

    function keptSeconds(clip, cuts = clip.cuts) {
      return keptRanges(clip.start, clip.end, cuts).reduce((sum, [s, e]) => sum + (e - s), 0);
    }

    function snapshot(clip) {
      return {
        trim: { start: clip.start, end: clip.end },
        cuts: (clip.cuts || []).map((c) => ({ start: c.start, end: c.end })),
        splits: [...splits],
      };
    }

    function pushUndo(clip, snap = snapshot(clip)) {
      undoStack.push(snap);
      if (undoStack.length > 50) undoStack.shift();
      redoStack = [];
    }

    function applySnap(snap) {
      splits = [...snap.splits];
      selectedSeg = null;
      change({ trim: { ...snap.trim }, cuts: snap.cuts.map((c) => ({ ...c })) }, true);
      render();
    }

    function updateSeg(id, { start, end }, done, part) {
      const clip = getClip();
      const segs = segmentsOf(clip);
      const idx = segs.findIndex((seg) => seg.id === id);
      if (idx < 0) return;
      if (!dragSnap) dragSnap = snapshot(clip);
      const trim = { start: clip.start, end: clip.end };
      if (segs.length === 1) {
        if (done && dragSnap) { pushUndo(clip, dragSnap); dragSnap = null; }
        change({ trim: { start, end }, cuts: [] }, done);
        if (part !== 'all') seek(part === 'start' ? start : end - 0.05);
        return;
      }
      if (idx === 0 && part === 'start') trim.start = start;
      else if (idx === segs.length - 1 && part === 'end') trim.end = end;
      const cuts = mergeCuts((clip.cuts || []).filter((c) => c.end > trim.start && c.start < trim.end).map((c) => ({ start: Math.max(trim.start, c.start), end: Math.min(trim.end, c.end) })));
      if (keptSeconds({ ...clip, start: trim.start, end: trim.end }, cuts) < Math.min(clip.trim_least || 1, clip.duration)) { if (done) dragSnap = null; return; }
      if (done && dragSnap) { pushUndo(clip, dragSnap); dragSnap = null; }
      change({ trim, cuts }, done);
      if (part !== 'all') seek(part === 'start' ? trim.start : trim.end - 0.05);
    }

    function removeSegment(segId) {
      const clip = getClip();
      const seg = segmentsOf(clip).find((item) => item.id === segId);
      if (!seg || seg.removed) return;
      const next = mergeCuts([...(clip.cuts || []), { start: seg.start, end: seg.end }]);
      if (keptSeconds(clip, next) < Math.min(clip.trim_least || 1, clip.duration)) {
        toast(t('cut_too_short'), 'warn');
        return;
      }
      pushUndo(clip);
      selectedSeg = null;
      change({ cuts: next }, true);
      render();
    }

    function restoreSegment(segId) {
      const clip = getClip();
      const seg = segmentsOf(clip).find((item) => item.id === segId);
      if (!seg || !seg.removed) return;
      const next = mergeCuts((clip.cuts || []).filter((c) => !(c.start < seg.end - 0.02 && c.end > seg.start + 0.02)));
      pushUndo(clip);
      selectedSeg = null;
      change({ cuts: next }, true);
      render();
    }

    const lanes = {
      trim: D.createLane(find('[data-lane="trim"]'), {
        name: (block) => (block.kind === 'cut' ? t('restore_part') : t('trim')),
        onSeek: (at) => seek(at),
        onSelect: (id) => {
          const clip = getClip();
          if (!clip) return;
          selectedSeg = id;
          selected = null;
          render();
        },
        onChange: updateSeg,
        onDelete: (id) => {
          const seg = segmentsOf(getClip()).find((item) => item.id === id);
          if (!seg) return;
          if (seg.removed) restoreSegment(id); else removeSegment(id);
        },
      }),
      zoom: D.createLane(find('[data-lane="zoom"]'), {
        name: () => t('zoom'),
        onSeek: (at) => { seek(at); if (selected !== null) { selected = null; render(); } },
        onSelect: (id) => { selected = Number(id); selectedSeg = null; const zoom = getClip()?.zooms[selected]; render(); if (zoom && (time() < zoom.start || time() > zoom.end)) seek((zoom.start + zoom.end) / 2); },
        onChange: (id, place, done) => { selected = Number(id); set(selected, place, done); },
        onDelete: (id) => remove(Number(id)),
      }),
    };

    function set(index, values, done = true) {
      const zooms = getClip().zooms.map((zoom, i) => (i === index ? { ...zoom, ...values } : zoom));
      change({ zooms }, done);
      if (!lanes.zoom.busy()) render(); else renderChosen();
    }

    function remove(index) {
      selected = null;
      change({ zooms: getClip().zooms.filter((_, i) => i !== index) }, true);
      render();
    }

    function add(spot) {
      const clip = getClip();
      const at = time();
      const here = clip.zooms.findIndex((zoom) => at >= zoom.start && at < zoom.end);
      if (here >= 0) { selected = here; render(); toast(t('zoom_here'), 'info'); return; }
      const end = Math.min(at + ZOOM_SECONDS, clip.end, ...clip.zooms.filter((zoom) => zoom.start > at).map((zoom) => zoom.start));
      if (end - at < clip.zoom_limits.seconds || clip.zooms.length >= clip.zoom_limits.count) { toast(t('zoom_no_room'), 'warn'); return; }
      const zoom = { ...spot, start: at, end, amount: clip.zoom_limits.standard, smooth: true };
      const zooms = [...clip.zooms, zoom].sort((a, b) => a.start - b.start);
      selected = zooms.indexOf(zoom);
      change({ zooms }, true);
      render();
    }

    async function spotFor(kind, box = null) {
      if (!video()?.videoWidth) return null;
      const chosen = await chooseSpot(video(), kind, box);
      if (!chosen) return null;
      if (kind === 'face') {
        const clip = getClip();
        const r = await window.pywebview.api.remember_face(clip.clip, chosen);
        if (r?.ok) clip.setFace?.(r.face);
      }
      return { x: chosen[0] + chosen[2] / 2, y: chosen[1] + chosen[3] / 2 };
    }

    async function faceSpot() {
      const box = getClip().face?.box;
      return box ? { x: box[0] + box[2] / 2, y: box[1] + box[3] / 2 } : spotFor('face');
    }

    const actions = {
      reset: () => {
        const clip = getClip();
        if (!clip) return;
        pushUndo(clip);
        splits = [];
        selectedSeg = null;
        change({ trim: { start: 0, end: clip.duration }, cuts: [] }, true);
        render();
      },
      split: () => {
        const clip = getClip();
        if (!clip) return;
        const at = Number(time().toFixed(2));
        const seg = segmentsOf(clip).find((item) => at > item.start + 0.25 && at < item.end - 0.25);
        if (!seg) { toast(t('split_edge'), 'info'); return; }
        pushUndo(clip);
        splits = [...new Set([...splits, at])].sort((a, b) => a - b);
        render();
      },
      undo: () => {
        const clip = getClip();
        if (!clip || !undoStack.length) return;
        redoStack.push(snapshot(clip));
        applySnap(undoStack.pop());
      },
      redo: () => {
        const clip = getClip();
        if (!clip || !redoStack.length) return;
        undoStack.push(snapshot(clip));
        applySnap(redoStack.pop());
      },
      'cut-part': () => removeSegment(selectedSeg),
      'restore-part': () => restoreSegment(selectedSeg),
      face: async () => { const spot = await faceSpot(); if (spot) add(spot); },
      spot: async () => { const spot = await spotFor('other'); if (spot) add(spot); },
      suggest: async () => {
        const spot = await faceSpot();
        if (!spot) return;
        const clip = getClip();
        const r = await window.pywebview.api.suggest_zooms(clip.clip, spot.x, spot.y);
        if (!r?.ok) { toast(window.romanError(r?.error || ''), 'error'); return; }
        const fresh = r.zooms.filter((zoom) => zoom.start < clip.end - 1 && zoom.end > clip.start + 1 && !clip.zooms.some((other) => other.start < zoom.end && other.end > zoom.start));
        if (!fresh.length) { toast(t('zoom_no_speech'), 'info'); return; }
        selected = null;
        change({ zooms: [...clip.zooms, ...fresh].sort((a, b) => a.start - b.start) }, true);
        render();
        toast(t('zoom_suggested', { count: fresh.length }), 'success');
      },
      clear: () => { selected = null; change({ zooms: [] }, true); render(); },
      move: async () => {
        const { x, y } = getClip().zooms[selected];
        const index = selected;
        const spot = await spotFor('other', [D.clamp(x - SPOT_SIZE / 2, 0, 1 - SPOT_SIZE), D.clamp(y - SPOT_SIZE / 2, 0, 1 - SPOT_SIZE), SPOT_SIZE, SPOT_SIZE]);
        if (spot && getClip()?.zooms[index]) set(index, spot);
      },
      delete: () => remove(selected),
    };
    root.addEventListener('click', (e) => {
      const button = e.target.closest('[data-do]');
      if (button) actions[button.dataset.do]();
      const smooth = e.target.closest('[data-smooth]');
      if (smooth) set(selected, { smooth: !!smooth.dataset.smooth });
    });
    const amount = find('.zoom-amount input');
    amount.addEventListener('input', () => set(selected, { amount: Number(amount.value) }, false));
    amount.addEventListener('change', () => set(selected, { amount: Number(amount.value) }));

    function renderChosen() {
      const clip = getClip();
      const zoom = clip?.zooms[selected];
      const off = !!clip?.faceOn;
      find('.zoom-chosen').hidden = !zoom || off;
      const segs = clip ? segmentsOf(clip) : [];
      const seg = selectedSeg && segs.find((item) => item.id === selectedSeg);
      const range = seg ? `${D.clock(seg.start, true)} – ${D.clock(seg.end, true)}` : '';
      let note = seg
        ? `${range} · ${t(seg.removed ? 'cut_removed_selected' : segs.length > 1 ? 'cut_selected' : 'trim_note')}`
        : off ? t('zoom_layout') : t(zoom ? 'zoom_selected' : clip?.zooms.length ? 'trim_note' : 'zoom_none');
      if (zoom && !off) {
        amount.min = clip.zoom_limits.least;
        amount.max = clip.zoom_limits.most;
        amount.value = zoom.amount;
        find('[data-value]').textContent = `${zoom.amount.toFixed(2)}x`;
        if (zoom.amount > clip.zoom_limits.soft) note = t('zoom_soft');
        root.querySelectorAll('[data-smooth]').forEach((button) => {
          const active = !!button.dataset.smooth === zoom.smooth;
          button.classList.toggle('active', active);
          button.setAttribute('aria-pressed', String(active));
        });
      }
      find('[data-note]').textContent = note;
    }

    function render() {
      const clip = getClip();
      root.hidden = !clip;
      if (!clip) return;
      const clipKey = `${clip.clip}:${clip.key || ''}`;
      if (clipKey !== lastClipKey) { lastClipKey = clipKey; splits = []; undoStack = []; redoStack = []; dragSnap = null; selectedSeg = null; }
      if (!clip.zooms[selected]) selected = null;
      root.querySelectorAll('[data-text]').forEach((el) => { el.textContent = t(el.dataset.text); });
      find('[data-do="move"]').textContent = t('zoom_move');
      find('[data-do="delete"]').textContent = t('zoom_delete');
      find('[data-smooth="1"]').textContent = t('zoom_smooth');
      find('[data-smooth=""]').textContent = t('zoom_instant');
      const segs = segmentsOf(clip);
      const chosenSeg = segs.find((item) => item.id === selectedSeg) || null;
      if (!chosenSeg) selectedSeg = null;
      const hasCuts = !!(clip.cuts && clip.cuts.length);
      const whole = clip.start < 0.05 && clip.end > clip.duration - 0.05 && !hasCuts && !splits.length;
      lanes.trim.render(
        segs.map((seg, i) => ({
          id: seg.id, start: seg.start, end: seg.end,
          label: seg.removed ? '✕' : D.clock(seg.end - seg.start, true),
          kind: seg.removed ? 'cut' : 'trim',
          resize: i === 0 || i === segs.length - 1,
          fixed: segs.length === 1 ? whole : true,
          least: segs.length === 1 ? clip.trim_least : 0.05,
        })),
        clip.duration,
        selectedSeg,
      );
      lanes.zoom.render(clip.zooms.map((zoom, i) => ({ id: i, start: zoom.start, end: zoom.end, label: `${zoom.amount.toFixed(1)}x`, kind: 'zoom', resize: true, exclusive: true, least: clip.zoom_limits.seconds })), clip.duration, selected);
      lanes.zoom.setOff(locked || !!clip.faceOn);
      lanes.trim.setOff(locked);
      find('[data-do="cut-part"]').hidden = !chosenSeg || chosenSeg.removed || segs.length <= 1;
      find('[data-do="restore-part"]').hidden = !chosenSeg || !chosenSeg.removed;
      find('[data-do="reset"]').hidden = whole;
      find('[data-do="clear"]').hidden = !clip.zooms.length || !!clip.faceOn;
      ['face', 'spot', 'suggest'].forEach((name) => { find(`.zoom-actions [data-do="${name}"]`).hidden = !!clip.faceOn; });
      root.querySelectorAll('button, input').forEach((el) => {
        const isCutBtn = ['split', 'cut-part', 'restore-part', 'undo', 'redo', 'reset'].includes(el.dataset.do);
        el.disabled = locked || (!!clip.faceOn && !isCutBtn);
      });
      find('[data-do="undo"]').disabled = locked || !undoStack.length;
      find('[data-do="redo"]').disabled = locked || !redoStack.length;
      renderChosen();
      setTime(time());
    }

    function setTime(at) {
      lanes.trim.setTime(at);
      lanes.zoom.setTime(at);
    }

    return { render, setTime, setLocked: (value) => { locked = value; render(); }, clear: () => { selected = null; selectedSeg = null; splits = []; undoStack = []; redoStack = []; dragSnap = null; } };
  }

  window.romanClipEditor = { create, keptRanges, mergeCuts, chooseSpot };
})();
