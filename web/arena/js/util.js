// Shared deterministic helpers. Nothing here may read the wall clock or Math.random:
// every frame must be a pure function of (episode, t).
import * as THREE from 'three';

export function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function hashStr(s) {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; }
  return h >>> 0;
}

export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (t) => { t = clamp(t); return t * t * (3 - 2 * t); };
export const smoother = (t) => { t = clamp(t); return t * t * t * (t * (t * 6 - 15) + 10); };
export const easeOut = (t) => { t = clamp(t); return 1 - (1 - t) * (1 - t); };
export const easeIn = (t) => { t = clamp(t); return t * t; };
export const seg = (t, a, b) => clamp((t - a) / Math.max(1e-6, b - a));
export const pulse = (t, a, b) => (t >= a && t <= b) ? Math.sin(Math.PI * seg(t, a, b)) : 0;

// Board geometry: square size 1, a1 at (-3.5, 0, 3.5), h8 at (3.5, 0, -3.5).
// White sits at +z (near the default camera), black at -z.
export const FILES = 'abcdefgh';
export function sqToXZ(sq) {
  const f = FILES.indexOf(sq[0]);
  const r = parseInt(sq[1], 10) - 1;
  return [f - 3.5, 3.5 - r];
}
export function sqToVec(sq, y = 0) {
  const [x, z] = sqToXZ(sq);
  return new THREE.Vector3(x, y, z);
}

export function lerpAngle(a, b, t) {
  let d = ((b - a + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
  return a + d * t;
}

// Value-noise texture painter used for marble, sand and stone (seeded, deterministic).
export function noiseCanvas(size, seed, paint) {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const g = c.getContext('2d');
  const img = g.createImageData(size, size);
  const rnd = mulberry32(seed);
  const grid = 64;
  const lattice = new Float32Array((grid + 1) * (grid + 1));
  for (let i = 0; i < lattice.length; i++) lattice[i] = rnd();
  const vnoise = (x, y) => {
    // tileable value noise on a (grid x grid) lattice
    x = ((x % grid) + grid) % grid; y = ((y % grid) + grid) % grid;
    const xi = Math.floor(x), yi = Math.floor(y);
    const xf = x - xi, yf = y - yi;
    const x1 = (xi + 1) % grid, y1 = (yi + 1) % grid;
    const a = lattice[yi * (grid + 1) + xi], b = lattice[yi * (grid + 1) + x1];
    const c2 = lattice[y1 * (grid + 1) + xi], d = lattice[y1 * (grid + 1) + x1];
    const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
    return a + (b - a) * u + (c2 - a) * v + (a - b - c2 + d) * u * v;
  };
  const fbm = (x, y, oct = 5) => {
    let s = 0, amp = 0.5, f = 1;
    for (let o = 0; o < oct; o++) { s += amp * vnoise(x * f, y * f); f *= 2; amp *= 0.5; }
    return s;
  };
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const u = x / size * 8, v = y / size * 8;
      const [r, gg, b] = paint(u, v, fbm, rnd);
      const k = (y * size + x) * 4;
      img.data[k] = r; img.data[k + 1] = gg; img.data[k + 2] = b; img.data[k + 3] = 255;
    }
  }
  g.putImageData(img, 0, 0);
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

export function hexToRgb(hex) {
  return [(hex >> 16) & 255, (hex >> 8) & 255, hex & 255];
}
