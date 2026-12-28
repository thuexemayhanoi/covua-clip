// V3 broadcast layer: 2D board (centre), match information centre (right), subtitle bar (bottom) and the frame
// around the 3D battle panel (left). Deterministic: window.setup(bc) then window.renderAt(t) -> JPEG data URL.
// Every value shown comes from the plan built by cinematic_engine/broadcast.py (engine analysis, game record,
// verified facts). The 3D layer is rendered separately and composited into `layout.hole` by ffmpeg.
import { pieceImage } from './pieces.js';
import { pieceImage31 } from './pieces31.js';

const THEMES = {
  imperial_gold: {
    name: 'imperial_gold', label: 'Imperial Gold',
    bg: ['#140f08', '#24190b'], panel: 'rgba(28,20,10,0.92)', panelEdge: '#c9a24a', accent: '#e8c46a', accent2: '#b0352b',
    text: '#f3ead6', dim: '#b9a888', light: '#ecd9b0', dark: '#a8763e', boardEdge: '#5a3d17', coord: '#e8d3a2',
    sub: ['#101318', '#1a1f27'], subEdge: '#c9a24a', titleFont: '"DejaVu Serif"',
    pieceW: { light: '#fffaf0', mid: '#efe2c4', dark: '#cdb27c', outline: '#3a2608', detail: '#8a6a32' },
    pieceB: { light: '#5a4f5e', mid: '#2b2430', dark: '#0d0a10', outline: '#e2c27a', detail: '#b8975a' },
  },
  emerald: {
    name: 'emerald', label: 'Emerald Championship',
    bg: ['#04140f', '#0a241b'], panel: 'rgba(6,30,24,0.93)', panelEdge: '#d4b45c', accent: '#e9cf7a', accent2: '#3fbf8f',
    text: '#eef4ee', dim: '#a5c2b4', light: '#efe9d8', dark: '#1f6b55', boardEdge: '#0c3a2d', coord: '#e9dfb8',
    sub: ['#071a15', '#0d2a22'], subEdge: '#d4b45c', titleFont: '"DejaVu Serif"',
    pieceW: { light: '#ffffff', mid: '#f1ecdf', dark: '#cbbf9f', outline: '#1d2a22', detail: '#6d7f70' },
    pieceB: { light: '#4d5552', mid: '#232a28', dark: '#070a09', outline: '#e6cf86', detail: '#b9a467' },
  },
  dark_roman: {
    name: 'dark_roman', label: 'Dark Roman Cinematic',
    bg: ['#0c0b0d', '#1c1716'], panel: 'rgba(20,16,16,0.93)', panelEdge: '#a8783e', accent: '#d9a65a', accent2: '#9c2a2a',
    text: '#f1e7da', dim: '#b3a596', light: '#e6e0d6', dark: '#6f6a66', boardEdge: '#2a2422', coord: '#e0d2bc',
    sub: ['#120f0f', '#1f1918'], subEdge: '#a8783e', titleFont: '"DejaVu Serif"', marble: true,
    pieceW: { light: '#fffdf8', mid: '#efe6d8', dark: '#c9b79c', outline: '#2c2018', detail: '#86705a' },
    pieceB: { light: '#5b4a4e', mid: '#2a2124', dark: '#0b0809', outline: '#e0b46e', detail: '#a88352' },
  },
};

const NAME_VI = { k: 'Vua', q: 'Hậu', r: 'Xe', b: 'Tượng', n: 'Mã', p: 'Tốt' };
const VAL = { p: 1, n: 3, b: 3, r: 5, q: 9, k: 0 };
const LABEL = {
  brilliant: { vi: 'NƯỚC ĐI XUẤT SẮC', sym: '!!', col: '#8e62c9', shape: 'star' },
  great: { vi: 'NƯỚC DUY NHẤT GIỮ THẾ', sym: '!', col: '#3a9a60', shape: 'circle' },
  best: { vi: 'NƯỚC TỐT NHẤT', sym: '★', col: '#3fbf6f', shape: 'circle' },
  excellent: { vi: 'NƯỚC ĐI TỐT', sym: '✓', col: '#3fbf6f', shape: 'circle' },
  good: { vi: 'NƯỚC ĐI ỔN', sym: '✓', col: '#7fb88f', shape: 'circle' },
  book: { vi: 'LÝ THUYẾT', sym: '≡', col: '#8fa3b8', shape: 'square' },
  inaccuracy: { vi: 'THIẾU CHÍNH XÁC', sym: '?!', col: '#b8902c', shape: 'diamond' },
  mistake: { vi: 'SAI LẦM', sym: '?', col: '#c86a2a', shape: 'diamond' },
  blunder: { vi: 'SAI LẦM NGHIÊM TRỌNG', sym: '??', col: '#bf3a3a', shape: 'triangle' },
  mate: { vi: 'CHIẾU HẾT', sym: '#', col: '#8e62c9', shape: 'star' },
};
const ARROW = {
  best: { col: '#46c46e', dash: [], w: 1 },        // green: good alternative
  danger: { col: '#e04848', dash: [], w: 1 },      // red: threat or mistake
  line: { col: '#4aa8ff', dash: [14, 9], w: 0.85 },// blue dashed: analysis variation (not a played move)
  brilliant: { col: '#b67cff', dash: [], w: 1.15 },// purple: exceptional move
};
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ease = (u) => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2);
const FILES = 'abcdefgh';

let S = null;
const STRIP31 = 44;   // V3.1 player strip height (px at 1080p)

function parseFen(fen) {
  const rows = fen.split(' ')[0].split('/');
  const b = {};
  rows.forEach((row, i) => {
    let f = 0;
    for (const ch of row) {
      if (/\d/.test(ch)) { f += +ch; continue; }
      b[FILES[f] + (8 - i)] = { t: ch.toLowerCase(), c: ch === ch.toUpperCase() ? 'w' : 'b' };
      f++;
    }
  });
  return b;
}

window.setup = async function (bc) {
  const W = bc.width || 1920, H = bc.height || 1080;
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  document.body.appendChild(c);
  const v31 = bc.ui_version === '3.1' || bc.ui_version === '3.2';   // 3.2: the same drawing, 3D board in the middle
  let th = THEMES[bc.theme] || THEMES.imperial_gold;
  if (v31) {
    // V3.1 (mobile readability): flat squares from themes31.json, shared with the QA contrast gate
    const T = await (await fetch('themes31.json')).json();
    const pal = T.palettes[bc.theme] || T.palettes.v31_jade;
    th = { ...THEMES.emerald, name: bc.theme, label: pal.label, light: pal.light, dark: pal.dark,
           boardEdge: T.board.edge, coordPx: T.board.coord_px, M: T.marks,
           P31: { id: bc.theme, scale: T.piece_scale ?? 1, white: { ...T.pieces.white, ...((pal.pieces || {}).white || {}) },
                  black: { ...T.pieces.black, ...((pal.pieces || {}).black || {}) } } };
  }
  const L = bc.layout;
  // board geometry inside the centre column
  const cx0 = L.left_w, cw = L.center_w, topH = H - L.sub_h;
  const bs = L.board_px, sq = bs / 8;
  let bx = cx0 + Math.round((cw - bs) / 2) + 10, by = Math.round((topH - bs) / 2);
  if (v31) {
    // the board fills the centre column; the two player strips sit directly above and below it
    bx = cx0 + Math.round((cw - bs) / 2);
    by = Math.round((topH - (bs + 2 * (STRIP31 + 4))) / 2) + STRIP31 + 4;
    // 3D board in the middle (LAYOUT32): the green 2D board is a small follower on the left, placed by the layout
    if (L.board_xy) [bx, by] = L.board_xy;
  }
  for (const e of bc.events) { e._before = parseFen(e.fen_before); e._after = parseFen(e.fen_after); }
  // fonts must be loaded before the first frame (deterministic text metrics)
  await document.fonts.load('bold 30px Inter'); await document.fonts.load('30px Inter');
  await document.fonts.load(`bold 30px ${th.titleFont}`);
  S = { bc, W, H, c, g: c.getContext('2d'), th, L, bx, by, bs, sq, start: parseFen(bc.start_fen), bg: null, v31 };
  S.bg = v31 ? drawStatic31() : drawStatic();
  window.ready = true;
  return { theme: th.label, events: bc.events.length, board: [bx, by, bs] };
};

// ---------------------------------------------------------------- static layer
function drawStatic() {
  const { W, H, th, L, bx, by, bs } = S;
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const g = c.getContext('2d');
  const bgr = g.createLinearGradient(0, 0, W, H);
  bgr.addColorStop(0, th.bg[0]); bgr.addColorStop(1, th.bg[1]);
  g.fillStyle = bgr; g.fillRect(0, 0, W, H);
  // faint arena arches across the background (decor, low contrast)
  g.save(); g.globalAlpha = 0.06; g.strokeStyle = th.accent; g.lineWidth = 3;
  for (let i = 0; i < 14; i++) { const x = i * 150 - 40; g.beginPath(); g.arc(x + 70, H - L.sub_h, 70, Math.PI, 0); g.stroke(); g.strokeRect(x, H - L.sub_h - 230, 140, 230); }
  g.restore();
  // left: frame around the 3D hole
  const [hx, hy, hw, hh] = L.hole;
  frame(g, hx - 8, hy - 8, hw + 16, hh + 16, th, 'ĐẤU TRƯỜNG 3D');
  g.fillStyle = '#000'; g.fillRect(hx, hy, hw, hh);
  // centre: board frame
  const fr = 34;
  const grd = g.createLinearGradient(bx - fr, by - fr, bx + bs + fr, by + bs + fr);
  grd.addColorStop(0, shade(th.boardEdge, 30)); grd.addColorStop(1, shade(th.boardEdge, -20));
  g.fillStyle = grd; roundRect(g, bx - fr, by - fr, bs + 2 * fr, bs + 2 * fr, 10); g.fill();
  g.strokeStyle = th.panelEdge; g.lineWidth = 2; roundRect(g, bx - fr + 4, by - fr + 4, bs + 2 * fr - 8, bs + 2 * fr - 8, 8); g.stroke();
  // squares
  for (let r = 0; r < 8; r++) for (let f = 0; f < 8; f++) {
    const light = (r + f) % 2 === 0;
    const x = bx + f * S.sq, y = by + r * S.sq;
    g.fillStyle = light ? th.light : th.dark; g.fillRect(x, y, S.sq, S.sq);
    if (th.marble) marble(g, x, y, S.sq, light, r * 8 + f);
    else woodGrain(g, x, y, S.sq, light, r * 8 + f);
  }
  g.strokeStyle = 'rgba(0,0,0,0.55)'; g.lineWidth = 2; g.strokeRect(bx, by, bs, bs);
  // coordinates on the frame (outside the playing area)
  g.font = 'bold 35px Inter'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.lineJoin = 'round'; g.strokeStyle = 'rgba(0,0,0,0.9)'; g.lineWidth = 5;
  for (let i = 0; i < 8; i++) {
    g.strokeText(FILES[i], bx + (i + 0.5) * S.sq, by + bs + fr / 2 + 1);
    g.strokeText(String(8 - i), bx - fr / 2, by + (i + 0.5) * S.sq);
  }
  g.fillStyle = '#fff8e2';
  for (let i = 0; i < 8; i++) {
    g.fillText(FILES[i], bx + (i + 0.5) * S.sq, by + bs + fr / 2 + 1);
    g.fillText(String(8 - i), bx - fr / 2, by + (i + 0.5) * S.sq);
  }
  g.shadowColor = 'transparent'; g.shadowBlur = 0; g.shadowOffsetY = 0;
  // right panel frame
  frame(g, L.left_w + L.center_w + 8, 8, L.right_w - 16, H - L.sub_h - 16, th, null);
  // subtitle bar
  const sy = H - L.sub_h;
  const sg = g.createLinearGradient(0, sy, 0, H);
  sg.addColorStop(0, th.sub[1]); sg.addColorStop(1, th.sub[0]);
  g.fillStyle = sg; g.fillRect(0, sy, W, L.sub_h);
  g.fillStyle = th.subEdge; g.fillRect(0, sy, W, 3); g.globalAlpha = 0.5; g.fillRect(0, sy + 7, W, 1); g.globalAlpha = 1;
  return c;
}

// V3.1: no decorative arches, studs or double borders; the board has a thin edge and coordinates inside the squares
function drawStatic31() {
  const { W, H, th, L, bx, by, bs } = S;
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const g = c.getContext('2d');
  const bgr = g.createLinearGradient(0, 0, 0, H);
  bgr.addColorStop(0, th.bg[0]); bgr.addColorStop(1, th.bg[1]);
  g.fillStyle = bgr; g.fillRect(0, 0, W, H);
  const [hx, hy, hw, hh] = L.hole;
  g.strokeStyle = 'rgba(212,180,92,0.55)'; g.lineWidth = 2; roundRect(g, hx - 6, hy - 6, hw + 12, hh + 12, 8); g.stroke();
  g.fillStyle = '#000'; g.fillRect(hx, hy, hw, hh);
  g.fillStyle = th.boardEdge; g.fillRect(bx - 4, by - 4, bs + 8, bs + 8);
  for (let r = 0; r < 8; r++) for (let f = 0; f < 8; f++) {
    g.fillStyle = (r + f) % 2 === 0 ? th.light : th.dark; g.fillRect(bx + f * S.sq, by + r * S.sq, S.sq, S.sq);
  }
  const px = L.left_w + L.center_w + 8;
  g.fillStyle = th.panel; roundRect(g, px, 8, L.right_w - 16, H - L.sub_h - 16, 10); g.fill();
  g.strokeStyle = 'rgba(212,180,92,0.35)'; g.lineWidth = 1.5; roundRect(g, px, 8, L.right_w - 16, H - L.sub_h - 16, 10); g.stroke();
  const sy = H - L.sub_h;
  g.fillStyle = th.sub[0]; g.fillRect(0, sy, W, L.sub_h);
  g.fillStyle = th.subEdge; g.globalAlpha = 0.7; g.fillRect(0, sy, W, 2); g.globalAlpha = 1;
  return c;
}
// coordinates in the corners of the edge squares (files bottom-right, ranks top-left), in the other square colour
function coords31(g) {
  const { th, bx, by, sq } = S;
  if (S.L.names) {   // V3.2: tọa độ nằm ngoài bàn, không đè lên quân
    g.save(); g.font = '800 44px Inter'; g.fillStyle = '#f2eadb'; g.textAlign = 'center'; g.textBaseline = 'middle';
    for (let i = 0; i < 8; i++) { g.fillText(FILES[i], bx + (i + 0.5) * sq, by + 8 * sq + 21); g.fillText(String(8 - i), bx - 21, by + (i + 0.5) * sq + 1); }
    g.restore(); return;
  }
  g.save(); g.font = `bold ${th.coordPx}px Inter`;
  for (let i = 0; i < 8; i++) {
    const fileLight = (7 + i) % 2 === 0, rankLight = i % 2 === 0;
    g.fillStyle = fileLight ? th.dark : th.light; g.textAlign = 'right'; g.textBaseline = 'bottom';
    g.fillText(FILES[i], bx + (i + 1) * sq - 4, by + 8 * sq - 2);
    g.fillStyle = rankLight ? th.dark : th.light; g.textAlign = 'left'; g.textBaseline = 'top';
    g.fillText(String(8 - i), bx + 4, by + i * sq + 3);
  }
  g.restore();
}

function frame(g, x, y, w, h, th, label) {
  g.save();
  g.fillStyle = th.panel; roundRect(g, x, y, w, h, 12); g.fill();
  g.strokeStyle = th.panelEdge; g.lineWidth = 2.5; roundRect(g, x, y, w, h, 12); g.stroke();
  g.globalAlpha = 0.45; g.lineWidth = 1; roundRect(g, x + 5, y + 5, w - 10, h - 10, 9); g.stroke(); g.globalAlpha = 1;
  // corner studs
  g.fillStyle = th.accent;
  for (const [cx, cy] of [[x + 12, y + 12], [x + w - 12, y + 12], [x + 12, y + h - 12], [x + w - 12, y + h - 12]]) { g.beginPath(); g.arc(cx, cy, 3, 0, Math.PI * 2); g.fill(); }
  g.restore();
}

function roundRect(g, x, y, w, h, r) {
  g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r);
  g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
}
function shade(hex, amt) {
  const n = parseInt(hex.slice(1), 16);
  const f = (v) => clamp(v + amt, 0, 255) | 0;
  return `rgb(${f(n >> 16)},${f((n >> 8) & 255)},${f(n & 255)})`;
}
function rnd(seed) { let s = seed * 9301 + 49297; return () => { s = (s * 9301 + 49297) % 233280; return s / 233280; }; }
function woodGrain(g, x, y, s, light, seed) {
  const r = rnd(seed + 7); g.save(); g.beginPath(); g.rect(x, y, s, s); g.clip();
  g.globalAlpha = light ? 0.07 : 0.1; g.strokeStyle = light ? '#7a5a2a' : '#000';
  for (let i = 0; i < 9; i++) { const yy = y + r() * s; g.lineWidth = 1 + r() * 2; g.beginPath(); g.moveTo(x, yy); g.bezierCurveTo(x + s * 0.3, yy + (r() - 0.5) * 8, x + s * 0.7, yy + (r() - 0.5) * 8, x + s, yy + (r() - 0.5) * 6); g.stroke(); }
  g.restore();
}
function marble(g, x, y, s, light, seed) {
  const r = rnd(seed + 3); g.save(); g.beginPath(); g.rect(x, y, s, s); g.clip();
  g.globalAlpha = light ? 0.14 : 0.18; g.strokeStyle = light ? '#9a9088' : '#d8d0c4';
  for (let i = 0; i < 3; i++) { g.lineWidth = 0.8 + r() * 1.4; g.beginPath(); let px = x + r() * s, py = y; g.moveTo(px, py); for (let k = 0; k < 6; k++) { px += (r() - 0.5) * 30; py += s / 6; g.lineTo(px, py); } g.stroke(); }
  g.restore();
}

// ---------------------------------------------------------------- dynamic
function activeEvent(t) {
  // last event whose 2D animation has started
  let cur = null;
  for (const e of S.bc.events) { if (e.anim_t0 <= t) cur = e; else break; }
  return cur;
}
// last event whose 2D piece has landed (quiet moves land on the 2D board before the 3D walk ends)
// the move the viewer is watching: it starts when its 3D warrior sets off (the 2D board marks it from then on)
function shownEvent(t) {
  let d = null;
  for (const e of S.bc.events) { if ((e.highlight_t0 ?? e.anim_t0) <= t) d = e; else break; }
  return d;
}
function lastLanded(t) {
  let d = null;
  for (const e of S.bc.events) { if ((e.anim_t1 ?? e.impact_time) <= t) d = e; else break; }
  return d;
}
function lastDone(t) {
  let d = null;
  for (const e of S.bc.events) { if (e.impact_time <= t) d = e; else break; }
  return d;
}
// V3.1 pacing: the question + silence before a think move (absent from V3 plans, so V3 draws exactly as before)
function thinkAt(t) { return (S.bc.think || []).find(w => t >= w.t0 && t < w.t1) || null; }
function sqXY(sq) { return [S.bx + FILES.indexOf(sq[0]) * S.sq, S.by + (8 - +sq[1]) * S.sq]; }

function drawBoardState(g, t) {
  const cur = activeEvent(t);
  const done = lastLanded(t);
  const end2d = (e) => e.anim_t1 ?? e.impact_time;
  const animating = cur && t < end2d(cur);
  const pos = animating ? cur._before : (done ? done._after : S.start);
  const hlEv = animating ? cur : done;
  // a capture being played in 3D: its attacker is marked from the moment it sets off (replacing the previous
  // move's marks), so the board shows which piece is going where before it lands
  const pending = S.bc.events.find(e => e.captured_square && t >= (e.highlight_t0 ?? e.anim_t0) && t < e.anim_t0);
  // last-move highlight (yellow) with outline so it does not rely on colour alone
  if (pending) lastMoveMark(g, pending.from_square, null);
  else if (hlEv) {
    const list = hlEv.anims && hlEv.anims.length ? hlEv.anims : [{ from: hlEv.from_square, to: hlEv.to_square }];
    // castling moves two pieces: the king's squares are the move, the rook's squares get a thin outline only
    const main = list.length > 1 ? (list.find(a => a.piece === 'k') || list[0]) : list[0];
    for (const a of list) { if (a !== main) secondaryMark(g, a.from, a.to); }
    lastMoveMark(g, main.from, main.to);
  }
  // king in check (after impact)
  if (done && !animating && done.check_square) {
    const [x, y] = sqXY(done.check_square);
    const rg = g.createRadialGradient(x + S.sq / 2, y + S.sq / 2, 4, x + S.sq / 2, y + S.sq / 2, S.sq * 0.7);
    rg.addColorStop(0, done.mate ? 'rgba(255,40,40,0.95)' : 'rgba(255,60,60,0.85)'); rg.addColorStop(1, 'rgba(255,0,0,0)');
    g.fillStyle = rg; g.fillRect(x, y, S.sq, S.sq);
    g.strokeStyle = '#ff3b3b'; g.lineWidth = 4; g.strokeRect(x + 2, y + 2, S.sq - 4, S.sq - 4);
  }
  // zones (key squares during commentary)
  for (const z of S.bc.zones || []) {
    if (t < z.t0 || t > z.t1) continue;
    const a = clamp((t - z.t0) / 0.3) * clamp((z.t1 - t) / 0.3);
    for (const sq of z.squares) { const [x, y] = sqXY(sq); g.strokeStyle = `rgba(${z.kind === 'danger' ? '230,72,72' : '70,196,110'},${0.9 * a})`; g.setLineDash([8, 6]); g.lineWidth = 3; g.strokeRect(x + 6, y + 6, S.sq - 12, S.sq - 12); g.setLineDash([]); }
  }
  // capture announced: from the moment the 3D attacker sets off until the 2D piece moves, mark the attacker
  // (yellow) and its target (red, dashed) so the board reacts as soon as the 3D action starts
  if (pending) {
    const [vx, vy] = sqXY(pending.captured_square);
    const pulse = 0.8 + 0.2 * Math.sin((t - pending.highlight_t0) * 9);
    g.fillStyle = `rgba(230,60,60,${(S.v31 ? 0.42 : 0.25) * pulse})`; g.fillRect(vx, vy, S.sq, S.sq);
    g.strokeStyle = `rgba(240,70,70,${0.95 * pulse})`; g.lineWidth = 4; g.strokeRect(vx + 3, vy + 3, S.sq - 6, S.sq - 6);
    S.pendingArrow = pending;
  }
  // arrows: V3 draws them over the pieces; V3.1 under them (nothing may cover a piece) and stops them at the
  // destination square's edge
  const drawArrows = () => {
    if (done && !animating && done.check_square && (done.checkers || []).length) {
      const al = clamp((t - end2d(done)) / 0.25);
      for (const c of done.checkers) arrow(g, c, done.check_square, ARROW.danger, al);
    }
    if (pending && S.pendingArrow === pending) arrow(g, pending.from_square, pending.captured_square, ARROW.danger, clamp((t - pending.highlight_t0) / 0.1));
    // arrows (max two at once)
    const arr = thinkAt(t) ? [] : (S.bc.arrows || []).filter(a => t >= a.t0 && t <= a.t1).slice(0, 2);
    for (const a of arr) {
      const al = clamp((t - a.t0) / 0.25) * clamp((a.t1 - t) / 0.25);
      arrow(g, a.from, a.to, ARROW[a.kind] || ARROW.line, al);
    }
  };
  if (S.v31) { coords31(g); drawArrows(); }
  const moving = new Set(animating ? cur.anims.map(a => a.from) : []);
  const pimg = (p) => (S.v31 ? pieceImage31(p.t, p.c, Math.round(S.sq), S.th.P31) : pieceImage(p.t, p.c, Math.round(S.sq), S.th));
  for (const [sq, p] of Object.entries(pos)) {
    if (moving.has(sq)) continue;
    let alpha = 1;
    if (animating && cur.captured_square === sq) alpha = clamp((cur.impact_time - t) / 0.12);  // captured piece fades at impact
    const [x, y] = sqXY(sq);
    g.globalAlpha = alpha; g.drawImage(pimg(p), x, y); g.globalAlpha = 1;
  }
  if (animating) {
    const u = ease(clamp((t - cur.anim_t0) / Math.max(0.05, end2d(cur) - cur.anim_t0)));
    for (const a of cur.anims) {
      const [x0, y0] = sqXY(a.from), [x1, y1] = sqXY(a.to);
      const lift = Math.sin(u * Math.PI) * S.sq * 0.12;
      const p = { t: a.piece, c: a.color };
      g.save(); g.shadowColor = 'rgba(0,0,0,0.45)'; g.shadowBlur = 14 * Math.sin(u * Math.PI); g.shadowOffsetY = 8;
      g.drawImage(pimg(p), x0 + (x1 - x0) * u, y0 + (y1 - y0) * u - lift); g.restore();
    }
  }
  // move label badge on the destination square (shape + colour + symbol)
  if (done && !animating && done.label && LABEL[done.label] && t - done.impact_time < (done.badge_s ?? 3.0)) {
    const lb = LABEL[done.mate ? 'mate' : done.label];
    if (!done.mate && ['brilliant', 'great', 'mistake', 'blunder', 'inaccuracy', 'best'].includes(done.label)) {
      const [x, y] = sqXY(done.to_square);
      badge(g, Math.min(x + S.sq + 3, S.L.names ? S.bx + S.bs - 10 : 1e9), S.L.names ? Math.max(y - 3, S.by + 10) : y - 3, S.L.names ? 27 : 18, lb);   // centred just outside the corner: it no longer covers the piece
    }
  }
  if (!S.v31) drawArrows();
}

// last move: the same opaque tint on light and dark squares. From-square pale with a dashed edge, to-square strong
// with a solid edge, so "from" and "to" differ by more than colour.
function lastMoveMark(g, from, to) {
  if (S.v31) return lastMoveMark31(g, from, to);
  if (from) {
    const [x, y] = sqXY(from);
    g.fillStyle = '#e2bf45'; g.fillRect(x, y, S.sq, S.sq);
    g.strokeStyle = '#8a5d00'; g.lineWidth = 4; g.setLineDash([12, 7]); g.strokeRect(x + 3, y + 3, S.sq - 6, S.sq - 6); g.setLineDash([]);
  }
  if (to) {
    const [x, y] = sqXY(to);
    g.fillStyle = '#f7d43c'; g.fillRect(x, y, S.sq, S.sq);
    g.strokeStyle = '#a87400'; g.lineWidth = 5; g.strokeRect(x + 2.5, y + 2.5, S.sq - 5, S.sq - 5);
  }
}

// V3.1: one yellow at two strengths over the square's own colour (light and dark squares stay recognisable);
// from = pale with a dashed edge, to = strong with a solid edge, so the two differ by more than colour
function lastMoveMark31(g, from, to) {
  const M = S.th.M;
  const tint = (sq, a) => { const [x, y] = sqXY(sq); g.save(); g.globalAlpha = a; g.fillStyle = M.move; g.fillRect(x, y, S.sq, S.sq); g.restore(); return [x, y]; };
  if (from) {
    const [x, y] = tint(from, M.move_from_alpha);
    g.strokeStyle = M.move_edge; g.lineWidth = 3; g.setLineDash([10, 7]); g.strokeRect(x + 3, y + 3, S.sq - 6, S.sq - 6); g.setLineDash([]);
  }
  if (to) {
    const [x, y] = tint(to, M.move_to_alpha);
    g.strokeStyle = M.move_edge; g.lineWidth = 4; g.strokeRect(x + 2, y + 2, S.sq - 4, S.sq - 4);
  }
}

function secondaryMark(g, from, to) {
  for (const sq of [from, to]) {
    if (!sq) continue;
    const [x, y] = sqXY(sq);
    g.strokeStyle = 'rgba(247,212,60,0.85)'; g.lineWidth = 3; g.setLineDash([6, 6]); g.strokeRect(x + 5, y + 5, S.sq - 10, S.sq - 10); g.setLineDash([]);
  }
}

function badge(g, x, y, r, lb) {
  g.save(); g.fillStyle = lb.col; g.strokeStyle = '#fff'; g.lineWidth = 2.5;
  g.beginPath();
  if (lb.shape === 'diamond') { g.moveTo(x, y - r); g.lineTo(x + r, y); g.lineTo(x, y + r); g.lineTo(x - r, y); g.closePath(); }
  else if (lb.shape === 'triangle') { g.moveTo(x, y - r); g.lineTo(x + r, y + r * 0.8); g.lineTo(x - r, y + r * 0.8); g.closePath(); }
  else if (lb.shape === 'star') { for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? r * 0.55 : r * 1.1; g.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr); } g.closePath(); }
  else if (lb.shape === 'square') { g.rect(x - r * 0.85, y - r * 0.85, r * 1.7, r * 1.7); }
  else g.arc(x, y, r, 0, Math.PI * 2);
  g.shadowColor = 'rgba(0,0,0,0.5)'; g.shadowBlur = 6; g.fill(); g.shadowBlur = 0; g.stroke();
  g.fillStyle = '#fff'; g.font = `bold ${Math.round(r * 0.95)}px Inter`; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillText(lb.sym, x, y + 1);
  g.restore();
}

function arrow(g, from, to, st, alpha) {
  const [x0, y0] = sqXY(from), [x1, y1] = sqXY(to);
  const h = S.sq / 2;
  const ax = x0 + h, ay = y0 + h, bx = x1 + h, by = y1 + h;
  const ang = Math.atan2(by - ay, bx - ax);
  // V3.1: between neighbouring squares an arrow under the pieces is only a scrap between them; the from/to and
  // check squares already say it
  if (S.v31 && Math.hypot(bx - ax, by - ay) < S.sq * 1.5) return;
  // V3.1: drawn under the pieces, the tip stops at the edge of the destination square (a piece there stays whole)
  const len = Math.hypot(bx - ax, by - ay) - S.sq * (S.v31 ? 0.42 : 0.28);
  const w = S.sq * (S.v31 ? 0.17 : 0.15) * st.w, head = S.sq * (S.v31 ? 0.4 : 0.36) * st.w;
  const start = S.v31 ? Math.min(S.sq * 0.42, Math.max(0, len - head * 1.2)) : S.sq * 0.18;
  g.save(); g.globalAlpha = (S.v31 ? 0.92 : 0.85) * alpha; g.translate(ax, ay); g.rotate(ang);
  g.strokeStyle = st.col; g.fillStyle = st.col; g.lineWidth = w; g.lineCap = 'round'; g.setLineDash(st.dash);
  g.shadowColor = 'rgba(0,0,0,0.5)'; g.shadowBlur = 6;
  g.beginPath(); g.moveTo(start, 0); g.lineTo(len - head * 0.8, 0); g.stroke(); g.setLineDash([]);
  g.beginPath(); g.moveTo(len, 0); g.lineTo(len - head, -head * 0.62); g.lineTo(len - head, head * 0.62); g.closePath(); g.fill();
  g.restore();
}

function material(pos) {
  const m = { w: 0, b: 0 };
  for (const p of Object.values(pos)) m[p.c] += VAL[p.t];
  return m;
}
const START_COUNT = { p: 8, n: 2, b: 2, r: 2, q: 1, k: 1 };
function capturedBy(pos) {
  // pieces missing from each side relative to a full set (promotions aside)
  const cnt = { w: {}, b: {} };
  for (const p of Object.values(pos)) cnt[p.c][p.t] = (cnt[p.c][p.t] || 0) + 1;
  const lost = { w: [], b: [] };
  for (const c of ['w', 'b']) for (const t of 'qrbnp') for (let i = (cnt[c][t] || 0); i < START_COUNT[t]; i++) lost[c].push(t);
  return lost;
}

function playerStrip(g, t, side, y) {
  const { th, bx, bs, bc } = S;
  const done = lastDone(t);
  const pos = done ? done._after : S.start;
  const lost = capturedBy(pos);
  const meta = bc.meta[side === 'w' ? 'white' : 'black'];
  const toMove = (done ? done.fen_after : bc.start_fen).split(' ')[1] === side;
  // V3.1: once mate is on the board nobody is to move (no turn marker on the mated side)
  if (S.v31) return playerStrip31(g, side, y, meta, toMove && !(done && done.mate), lost, pos);
  const x = bx - 34, w = bs + 68, h = 46;
  g.save();
  g.fillStyle = 'rgba(0,0,0,0.35)'; roundRect(g, x, y, w, h, 8); g.fill();
  if (toMove) { g.strokeStyle = th.accent; g.lineWidth = 2; roundRect(g, x, y, w, h, 8); g.stroke(); }
  // colour chip
  g.fillStyle = side === 'w' ? '#f4ecd8' : '#141014'; g.strokeStyle = th.accent; g.lineWidth = 2;
  g.beginPath(); g.arc(x + 26, y + h / 2, 11, 0, Math.PI * 2); g.fill(); g.stroke();
  g.fillStyle = th.text; g.font = 'bold 24px Inter'; g.textAlign = 'left'; g.textBaseline = 'middle';
  g.fillText(meta.name, x + 48, y + h / 2 + 1);
  let nx = x + 54 + g.measureText(meta.name).width;
  if (meta.elo) { g.fillStyle = th.dim; g.font = '20px Inter'; g.fillText(String(meta.elo), nx + 4, y + h / 2 + 1); nx += 60; }
  // pieces this side has captured = opponent's lost pieces; material lead
  const opp = side === 'w' ? 'b' : 'w';
  const capt = lost[opp];
  let cx = x + w - 16;
  const m = material(pos), lead = m[side] - m[opp];
  g.textAlign = 'right';
  if (lead > 0) { g.fillStyle = th.accent; g.font = 'bold 34px Inter'; g.fillText(`+${lead}`, cx, y + h / 2 + 1); cx -= g.measureText(`+${lead}`).width + 8; }
  const sz = 42;
  for (let i = capt.length - 1; i >= 0; i--) { cx -= sz * 0.6; g.drawImage(pieceImage(capt[i], opp, sz, th), cx - sz * 0.2, y + 2); }
  if (toMove) { g.fillStyle = th.accent; g.font = 'bold 23px Inter'; g.textAlign = 'right'; g.fillText('ĐẾN LƯỢT', Math.min(cx - 14, x + w - 16), y + h / 2 + 1); }
  g.restore();
}

// V3.1: as wide as the board, colour named by a tag (TRẮNG/ĐEN) as well as the disc; the right panel no longer
// repeats the names
// L.names: the left column holds only the small 2D board and the two players, so each name gets a tall block:
// the name on one row, the captured pieces and the material lead on the other (the name row is the one away from the board)
function playerBlock(g, side, meta, toMove, lost, pos) {
  const { th, bx, by, bs } = S;
  const h = 124, x = bx - 36, w = bs + 40, y = side === 'b' ? by - 10 - h : by + bs + 44;
  g.save();
  g.fillStyle = 'rgba(0,0,0,0.38)'; roundRect(g, x, y, w, h, 9); g.fill();
  if (toMove) { g.strokeStyle = th.accent; g.lineWidth = 3; roundRect(g, x, y, w, h, 9); g.stroke(); }
  const r1 = y + (side === 'b' ? 33 : h - 33), r2 = y + (side === 'b' ? h - 34 : 34);
  const tag = side === 'w' ? 'TRẮNG' : 'ĐEN';
  g.font = `bold ${S.L.phone === 2 ? 31 : 23}px Inter`; const tw = g.measureText(tag).width + 24;
  g.fillStyle = side === 'w' ? '#f4ecd8' : '#141014'; roundRect(g, x + 14, r1 - 20, tw, 40, 7); g.fill();
  g.strokeStyle = th.accent; g.lineWidth = 1.5; roundRect(g, x + 14, r1 - 20, tw, 40, 7); g.stroke();
  g.fillStyle = side === 'w' ? '#1a140c' : '#f4ecd8'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillText(tag, x + 14 + tw / 2, r1 + 1);
  const room = w - tw - 44;
  let px = 40; g.font = `800 ${px}px Inter`;
  while (px > 24 && g.measureText(meta.name).width > room) g.font = `800 ${--px}px Inter`;
  let name = meta.name;
  while (name.length > 4 && g.measureText(name).width > room) name = name.slice(0, -2).trimEnd() + '…';
  g.fillStyle = th.text; g.textAlign = 'left'; g.fillText(name, x + 28 + tw, r1 + 1);
  const opp = side === 'w' ? 'b' : 'w', capt = lost[opp], sz = 84, m = material(pos), lead = m[side] - m[opp];
  const step = Math.min(sz * 0.58, (w - 140) / Math.max(1, capt.length));
  if (S.L.names) {   // V3.2: mỗi loại một hình kèm số lượng, không xếp chồng: ở cỡ điện thoại mới phân biệt được quân
    const nhom = new Map(); capt.forEach(p => nhom.set(p, (nhom.get(p) || 0) + 1));
    const [b1, b2] = S.L.phone ? [80, 116] : [66, 98], rong = [...nhom.values()].reduce((a, n) => a + (n > 1 ? b2 : b1), 0), co = Math.min(S.L.phone === 2 ? 0.8 : 1, (w - 104) / Math.max(1, rong));   // phone 2: hàng quân bị ăn không chạm nhãn TRẮNG/ĐEN
    let cx = x + 6; g.fillStyle = th.text; g.textAlign = 'left';
    for (const [p, n] of nhom) { g.drawImage(pieceImage31(p, opp, sz, th.P31), cx, r2 - sz * co / 2, sz * co, sz * co); if (n > 1) { g.font = `800 ${S.L.phone === 2 ? Math.round(50 * co) : Math.round(38 * co)}px Inter`; g.fillText(`${n}`, cx + 74 * co, r2 + 4); } cx += (n > 1 ? b2 : b1) * co; }
  } else
  capt.forEach((p, i) => g.drawImage(pieceImage31(p, opp, sz, th.P31), x + 10 + i * step, r2 - sz / 2));
  if (lead > 0) { g.fillStyle = th.accent; g.font = 'bold 42px Inter'; g.textAlign = 'right'; g.fillText(`+${lead}`, x + w - 16, r2 + 1); }
  g.restore();
}

function playerStrip31(g, side, y, meta, toMove, lost, pos) {
  if (S.L.names) return playerBlock(g, side, meta, toMove, lost, pos);
  const { th, bx, bs } = S;
  const x = bx - 4, w = bs + 8, h = STRIP31;
  g.save();
  g.fillStyle = 'rgba(0,0,0,0.38)'; roundRect(g, x, y, w, h, 7); g.fill();
  if (toMove) { g.strokeStyle = th.accent; g.lineWidth = 2.5; roundRect(g, x, y, w, h, 7); g.stroke(); }
  const tag = side === 'w' ? 'TRẮNG' : 'ĐEN';
  g.font = 'bold 19px Inter'; const tw = g.measureText(tag).width + 18;
  g.fillStyle = side === 'w' ? '#f4ecd8' : '#141014'; roundRect(g, x + 10, y + 8, tw, h - 16, 6); g.fill();
  g.strokeStyle = th.accent; g.lineWidth = 1.5; roundRect(g, x + 10, y + 8, tw, h - 16, 6); g.stroke();
  g.fillStyle = side === 'w' ? '#1a140c' : '#f4ecd8'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillText(tag, x + 10 + tw / 2, y + h / 2 + 1);
  // right block first (material lead, captured pieces, turn), so a long name is shortened instead of touching it
  const opp = side === 'w' ? 'b' : 'w';
  const capt = lost[opp];
  let cx = x + w - 12;
  const m = material(pos), lead = m[side] - m[opp];
  g.textAlign = 'right';
  if (lead > 0) { g.fillStyle = th.accent; g.font = 'bold 32px Inter'; g.fillText(`+${lead}`, cx, y + h / 2 + 1); cx -= g.measureText(`+${lead}`).width + 8; }
  const sz = 38;
  for (let i = capt.length - 1; i >= 0; i--) { cx -= sz * 0.62; g.drawImage(pieceImage31(capt[i], opp, sz, th.P31), cx - sz * 0.2, y + 3); }
  // a narrow strip (small 2D board) marks the turn by its gold outline alone, so the name keeps its room
  if (toMove && bs >= 600) { g.fillStyle = th.accent; g.font = 'bold 22px Inter'; g.fillText('ĐẾN LƯỢT', cx - 14, y + h / 2 + 1); cx -= 14 + g.measureText('ĐẾN LƯỢT').width; }
  g.fillStyle = th.text; g.font = 'bold 26px Inter'; g.textAlign = 'left';
  const nx = x + 22 + tw, room = cx - 24 - nx;
  let name = meta.name;
  for (let px = 26; bs < 600 && px > 19 && g.measureText(name).width > room;) g.font = `bold ${--px}px Inter`;   // narrow strip: smaller before shorter
  while (name.length > 4 && g.measureText(name).width > room) name = name.slice(0, -2).trimEnd() + '…';
  g.fillText(name, nx, y + h / 2 + 1);
  g.restore();
}

// ---------------------------------------------------------------- right panel
function evalText(ev) {
  if (!ev) return { txt: '—', frac: 0.5 };
  if (ev.mated) return { txt: ev.mated === 'w' ? '# 1-0' : '# 0-1', frac: ev.mated === 'w' ? 1 : 0, mate: 0 };   // mated = side that delivered mate
  if (ev.mate != null) return { txt: (ev.mate > 0 ? '+M' : '−M') + Math.abs(ev.mate), frac: ev.mate > 0 ? 0.985 : 0.015, mate: ev.mate };
  // Stockfish viết thế tàn cuộc thắng chắc (tra bảng Syzygy) thành ±200 tốt trừ dần: in "+199.8" thì sai nghĩa (QA WCL063)
  if (Math.abs(ev.cp || 0) >= 15000) return { txt: S.L.names ? `Thế thắng: ${ev.cp > 0 ? 'Trắng' : 'Đen'}` : ev.cp > 0 ? 'Trắng thắng' : 'Đen thắng', frac: ev.cp > 0 ? 0.985 : 0.015, tb: true };
  const cp = Math.abs(ev.cp || 0) < 5 ? 0 : ev.cp;   // |cp| < 0.05 prints 0.0, never −0.0
  // logarithmic in pawns up to 20: +1 and +3 are clearly apart, and so are +5.7 and +12.5 (a logistic curve
  // squeezes everything above +4 against the end of the bar)
  const p = Math.min(20, Math.abs(cp) / 100);
  const half = 0.47 * Math.log1p(p) / Math.log1p(20);
  return { txt: (cp >= 0 ? '+' : '−') + (Math.abs(cp) / 100).toFixed(1), frac: 0.5 + Math.sign(cp) * half };
}

// V3.2, cho màn hình điện thoại (WCL071: mục điện thoại 6,9): năm đã có trong tên giải thì không nhắc lại ở dòng nơi đấu, và bỏ
// phần cuối chỉ lặp lại nơi đấu ("Ván đấu ở Sochi"), để chữ còn lại to hơn. Không đổi dữ kiện nào.
function dongPhu(giai, l2) {
  const p = l2.split(' · ');
  if (p.length < 3) return l2;
  const [noi, nam, ...con] = p; let duoi = con.join(' · ');
  if (duoi.length > 14) { if (duoi.startsWith('Ván giao hữu')) duoi = 'Ván giao hữu'; else if (duoi.includes(noi.split(',')[0])) duoi = ''; }
  return [noi, giai.includes(nam) ? '' : nam, duoi.replace(/^ván/, 'Ván')].filter(Boolean).join(' · ');
}
// L.phone (WCL100, chủ repo 27/12/2026: "dễ xem trên điện thoại"): cột phải bớt dòng, chữ to hơn. Không đổi dữ kiện nào.
function dongPhuTo(giai, l2) {
  const [noi, ...con] = dongPhu(giai, l2).split(' · '), [tp, ...nuoc] = noi.split(', ');
  return [nuoc.length && giai.includes(tp) ? nuoc.join(', ') : noi, ...con].join(' · ');
}
// L.phone = 2 (WCL081): dòng địa điểm quá dài thì bỏ tên nước để chữ không co nhỏ; nhãn TRẮNG/ĐEN cạnh tên to hơn
const dongPhuVua = (g, d, w) => { g.font = '700 42px Inter'; return g.measureText(d).width > w * 1.25 ? d.replace(/, [^,·]+(?= ·|$)/, '') : d; };
function eventBlock(g, x, y, w) {
  const { th, bc } = S;
  if (S.L.phone) {
    g.textAlign = 'left'; g.textBaseline = 'top'; y -= 8; g.fillStyle = th.text;
    for (const d of wrapWords(g, bc.meta.event, w, '800 42px Inter', 2)) { fitText(g, d, x, y, w, 42, 'Inter', '800'); y += 47; }
    g.fillStyle = th.accent; const dp = dongPhuTo(bc.meta.event, bc.meta.line2 || ''); fitText(g, S.L.phone === 2 ? dongPhuVua(g, dp, w) : dp, x, y, w, 42, 'Inter', '700'); return y + 49;
  }
  g.textAlign = 'left'; g.textBaseline = 'top';
  if (S.L.names) {   // V3.2: tên giải to, tối đa hai dòng, thay cho dòng tên loạt phim nhỏ
    g.fillStyle = th.text; const ds = wrapWords(g, bc.meta.event, w, '800 36px Inter', 2);
    if (ds.length > 1) y -= 8;   // tên hai dòng: nhường chỗ để ô cận cảnh không cắt chân dòng "Trắng thắng" (nhóm A, WCL067)
    for (const d of ds) { fitText(g, d, x, y, w, 36, 'Inter', '800'); y += 41; }
    // tên giải dài: hai dòng 30 px thay vì co một dòng xuống cỡ không đọc được (WCL052: còn 14 px)
    const l2 = dongPhu(bc.meta.event, bc.meta.line2 || ""); g.fillStyle = th.accent; g.font = "700 36px Inter";
    if (g.measureText(l2).width > w * 1.4) { const cd = l2.lastIndexOf(' · '), hai = cd > 0 ? [l2.slice(0, cd), l2.slice(cd + 3)] : wrapWords(g, l2, w, "700 30px Inter", 2); for (const d of hai) { fitText(g, d, x, y + 2, w, 30, "Inter", "700"); y += 36; } return y + 9; }
    fitText(g, l2, x, y + 1, w, 36, "Inter", "700"); return y + 43;
  }
  g.fillStyle = th.accent; g.font = 'bold 22px Inter'; g.fillText(bc.meta.kicker || 'THÔNG TIN TRẬN ĐẤU', x, y); y += 30;
  g.fillStyle = th.text; fitText(g, bc.meta.event, x, y, w, 38, 'Inter', '800'); y += 46;
  g.fillStyle = th.dim; fitText(g, bc.meta.line2 || '', x, y, w, 28, 'Inter', '600');
  return y + 36;
}
// L.right_zoom: chữ của cả bảng bên phải to lên cùng tỷ lệ
function rightPanel(g, t) {
  const k = S.L.right_zoom || 1;
  if (k === 1) return rightPanelBody(g, t, 1);
  g.save(); g.scale(k, k); rightPanelBody(g, t, k); g.restore();
}
function rightPanelBody(g, t, k) {
  // phone-first sizes (QA V3 at 480p): body text >= 24 px at 1080p, key numbers 48-52 px
  const { th, L, H, bc } = S;
  const x = (L.left_w + L.center_w + 30) / k, w = (L.right_w - 60) / k;
  let y = 28 / k;
  // the panel follows the 2D board: a move counts as played once it has landed on the 2D board
  const done = lastLanded(t);
  const cur = activeEvent(t);
  const mvNo = (e) => `${Math.ceil(e.ply / 2)}${e.color === 'w' ? '.' : '...'}`;
  const mvNum = (e) => `${mvNo(e)} ${e.san}`;
  // A. event (L.event: drawn above the small 2D board in the left column instead)
  g.textAlign = 'left'; g.textBaseline = 'top';
  if (!L.event) { y = eventBlock(g, x, y, w); y += 2; hr(g, x, y, w, th); y += 14; }
  // B. players (V3.1: named in the strips beside the board instead)
  for (const side of (S.v31 ? [] : ['white', 'black'])) {
    const m = bc.meta[side];
    g.fillStyle = side === 'white' ? '#f4ecd8' : '#141014'; g.strokeStyle = th.accent; g.lineWidth = 2;
    g.lineWidth = 3; g.beginPath(); g.arc(x + 13, y + 15, 13, 0, Math.PI * 2); g.fill(); g.stroke();
    // the disc gives the colour; an Elo is shown only when a source gives one
    const right = m.elo ? `Elo ${m.elo}` : '';
    // the side as a word on a tag in its own colour, so it does not rest on the disc alone
    const tag = side === 'white' ? 'TRẮNG' : 'ĐEN';
    g.font = 'bold 20px Inter'; const tw = g.measureText(tag).width + 18;
    const tx = x + w - tw;
    g.fillStyle = side === 'white' ? '#f4ecd8' : '#141014'; roundRect(g, tx, y + 2, tw, 28, 6); g.fill();
    g.strokeStyle = th.accent; g.lineWidth = 1.5; roundRect(g, tx, y + 2, tw, 28, 6); g.stroke();
    g.fillStyle = side === 'white' ? '#1a140c' : '#f4ecd8'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(tag, tx + tw / 2, y + 17); g.textAlign = 'left'; g.textBaseline = 'top';
    const avail = w - 36 - tw - 12 - (right ? 110 : 0);
    g.fillStyle = th.text; g.font = 'bold 29px Inter';
    let extra = 0;
    if (g.measureText(m.name).width > avail) {
      // a long name (two consulting players) goes on two lines at a readable size instead of shrinking to ~20 px
      const words = m.name.split(' ');
      let k = words.indexOf('&'); if (k < 1) k = Math.ceil(words.length / 2);
      const l1 = words.slice(0, k).join(' '), l2 = words.slice(k).join(' ');
      fitText(g, l1, x + 36, y, avail, 27, 'Inter', 'bold'); fitText(g, l2, x + 36, y + 32, avail, 27, 'Inter', 'bold');
      extra = 32;
    } else g.fillText(m.name, x + 36, y);
    if (right) { g.fillStyle = th.dim; g.font = '24px Inter'; g.textAlign = 'right'; g.fillText(right, tx - 10, y + 2); g.textAlign = 'left'; }
    y += 38 + extra;
  }
  if (bc.meta.score) { g.fillStyle = th.dim; fitText(g, bc.meta.score, x, y, w, 24, 'Inter', ''); y += 32; }
  if (!S.v31) { y += 2; hr(g, x, y, w, th); y += 14; }
  // C. move: the header move is also the last row of the list
  const ev = shownEvent(t) || cur || done;
  // between the 3D warrior setting off and the 2D piece landing the move is announced as in progress
  const inProgress = ev && t < (ev.anim_t1 ?? ev.impact_time);
  g.fillStyle = inProgress ? '#ff8f6b' : th.accent; g.font = `bold ${L.names ? 27 : 22}px Inter`;
  // L.phone: không có dòng nhãn nhỏ; nước đang đi tô cam, đi xong tô trắng
  if (!L.phone) { g.fillText(inProgress ? 'ĐANG ĐI ▸' : 'NƯỚC ĐI', x, y); y += L.names ? 33 : 30; }
  if (ev) {
    g.fillStyle = L.phone && inProgress ? '#ff8f6b' : th.text; let c0 = L.phone ? 60 : 52; g.font = `bold ${c0}px ${th.titleFont}`;
    while (L.phone && c0 > 44 && g.measureText(mvNum(ev)).width > w - 62) g.font = `bold ${--c0}px ${th.titleFont}`;   // chừa chỗ cho huy hiệu
    g.fillText(mvNum(ev), x, y - (L.phone ? 4 : 0));
    const lbKey = t >= ev.impact_time ? (ev.mate ? 'mate' : ev.label) : null;
    if (lbKey && LABEL[lbKey] && ['brilliant', 'great', 'mistake', 'blunder', 'inaccuracy', 'mate'].includes(lbKey)) {
      const tw = g.measureText(mvNum(ev)).width;
      badge(g, x + tw + (L.names ? 38 : 32), y + 28, L.names ? 29 : 22, LABEL[lbKey]);
    }
    y += 62;
    g.fillStyle = th.text; if (L.phone) y += 4; fitText(g, L.phone ? ev.vi.replace(/, chiếu Vua$/, ', chiếu') : ev.vi, x, y, w, L.phone ? 42 : L.names ? 35 : 28, 'Inter', L.names ? '600' : ''); y += L.phone ? 55 : L.names ? 47 : 40;
  } else {
    const f = bc.events[0];
    const wait = bc.meta.waiting || (f ? `${f.color === 'w' ? 'Trắng' : 'Đen'} chuẩn bị đi nước ${Math.ceil(f.ply / 2)}` : 'Chuẩn bị');
    if (L.phone) {   // "Toàn bộ ván đấu, 33 nước" thành hai dòng chữ to
      g.fillStyle = th.text; for (const d of wrapWords(g, wait, w, 'bold 42px Inter', 2)) { fitText(g, d, x, y + 2, w, 42, 'Inter', 'bold'); y += 48; }
      g.fillStyle = th.dim; for (const d of (bc.meta.line3 || '').split(', ').filter(Boolean)) { fitText(g, d, x, y + 6, w, 38, 'Inter', '600'); y += 45; }
      y += 18;
    } else {
    g.fillStyle = th.text; fitText(g, wait, x, y + 6, w, 32, 'Inter', 'bold');
    if (bc.meta.line3) { g.fillStyle = th.dim; fitText(g, bc.meta.line3, x, y + 50, w, 26, 'Inter', ''); }
    y += 102; }
  }
  const upto = ev ? ev.ply : 0;
  const pre = bc.prior || [];
  // the last three move numbers (up to six plies), rows start on a White move; 37 px so the list still reads at 480p
  // (QA V3 BASIC: 33 px rows were 7-9 px tall on a phone)
  let rows = [...pre, ...bc.events.filter(e => e.ply <= upto).map(e => ({ ply: e.ply, san: e.san }))].slice(-6);
  while (rows.length && rows[0].ply % 2 === 0 && rows.length > 5) rows = rows.slice(1);
  if (L.phone) { const so = [...new Set(rows.map(r => Math.ceil(r.ply / 2)))].slice(-2); rows = rows.filter(r => so.includes(Math.ceil(r.ply / 2))); }   // hai nước gần nhất
  const to = L.names, hang = to ? 49 : 44; g.font = `700 ${to ? 42 : 37}px "JetBrains Mono"`;   // V3.2: QA WCL051 r2, danh sách nước nhỏ ở 480p
  let ry = y;
  for (let i = 0; i < rows.length; i++) {
    const r = rows[i];
    const col = r.ply % 2 === 1 ? 0 : 1;
    if (col === 0 || i === 0) { if (i > 0) ry += hang; g.fillStyle = th.dim; g.fillText(`${Math.ceil(r.ply / 2)}.`, x, ry); }
    g.fillStyle = i === rows.length - 1 ? th.accent : th.text;
    const nuoc = col === 0 ? r.san : (i === 0 ? '… ' + r.san : r.san);
    if (to) { fitText(g, nuoc, x + 78 + col * 176, ry, col ? w - 254 : 168, 42, '"JetBrains Mono"', '700'); g.font = '700 42px "JetBrains Mono"'; }
    else g.fillText(nuoc, x + 74 + col * 178, ry);
  }
  y = rows.length ? ry + 52 : y;
  if (inProgress) { /* the row being played is drawn in the accent colour; nothing else changes until it lands */ }
  hr(g, x, y, w, th); y += 14;
  // D. Stockfish: always about the last completed move, and says which one
  const ref = done;
  const evNow = ref ? ref.eval_after : bc.eval_start;
  const engLabel = (bc.meta.engine_label || 'STOCKFISH').split('·')[0].trim();
  g.fillStyle = th.accent; g.font = 'bold 22px Inter';
  const first = bc.events[0];
  if (L.names) { fitText(g, ref ? `STOCKFISH · ${mvNum(ref)}` : 'STOCKFISH · ĐẦU VÁN', x, y - 4, w, 36, 'Inter', 'bold'); y += 37; }
  else { fitText(g, ref ? `${engLabel} · SAU ${mvNum(ref)}` : `${engLabel} · TRƯỚC NƯỚC ${first ? Math.ceil(first.ply / 2) : 1}`, x, y, w, 22, 'Inter', 'bold'); y += 32; }
  const et = evalText(evNow);
  const barH = L.phone ? 54 : 46;
  g.fillStyle = '#16121a'; roundRect(g, x, y, w, barH, 8); g.fill();
  g.fillStyle = '#f2eadb'; roundRect(g, x, y, Math.max(8, w * et.frac), barH, 8); g.fill();
  g.strokeStyle = th.panelEdge; g.lineWidth = 1.5; roundRect(g, x, y, w, barH, 8); g.stroke();
  if (!L.names) { g.fillStyle = th.accent; g.fillRect(x + w / 2 - 1, y - 3, 2, barH + 6); }
  // a strong centre line marks equality (scale ticks read as clutter: QA lần 8); the bar is logarithmic in pawns
  if (!L.names) { g.fillStyle = th.accent; g.fillRect(x + w / 2 - 2, y - 7, 4, barH + 14); }
  // V3.2: hai khấc nhỏ ở mép trên và dưới; vạch vàng cắt ngang thanh bị đọc nhầm là ranh giới Trắng/Đen (chấm thử WCL053)
  else { g.fillStyle = '#8f8a7c'; g.fillRect(x + w / 2 - 1.5, y, 3, 9); g.fillRect(x + w / 2 - 1.5, y + barH - 9, 3, 9); }
  // V3.1: the side labels in the bar are 24 px (18 px read as 8 px on a 480p phone: QA V31EP001)
  g.font = L.phone ? '800 40px Inter' : L.names ? '800 32px Inter' : S.v31 ? 'bold 24px Inter' : 'bold 18px Inter'; g.textBaseline = 'middle';
  g.fillStyle = '#2a2224'; g.textAlign = 'left'; if (et.frac > (L.phone ? 0.4 : L.names ? 0.34 : 0.27)) g.fillText('TRẮNG', x + 10, y + barH / 2 + 1);
  g.fillStyle = '#e9e2d4'; g.textAlign = 'right'; if (et.frac < (L.names ? 0.78 : 0.83)) g.fillText('ĐEN', x + w - 10, y + barH / 2 + 1);
  g.textAlign = 'left'; g.textBaseline = 'top';
  y += barH + 10;
  g.fillStyle = et.mate != null ? th.accent : th.text; g.font = et.tb ? 'bold 40px Inter' : 'bold 50px Inter'; if (!(L.phone && et.txt === '—')) g.fillText(et.txt, x, et.tb ? y + 6 : y);
  const y0e = y;
  const isMate = evNow && (evNow.mate || evNow.mated);
  // (the "▲ x nghiêng về" change line was dropped: at 480p it was unreadable and read as a second evaluation)
  const info = ref ? { depth: ref.depth_after, win: ref.win_white } : { depth: (bc.start_info || {}).depth, win: (bc.start_info || {}).win_white };
  g.fillStyle = th.text; g.font = `bold ${L.names ? 46 : 35}px Inter`; g.textAlign = 'right';
  { const yy = y0e; const yb = y; y = yy;
  // a forced mate is the information itself; a mate-in-1 search reports a meaningless max depth
  // depth beside the evaluation; the win chance on its own line under them, so a long "+12.5" never touches it
  if (info.depth && !isMate && !(L.names && et.tb)) g.fillText(`độ sâu ${info.depth}`, x + w, y + (L.names ? 4 : 10));
  // tên giải và địa điểm cùng xuống hai dòng thì dòng này chạm ô cận cảnh: chờ hết pha đánh (nhóm B, WCL078)
  const biChe = L.names && canCanhAt(t) && y + 53 + 48 > S.bc.can_canh.rect[1];
  if (info.win != null && !isMate && !biChe) {
    g.textAlign = 'left';   // V3.2: "Trắng thắng 16%" bị đọc thành kết quả ván (QA WCL063) nên ghi là cơ hội
    if (L.names) fitText(g, et.tb ? 'theo bảng tàn cuộc' : `Cơ hội Trắng ${info.win}%`, x, y + 53, w, et.tb ? 38 : 42, 'Inter', 'bold');
    else g.fillText(et.tb ? 'Tàn cuộc đã rõ kết quả' : `Trắng thắng ${info.win}%`, x, y + 60);
    g.textAlign = 'right';
  }
  if (isMate) {
    g.fillStyle = th.accent; g.font = 'bold 31px Inter';
    if (evNow.mated) g.fillText('Chiếu hết!', x + w, y + 14);
    else { g.fillText('Chiếu hết', x + w, y - 4); g.fillText(`sau ${Math.abs(evNow.mate)} nước`, x + w, y + 31); }
  }
  y = yb; }
  g.textAlign = 'left'; y += (info.win != null && !isMate) ? (L.names ? 101 : 108) : 70;
  if (ref && !(canCanhAt(t) && (!chanDungAt(t) || y + 96 > S.bc.can_canh.rect[1]))) {   // đang chiếu ô cận cảnh thì nhãn đánh giá chờ hết pha đánh mới hiện, không bị che nửa dòng (QA WCL052)
    // the engine's choice in the same position, written with its own move number so it never reads as the next move
    if (ref.best_san && ref.best_san !== ref.san) { g.fillStyle = '#a6f0bb'; fitText(g, `${L.names ? 'Máy chọn' : 'Engine thích hơn'}: ${mvNo(ref)} ${ref.best_san}`, x, y, w, L.names ? 40 : S.v31 ? 32 : 29, 'Inter', 'bold'); y += L.names ? 47 : S.v31 ? 41 : 38; }
    else if (ref.best_san && !(LABEL[ref.label] && ref.label !== 'book')) { g.fillStyle = '#7fd69a'; fitText(g, 'Engine: nước tốt nhất ✓', x, y, w, 26, 'Inter', 'bold'); y += 36; }
    if (thinkAt(t)) { /* đang đố người xem: tên đòn của nước trước dễ bị hiểu là gợi ý (QA WCL059) */ }
    else if (ref.motifs_vi && ref.motifs_vi.length && S.v31) {
      // V3.1: 30 px on up to two lines instead of one line shrunk to fit (it fell to ~8 px at 480p: QA V31EP001)
      g.fillStyle = th.accent;
      const cc = L.names ? 36 : 30, noi = L.names ? ref.motifs_vi.join(', ').replace(/^./, m => m.toUpperCase()) : 'Chiến thuật: ' + ref.motifs_vi.join(', ');   // V3.2: bỏ chữ "Chiến thuật:" để tên đòn to hơn
      for (const ln of wrapWords(g, noi, w, `bold ${cc}px Inter`, L.names ? 1 : 2)) {
        fitText(g, ln, x, y, w, cc, 'Inter', 'bold'); y += cc + 8;
      }
    } else if (ref.motifs_vi && ref.motifs_vi.length) { g.fillStyle = th.accent; fitText(g, 'Chiến thuật: ' + ref.motifs_vi.join(', '), x, y, w, 25, 'Inter', 'bold'); y += 35; }
    const lb = LABEL[ref.mate ? 'mate' : ref.label];
    // "good"/"excellent" next to "engine prefers X" reads as a contradiction: the preference alone is shown
    const soft = ['good', 'excellent'].includes(ref.label) && ref.best_san && ref.best_san !== ref.san;
    if (lb && ref.label !== 'book' && !soft) {
      let txt = `${lb.vi}  ${lb.sym}`;
      // phone 2 (giám khảo QL02, QL03, QL07: nhãn này quá nhỏ trên điện thoại): chữ 40 px, dài thì xuống hai dòng nếu cột còn chỗ
      const day = (H - L.sub_h - 22) / k, ban = thinkAt(t) || (bc.pv_blocks || []).some(b => t >= b.t0 && t <= b.t1) || (bc.cards || []).some(c => t >= c.t0 && t <= c.t1);
      g.font = 'bold 40px Inter';
      if (L.phone === 2 && !ban && g.measureText(txt).width > (w - 28) * 1.18 && y + 104 + 132 < day) {
        const hai = wrapWords(g, txt, w - 28, 'bold 40px Inter', 2), pw2 = Math.max(...hai.map(d => g.measureText(d).width)) + 28;
        g.fillStyle = lb.col; roundRect(g, x, y - 3, pw2, 98, 8); g.fill();
        g.fillStyle = '#ffffff'; hai.forEach((d, i) => g.fillText(d, x + 14, y + 4 + 44 * i)); y += 106;
      } else {
      if (L.phone === 2) txt = txt.replace(/ GIỮ THẾ/i, '');      // một dòng thì rút gọn để chữ vẫn to
      let fs = L.phone === 2 ? 40 : L.names ? 31 : 27; g.font = `bold ${fs}px Inter`;
      while (g.measureText(txt).width > w - 28 && fs > 18) { fs -= 1; g.font = `bold ${fs}px Inter`; }
      const pw = g.measureText(txt).width + 28;
      g.fillStyle = lb.col; roundRect(g, x, y - 3, pw, fs + 14, 8); g.fill();
      g.fillStyle = '#ffffff'; g.fillText(txt, x + 14, y + 4); y += fs + 22; }
      // the evidence behind "only move": the engine's second choice in the same position (QA V3 BASIC: "+8.6 and
      // only move?" looked implausible without a number)
      if (ref.label === 'great' && ref.second_gap != null && !S.L.names) {
        g.fillStyle = th.dim; fitText(g, `Nước tốt thứ hai kém ${ref.second_gap} điểm % thắng`, x, y - 8, w, 26, 'Inter', 'bold'); y += 30;
      }
    }
  }
  S.panelEnd = y * k;
  const bottom = (H - L.sub_h - 22) / k;
  // analysis line (clearly a variation) takes the graph's place while it is shown
  const think = thinkAt(t);
  const pv = think ? null : (bc.pv_blocks || []).find(b => t >= b.t0 && t <= b.t1);
  const res = (bc.cards || []).find(cd => t >= cd.t0 && t <= cd.t1);
  S.panelCard = !!(think || pv || res) && !!L.graph && L.graph[0] >= L.left_w;   // the card takes the graph's place
  if (think && !res) {
    thinkCard(g, t, think, x, w, bottom);
  } else if (pv && !res && L.phone) {   // bốn nước chia hai dòng, chữ to
    const nc = pv.text.split(' '), nua = Math.ceil(nc.length / 2), ds = [nc.slice(0, nua).join(' '), nc.slice(nua).join(' ')].filter(Boolean);
    let py = Math.max(y + 2, bottom - 80 - 60 * ds.length);
    g.fillStyle = '#8fd0ff'; for (const d of ['BIẾN PHÂN TÍCH –', 'KHÔNG PHẢI VÁN THẬT']) { fitText(g, d, x, py, w, 36, 'Inter', 'bold'); py += 39; }
    g.fillStyle = '#ffffff'; for (const d of ds) { fitText(g, d, x, py + 4, w, 56, '"JetBrains Mono"', '700'); py += 60; }
  } else if (pv && !res) {
    // V3.2: cột chật (tên giải hai dòng, đủ các nhãn) thì khối này gọn lại, dòng nước không đè lên viền đáy (nhóm B, WCL058)
    const to = L.names, hep = to && y + 6 + 134 > bottom, py = hep ? y : Math.max(y + 6, bottom - (to ? 148 : 128)), c1 = hep ? 29 : 32;
    g.fillStyle = to ? '#8fd0ff' : '#4aa8ff'; fitText(g, 'BIẾN PHÂN TÍCH –', x, py, w, to ? c1 : 22, 'Inter', 'bold');
    fitText(g, to ? 'KHÔNG PHẢI VÁN THẬT' : 'KHÔNG PHẢI DIỄN BIẾN THỰC TẾ', x, py + (to ? c1 + (hep ? 2 : 5) : 26), w, to ? c1 : 22, 'Inter', 'bold');
    g.fillStyle = to ? '#ffffff' : '#9fd0ff'; fitText(g, pv.text, x, py + (to ? (hep ? 65 : 82) : 58), w, to ? (hep ? 40 : 44) : 25, '"JetBrains Mono"', to ? '700' : '');
  } else if (res) {
    const a = clamp((t - res.t0) / 0.4) * clamp((res.t1 - t) / 0.4);
    const ry2 = bottom - (L.phone ? 176 : 128);
    if (L.phone) {   // tên hai bên và tỉ số tách dòng
      const m = (res.sub || '').match(/^(.*?)\s+(1-0|0-1|½-½|1\/2-1\/2)\s+(.*)$/), ds = m ? [`${m[1]}  ${m[2].split('-')[0]}`, `${m[3]}  ${m[2].split('-')[1]}`] : wrapWords(g, res.sub || '', w, '700 38px Inter', 2);
      g.save(); g.globalAlpha = a; g.fillStyle = 'rgba(0,0,0,0.55)'; roundRect(g, x - 8, ry2, w + 16, 176, 10); g.fill();
      g.strokeStyle = th.accent; g.lineWidth = 2; roundRect(g, x - 8, ry2, w + 16, 176, 10); g.stroke();
      g.fillStyle = th.accent; fitText(g, res.title, x + w / 2, ry2 + 12, w, 50, th.titleFont, 'bold', 'center');
      g.fillStyle = th.text; ds.forEach((d, i) => fitText(g, d, x + w / 2, ry2 + 76 + i * 46, w - 8, 38, 'Inter', '700', 'center'));
      g.restore(); return;
    }
    g.save(); g.globalAlpha = a; g.fillStyle = 'rgba(0,0,0,0.55)'; roundRect(g, x - 8, ry2, w + 16, 128, 10); g.fill();
    g.strokeStyle = th.accent; g.lineWidth = 2; roundRect(g, x - 8, ry2, w + 16, 128, 10); g.stroke();
    g.fillStyle = th.accent; fitText(g, res.title, x + w / 2, ry2 + 14, w, 40, th.titleFont, 'bold', 'center');
    g.fillStyle = th.text; fitText(g, res.sub || '', x + w / 2, ry2 + 74, w, 25, 'Inter', '', 'center');
    g.restore();
  } else if (!L.graph && bottom - (y + 8) >= 110) {
    // eval history of the moves already played fills the rest of the panel (nothing about later moves is shown)
    evalGraph(g, t, x, y + 8, w, Math.min(230, bottom - (y + 8)));
  }
}
// the invitation to think: whose turn it is and, during the silence, a countdown to the move. Nothing about the
// answer: no square, piece, arrow or engine line is drawn while it is on screen.
function thinkCard(g, t, w0, x, w, bottom) {
  const { th } = S;
  const h = 156, y = bottom - h;
  const a = clamp((t - w0.t0) / 0.3) * clamp((w0.t1 - t) / 0.15);
  g.save(); g.globalAlpha = a;
  g.fillStyle = 'rgba(0,0,0,0.6)'; roundRect(g, x - 8, y, w + 16, h, 12); g.fill();
  g.strokeStyle = th.accent; g.lineWidth = 2.5; roundRect(g, x - 8, y, w + 16, h, 12); g.stroke();
  g.textAlign = 'left'; g.textBaseline = 'top';
  g.fillStyle = th.accent; fitText(g, 'BẠN SẼ ĐI NƯỚC NÀO?', x + 8, y + (S.L.names ? 10 : 14), w - 16, S.L.names ? 36 : 31, 'Inter', '800');
  const side = w0.side === 'w' ? 'TRẮNG' : 'ĐEN';
  g.fillStyle = w0.side === 'w' ? '#f4ecd8' : '#141014'; g.strokeStyle = th.accent; g.lineWidth = 2;
  g.beginPath(); g.arc(x + 22, y + 72, 13, 0, Math.PI * 2); g.fill(); g.stroke();
  g.fillStyle = th.text; if (S.L.names) fitText(g, `ĐẾN LƯỢT ${side}`, x + 48, y + 52, w - 56, 42, 'Inter', '800'); else fitText(g, `Lượt ${side} · hãy tự tìm nước đi`, x + 46, y + 58, w - 54, 27, 'Inter', 'bold');
  // countdown: the bar empties over the silence; the seconds left stand at its right end
  const bx = x + 8, by = y + 112, bw = w - 70, bh = 18;
  const silent = t >= w0.silent_t0;
  const frac = silent ? clamp((w0.t1 - t) / Math.max(0.1, w0.t1 - w0.silent_t0)) : 1;
  g.fillStyle = '#16121a'; roundRect(g, bx, by, bw, bh, 9); g.fill();
  g.fillStyle = th.accent; roundRect(g, bx, by, Math.max(bh, bw * frac), bh, 9); g.fill();
  if (silent) {
    g.fillStyle = th.text; g.font = 'bold 40px Inter'; g.textAlign = 'right'; g.textBaseline = 'middle';
    g.fillText(String(Math.max(1, Math.ceil(w0.t1 - t - 1e-6))), x + w, by + bh / 2 + 1);
  }
  g.restore();
}
const chanDungAt = (t) => !!S.bc.can_canh?.cua.some(([a, b, c]) => c && t >= a && t <= b);   // ô chân dung quân vừa đi: nhãn đánh giá vẫn hiện nếu không bị che
const canCanhAt = (t) => !!S.bc.can_canh && S.bc.can_canh.cua.some(([a, b]) => t >= a && t <= b);
// V3.2: biểu đồ cho điện thoại, đọc như thanh đánh giá kéo theo thời gian: phần kem ở dưới là cơ hội của Trắng, phần tối ở trên là của
// Đen. Không có số li ti ở trục; vạch vàng là thế cân bằng.
function bieuDo(g, t, x, y, w, h, pts) {
  const { th, bc } = S, last = pts[pts.length - 1], lastPly = Math.max(last.ply, (bc.events[0] ? bc.events[0].ply : 1) + 7);
  const X = ply => x + w * (ply / Math.max(1, lastPly)), Y = f => y + h * (1 - f), xe = X(last.ply);
  g.save(); roundRect(g, x, y, w, h, 8); g.clip();
  g.fillStyle = '#04100d'; g.fillRect(x, y, w, h);
  g.fillStyle = '#16121a'; g.fillRect(x, y, xe - x, h);
  g.beginPath(); g.moveTo(x, y + h); g.lineTo(x, Y(pts[0].f)); pts.forEach(p => g.lineTo(X(p.ply), Y(p.f))); g.lineTo(xe, y + h); g.closePath(); g.fillStyle = '#f2eadb'; g.fill();
  g.fillStyle = th.accent; g.fillRect(x, Y(0.5) - 1.5, w, 3); g.restore();
  g.strokeStyle = th.panelEdge; g.lineWidth = 1.5; roundRect(g, x, y, w, h, 8); g.stroke();
  g.fillStyle = th.accent; g.strokeStyle = '#04100d'; g.lineWidth = 3; g.beginPath(); g.arc(Math.min(xe, x + w - 11), clamp(Y(last.f), y + 11, y + h - 11), 10, 0, Math.PI * 2); g.fill(); g.stroke();
  g.font = `800 ${S.L.phone ? 38 : 32}px Inter`; g.textAlign = 'left'; g.textBaseline = 'middle'; g.lineJoin = 'round'; g.lineWidth = 6;
  for (const [s, yy, mau, vien] of [['ĐEN', y + 24, '#e9e2d4', '#16121a'], ['TRẮNG', y + h - 22, '#2a2224', '#f2eadb']]) { g.strokeStyle = vien; g.strokeText(s, x + 12, yy); g.fillStyle = mau; g.fillText(s, x + 12, yy); }
}
function evalGraph(g, t, x, y, w, h) {
  const { th, bc } = S;
  const played = bc.events.filter(e => e.impact_time <= t);
  // the whole game so far: moves before the excerpt (already played) then the excerpt's moves as they land
  const prior = (bc.prior_evals || []).map(p => ({ ply: p.ply, f: evalText(p.eval).frac }));
  const pts = [...prior, ...played.map(e => ({ ply: e.ply, f: evalText(e.eval_after).frac }))];
  if (!pts.length) pts.push({ ply: (bc.events[0] ? bc.events[0].ply - 1 : 0), f: evalText(bc.eval_start).frac });
  const to = S.L.names;                // V3.2: labels large enough for a phone
  if (to) return bieuDo(g, t, x, y, w, h, pts);
  g.fillStyle = th.accent; g.font = `bold ${to ? 31 : 22}px Inter`; g.textAlign = 'left'; g.textBaseline = 'top';
  g.fillText(to ? 'ĐÁNH GIÁ' : 'DIỄN BIẾN ĐÁNH GIÁ', x, y);
  g.font = `bold ${to ? 31 : 22}px Inter`; g.textAlign = 'right'; g.fillStyle = '#f2eadb'; g.fillText(to ? '▲Trắng ▼Đen' : '▲ Trắng  ▼ Đen', x + w, y);
  const ax = 50;                       // room for the axis labels
  const gx = x + ax, gw = w - ax, gy = y + (to ? 38 : 32), gh = h - (to ? 38 : 32) - (to ? 38 : S.v31 ? 30 : 26);
  g.fillStyle = 'rgba(0,0,0,0.28)'; roundRect(g, gx, gy, gw, gh, 6); g.fill();
  g.strokeStyle = th.panelEdge; g.globalAlpha = 0.6; g.lineWidth = 1; roundRect(g, gx, gy, gw, gh, 6); g.stroke(); g.globalAlpha = 1;
  const lastPly = Math.max(pts[pts.length - 1].ply, (bc.events[0] ? bc.events[0].ply : 1) + 7);
  const X = ply => gx + 6 + (gw - 12) * (ply / Math.max(1, lastPly));
  const Y = f => gy + 5 + (gh - 10) * (1 - f);
  // axis: 0 and +/-5 pawns (the curve is the win-chance scale, so the marks are where those evaluations sit)
  g.font = S.v31 ? 'bold 28px Inter' : 'bold 26px Inter'; g.textAlign = 'right'; g.textBaseline = 'middle';
  // a short graph keeps only the 0 line labelled, so the axis numbers never sit on top of each other
  const roomy = Y(evalText({ cp: -500 }).frac) - Y(evalText({ cp: 0 }).frac) >= 26;
  for (const [cp, lab] of (roomy ? [[500, '+5'], [0, '0'], [-500, '−5']] : [[0, '0']])) {
    const yy = Y(evalText({ cp }).frac);
    g.fillStyle = th.panelEdge; g.globalAlpha = cp === 0 ? 0.6 : 0.3; g.fillRect(gx + 2, yy, gw - 4, 1); g.globalAlpha = 1;
    g.fillStyle = th.dim; g.fillText(lab, gx - 6, yy);
  }
  g.beginPath(); g.moveTo(X(pts[0].ply), Y(0.5));
  pts.forEach(p => g.lineTo(X(p.ply), Y(p.f)));
  g.lineTo(X(pts[pts.length - 1].ply), Y(0.5)); g.closePath();
  g.fillStyle = 'rgba(242,234,219,0.22)'; g.fill();
  g.beginPath(); pts.forEach((p, i) => (i ? g.lineTo(X(p.ply), Y(p.f)) : g.moveTo(X(p.ply), Y(p.f))));
  g.strokeStyle = '#f2eadb'; g.lineWidth = 3.6; g.stroke();
  const last = pts[pts.length - 1];
  g.fillStyle = th.accent; g.beginPath(); g.arc(X(last.ply), Y(last.f), 7, 0, Math.PI * 2); g.fill();
  // move-number ticks under the graph
  g.fillStyle = to ? '#f2eadb' : th.dim; g.font = to ? 'bold 34px Inter' : S.v31 ? 'bold 28px Inter' : 'bold 25px Inter'; g.textBaseline = 'top'; g.textAlign = 'center';
  const step = lastPly > 30 ? 10 : 5;
  const sauChu = to ? gx + g.measureText('nước').width + 34 : -1;   // V3.2: số nào chạm chữ "nước" thì bỏ
  for (let mv = step; 2 * mv - 1 <= lastPly; mv += step) if (X(2 * mv - 1) > sauChu) g.fillText(String(mv), X(2 * mv - 1), gy + gh + 4);
  g.textAlign = 'left'; g.fillText('nước', gx, gy + gh + 4);
}
// greedy word wrap into at most `max` lines (the last line keeps the rest; fitText shrinks it only if it must)
function wrapWords(g, s, w, font, max) {
  g.font = font;
  const words = s.split(' '), lines = [];
  let cur = '';
  for (const wd of words) {
    const t = cur ? cur + ' ' + wd : wd;
    if (cur && g.measureText(t).width > w && lines.length < max - 1) { lines.push(cur); cur = wd; } else cur = t;
  }
  if (cur) lines.push(cur);
  return lines;
}
function hr(g, x, y, w, th) { g.fillStyle = th.panelEdge; g.globalAlpha = 0.5; g.fillRect(x, y, w, 1); g.globalAlpha = 1; }
function fitText(g, s, x, y, w, size, font, weight, align = 'left') {
  let fs = size;
  g.font = `${weight} ${fs}px ${font}`;
  while (g.measureText(s).width > w && fs > 12) { fs -= 1; g.font = `${weight} ${fs}px ${font}`; }
  const a = g.textAlign; g.textAlign = align; g.fillText(s, x, y); g.textAlign = a;
}

// ---------------------------------------------------------------- subtitles + title over the 3D frame
function subtitle(g, t) {
  const { W, H, L, th, bc } = S;
  const cap = (bc.captions || []).find(c => t >= c.t0 && t <= c.t1);
  const sy = H - L.sub_h;
  g.save();
  // channel name: small and dim in the bar's bottom-right corner, outside the subtitle area
  if (L.names) {   // V3.2: tên kênh ở khoảng trống trên cột trái, đủ lớn cho điện thoại và không chạm phụ đề
    g.globalAlpha = 0.9; g.fillStyle = th.accent; g.textAlign = 'center'; g.textBaseline = 'middle'; fitText(g, bc.meta.brand || 'ĐẤU TRƯỜNG CỜ VUA 3D', L.left_w / 2, 44, L.left_w - 60, 34, 'Inter', '800', 'center');
  } else {
    g.globalAlpha = 0.6; g.fillStyle = th.dim; g.font = '600 18px Inter'; g.textAlign = 'right'; g.textBaseline = 'bottom';
    g.fillText(bc.meta.brand || 'ĐẤU TRƯỜNG CỜ VUA 3D', W - 22, H - 12);
  }
  g.globalAlpha = 1;
  S.subStat = null;
  if (cap) {
    const a = clamp((t - cap.t0) / 0.08) * clamp((cap.t1 - t) / 0.08);
    g.globalAlpha = a; g.fillStyle = th.text; g.textAlign = 'center'; g.textBaseline = 'middle';
    const maxW = W - 2 * 290;
    let fs = L.names ? 54 : 50; const lines = wrap(g, cap.text, maxW, fs);
    let ls = lines;
    while (ls.length > 2 && fs > 44) { fs -= 2; ls = wrap(g, cap.text, maxW, fs); }   // V3 spec: 42-54 px, max 2 lines
    if (L.names && ls.length === 2) { fs = Math.min(fs, 47); ls = wrap(g, cap.text, maxW, fs); }   // hai dòng nằm gọn trong dải phụ đề
    S.subStat = { size: fs, lines: ls.length, chars: cap.text.length };
    g.font = `600 ${fs}px Inter`;
    const lh = fs * 1.18, y0 = sy + L.sub_h / 2 - (ls.length - 1) * lh / 2;
    // a plate of its own behind the words, then a dark outline: readable on any background
    const tw = Math.max(...ls.map(l => g.measureText(l).width));
    g.fillStyle = 'rgba(0,0,0,0.42)'; roundRect(g, W / 2 - tw / 2 - 26, y0 - lh / 2 - 6, tw + 52, ls.length * lh + 12, 12); g.fill();
    if (L.names) { g.strokeStyle = th.panelEdge; g.lineWidth = 1.5; g.stroke(); }   // V3.2: the same plate as the move caption
    g.fillStyle = th.text;
    // dark outline + soft shadow: readable on any frame, not only on the dark bar
    g.lineJoin = 'round'; g.strokeStyle = 'rgba(0,0,0,0.9)'; g.lineWidth = 6;
    ls.forEach((ln, i) => g.strokeText(ln, W / 2, y0 + i * lh));
    g.shadowColor = 'rgba(0,0,0,0.8)'; g.shadowBlur = 6;
    ls.forEach((ln, i) => g.fillText(ln, W / 2, y0 + i * lh));
  } else {
    // no narration at this instant: the bar names the move on the board (a caption of the picture, styled apart
    // from spoken subtitles: smaller, accent colour, move number first)
    const ev = shownEvent(t);
    if (ev) {
      const a = clamp((t - (ev.start_time ?? 0)) / 0.3);
      const num = `${Math.ceil(ev.ply / 2)}${ev.color === 'w' ? '.' : '...'} ${ev.san}`;
      // the move on a plate in the same place as the subtitles (accent number, no outline: a caption of the
      // picture, not speech)
      g.globalAlpha = a; g.textBaseline = 'middle';
      const yy = sy + L.sub_h / 2;
      g.font = '700 44px Inter'; const wn = g.measureText(num).width;
      g.font = '500 40px Inter'; const wv = g.measureText(ev.vi).width;
      const bw = wn + wv + 80, bx = W / 2 - bw / 2;
      g.fillStyle = 'rgba(0,0,0,0.42)'; roundRect(g, bx, yy - 34, bw, 68, 12); g.fill();
      g.strokeStyle = th.panelEdge; g.lineWidth = 1.5; roundRect(g, bx, yy - 34, bw, 68, 12); g.stroke();
      g.textAlign = 'left'; g.fillStyle = th.accent; g.font = '700 44px Inter'; g.fillText(num, bx + 26, yy + 1);
      g.fillStyle = th.text; g.font = '500 40px Inter'; g.fillText(ev.vi, bx + 54 + wn, yy + 1);
    }
  }
  g.restore();
}
function wrap(g, text, maxW, fs) {
  g.font = `600 ${fs}px Inter`;
  const words = text.split(' '); const out = []; let line = '';
  for (const w of words) { const tt = line ? line + ' ' + w : w; if (g.measureText(tt).width > maxW && line) { out.push(line); line = w; } else line = tt; }
  if (line) out.push(line);
  // balance two lines so the break does not leave one word alone
  if (out.length === 2) {
    const all = text.split(' ');
    let best = null;
    for (let k = 1; k < all.length; k++) {
      const a = all.slice(0, k).join(' '), b = all.slice(k).join(' ');
      const wa = g.measureText(a).width, wb = g.measureText(b).width;
      if (wa > maxW || wb > maxW) continue;
      const sc = Math.abs(wa - wb) - (/[,;:]$/.test(all[k - 1]) ? 120 : 0);
      if (!best || sc < best.sc) best = { sc, l: [a, b] };
    }
    if (best) return best.l;
  }
  return out;
}
function holeCaption(g, t) {
  // the 3D panel's top label: what the warriors are doing (drawn on the UI frame above the hole)
  const { L, th, bc } = S;
  const [hx, hy, hw] = L.hole;
  const tag = (bc.battle_tags || []).find(b => t >= b.t0 && t <= b.t1);
  g.save();
  g.fillStyle = th.accent; g.font = 'bold 13px Inter'; g.textAlign = 'left'; g.textBaseline = 'middle';
  g.restore();
  return tag;
}

window.renderAt = function (t, quality = 0.92) {
  const { g, c } = S;
  g.drawImage(S.bg, 0, 0);
  const [hx, hy, hw, hh] = S.L.hole;
  drawBoardState(g, t);
  if (S.v31) {
    playerStrip(g, t, 'b', S.by - 4 - STRIP31 - 2);
    playerStrip(g, t, 'w', S.by + S.bs + 4 + 2);
  } else {
    playerStrip(g, t, 'b', S.by - 34 - 46 - 4 < 0 ? 4 : S.by - 34 - 50);
    playerStrip(g, t, 'w', S.by + S.bs + 34 + 4);
  }
  rightPanel(g, t);
  if (canCanhAt(t)) {                                                     // khung của ô cận cảnh; hình do bước ghép đặt vào
    const [cx, cy, cw, ch] = S.bc.can_canh.rect; g.save(); g.fillStyle = '#000'; g.fillRect(cx, cy, cw, ch);
    g.strokeStyle = S.th.accent; g.lineWidth = 5; roundRect(g, cx - 2.5, cy - 2.5, cw + 5, ch + 5, 4); g.stroke(); g.restore();
  } else if (S.L.graph && !S.panelCard) {
    // the graph keeps its place; under a long panel text it starts lower, and it gives way when no room is left
    const [ex, ey, ew, eh] = S.L.graph, y0 = Math.max(S.L.phone === 2 ? ey - 66 : ey, S.panelEnd + 10), left = ey + eh - y0;
    if (ex < S.L.left_w || left >= 110) evalGraph(g, t, ex, ex < S.L.left_w ? ey : y0, ew, ex < S.L.left_w ? eh : left);
  }
  if (S.L.event) eventBlock(g, ...S.L.event);
  subtitle(g, t);
  holeCaption(g, t);
  window.lastStats = { t, hole: [hx, hy, hw, hh], board: [S.bx, S.by, S.bs], sub: S.subStat, panelEnd: S.panelEnd };
  return quality === 'png' ? c.toDataURL('image/png') : c.toDataURL('image/jpeg', quality);
};
window.THEMES = Object.keys(THEMES);
window.pageReady = true;
