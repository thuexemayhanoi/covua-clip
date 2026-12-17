// 2D broadcast overlay drawn over the WebGL frame: player plates, eval bar (toggleable),
// move banner, subtitles, title cards and analysis panels. Pure function of (hud data, t).
import { clamp, smooth, seg } from './util.js';

const GOLD = '#e8c25e', IVORY = '#f4ecd8', PURPLE = '#b46cff';
const GLYPH = { k: '♚', q: '♛', r: '♜', b: '♝', n: '♞', p: '♟' };

function winProb(cp, mate) {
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
    if (cap) this.caption(cap.text, t, cap);
    if (hud.brand !== false) {
      // bottom-right corner: never collides with the player plates (top) or the move banner (bottom-left)
      g.font = `bold ${Math.round(15 * s)}px "DejaVu Serif"`; g.textAlign = 'right'; g.textBaseline = 'bottom';
      g.fillStyle = 'rgba(232,194,94,0.6)';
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
        g.font = `${Math.round(22 * s)}px "DejaVu Sans"`; g.fillStyle = 'rgba(244,236,216,0.9)';
        g.fillText(tray, side === 'white' ? x + w - 12 * s : x + 12 * s, y + h + 18 * s);
      }
    };
    if (P) { draw((W - w) / 2, 'black'); } else { draw(24 * s, 'white'); draw(W - w - 24 * s, 'black'); }
    if (P) {
      // portrait: white plate sits low (white is nearest the camera)
      const yy = y; // reuse
      const save = y;
      g.save(); g.translate(0, this.H * 0.677 - save); draw((W - w) / 2, 'white'); g.restore();
    }
    if (hud.event) {
      g.font = `${Math.round(18 * s)}px "DejaVu Serif"`; g.textAlign = 'center'; g.textBaseline = 'top';
      g.fillStyle = 'rgba(244,236,216,0.85)';
      g.fillText(hud.event, W / 2, (P ? 30 : 30) * s);
    }
  }

  evalBar(t) {
    const g = this.g, s = this.s, H = this.H;
    const e = lastBefore(this.hud.evals, t);
    if (!e) return;
    const prev = (this.hud.evals || []).filter(x => x.t <= t).slice(-2)[0] || e;
    const k = smooth(seg(t, e.t, e.t + 0.6));
    const p = winProb(prev.cp, prev.mate) * (1 - k) + winProb(e.cp, e.mate) * k;
    const label = e.mate !== null && e.mate !== undefined ? `M${Math.abs(e.mate)}` : (Math.abs(e.cp) / 100).toFixed(1);
    if (this.portrait) {             // horizontal bar under the black plate: White fills from the left
      const bx = 140 * s, by = 176 * s, bw = this.W - 280 * s, bh = 16 * s;
      roundRect(g, bx - 3 * s, by - 3 * s, bw + 6 * s, bh + 6 * s, 6 * s); g.fillStyle = 'rgba(0,0,0,0.55)'; g.fill();
      g.fillStyle = '#2a2230'; g.fillRect(bx, by, bw, bh);
      g.fillStyle = '#f1e6c8'; g.fillRect(bx, by, bw * p, bh);
      g.fillStyle = GOLD; g.fillRect(bx + bw / 2 - 1 * s, by, 2 * s, bh);
      g.font = `bold ${Math.round(18 * s)}px "DejaVu Sans"`; g.textBaseline = 'middle';
      g.textAlign = p >= 0.5 ? 'right' : 'left'; g.fillStyle = 'rgba(244,236,216,0.95)';
      g.fillText(label, p >= 0.5 ? bx - 10 * s : bx + bw + 10 * s, by + bh / 2);
      return;
    }
    const x = 22 * this.s, y = 140 * s, w = 26 * s, h = 640 * s;
    roundRect(g, x - 3 * s, y - 3 * s, w + 6 * s, h + 6 * s, 6 * s); g.fillStyle = 'rgba(0,0,0,0.55)'; g.fill();
    g.fillStyle = '#2a2230'; g.fillRect(x, y, w, h);
    g.fillStyle = '#f1e6c8'; g.fillRect(x, y + h * (1 - p), w, h * p);
    g.fillStyle = GOLD; g.fillRect(x, y + h / 2 - 1 * s, w, 2 * s);
    g.font = `bold ${Math.round(15 * s)}px "DejaVu Sans"`; g.textAlign = 'center'; g.textBaseline = 'middle';
    const white = p >= 0.5;
    g.fillStyle = white ? '#3a2408' : '#f0e0ff';
    g.fillText(label, x + w / 2, white ? y + h - 14 * s : y + 14 * s);
  }

  moveBanner(t) {
    const m = lastBefore(this.hud.moves, t);
    if (!m || t - m.t > (m.hold || 4.5)) return;
    const g = this.g, s = this.s, W = this.W, H = this.H;
    const a = clamp((t - m.t) / 0.25) * clamp(((m.hold || 4.5) - (t - m.t)) / 0.4);
    g.save(); g.globalAlpha = a;
    g.font = `bold ${Math.round(34 * s)}px "DejaVu Serif"`;
    const text = m.text;
    const sub = m.sub || '';
    g.font = `bold ${Math.round(34 * s)}px "DejaVu Serif"`;
    const w1 = g.measureText(text).width;
    g.font = `${Math.round(20 * s)}px "DejaVu Sans"`;
    const w2 = g.measureText(sub).width;
    const w = Math.max(w1, w2) + 60 * s, h = (sub ? 92 : 62) * s;
    const x = this.portrait ? (W - w) / 2 : 70 * s, y = this.portrait ? H * 0.612 : H - h - 170 * s;
    roundRect(g, x, y, w, h, 10 * s);
    g.fillStyle = m.color === 'b' ? 'rgba(40,14,60,0.85)' : 'rgba(54,36,10,0.85)'; g.fill();
    g.strokeStyle = m.color === 'b' ? PURPLE : GOLD; g.lineWidth = 2 * s; g.stroke();
    g.textAlign = 'left'; g.textBaseline = 'top';
    g.fillStyle = IVORY; g.font = `bold ${Math.round(34 * s)}px "DejaVu Serif"`;
    g.fillText(text, x + 30 * s, y + 12 * s);
    if (sub) { g.fillStyle = m.color === 'b' ? '#d8b4ff' : '#f2d58a'; g.font = `${Math.round(20 * s)}px "DejaVu Sans"`; g.fillText(sub, x + 30 * s, y + 56 * s); }
    g.restore();
  }

  panel(p, t) {
    const g = this.g, s = this.s, W = this.W, H = this.H;
    const a = clamp((t - p.t0) / 0.3) * clamp((p.t1 - t) / 0.3);
    g.save(); g.globalAlpha = a;
    const w = (this.portrait ? 900 : 560) * s;
    const lines = p.lines || [];
    const h = (70 + lines.length * 40) * s;
    const x = this.portrait ? (W - w) / 2 : W - w - 40 * s, y = this.portrait ? H * 0.835 : 150 * s;
    roundRect(g, x, y, w, h, 12 * s); g.fillStyle = 'rgba(12,10,16,0.82)'; g.fill();
    g.strokeStyle = GOLD; g.lineWidth = 2 * s; g.stroke();
    g.textAlign = 'left'; g.textBaseline = 'top';
    g.fillStyle = GOLD; g.font = `bold ${Math.round(24 * s)}px "DejaVu Serif"`;
    g.fillText(p.title || '', x + 24 * s, y + 18 * s);
    g.font = `${Math.round(21 * s)}px "DejaVu Sans"`;
    lines.forEach((ln, i) => { g.fillStyle = ln.color || IVORY; g.fillText(ln.text ?? ln, x + 24 * s, y + (62 + i * 40) * s); });
    g.restore();
  }

  title(e, t) {
    const g = this.g, s = this.s, W = this.W, H = this.H;
    const a = clamp((t - e.t0) / 0.5) * clamp((e.t1 - t) / 0.5);
    g.save(); g.globalAlpha = a;
    if (e.full) { g.fillStyle = 'rgba(0,0,0,0.45)'; g.fillRect(0, 0, W, H); }
    g.textAlign = 'center'; g.textBaseline = 'middle';
    const size = (e.size || (this.portrait ? 76 : 88)) * s;
    g.font = `bold ${Math.round(size)}px "DejaVu Serif"`;
    const lines = wrap(g, e.title, W * 0.86);
    const y0 = (e.y ?? 0.42) * H - (lines.length - 1) * size * 0.6;
    lines.forEach((ln, i) => {
      g.lineWidth = 8 * s; g.strokeStyle = 'rgba(20,10,0,0.85)'; g.strokeText(ln, W / 2, y0 + i * size * 1.15);
      const gr = g.createLinearGradient(0, y0 + i * size * 1.15 - size / 2, 0, y0 + i * size * 1.15 + size / 2);
      gr.addColorStop(0, '#fff2c0'); gr.addColorStop(0.5, GOLD); gr.addColorStop(1, '#a8771f');
      g.fillStyle = gr; g.fillText(ln, W / 2, y0 + i * size * 1.15);
    });
    if (e.sub) {
      g.font = `${Math.round(size * 0.36)}px "DejaVu Sans"`;
      const sl = wrap(g, e.sub, W * 0.8);
      sl.forEach((ln, i) => {
        const yy = y0 + lines.length * size * 1.1 + 10 * s + i * size * 0.5;
        g.lineWidth = 5 * s; g.strokeStyle = 'rgba(0,0,0,0.8)'; g.strokeText(ln, W / 2, yy);
        g.fillStyle = IVORY; g.fillText(ln, W / 2, yy);
      });
    }
    g.restore();
  }

  caption(text, t, cap) {
    const g = this.g, s = this.s, W = this.W, H = this.H;
    const size = (this.portrait ? 50 : 40) * s;
    g.font = `bold ${Math.round(size)}px "DejaVu Sans"`;
    const lines = wrap(g, text, W * (this.portrait ? 0.86 : 0.72)).slice(0, 3);
    const yBase = this.portrait ? H * 0.745 : H - 60 * s - (lines.length - 1) * size * 1.2;
    g.textAlign = 'center'; g.textBaseline = 'middle';
    lines.forEach((ln, i) => {
      const y = yBase + i * size * 1.2;
      g.lineWidth = 7 * s; g.strokeStyle = 'rgba(0,0,0,0.9)'; g.lineJoin = 'round'; g.strokeText(ln, W / 2, y);
      g.fillStyle = '#ffffff'; g.fillText(ln, W / 2, y);
    });
  }
}
