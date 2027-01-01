(() => {
  const FRAME_HEIGHT = 1920;
  const ARIAL_LINE = (1854 + 434) / 2048;
  const ARIAL_DESCENT = 434 / 2048;
  const MOST_PIXELS = 960;
  const fontFaces = {};

  const clamp = (value, least, most) => Math.max(least, Math.min(most, value));

  async function loadFont(id) {
    if (!id || fontFaces[id]) return false;
    const r = await window.pywebview.api.font_data(id);
    if (!r?.ok) throw new Error(window.romanError(r?.error || ''));
    const face = new FontFace(`roman-${id.replace(/\W/g, '-')}`, Uint8Array.from(atob(r.data), (c) => c.charCodeAt(0)));
    await face.load();
    document.fonts.add(face);
    fontFaces[id] = face.family;
    return true;
  }

  function cropTo([x, y, w, h], ratio, side = 0.5) {
    const crop = w / h > ratio ? [x + (w - h * ratio) * side, y, h * ratio, h] : [x, y + (h - w / ratio) / 2, w, w / ratio];
    return crop.map((value) => 2 * Math.floor(value / 2));
  }

  function faceLayout(face, scene, sourceW, sourceH) {
    const { width, height, face_limits: [least, most] } = scene;
    if (!face?.on || !face.box || height <= width || !sourceW) return null;
    const { box, game, split } = face;
    const area = [box[0] * sourceW, box[1] * sourceH, box[2] * sourceW, box[3] * sourceH];
    const top = 2 * Math.floor((split ? split * height : clamp(width * area[3] / area[2], least * height, most * height)) / 2);
    const baseGame = cropTo([0, 0, sourceW, sourceH], width / (height - top), game / 100);
    const fz = scene.frame_zoom;
    const fzScale = fz && fz.scale > 1.005 ? clamp(fz.scale, 1, 3) : 1;
    let gameRect = baseGame;
    if (fzScale > 1.005) {
      const [gx, gy, gw, gh] = baseGame;
      const zw = gw / fzScale;
      const zh = gh / fzScale;
      gameRect = [gx + (gw - zw) * clamp(fz.x ?? 0.5, 0, 1), gy + (gh - zh) * clamp(fz.y ?? 0.5, 0, 1), zw, zh];
    }
    return { top, face: cropTo(area, width / top), game: gameRect };
  }

  function zoomView(zooms, time, limits, sourceW, sourceH, frameZoom) {
    const fzScale = frameZoom && frameZoom.scale > 1.005 ? clamp(frameZoom.scale, 1, 3) : 1;
    const bw = sourceW / fzScale;
    const bh = sourceH / fzScale;
    const bx = (sourceW - bw) * clamp(frameZoom?.x ?? 0.5, 0, 1);
    const by = (sourceH - bh) * clamp(frameZoom?.y ?? 0.5, 0, 1);
    const zoom = (zooms || []).find((z) => time >= z.start && time <= z.end);
    if (!zoom) return [bx, by, bw, bh];
    let part = 1;
    if (zoom.kind === 'out') {
      part = zoom.smooth ? clamp((zoom.end - time) / Math.max(0.05, zoom.end - zoom.start), 0, 1) : 1;
    } else {
      const ramp = zoom.smooth ? Math.min(limits.ramp, (zoom.end - zoom.start) / 3) : 0.001;
      part = clamp(Math.min(time - zoom.start, zoom.end - time) / ramp, 0, 1);
    }
    const size = 1 / (1 + (zoom.amount - 1) * part * part * (3 - 2 * part));
    return [bx + clamp(zoom.x - size / 2, 0, 1 - size) * bw, by + clamp(zoom.y - size / 2, 0, 1 - size) * bh, size * bw, size * bh];
  }

  function captionFont(scene, scale) {
    const em = scene.style.size * scale / ARIAL_LINE;
    const family = fontFaces[scene.style.font];
    const font = family && scene.fonts.find((item) => item.id === scene.style.font);
    return {
      css: font ? `${em}px "${family}", Arial, sans-serif` : `bold ${em}px Arial, sans-serif`,
      size: em * (font ? font.line : ARIAL_LINE),
      descent: em * (font ? font.descent : ARIAL_DESCENT),
    };
  }

  function wrapLines(ctx, text, limit) {
    const words = String(text).split(' ');
    const width = (from, to) => {
      const { actualBoundingBoxLeft: left, actualBoundingBoxRight: right } = ctx.measureText(words.slice(from, to).join(' '));
      return left + right;
    };
    const starts = new Set();
    let start = 0;
    for (let i = 1; i < words.length; i++) {
      if (width(start, i + 1) < limit) continue;
      starts.add(i);
      start = i;
    }
    for (let round = 0, again = starts.size > 0; again && round < words.length; round++) {
      again = false;
      const marks = [0, ...[...starts].sort((a, b) => a - b), words.length];
      for (let i = 2; i < marks.length; i++) {
        const [first, second, end] = marks.slice(i - 2, i + 1);
        const last = second - 1;
        if (last <= first) continue;
        const difference = (at) => Math.abs(width(first, at) - width(at, end));
        if (difference(last) >= difference(second)) continue;
        starts.delete(second);
        starts.add(last);
        marks[i - 1] = last;
        again = true;
      }
    }
    const marks = [0, ...[...starts].sort((a, b) => a - b), words.length];
    return marks.slice(1).map((end, i) => words.slice(marks[i], end).join(' '));
  }

  function subtitleFall(scene, burst) {
    const still = { alpha: 1, shift: 0 };
    if (!scene.playing) return still;
    const { seconds, share } = scene.fall;
    const limit = (burst.end - burst.start) * share;
    const fallIn = Math.min(seconds[scene.style.fall_in], limit);
    const fallOut = Math.min(seconds[scene.style.fall_out], limit);
    const entered = scene.time - burst.start;
    const left = burst.end - scene.time;
    if (entered < fallIn) return { alpha: Math.max(0, entered / fallIn), shift: entered / fallIn - 1 };
    if (left < fallOut) return { alpha: Math.max(0, left / fallOut), shift: 1 - left / fallOut };
    return still;
  }

  function drawSubtitle(ctx, scene, scale, width, height) {
    const { captions, time, style } = scene;
    const burst = captions.find((c) => !c.hidden && time >= c.start && time < c.end);
    if (!burst) return;
    const { css, size, descent } = captionFont(scene, scale);
    const fall = subtitleFall(scene, burst);
    const shift = fall.shift * Math.round(scene.fall.distance * scene.height / FRAME_HEIGHT) * scale;
    const margin = scene.height === FRAME_HEIGHT ? scene.margin : Math.max(40, Math.round(scene.margin * scene.height / FRAME_HEIGHT));
    ctx.font = css;
    ctx.globalAlpha = fall.alpha;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'alphabetic';
    ctx.lineJoin = 'round';
    ctx.lineWidth = 2 * scene.outlines[style.outline] * scale;
    ctx.strokeStyle = '#000';
    const words = String(burst.text).split(' ');
    const lines = wrapLines(ctx, burst.text, width - 40 * scale);
    const cstyle = style.caption_style || 'classic';
    const spoken = !style.highlight || burst.words?.length !== words.length ? -1 : Math.max(0, burst.words.findLastIndex((at) => at <= time));
    let first = 0;
    lines.forEach((line, i) => {
      const y = height - margin * scale + shift - descent - (lines.length - 1 - i) * size;
      const lineW = ctx.measureText(line).width;
      if (cstyle === 'box') {
        const padX = 14 * scale;
        const padY = 8 * scale;
        const bx = width / 2 - lineW / 2 - padX;
        const by = y - size + descent - padY * 0.25;
        const bw = lineW + padX * 2;
        const bh = size + padY * 0.75;
        const rad = 10 * scale;
        ctx.save();
        ctx.fillStyle = 'rgba(0, 0, 0, 0.62)';
        ctx.beginPath();
        ctx.roundRect(bx, by, bw, bh, rad);
        ctx.fill();
        ctx.restore();
      }
      if (spoken < 0) {
        if (cstyle !== 'box') ctx.strokeText(line, width / 2, y);
        ctx.fillStyle = style.color;
        ctx.fillText(line, width / 2, y);
        return;
      }
      const parts = line.split(' ');
      const left = width / 2 - lineW / 2;
      ctx.textAlign = 'left';
      parts.forEach((part, index) => {
        const before = parts.slice(0, index).map((word) => `${word} `).join('');
        const isSpoken = first + index === spoken;
        const px = left + ctx.measureText(before).width;
        if (cstyle === 'pop' && isSpoken) {
          const pw = ctx.measureText(part).width;
          ctx.save();
          ctx.translate(px + pw / 2, y - size * 0.3);
          ctx.scale(1.12, 1.12);
          ctx.textAlign = 'center';
          ctx.strokeText(part, 0, size * 0.3);
          ctx.fillStyle = style.highlight;
          ctx.fillText(part, 0, size * 0.3);
          ctx.restore();
        } else {
          if (cstyle !== 'box') ctx.strokeText(part, px, y);
          ctx.fillStyle = isSpoken ? style.highlight : style.color;
          ctx.fillText(part, px, y);
        }
      });
      ctx.textAlign = 'center';
      first += parts.length;
    });
    ctx.globalAlpha = 1;
  }

  function hookAlpha(hook, time, fade) {
    const start = Number(hook.start || 0);
    if (time < start) return 0;
    if (!hook.seconds || time < start + hook.seconds) return 1;
    return Math.max(0, 1 - (time - start - hook.seconds) / fade);
  }

  function hookBox(scene, hook) {
    if (!hook?.image) return null;
    const { img, pad } = hook.image;
    const x = hook.x !== undefined && hook.x !== null ? Math.round(hook.x * scene.width - img.width / 2) : (scene.width - img.width) / 2;
    return { x, y: Math.round(hook.top * scene.height / FRAME_HEIGHT) - pad, w: img.width, h: img.height };
  }

  function drawImages(ctx, scene, width, height) {
    const list = scene.images || [];
    const at = scene.imageTime ?? scene.time;
    for (const item of list) {
      if (!item?.img || at < item.start || at > item.end) continue;
      const nw = item.img.naturalWidth;
      const nh = item.img.naturalHeight;
      const cl = clamp(item.crop_l || 0, 0, 0.45);
      const cr = clamp(item.crop_r || 0, 0, 0.45);
      const ct = clamp(item.crop_t || 0, 0, 0.45);
      const cb = clamp(item.crop_b || 0, 0, 0.45);
      const sx = nw * cl;
      const sy = nh * ct;
      const sw = Math.max(1, nw * (1 - cl - cr));
      const sh = Math.max(1, nh * (1 - ct - cb));
      const w = Math.max(8, Math.round((item.scale || 0.35) * width));
      const h = item.scale_y > 0 ? Math.max(8, Math.round(item.scale_y * height)) : Math.max(8, Math.round(w * (sh / sw)));
      const cx = item.x * width;
      const cy = item.y * height;
      const rad = ((item.rotate || 0) * Math.PI) / 180;
      ctx.save();
      ctx.translate(cx, cy);
      if (rad) ctx.rotate(rad);
      ctx.drawImage(item.img, sx, sy, sw, sh, -w / 2, -h / 2, w, h);
      if (item.selected) {
        ctx.strokeStyle = '#FCEE0A';
        ctx.lineWidth = Math.max(2, Math.round(width / 360));
        ctx.strokeRect(-w / 2, -h / 2, w, h);
        const hs = Math.max(6, Math.round(width / 90));
        ctx.fillStyle = '#FCEE0A';
        for (const [hx, hy] of [[-w / 2, -h / 2], [0, -h / 2], [w / 2, -h / 2], [-w / 2, 0], [w / 2, 0], [-w / 2, h / 2], [0, h / 2], [w / 2, h / 2]]) {
          ctx.fillRect(hx - hs / 2, hy - hs / 2, hs, hs);
        }
      }
      ctx.restore();
    }
  }

  function drawHook(ctx, scene, scale) {
    const box = hookBox(scene, scene.hook);
    const alpha = box ? hookAlpha(scene.hook, scene.hookTime, scene.hook_fade) : 0;
    if (!alpha) return;
    const w = box.w * scale;
    const h = box.h * scale;
    const cx = box.x * scale + w / 2;
    const cy = box.y * scale + h / 2;
    const rad = ((scene.hook?.rotate || 0) * Math.PI) / 180;
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.translate(cx, cy);
    if (rad) ctx.rotate(rad);
    ctx.drawImage(scene.hook.image.img, -w / 2, -h / 2, w, h);
    if (scene.hook?.selected) {
      ctx.strokeStyle = '#FCEE0A';
      ctx.lineWidth = Math.max(2, Math.round(scene.width * scale / 360));
      ctx.strokeRect(-w / 2, -h / 2, w, h);
      const hs = Math.max(6, Math.round(scene.width * scale / 90));
      ctx.fillStyle = '#FCEE0A';
      for (const [hx, hy] of [[-w / 2, -h / 2], [w / 2, -h / 2], [-w / 2, h / 2], [w / 2, h / 2]]) {
        ctx.fillRect(hx - hs / 2, hy - hs / 2, hs, hs);
      }
    }
    ctx.restore();
  }

  function drawFrame(canvas, v, scene) {
    if (v.readyState < 2 || !v.videoWidth) return false;
    const plain = !!scene.plain;
    const frameW = plain ? v.videoWidth : scene.width;
    const frameH = plain ? v.videoHeight : scene.height;
    const scale = Math.min(1, MOST_PIXELS / Math.max(frameW, frameH));
    const width = Math.round(frameW * scale);
    const height = Math.round(frameH * scale);
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }
    const ctx = canvas.getContext('2d');
    const layout = plain ? null : faceLayout(scene.face, scene, v.videoWidth, v.videoHeight);
    const view = plain || layout ? [0, 0, v.videoWidth, v.videoHeight] : zoomView(scene.zooms, scene.time, scene.zoom_limits, v.videoWidth, v.videoHeight, scene.frame_zoom);
    const place = (ratio, grow = 0) => {
      const w = v.videoWidth * ratio + grow * 2;
      const h = v.videoHeight * ratio + grow * 2;
      ctx.drawImage(v, ...view, (width - w) / 2, (height - h) / 2, w, h);
    };
    const fit = Math.min(width / v.videoWidth, height / v.videoHeight);
    const fill = Math.max(width / v.videoWidth, height / v.videoHeight);
    ctx.filter = 'none';
    ctx.fillStyle = '#000';
    ctx.fillRect(0, 0, width, height);
    if (layout) {
      const top = layout.top * scale;
      ctx.drawImage(v, ...layout.face, 0, 0, width, top);
      const [gx, gy, gw, gh] = layout.game;
      const [zx, zy, zw, zh] = zoomView(scene.zooms, scene.time, scene.zoom_limits, gw, gh, null);
      ctx.drawImage(v, gx + zx, gy + zy, zw, zh, 0, top, width, height - top);
    } else if (plain) {
      place(fit);
    } else if (scene.background === 'none') {
      place(fill);
    } else {
      if (scene.background === 'blur' && fill > fit * 1.001) {
        const blur = 20 * scale;
        ctx.filter = `blur(${blur}px)`;
        place(fill, blur * 2);
        ctx.filter = 'none';
      }
      place(fit);
    }
    if (!plain) {
      drawImages(ctx, scene, width, height);
      drawSubtitle(ctx, scene, scale, width, height);
      drawHook(ctx, scene, scale);
    }
    return true;
  }

  function clock(seconds, tenths = false) {
    const total = Math.max(0, Number(seconds) || 0);
    const whole = Math.floor(total);
    const hours = Math.floor(whole / 3600);
    const minutes = Math.floor(whole / 60) % 60;
    const rest = `${String(whole % 60).padStart(2, '0')}${tenths ? `.${Math.floor(total * 10 + 0.001) % 10}` : ''}`;
    return hours ? `${hours}:${String(minutes).padStart(2, '0')}:${rest}` : `${minutes}:${rest}`;
  }

  function createLane(el, { onSeek, onSelect, onChange, onDelete, name }) {
    let length = 1;
    let blocks = [];
    let selected = null;
    let drag = null;
    el.classList.add('lane');
    el.innerHTML = '<div class="lane-blocks"></div><div class="lane-time" aria-hidden="true"></div>';
    const holder = el.querySelector('.lane-blocks');
    const percent = (time) => `${100 * clamp(time / length, 0, 1)}%`;
    const timeAt = (e) => {
      const rect = holder.getBoundingClientRect();
      return clamp((e.clientX - rect.left) / rect.width, 0, 1) * length;
    };

    function place(node, block) {
      node.style.left = percent(block.start);
      node.style.width = `${100 * Math.max(0, Math.min(block.end, length) - block.start) / length}%`;
      node.setAttribute('aria-label', `${name?.(block) || block.label || ''} ${clock(block.start, true)} – ${clock(block.end, true)}`.trim());
    }

    function render(next, total, chosen = null) {
      if (drag) return;
      blocks = next.map((block) => ({ ...block }));
      length = Math.max(0.1, total);
      selected = chosen;
      const focused = holder.contains(document.activeElement) ? document.activeElement.dataset.id : null;
      holder.innerHTML = '';
      blocks.forEach((block) => {
        const node = document.createElement('div');
        node.className = `lane-block ${block.kind || ''} ${block.id === selected ? 'selected' : ''} ${block.fixed ? 'stays' : ''}`;
        node.dataset.id = block.id;
        node.tabIndex = 0;
        node.setAttribute('role', 'button');
        node.innerHTML = block.resize ? '<i data-edge="start"></i><span></span><i data-edge="end"></i>' : '<span></span>';
        node.querySelector('span').textContent = block.label || '';
        place(node, block);
        holder.appendChild(node);
        if (block.id === focused) node.focus();
      });
    }

    function moved(block, part, change) {
      const least = block.least || 0.1;
      const others = block.exclusive ? blocks.filter((other) => other.id !== block.id) : [];
      const floor = Math.max(0, ...others.filter((other) => other.end <= drag.start + 0.001).map((other) => other.end));
      const roof = Math.min(block.open ? Infinity : length, ...others.filter((other) => other.start >= drag.end - 0.001).map((other) => other.start));
      if (part === 'start') return { start: clamp(drag.start + change, floor, drag.end - least), end: drag.end };
      if (part === 'end') return { start: drag.start, end: clamp(drag.end + change, drag.start + least, roof) };
      const size = drag.end - drag.start;
      const start = clamp(drag.start + change, floor, Math.max(floor, block.open ? length - 0.1 : roof - size));
      return { start, end: start + size };
    }

    el.addEventListener('pointerdown', (e) => {
      if (e.button !== 0 || el.classList.contains('off')) return;
      const node = e.target.closest('.lane-block');
      const block = node && blocks.find((item) => String(item.id) === node.dataset.id);
      if (!block || (block.fixed && !e.target.dataset.edge)) {
        drag = { seek: true, selectId: block ? block.id : null };
        if (node) {
          holder.querySelectorAll('.lane-block.selected').forEach((item) => item.classList.remove('selected'));
          node.classList.add('selected');
        }
        onSeek?.(timeAt(e));
      } else {
        drag = { block, node, part: e.target.dataset.edge || 'all', from: timeAt(e), start: block.start, end: block.end, moved: false };
      }
      el.setPointerCapture(e.pointerId);
    });
    el.addEventListener('pointermove', (e) => {
      if (!drag) return;
      if (drag.seek) { onSeek?.(timeAt(e)); return; }
      const change = timeAt(e) - drag.from;
      if (!drag.moved && Math.abs(change) * holder.clientWidth / length < 3) return;
      drag.moved = true;
      Object.assign(drag.block, moved(drag.block, drag.part, change));
      place(drag.node, drag.block);
      onChange?.(drag.block.id, { start: drag.block.start, end: drag.block.end }, false, drag.part);
    });
    const release = () => {
      const done = drag;
      drag = null;
      if (!done) return;
      if (done.selectId !== null && done.selectId !== undefined) { onSelect?.(done.selectId); return; }
      if (!done.block) return;
      onSelect?.(done.block.id);
      if (done.moved) onChange?.(done.block.id, { start: done.block.start, end: done.block.end }, true, done.part);
    };
    el.addEventListener('pointerup', release);
    el.addEventListener('pointercancel', release);
    el.addEventListener('keydown', (e) => {
      const block = blocks.find((item) => String(item.id) === e.target.dataset?.id);
      if (!block || el.classList.contains('off')) return;
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onSelect?.(block.id); return; }
      if (e.key === 'Delete' && onDelete) { e.preventDefault(); onDelete(block.id); return; }
      const step = { ArrowLeft: -0.1, ArrowRight: 0.1 }[e.key];
      if (!step) return;
      e.preventDefault();
      const part = e.shiftKey && block.resize ? 'end' : e.ctrlKey && block.resize ? 'start' : 'all';
      if (block.fixed && part === 'all') return;
      drag = { start: block.start, end: block.end };
      const next = moved(block, part, step);
      drag = null;
      Object.assign(block, next);
      place(e.target, block);
      onChange?.(block.id, next, true, part);
    });

    return {
      render,
      busy: () => !!drag?.block,
      setTime: (time) => { el.querySelector('.lane-time').style.left = percent(time); },
      setOff: (off) => el.classList.toggle('off', off),
    };
  }

  window.romanDraw = { FRAME_HEIGHT, clamp, clock, fontFaces, loadFont, cropTo, faceLayout, zoomView, captionFont, wrapLines, hookAlpha, hookBox, drawFrame, createLane };
})();
