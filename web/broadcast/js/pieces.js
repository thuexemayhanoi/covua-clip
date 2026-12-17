// Original vector chess pieces (drawn for this project; no third-party piece set).
// Each piece is a set of SVG path strings in a 100x100 box, base on y=90.
// White: ivory body, dark bronze outline. Black: obsidian body, gold outline (keeps contrast on dark squares).

const BASE = 'M22 92 Q22 84 30 83 L70 83 Q78 84 78 92 Z';
const COLLAR = (y, w) => `M${50 - w} ${y} Q50 ${y - 4} ${50 + w} ${y} Q50 ${y + 4} ${50 - w} ${y} Z`;

export const PIECE_PATHS = {
  p: {
    body: ['M33 83 Q36 70 42 62 L58 62 Q64 70 67 83 Z', COLLAR(61, 13), 'M50 26 A13 13 0 1 1 49.9 26 Z', BASE],
    detail: [],
  },
  r: {
    body: [
      'M34 83 L37 48 L63 48 L66 83 Z',
      'M29 46 L29 24 L37 24 L37 31 L45 31 L45 24 L55 24 L55 31 L63 31 L63 24 L71 24 L71 46 Z',
      COLLAR(47, 19), BASE],
    detail: ['M38 58 L62 58', 'M37 70 L63 70'],
  },
  b: {
    body: [
      'M36 83 Q40 70 44 63 L56 63 Q60 70 64 83 Z', COLLAR(62, 14),
      'M50 18 Q66 32 63 48 Q61 58 50 60 Q39 58 37 48 Q34 32 50 18 Z',
      'M50 8 A5 5 0 1 1 49.9 8 Z', BASE],
    detail: ['M54 31 L45 43', 'M45 52 L55 52'],
  },
  q: {
    body: [
      'M34 83 Q38 64 41 50 L59 50 Q62 64 66 83 Z', COLLAR(51, 18),
      'M30 46 L24 22 L37 36 L42 16 L50 32 L58 16 L63 36 L76 22 L70 46 Z',
      'M24 21 A4 4 0 1 1 23.9 21 Z', 'M42 15 A4 4 0 1 1 41.9 15 Z', 'M58 15 A4 4 0 1 1 57.9 15 Z',
      'M76 21 A4 4 0 1 1 75.9 21 Z', BASE],
    detail: ['M40 66 L60 66'],
  },
  k: {
    body: [
      'M34 83 Q38 64 41 52 L59 52 Q62 64 66 83 Z', COLLAR(52, 18),
      'M31 49 Q26 34 38 30 Q45 28 50 36 Q55 28 62 30 Q74 34 69 49 Z',
      'M47 8 L53 8 L53 15 L60 15 L60 21 L53 21 L53 30 L47 30 L47 21 L40 21 L40 15 L47 15 Z', BASE],
    detail: ['M40 66 L60 66', 'M50 36 L50 47'],
  },
  n: {
    body: [
      // horse head and neck, facing left
      'M30 83 L72 83 Q76 66 70 50 Q66 34 58 24 L57 12 L50 20 L46 14 L43 23 Q33 28 27 40 L20 52 Q18 59 25 61 Q31 61 36 56 Q41 54 46 52 Q40 64 30 83 Z',
      BASE],
    detail: ['M57 28 Q66 42 68 60', 'M23 54 L27 53'],
    eye: [40, 34, 2.6],
  },
};

const cache = new Map();

export function pieceImage(type, color, size, theme) {
  const key = `${type}${color}${size}${theme.name}`;
  if (cache.has(key)) return cache.get(key);
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const g = c.getContext('2d');
  const k = size / 100;
  g.scale(k, k);
  const P = PIECE_PATHS[type];
  const white = color === 'w';
  const pal = white ? theme.pieceW : theme.pieceB;
  // soft contact shadow
  g.fillStyle = 'rgba(0,0,0,0.28)';
  g.beginPath(); g.ellipse(51, 92, 30, 4.5, 0, 0, Math.PI * 2); g.fill();
  const grad = g.createLinearGradient(20, 10, 80, 92);
  grad.addColorStop(0, pal.light); grad.addColorStop(0.55, pal.mid); grad.addColorStop(1, pal.dark);
  g.lineJoin = 'round'; g.lineCap = 'round';
  if (!white) {
    // black pieces: a light halo under the gold outline keeps the silhouette on dark squares at phone size
    g.strokeStyle = 'rgba(244,232,196,0.92)'; g.lineWidth = 8.5;
    for (const d of P.body) g.stroke(new Path2D(d));
  }
  for (const d of P.body) {
    const p = new Path2D(d);
    g.fillStyle = grad; g.fill(p);
    g.strokeStyle = pal.outline; g.lineWidth = 3.4; g.stroke(p);
  }
  g.strokeStyle = pal.detail; g.lineWidth = 2.4;
  for (const d of P.detail) g.stroke(new Path2D(d));
  if (P.eye) { g.fillStyle = pal.outline; g.beginPath(); g.arc(P.eye[0], P.eye[1], P.eye[2], 0, Math.PI * 2); g.fill(); }
  // rim highlight
  g.globalCompositeOperation = 'source-atop';
  const hl = g.createLinearGradient(0, 0, 100, 0);
  hl.addColorStop(0, 'rgba(255,255,255,0.18)'); hl.addColorStop(0.35, 'rgba(255,255,255,0)');
  g.fillStyle = hl; g.fillRect(0, 0, 100, 100);
  cache.set(key, c);
  return c;
}
