import { measureCaption } from '../../shared/text-safe.mjs';
// 2D broadcast overlay drawn over the WebGL frame: player plates, eval bar (toggleable),
// move banner, subtitles, title cards and analysis panels. Pure function of (hud data, t).
import { clamp, smooth, seg } from './util.js';

const GOLD = '#e8c25e', IVORY = '#f4ecd8', PURPLE = '#b46cff';
const GLYPH = { k: '♚', q: '♛', r: '♜', b: '♝', n: '♞', p: '♟' };

function winProb(cp, mate, mated) {
  if (mated) return mated === 'w' ? 1 : 0;        // checkmate on the board
  if (mate !== null && mate !== undefined) return mate > 0 ? 1 : 0;
  return 1 / (1 + Math.exp(-0.00368208 * cp));  // logistic map of centipawns (display only)
}

function roundRect(g, x, y, w, h, r) {
  g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r);
  g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
}

function wrap(g, text, maxW) {
  const words = text.split(/\s+/); const lines = []; let cur = '';
  for (const w of words) {
    const test = cur ? cur + ' ' + w : w;
    if (g.measureText(test).width > maxW && cur) { lines.push(cur); cur = w; } else cur = test;
  }
  if (cur) lines.push(cur);
  return lines;
}

// two lines of similar width instead of a long line and an orphan word (captions)
function wrapBalanced(g, text, maxW) {
  const lines = wrap(g, text, maxW);
  if (lines.length !== 2) return lines;
  const words = text.split(/\s+/);
  let best = lines, bestW = Infinity;
  for (let i = 1; i < words.length; i++) {
    const a = words.slice(0, i).join(' '), b = words.slice(i).join(' ');
    const wa = g.measureText(a).width, wb = g.measureText(b).width;
    if (wa <= maxW && wb <= maxW && Math.max(wa, wb) < bestW) { bestW = Math.max(wa, wb); best = [a, b]; }
  }
  return best;
}

function lastBefore(arr, t, key = 't') {
  let r = null;
  for (const e of arr || []) { if (e[key] <= t) r = e; else break; }
  return r;
}

export class HUD {
  constructor(W, H, hud) {
    this.W = W; this.H = H; this.hud = hud || {};
    this.portrait = H > W;
    this.canvas = document.createElement('canvas');
    this.canvas.width = W; this.canvas.height = H;
    this.g = this.canvas.getContext('2d');
    this.s = this.portrait ? W / 1080 : H / 1080;  // UI scale
  }

  compose(glCanvas, t) {
    const g = this.g, W = this.W, H = this.H, s = this.s, hud = this.hud;
    g.drawImage(glCanvas, 0, 0, W, H);
    // gentle cinematic vignette
    const vg = g.createRadialGradient(W / 2, H / 2, Math.min(W, H) * 0.35, W / 2, H / 2, Math.max(W, H) * 0.75);
    vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, 'rgba(0,0,0,0.35)');
    g.fillStyle = vg; g.fillRect(0, 0, W, H);
    const fade = hud.fade || [];
    const title = (hud.titles || []).find(e => t >= e.t0 && t <= e.t1);
    const hideChrome = title && title.full;
    if (!hideChrome && hud.plates !== false) this.plates(t);
    if (!hideChrome && hud.evalbar) this.evalBar(t);
    if (!hideChrome) this.moveBanner(t);
    const panel = (hud.panels || []).find(e => t >= e.t0 && t <= e.t1);
    if (panel) this.panel(panel, t);
    if (title) this.title(title, t);
    const cap = (hud.captions || []).find(e => t >= e.t0 && t <= e.t1);
    this.captionQa = null;
    this.captionExpected = Boolean(cap);
    if (cap) this.caption(cap.text, t, cap);
    if (hud.brand !== false) {
      // bottom-right corner: never collides with the player plates (top) or the move banner (bottom-left)
      g.font = `bold ${Math.round(20 * s)}px "DejaVu Serif"`; g.textAlign = 'right'; g.textBaseline = 'bottom';
      g.lineJoin = 'round'; g.lineWidth = 4 * s; g.strokeStyle = 'rgba(0,0,0,0.6)';
      g.strokeText('ĐẤU TRƯỜNG CỜ VUA 3D', W - 22 * s, H - (this.portrait ? 30 : 14) * s);
      g.fillStyle = 'rgba(240,204,104,0.9)';
      g.fillText('ĐẤU TRƯỜNG CỜ VUA 3D', W - 22 * s, H - (this.portrait ? 30 : 14) * s);
    }
    for (const f of fade) {           // fades to/from black
      if (t >= f.t0 && t <= f.t1) {
        const a = f.dir === 'in' ? 1 - smooth(seg(t, f.t0, f.t1)) : smooth(seg(t, f.t0, f.t1));
        g.fillStyle = `rgba(0,0,0,${a})`; g.fillRect(0, 0, W, H);
      }
    }
    return this.canvas;
  }

  plates(t) {
    const g = this.g, s = this.s, hud = this.hud, W = this.W;
    const P = this.portrait;
    const w = (P ? 470 : 520) * s, h = 76 * s, y = (P ? 70 : 22) * s;
    const caps = lastBefore(hud.material, t) || { w: '', b: '' };
    const draw = (x, side) => {
      const info = hud[side] || {};
      const grad = g.createLinearGradient(x, y, x + w, y);
      if (side === 'white') { grad.addColorStop(0, 'rgba(60,40,12,0.88)'); grad.addColorStop(1, 'rgba(25,18,8,0.72)'); }
      else { grad.addColorStop(0, 'rgba(26,12,40,0.72)'); grad.addColorStop(1, 'rgba(46,18,70,0.88)'); }
      roundRect(g, x, y, w, h, 12 * s); g.fillStyle = grad; g.fill();
      g.lineWidth = 2 * s; g.strokeStyle = side === 'white' ? GOLD : PURPLE; g.stroke();
      const ex = side === 'white' ? x + 40 * s : x + w - 40 * s;
      g.beginPath(); g.arc(ex, y + h / 2, 26 * s, 0, Math.PI * 2);
      g.fillStyle = side === 'white' ? '#d8a945' : '#3b1452'; g.fill();
      g.strokeStyle = side === 'white' ? '#fff3c4' : '#d8b4ff'; g.stroke();
      g.fillStyle = side === 'white' ? '#3a2408' : '#f0e0ff';
      g.font = `${Math.round(30 * s)}px "DejaVu Sans"`; g.textAlign = 'center'; g.textBaseline = 'middle';
      g.fillText(side === 'white' ? '♔' : '♚', ex, y + h / 2 + 2 * s);
      const tx = side === 'white' ? x + 80 * s : x + w - 80 * s;
      g.textAlign = side === 'white' ? 'left' : 'right';
      g.fillStyle = IVORY; g.font = `bold ${Math.round(26 * s)}px "DejaVu Sans"`;
      g.fillText(info.name || '', tx, y + 28 * s);
      g.fillStyle = side === 'white' ? '#f2d58a' : '#d8b4ff'; g.font = `${Math.round(17 * s)}px "DejaVu Sans"`;
      g.fillText(info.sub || '', tx, y + 55 * s);
      const tray = side === 'white' ? caps.w : caps.b;
      if (tray) {
        // landscape: chip under the plate; portrait: chip to the right of the plate (above/below are taken
        // by the eval bar, the move banner and the captions)
        let fs = 30 * s;
        g.font = `${Math.round(fs)}px "DejaVu Sans"`; g.textBaseline = 'middle';
        const room = P ? W - (x + w) - 20 * s : w;
        while (g.measureText(tray).width + 20 * s > room && fs > 14 * s) { fs -= 2 * s; g.font = `${Math.round(fs)}px "DejaVu Sans"`; }
        const tw = g.measureText(tray).width + 20 * s, th = fs + 10 * s;
        const tx2 = P ? x + w + 10 * s : (side === 'white' ? x + w - tw : x);
        const ty2 = P ? y + (h - th) / 2 : y + h + 4 * s;
        roundRect(g, tx2, ty2, tw, th, 8 * s); g.fillStyle = 'rgba(10,8,14,0.7)'; g.fill();
        g.fillStyle = '#f4ecd8'; g.textAlign = 'left';
        g.fillText(tray, tx2 + 10 * s, ty2 + th / 2 + 1 * s);
      }
    };
    if (P) { draw((W - w) / 2, 'black'); } else { draw(24 * s, 'white'); draw(W - w - 24 * s, 'black'); }
    if (P) {
      // portrait: white plate sits low (white is nearest the camera)
      const yy = y; // reuse
      const save = y;
      g.save(); g.translate(0, this.H * 0.677 - save); draw((W - w) / 2, 'white'); g.restore();
    }
    // a top-centre title box takes the event line's place while it is on screen (cross-fade, no overlap)
    const pill = (hud.titles || []).find(e => e.pill && t >= e.t0 && t <= e.t1);
    const evA = pill ? 1 - clamp((t - pill.t0) / 0.3) * clamp((pill.t1 - t) / 0.3) : 1;
    if (hud.event && evA > 0.01) {
      g.save(); g.globalAlpha *= evA;
      g.font = `bold ${Math.round(24 * s)}px "DejaVu Serif"`; g.textAlign = 'center'; g.textBaseline = 'top';
      g.lineJoin = 'round'; g.lineWidth = 5 * s; g.strokeStyle = 'rgba(0,0,0,0.7)';
      g.strokeText(hud.event, W / 2, (P ? 26 : 28) * s);
      g.fillStyle = '#f4ecd8';
      g.fillText(hud.event, W / 2, (P ? 26 : 28) * s);
      g.restore();
    }
  }

  evalBar(t) {
    const g = this.g, s = this.s, H = this.H;
    const e = lastBefore(this.hud.evals, t);
    if (!e) return;
    const prev = (this.hud.evals || []).filter(x => x.t <= t).slice(-2)[0] || e;
    const k = smooth(seg(t, e.t, e.t + 0.6));
    const p = winProb(prev.cp, prev.mate, prev.mated) * (1 - k) + winProb(e.cp, e.mate, e.mated) * k;
    // mate counts are moves left for the mating side after this ply; '#' once mate is on the board
    const label = e.mated ? (e.mated === 'w' ? '1-0' : '0-1') : e.mate !== null && e.mate !== undefined ? `M${Math.abs(e.mate)}` : (Math.abs(e.cp) / 100).toFixed(1);
    if (this.portrait) {             // horizontal bar under the black plate: White fills from the left
      const bx = 150 * s, by = 158 * s, bw = this.W - 300 * s, bh = 16 * s;
      roundRect(g, bx - 3 * s, by - 3 * s, bw + 6 * s, bh + 6 * s, 6 * s); g.fillStyle = 'rgba(0,0,0,0.55)'; g.fill();
      g.fillStyle = '#2a2230'; g.fillRect(bx, by, bw, bh);
      g.fillStyle = '#f1e6c8'; g.fillRect(bx, by, bw * p, bh);
      g.fillStyle = GOLD; g.fillRect(bx + bw / 2 - 1 * s, by, 2 * s, bh);
      g.font = `bold ${Math.round(24 * s)}px "DejaVu Sans"`; g.textBaseline = 'middle'; g.textAlign = 'center';
      const cw = Math.max(64 * s, g.measureText(label).width + 18 * s), ch = 34 * s;
      const cx = p >= 0.5 ? bx - 12 * s - cw / 2 : bx + bw + 12 * s + cw / 2;
      roundRect(g, cx - cw / 2, by + bh / 2 - ch / 2, cw, ch, 8 * s);
      g.fillStyle = p >= 0.5 ? '#f1e6c8' : '#2a1640'; g.fill();
      g.strokeStyle = p >= 0.5 ? GOLD : PURPLE; g.lineWidth = 2 * s; g.stroke();
      g.fillStyle = p >= 0.5 ? '#2a1a06' : '#f4e8ff';
      g.fillText(label, cx, by + bh / 2 + 1 * s);
      return;
    }
    const x = 22 * this.s, y = 140 * s, w = 26 * s, h = 640 * s;
    roundRect(g, x - 3 * s, y - 3 * s, w + 6 * s, h + 6 * s, 6 * s); g.fillStyle = 'rgba(0,0,0,0.55)'; g.fill();
    g.fillStyle = '#2a2230'; g.fillRect(x, y, w, h);
    g.fillStyle = '#f1e6c8'; g.fillRect(x, y + h * (1 - p), w, h * p);
    g.fillStyle = GOLD; g.fillRect(x, y + h / 2 - 1 * s, w, 2 * s);
    g.font = `bold ${Math.round(22 * s)}px "DejaVu Sans"`; g.textAlign = 'center'; g.textBaseline = 'middle';
    const white = p >= 0.5;
    const cw = Math.max(52 * s, g.measureText(label).width + 16 * s);
    roundRect(g, x + w / 2 - cw / 2, y + h + 12 * s, cw, 34 * s, 8 * s);
    g.fillStyle = white ? '#f1e6c8' : '#2a1640'; g.fill();
    g.strokeStyle = white ? GOLD : PURPLE; g.lineWidth = 2 * s; g.stroke();
    g.fillStyle = white ? '#2a1a06' : '#f4e8ff';
    g.fillText(label, x + w / 2, y + h + 29 * s);
  }

  moveBanner(t) {
    const m = lastBefore(this.hud.moves, t);
    if (!m || t - m.t > (m.hold || 4.5)) return;
    const g = this.g, s = this.s, W = this.W, H = this.H;
    const a = clamp((t - m.t) / 0.2) * clamp(((m.hold || 4.5) - (t - m.t)) / 0.2);
    g.save(); g.globalAlpha = a;
    g.font = `bold ${Math.round(34 * s)}px "DejaVu Serif"`;
    const text = m.text;
    const sub = m.sub || '';
    g.font = `bold ${Math.round(34 * s)}px "DejaVu Serif"`;
    const w1 = g.measureText(text).width;
    g.font = `${Math.round(23 * s)}px "DejaVu Sans"`;
    const w2 = g.measureText(sub).width;
    const w = Math.max(w1, w2) + 60 * s, h = (sub ? 92 : 62) * s;
    const x = this.portrait ? (W - w) / 2 : 70 * s, y = this.portrait ? H * 0.612 : H - h - 170 * s;
    roundRect(g, x, y, w, h, 10 * s);
    g.fillStyle = m.color === 'b' ? 'rgba(30,10,46,0.93)' : 'rgba(44,28,8,0.93)'; g.fill();
    g.strokeStyle = m.color === 'b' ? PURPLE : GOLD; g.lineWidth = 2 * s; g.stroke();
    g.textAlign = 'left'; g.textBaseline = 'top';
    g.fillStyle = IVORY; g.font = `bold ${Math.round(34 * s)}px "DejaVu Serif"`;
    g.fillText(text, x + 30 * s, y + 12 * s);
    if (sub) { g.fillStyle = m.color === 'b' ? '#efe0ff' : '#fbe9b8'; g.font = `${Math.round(23 * s)}px "DejaVu Sans"`; g.fillText(sub, x + 30 * s, y + 55 * s); }
    g.restore();
  }

  panel(p, t) {
    const g = this.g, s = this.s, W = this.W, H = this.H;
    // contiguous panels (one per move in 9:16) swap content in place instead of fading out and back in
    const a = (p.fadeIn === false ? 1 : clamp((t - p.t0) / 0.3)) * (p.fadeOut === false ? 1 : clamp((p.t1 - t) / 0.3));
    g.save(); g.globalAlpha = a;
    const w = (this.portrait ? 900 : 440) * s;
    const lines = (p.lines || []).filter((ln) => String(ln.text ?? ln).trim() && !/:\s*$/.test(String(ln.text ?? ln)));
    const h = (66 + lines.length * 38) * s;
    // landscape: tucked against the right edge below the black plate, clear of the board's h-file
    const x = this.portrait ? (W - w) / 2 : W - w - 18 * s, y = this.portrait ? H * 0.855 : 158 * s;
    roundRect(g, x, y, w, h, 12 * s); g.fillStyle = 'rgba(12,10,16,0.82)'; g.fill();
    g.strokeStyle = GOLD; g.lineWidth = 2 * s; g.stroke();
    g.textAlign = 'left'; g.textBaseline = 'top';
    g.fillStyle = GOLD; g.font = `bold ${Math.round(24 * s)}px "DejaVu Serif"`;
    g.fillText(p.title || '', x + 24 * s, y + 18 * s);
    g.font = `${Math.round(21 * s)}px "DejaVu Sans"`;
    lines.forEach((ln, i) => {
      g.fillStyle = ln.color === '#9ee8ff' ? '#c4f2ff' : (ln.color || IVORY);
      let txt = String(ln.text ?? ln);
      while (g.measureText(txt).width > w - 44 * s && txt.includes(' ')) txt = txt.slice(0, txt.lastIndexOf(' '));
      g.fillText(txt, x + 22 * s, y + (62 + i * 40) * s);
    });
    g.restore();
  }

  title(e, t) {
    const g = this.g, s = this.s, W = this.W, H = this.H;
    const a = clamp((t - e.t0) / 0.3) * clamp((e.t1 - t) / 0.3);   // crisp reveal: a paused frame shows the card, not a ghost of it
    g.save(); g.globalAlpha = a;
    if (e.full) { g.fillStyle = 'rgba(0,0,0,0.45)'; g.fillRect(0, 0, W, H); }
    g.textAlign = 'center'; g.textBaseline = 'middle';
    if (e.pill) { this.pillTitle(e); g.restore(); return; }
    const size = (e.size || (this.portrait ? 76 : 88)) * s;
    g.font = `bold ${Math.round(size)}px "DejaVu Serif"`;
    const lines = wrap(g, e.title, W * 0.86);
    const SUB_K = 0.42;   // subtitle size relative to the title
    const y0 = (e.y ?? 0.42) * H - (lines.length - 1) * size * 0.6;
    if (!e.full) {                     // dark band behind the title so it reads over any background
      g.font = `${Math.round(size * SUB_K)}px "DejaVu Sans"`;
      const subN = e.sub ? wrap(g, e.sub, W * 0.8).length : 0;
      g.font = `bold ${Math.round(size)}px "DejaVu Serif"`;
      const top = y0 - size * 0.75, bot = y0 + (lines.length - 1) * size * 1.15 + size * 0.7 + (subN ? 14 * s + subN * size * 0.55 : 0);
      const band = g.createLinearGradient(0, top, 0, bot);
      band.addColorStop(0, 'rgba(8,6,4,0)'); band.addColorStop(0.15, 'rgba(8,6,4,0.8)');
      band.addColorStop(0.85, 'rgba(8,6,4,0.8)'); band.addColorStop(1, 'rgba(8,6,4,0)');
      g.fillStyle = band; g.fillRect(0, top, W, bot - top);
    }
    lines.forEach((ln, i) => {
      g.lineWidth = 8 * s; g.strokeStyle = 'rgba(20,10,0,0.85)'; g.strokeText(ln, W / 2, y0 + i * size * 1.15);
      const gr = g.createLinearGradient(0, y0 + i * size * 1.15 - size / 2, 0, y0 + i * size * 1.15 + size / 2);
      gr.addColorStop(0, '#fff2c0'); gr.addColorStop(0.5, GOLD); gr.addColorStop(1, '#a8771f');
      g.fillStyle = gr; g.fillText(ln, W / 2, y0 + i * size * 1.15);
    });
    if (e.sub) {
      g.font = `${Math.round(size * SUB_K)}px "DejaVu Sans"`;
      const sl = wrap(g, e.sub, W * 0.8);
      sl.forEach((ln, i) => {
        const yy = y0 + lines.length * size * 1.1 + 10 * s + i * size * 0.55;
        g.lineWidth = 5 * s; g.strokeStyle = 'rgba(0,0,0,0.8)'; g.strokeText(ln, W / 2, yy);
        g.fillStyle = IVORY; g.fillText(ln, W / 2, yy);
      });
    }
    g.restore();
  }

  // landscape title card that keeps the whole board visible: a compact box at the top centre, between the two
  // player plates (QA vision flagged full-width bands over the middle ranks). Text shrinks to fit the gap.
  pillTitle(e) {
    const g = this.g, s = this.s, W = this.W, H = this.H;
    const gap = W - 2 * (24 + 520 + 18) * s, pad = 26 * s;
    let size = (e.size || 56) * s;
    g.font = `bold ${Math.round(size)}px "DejaVu Serif"`;
    while (g.measureText(e.title).width > gap - 2 * pad && size > 30 * s) { size -= 2 * s; g.font = `bold ${Math.round(size)}px "DejaVu Serif"`; }
    let sub = size * 0.5;
    const subFont = () => `${Math.round(sub)}px "DejaVu Sans"`;
    g.font = subFont();
    while (e.sub && g.measureText(e.sub).width > gap - 2 * pad && sub > 18 * s) { sub -= 1 * s; g.font = subFont(); }
    const sw = e.sub ? g.measureText(e.sub).width : 0;
    g.font = `bold ${Math.round(size)}px "DejaVu Serif"`;
    const tw = Math.max(g.measureText(e.title).width, sw);
    const top = (e.y ?? 0.02) * H, cy = top + 12 * s + size * 0.55;
    const bh = 12 * s + size * 1.1 + (e.sub ? sub * 1.35 : 0) + 12 * s;
    roundRect(g, W / 2 - tw / 2 - pad, top, tw + 2 * pad, bh, 14 * s);
    g.fillStyle = 'rgba(10,8,6,0.82)'; g.fill();
    g.lineWidth = 2 * s; g.strokeStyle = 'rgba(232,192,106,0.75)'; g.stroke();
    g.lineWidth = 6 * s; g.strokeStyle = 'rgba(20,10,0,0.85)'; g.strokeText(e.title, W / 2, cy);
    const gr = g.createLinearGradient(0, cy - size / 2, 0, cy + size / 2);
    gr.addColorStop(0, '#fff2c0'); gr.addColorStop(0.5, GOLD); gr.addColorStop(1, '#a8771f');
    g.fillStyle = gr; g.fillText(e.title, W / 2, cy);
    if (e.sub) {
      g.font = subFont();
      const yy = cy + size * 0.55 + sub * 0.75;
      g.lineWidth = 4 * s; g.strokeStyle = 'rgba(0,0,0,0.8)'; g.strokeText(e.sub, W / 2, yy);
      g.fillStyle = IVORY; g.fillText(e.sub, W / 2, yy);
    }
  }

  caption(text, t, cap) {
    const g = this.g, s = this.s, W = this.W, H = this.H;
    const size = (this.portrait ? 56 : 40) * s;
    g.font = `bold ${Math.round(size)}px "DejaVu Sans"`;
    const lines = wrapBalanced(g, text, W * (this.portrait ? 0.88 : 0.72)).slice(0, 3);
    // 9:16: captions sit in the lower third, below the white plate (the space QA vision called empty)
    const yBase = this.portrait ? H * 0.79 : H - 60 * s - (lines.length - 1) * size * 1.2;
    g.textAlign = 'center'; g.textBaseline = 'middle';
    this.captionQa = measureCaption(g, {
      lines, text, width: W, height: H, x: W / 2, y: yBase,
      lineHeight: size * 1.2, pad: 7 * s / 2,
    });
    lines.forEach((ln, i) => {
      const y = yBase + i * size * 1.2;
      g.lineWidth = 7 * s; g.strokeStyle = 'rgba(0,0,0,0.9)'; g.lineJoin = 'round'; g.strokeText(ln, W / 2, y);
      g.fillStyle = '#ffffff'; g.fillText(ln, W / 2, y);
    });
  }
}
