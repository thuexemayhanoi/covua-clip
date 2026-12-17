// V3.1 pieces for phone screens (original vector shapes drawn for this project; no third-party piece set).
// 100x100 box, base on y=94. Fuller bodies and heads than the V3 set; heights: pawn 78 %, rook 81 %, knight 85 %,
// bishop 86 %, queen 88 %, king 88 % of the square. White: near-black outline 7 units thick; black: a light rim
// 6 units thick, so each colour keeps its silhouette on both square colours. Colours come from themes31.json.

const BASE = 'M17 94 Q17 85 26 84 L74 84 Q83 85 83 94 Z';
const lens = (y, w) => `M${50 - w} ${y} Q50 ${y - 6} ${50 + w} ${y} Q50 ${y + 6} ${50 - w} ${y} Z`;
const disc = (cx, cy, r) => `M${cx} ${cy - r} A${r} ${r} 0 1 1 ${cx - 0.1} ${cy - r} Z`;

export const PIECE_PATHS31 = {
  p: {
    body: ['M30 84 Q32 68 42 55 L58 55 Q68 68 70 84 Z', lens(52, 17), disc(50, 31, 14.5),
      'M20 94 Q20 86 28 85 L72 85 Q80 86 80 94 Z'],
    detail: [],
  },
  r: {
    body: ['M31 84 L34 45 L66 45 L69 84 Z', 'M27 46 L73 46 L70 38 L30 38 Z',
      'M25 39 L25 13 L35.5 13 L35.5 21 L44.5 21 L44.5 13 L55.5 13 L55.5 21 L64.5 21 L64.5 13 L75 13 L75 39 Z', BASE],
    detail: ['M35 58 L65 58', 'M33 71 L67 71'],
  },
  b: {
    body: ['M31 84 Q36 73 42 69 L58 69 Q64 73 69 84 Z', lens(67, 20),
      'M50 18 Q73 33 69 51 Q66 63 50 65 Q34 63 31 51 Q27 33 50 18 Z', disc(50, 13, 5.5), BASE],
    detail: ['M57 31 L46 45', 'M39 56 L61 56'],
    detailW: 3.4,
  },
  n: {
    body: ['M27 84 L75 84 Q79 62 73 45 Q67 27 57 19 L57 9 L49 16 L44 10 L41 20 Q29 26 22 39 L14 53 Q11 63 21 65 Q29 66 35 60 Q41 57 48 55 Q37 66 27 84 Z', BASE],
    detail: ['M58 24 Q69 40 70 62', 'M18 58 L23 57'],
    eye: [39, 33, 3.2],
  },
  q: {
    body: ['M30 84 Q35 70 39 61 L61 61 Q65 70 70 84 Z', lens(58, 22),
      'M27 55 L16 25 L35 40 L32 15 L45 35 L50 13 L55 35 L68 15 L65 40 L84 25 L73 55 Z',
      disc(16, 21, 4.5), disc(32, 11, 4.5), disc(50, 9, 4.5), disc(68, 11, 4.5), disc(84, 21, 4.5), BASE],
    detail: ['M38 72 L62 72'],
  },
  k: {
    body: ['M32 84 Q36 70 40 61 L60 61 Q64 70 68 84 Z', lens(58, 21),
      'M27 55 Q18 37 35 31 Q45 28 50 37 Q55 28 65 31 Q82 37 73 55 Z',
      'M46 6 L54 6 L54 13 L61 13 L61 20.5 L54 20.5 L54 28 L46 28 L46 20.5 L39 20.5 L39 13 L46 13 Z', BASE],
    detail: ['M50 38 L50 52', 'M38 72 L62 72'],
  },
};

const cache = new Map();

export function pieceImage31(type, color, size, P31) {
  const key = `${type}${color}${size}${P31.id || ''}${P31.scale || 1}`;
  if (cache.has(key)) return cache.get(key);
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const g = c.getContext('2d');
  // the 100-unit box scaled about its centre, so a piece stays centred in its square at any scale
  const k = (P31.scale || 1) * size / 100;
  g.translate(size / 2, size / 2); g.scale(k, k); g.translate(-50, -50);
  const P = PIECE_PATHS31[type];
  const st = color === 'w' ? P31.white : P31.black;
  const parts = P.body.map((d) => new Path2D(d));
  g.lineJoin = 'round'; g.lineCap = 'round';
  // 1. outer outline: every part stroked thick first, so the fills below cover its inner half
  g.strokeStyle = st.outline; g.lineWidth = st.outline_w;
  for (const p of parts) g.stroke(p);
  // 2. flat-ish fill (a gentle top-to-bottom shade, no gloss)
  const grad = g.createLinearGradient(0, 5, 0, 94);
  grad.addColorStop(0, st.top); grad.addColorStop(1, st.bottom);
  // 3. each part filled then edged, in order: later parts sit on earlier ones and keep a visible seam
  for (const p of parts) { g.fillStyle = grad; g.fill(p); g.strokeStyle = st.line; g.lineWidth = st.line_w; g.stroke(p); }
  g.strokeStyle = st.line; g.lineWidth = (P.detailW || st.line_w + 0.4) * (st.detail_k ?? 1);
  for (const d of P.detail) g.stroke(new Path2D(d));
  if (P.eye) { g.fillStyle = st.line; g.beginPath(); g.arc(P.eye[0], P.eye[1], P.eye[2], 0, Math.PI * 2); g.fill(); }
  cache.set(key, c);
  return c;
}
