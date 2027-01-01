(() => {
  const D = window.romanDraw;
  const LATE = 0.25;
  const loud = (decibels) => 10 ** ((decibels || 0) / 20);

  function joined(parts, pause) {
    const result = [];
    for (const [start, end] of [...parts].sort((a, b) => a[0] - b[0])) {
      const last = result[result.length - 1];
      if (last && start - last[1] < pause) last[1] = Math.max(last[1], end);
      else result.push([start, end]);
    }
    return result;
  }

  function quieterAt(time, parts, { quiet, before, after }) {
    let amount = 0;
    for (const [start, end] of parts) {
      if (time < start - before || time > end + after) continue;
      amount = Math.max(amount, D.clamp(Math.min((time - start + before) / before, (end + after - time) / after), 0, 1));
    }
    return 1 - (1 - quiet) * amount;
  }

  class RomanPlayer {
    constructor(root, { onTime, onState, onItem, onError, onDraw }) {
      Object.assign(this, { root, onTime, onState, onItem, onError, onDraw });
      this.canvas = root.querySelector('canvas');
      this.slots = [0, 1].map(() => {
        const video = document.createElement('video');
        video.className = 'preview-source';
        video.playsInline = true;
        video.preload = 'auto';
        root.appendChild(video);
        const slot = { video, voices: new Audio(), url: '', index: -1 };
        slot.voices.preload = 'auto';
        video.addEventListener('seeked', () => { if (slot === this.slot) this.draw(); });
        video.addEventListener('error', () => { if (slot === this.slot && slot.url) this.onError?.(video.error?.message || ''); });
        return slot;
      });
      this.slot = this.slots[0];
      this.extra = new Map();
      this.labels = new Map();
      this.imageCache = new Map();
      this.selectedImage = null;
      this.selectedHook = false;
      this.items = [];
      this.index = -1;
      this.time = 0;
      this.playing = false;
      this.muted = false;
      this.turn = 0;
      document.addEventListener('visibilitychange', () => {
        if (document.hidden && this.playing) this.pause();
      });
    }

    get length() { return this.offsets?.[this.items.length] || 0; }
    get item() { return this.items[this.index]; }
    get video() { return this.slot.video; }

    load(timeline, sound, options = {}) {
      const key = options.key || this.item?.key;
      const inside = this.item ? this.time - this.offsets[this.index] + this.item.start : 0;
      this.timeline = timeline;
      this.items = (timeline?.items || []).filter((item) => !item.missing);
      this.measure();
      this.setSound(sound, options.ducking, options.files);
      this.labels.forEach((label) => { label.used = false; });
      this.items.forEach((item) => this.loadLabel(item));
      this.loadMontageHook();
      this.loadImages();
      D.loadFont(timeline?.style.font).then((fresh) => fresh && this.draw()).catch((e) => this.onError?.(String(e.message || e)));
      if (!this.items.length) { this.unload(); this.canvas.classList.add('hidden'); return; }
      const index = this.items.findIndex((item) => item.key === key);
      if (index < 0) this.seek(Math.min(options.time ?? 0, this.length));
      else this.seek(this.offsets[index] + this.localAt(this.items[index], options.time ?? inside));
    }

    keptOf(item) {
      if (item._kept && item._keptFor === item.kept) return item._kept;
      if (item.kept?.length) { item._kept = item.kept; item._keptFor = item.kept; return item._kept; }
      const result = [];
      let cursor = item.start;
      for (const cut of [...(item.cuts || [])].sort((a, b) => a.start - b.start)) {
        if (cut.end <= cursor || cut.start >= item.end) continue;
        if (cut.start - cursor >= 0.05) result.push([cursor, Math.min(cut.start, item.end)]);
        cursor = Math.max(cursor, cut.end);
      }
      if (item.end - cursor >= 0.05) result.push([cursor, item.end]);
      item._kept = result.length ? result : [[item.start, item.end]];
      item._keptFor = item.kept;
      return item._kept;
    }

    segIndexAt(kept, srcTime) {
      for (let i = 0; i < kept.length; i++) {
        if (srcTime < kept[i][1] - 0.02) return i;
      }
      return kept.length - 1;
    }

    sourceAt(item, localTime) {
      const kept = this.keptOf(item);
      let left = Math.max(0, localTime);
      for (const [s, e] of kept) {
        const len = e - s;
        if (left < len - 0.001) return s + left;
        left -= len;
      }
      const last = kept[kept.length - 1];
      return Math.max(last[0], last[1] - 0.02);
    }

    localAt(item, srcTime) {
      const kept = this.keptOf(item);
      let offset = 0;
      for (const [s, e] of kept) {
        if (srcTime < s) return offset;
        if (srcTime <= e) return offset + (srcTime - s);
        offset += e - s;
      }
      return offset;
    }

    measure() {
      this.offsets = [0];
      this.items.forEach((item, i) => {
        delete item._kept;
        const kept = this.keptOf(item);
        const len = kept.reduce((sum, [s, e]) => sum + (e - s), 0);
        this.offsets.push(this.offsets[i] + len);
      });
      this.master = 1 / Math.max(1, ...this.items.map((item) => loud(item.gain)));
      this.listen();
    }

    setSound(sound, ducking = this.ducking, files = this.files) {
      Object.assign(this, { sound, ducking, files });
      this.listen();
      this.syncSound(true);
    }

    listen() {
      if (!this.ducking || !this.sound) { this.spoken = []; this.speech = []; return; }
      const voices = this.sound.voices.map((voice) => [voice.at, voice.at + voice.seconds]);
      const clips = this.items.flatMap((item, i) => item.speech.map(([start, end]) => [start + this.offsets[i], end + this.offsets[i]]));
      this.spoken = joined(voices, this.ducking.join);
      this.speech = joined([...voices, ...clips], this.ducking.join);
    }

    async loadMontageHook() {
      const mh = this.timeline?.montage_hook;
      if (!mh?.text) return;
      const { hook_font: font, hook_size: size, hook_color: color } = this.timeline.style;
      const orientation = this.timeline.width > this.timeline.height ? 'horizontal' : 'vertical';
      const align = mh.align || 'center';
      const outline = mh.outline || 'medium';
      const bold = mh.bold !== false;
      const box = !!mh.box;
      const key = JSON.stringify([mh.text, font, size, color, orientation, align, outline, bold, box]);
      this.montageHookKey = key;
      if (this.labels.has(key)) return;
      this.labels.set(key, {});
      try {
        const r = await window.pywebview.api.draw_hook(mh.text, font, size, color, orientation, align, outline, bold, box);
        if (!r?.image) return;
        const img = new Image();
        img.src = r.image;
        await img.decode();
        this.labels.set(key, { img, pad: r.pad });
        this.draw();
      } catch (e) { this.labels.delete(key); }
    }

    refreshMontageHook() {
      this.loadMontageHook();
      this.draw();
    }

    loadImages() {
      const base = this.timeline?.image_files || '';
      const list = this.timeline?.images || [];
      for (const item of list) {
        if (!item?.file || this.imageCache.has(item.file) || !base) continue;
        const img = new Image();
        img.src = `${base}/${encodeURIComponent(item.file)}`;
        this.imageCache.set(item.file, img);
        img.onload = () => this.draw();
      }
    }

    setSelectedImage(idx) {
      this.selectedImage = idx;
      this.draw();
    }

    setSelectedHook(on) {
      this.selectedHook = !!on;
      this.draw();
    }

    hookImage() {
      const item = this.item;
      const mh = this.timeline?.montage_hook;
      const mhActive = mh?.text && (!mh.seconds || this.time < (mh.start || 0) + mh.seconds + (this.timeline.hook_fade || 0.4));
      const label = mhActive ? this.labels.get(this.montageHookKey) : this.labels.get(item?.labelKey);
      return label?.img ? label : null;
    }

    refreshLook() {
      this.items.forEach((item) => this.loadLabel(item));
      this.loadMontageHook();
      D.loadFont(this.timeline?.style.font).then((fresh) => fresh && this.draw()).catch(() => {});
      this.draw();
    }

    async loadLabel(item) {
      const { text } = item.hook;
      if (!text) return;
      const { hook_font: font, hook_size: size, hook_color: color } = this.timeline.style;
      const orientation = this.timeline.width > this.timeline.height ? 'horizontal' : 'vertical';
      const align = item.hook.align || 'center';
      const outline = item.hook.outline || 'medium';
      const bold = item.hook.bold !== false;
      const box = !!item.hook.box;
      const key = JSON.stringify([text, font, size, color, orientation, align, outline, bold, box]);
      item.labelKey = key;
      if (this.labels.has(key)) return;
      this.labels.set(key, {});
      try {
        const r = await window.pywebview.api.draw_hook(text, font, size, color, orientation, align, outline, bold, box);
        if (!r?.image) return;
        const img = new Image();
        img.src = r.image;
        await img.decode();
        this.labels.set(key, { img, pad: r.pad });
        this.draw();
      } catch (e) { this.labels.delete(key); }
    }

    indexAt(time) {
      let index = 0;
      while (index < this.items.length - 1 && time >= this.offsets[index + 1] - 0.001) index++;
      return index;
    }

    fill(slot, index) {
      const item = this.items[index];
      slot.index = index;
      if (slot.url !== item.url) {
        slot.url = item.url;
        slot.video.src = item.url;
        slot.video.load();
      }
      const voices = item.voices?.on && item.voices.url ? item.voices.url : '';
      if ((slot.voicesUrl || '') !== voices) {
        slot.voicesUrl = voices;
        if (voices) slot.voices.src = voices; else { slot.voices.removeAttribute('src'); slot.voices.load(); }
      }
    }

    ready(slot) {
      const { video } = slot;
      if (video.readyState >= 2 && !video.seeking) return Promise.resolve();
      return new Promise((resolve) => {
        const check = () => {
          if (video.readyState < 2 || video.seeking) return;
          ['loadeddata', 'seeked', 'canplay'].forEach((name) => video.removeEventListener(name, check));
          resolve();
        };
        ['loadeddata', 'seeked', 'canplay'].forEach((name) => video.addEventListener(name, check));
      });
    }

    async seek(time, jump = true) {
      if (!this.items.length) return;
      const turn = ++this.turn;
      this.time = D.clamp(time, 0, this.length);
      const index = this.indexAt(this.time);
      const item = this.items[index];
      const at = this.sourceAt(item, this.time - this.offsets[index]);
      const slot = this.slots.find((candidate) => candidate.url === item.url) || this.slots.find((candidate) => candidate !== this.slot) || this.slot;
      const other = this.slots.find((candidate) => candidate !== slot);
      other.video.pause();
      other.voices.pause();
      const changed = index !== this.index;
      this.slot = slot;
      this.index = index;
      this.fill(slot, index);
      if (Math.abs(slot.video.currentTime - at) > 0.01) slot.video.currentTime = at;
      if (changed) this.onItem?.(item);
      this.onTime?.(this.time);
      await this.ready(slot);
      if (turn !== this.turn) return;
      this.draw();
      this.prepareNext();
      this.syncSound(jump);
      if (this.playing) this.start();
    }

    prepareNext() {
      const slot = this.slots.find((candidate) => candidate !== this.slot);
      const item = this.item;
      if (item) {
        const kept = this.keptOf(item);
        const nextSeg = kept[this.segIndexAt(kept, this.slot.video.currentTime) + 1];
        if (nextSeg) {
          this.fill(slot, this.index);
          if (Math.abs(slot.video.currentTime - nextSeg[0]) > 0.05) slot.video.currentTime = nextSeg[0];
          return;
        }
      }
      const next = this.items[this.index + 1];
      if (!next) return;
      this.fill(slot, this.index + 1);
      const firstStart = this.keptOf(next)[0][0];
      if (Math.abs(slot.video.currentTime - firstStart) > 0.01) slot.video.currentTime = firstStart;
    }

    async start() {
      const { video } = this.slot;
      try {
        await video.play();
      } catch (e) {
        if (e.name !== 'AbortError') { this.pause(); this.onError?.(String(e.message || e)); }
        return;
      }
      cancelAnimationFrame(this.handle);
      const step = () => {
        if (!this.playing) return;
        if (!document.hidden) this.tick();
        this.handle = requestAnimationFrame(step);
      };
      step();
    }

    play() {
      if (!this.items.length || this.playing) return Promise.resolve();
      this.playing = true;
      this.onState?.(true);
      return this.time >= this.length - 0.05 ? this.seek(0) : this.seek(this.time);
    }

    pause() {
      const was = this.playing;
      this.playing = false;
      cancelAnimationFrame(this.handle);
      this.slots.forEach((slot) => { slot.video.pause(); slot.voices.pause(); });
      this.extra.forEach((audio) => audio.pause());
      if (was) this.onState?.(false);
      this.draw();
    }

    toggle() { if (this.playing) this.pause(); else this.play(); }

    tick() {
      const item = this.item;
      const { video } = this.slot;
      if (!item || video.seeking || video.readyState < 2) return;
      const kept = this.keptOf(item);
      const lastEnd = kept[kept.length - 1][1];
      if (video.currentTime >= lastEnd - 0.01 || video.ended) {
        if (this.index >= this.items.length - 1) {
          this.time = this.length;
          this.pause();
          this.onTime?.(this.time);
        } else {
          const nextIdx = this.index + 1;
          const nextItem = this.items[nextIdx];
          const firstStart = this.keptOf(nextItem)[0][0];
          const other = this.slots.find((candidate) => candidate !== this.slot);
          if (other && other.index === nextIdx && other.url === nextItem.url && other.video.readyState >= 2 && !other.video.seeking && Math.abs(other.video.currentTime - firstStart) < 0.25) {
            this.slot.video.pause();
            this.slot.voices.pause();
            this.slot = other;
            this.index = nextIdx;
            this.time = this.offsets[nextIdx];
            this.onItem?.(nextItem);
            this.syncSound(true);
            this.draw();
            this.onTime?.(this.time);
            this.slot.video.play().catch(() => {});
            this.prepareNext();
            return;
          }
          this.seek(this.offsets[nextIdx], false);
        }
        return;
      }
      const now = video.currentTime;
      const segIdx = this.segIndexAt(kept, now);
      const seg = kept[segIdx];
      if (now < seg[0] - 0.02 || now >= seg[1] - 0.02) {
        const nextSeg = kept.find(([s]) => s > now - 0.02);
        if (nextSeg) {
          const other = this.slots.find((candidate) => candidate !== this.slot);
          if (other && other.url === item.url && other.video.readyState >= 2 && !other.video.seeking && Math.abs(other.video.currentTime - nextSeg[0]) < 0.2) {
            this.slot.video.pause();
            this.slot.voices.pause();
            this.slot = other;
            this.time = this.offsets[this.index] + this.localAt(item, nextSeg[0]);
            this.syncSound(true);
            this.draw();
            this.onTime?.(this.time);
            this.slot.video.play().catch(() => {});
            this.prepareNext();
            return;
          }
          video.currentTime = nextSeg[0];
          this.time = this.offsets[this.index] + this.localAt(item, nextSeg[0]);
          this.syncSound(true);
          return;
        }
      }
      this.time = this.offsets[this.index] + this.localAt(item, now);
      this.draw();
      this.syncSound();
      this.onTime?.(this.time);
    }

    volumes() {
      const item = this.item;
      const { sound, ducking } = this;
      const quieter = sound?.quieter && ducking;
      const own = this.muted || !item ? 0 : loud(item.gain) * this.master * (sound ? sound.clip_volume / 100 : 1) * (quieter ? quieterAt(this.time, this.spoken, ducking) : 1);
      const strength = this.slot.voicesUrl ? item.voices.strength / 100 : 0;
      return { clip: own * (1 - strength), voices: own * strength, music: this.muted ? 0 : this.master * (quieter ? quieterAt(this.time, this.speech, ducking) : 1), over: this.muted ? 0 : this.master };
    }

    follow(audio, place, volume, jump) {
      audio.volume = D.clamp(volume, 0, 1);
      if (jump || Math.abs(audio.currentTime - place) > LATE) audio.currentTime = place;
      if (audio.paused) audio.play().catch(() => {});
    }

    syncSound(jump = false) {
      const volumes = this.volumes();
      this.slot.video.volume = D.clamp(volumes.clip, 0, 1);
      if (!this.playing) { this.extra.forEach((audio) => audio.pause()); this.slot.voices.pause(); return; }
      if (this.slot.voicesUrl) this.follow(this.slot.voices, this.slot.video.currentTime, volumes.voices, jump);
      const used = new Set();
      const add = (kind, item, i, seconds, place, volume) => {
        const past = this.time - item.at;
        const key = `${kind}${i}${item.file}`;
        used.add(key);
        let audio = this.extra.get(key);
        if (!audio) {
          audio = new Audio(`${this.files}/${encodeURIComponent(item.file)}`);
          audio.preload = 'auto';
          this.extra.set(key, audio);
        }
        if (past < 0 || past >= seconds) { audio.pause(); return; }
        this.follow(audio, place, volume, jump);
      };
      (this.sound?.music || []).forEach((item, i) => {
        const past = this.time - item.at;
        const seconds = item.duration > 0 ? Math.min(this.length - item.at, item.duration) : item.loop ? this.length - item.at : Math.min(this.length - item.at, item.seconds - item.start);
        const place = item.loop ? (item.start + past) % item.seconds : item.start + past;
        const fadeIn = item.fade_in ? Math.min(1, past / Math.min(item.fade_in, seconds / 2)) : 1;
        const fadeOut = item.fade_out ? Math.min(1, (seconds - past) / Math.min(item.fade_out, seconds / 2)) : 1;
        add('music', item, i, seconds, Math.max(0, place), volumes.music * item.volume / 100 * Math.max(0, Math.min(fadeIn, fadeOut)));
      });
      (this.sound?.voices || []).forEach((item, i) => {
        const vStart = item.start || 0;
        const vLen = item.duration > 0 ? Math.min(this.length - item.at, item.duration) : Math.max(0, item.seconds - vStart);
        add('voice', item, i, vLen, Math.max(0, vStart + (this.time - item.at)), volumes.over * item.volume / 100);
      });
      this.extra.forEach((audio, key) => { if (!used.has(key)) { audio.pause(); this.extra.delete(key); } });
    }

    updateVolumes() {
      const volumes = this.volumes();
      this.slot.video.volume = D.clamp(volumes.clip, 0, 1);
      if (!this.playing) return;
      if (this.slot.voicesUrl) this.slot.voices.volume = D.clamp(volumes.voices, 0, 1);
      (this.sound?.music || []).forEach((item, i) => {
        const audio = this.extra.get(`music${i}${item.file}`);
        if (!audio) return;
        const past = this.time - item.at;
        const seconds = item.duration > 0 ? Math.min(this.length - item.at, item.duration) : item.loop ? this.length - item.at : Math.min(this.length - item.at, item.seconds - item.start);
        const fadeIn = item.fade_in ? Math.min(1, past / Math.min(item.fade_in, seconds / 2)) : 1;
        const fadeOut = item.fade_out ? Math.min(1, (seconds - past) / Math.min(item.fade_out, seconds / 2)) : 1;
        audio.volume = D.clamp(volumes.music * item.volume / 100 * Math.max(0, Math.min(fadeIn, fadeOut)), 0, 1);
      });
      (this.sound?.voices || []).forEach((item, i) => {
        const audio = this.extra.get(`voice${i}${item.file}`);
        if (audio) audio.volume = D.clamp(volumes.over * item.volume / 100, 0, 1);
      });
    }

    draw() {
      const item = this.item;
      if (!item || !this.timeline) return;
      const { video } = this.slot;
      const mh = this.timeline.montage_hook;
      const mhActive = mh?.text && (!mh.seconds || this.time < mh.seconds + (this.timeline.hook_fade || 0.4));
      let hookScene;
      let hookTime;
      if (mhActive) {
        const mhLabel = this.labels.get(this.montageHookKey);
        hookScene = { ...mh, image: mhLabel?.img ? mhLabel : null, selected: this.selectedHook };
        hookTime = this.time;
      } else {
        const label = this.labels.get(item.labelKey);
        hookScene = { ...item.hook, image: label?.img ? label : null, selected: this.selectedHook };
        hookTime = this.localAt(item, video.currentTime);
      }
      const activeImages = (this.timeline.images || []).map((it, i) => ({ ...it, img: this.imageCache.get(it.file), selected: i === this.selectedImage })).filter((it) => it.img?.complete && it.img.naturalWidth);
      const scene = {
        ...this.timeline, margin: this.timeline.margin_v, face: item.face, zooms: item.zooms, frame_zoom: item.frame_zoom, captions: item.captions, time: video.currentTime, playing: this.playing,
        hook: hookScene, hookTime, images: activeImages, imageTime: this.time,
      };
      if (D.drawFrame(this.canvas, video, scene)) this.canvas.classList.remove('hidden');
      this.onDraw?.();
    }

    setMuted(muted) { this.muted = muted; this.syncSound(); }

    unload() {
      this.turn++;
      this.pause();
      this.slots.forEach((slot) => {
        slot.url = '';
        slot.voicesUrl = '';
        slot.index = -1;
        [slot.video, slot.voices].forEach((media) => { media.removeAttribute('src'); media.load(); });
      });
      this.extra.forEach((audio) => { audio.removeAttribute('src'); audio.load(); });
      this.extra.clear();
    }
  }

  window.romanPlayer = { RomanPlayer, quieterAt, joined };
})();
