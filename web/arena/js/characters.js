// Character library: 6 original piece archetypes x 2 colour schemes = 12 templates.
// All geometry is procedural and original (no third-party meshes): Roman-inspired
// legionary (pawn), tower guardian (rook), equestrian (knight), augur (bishop),
// war empress (queen), emperor (king). Each template = Skeleton + SkinnedMesh x 3 LODs.
import * as THREE from 'three';
import { RigBuilder, HUMANOID, HORSE_RIDER } from './rig.js';

export const PALETTES = {
  w: {
    name: 'Imperial Gold',
    primary: { color: 0xc9952e, metalness: 1.0, roughness: 0.34 },   // gold
    secondary: { color: 0xc9ced6, metalness: 1.0, roughness: 0.28 }, // silver
    cloth: { color: 0xe6d8b4, metalness: 0.0, roughness: 0.65 },      // ivory
    cape: { color: 0xa3191c, metalness: 0.0, roughness: 0.78 },       // red cape
    dark: { color: 0x2a2018, metalness: 0.2, roughness: 0.6 },        // leather / visor
    glow: 0xffc860,
    base: 0xd8a945,
  },
  b: {
    name: 'Obsidian Bronze',
    primary: { color: 0x34373e, metalness: 1.0, roughness: 0.36 },    // black steel
    secondary: { color: 0x9a6232, metalness: 1.0, roughness: 0.34 },  // bronze
    cloth: { color: 0x4a1a68, metalness: 0.0, roughness: 0.7 },       // deep purple
    cape: { color: 0x1d0f2a, metalness: 0.0, roughness: 0.82 },       // dark cape
    dark: { color: 0x0e0c10, metalness: 0.3, roughness: 0.55 },
    glow: 0x8fb4e0,   // cold steel: warm gold vs cold steel tells the sides apart without a magenta ring
    base: 0x2e3440,
  },
};

const SLOTS = ['primary', 'secondary', 'cloth', 'cape', 'dark', 'glow'];

export function makeMaterials(color) {
  const P = PALETTES[color];
  const mats = {};
  for (const s of ['primary', 'secondary', 'cloth', 'dark']) {
    mats[s] = new THREE.MeshStandardMaterial({ ...P[s], alphaHash: true, envMapIntensity: 1.0 });
  }
  mats.cape = new THREE.MeshStandardMaterial({ ...P.cape, side: THREE.DoubleSide, alphaHash: true });
  mats.glow = new THREE.MeshStandardMaterial({ color: P.glow, emissive: P.glow, emissiveIntensity: 1.6, roughness: 0.4, alphaHash: true });
  for (const m of Object.values(mats)) m.userData.baseEmissive = m.emissive.clone();
  return mats;
}

// Board-unit height of each piece (crown top), chosen so silhouettes read from above.
export const PIECE_HEIGHT = { p: 0.86, n: 1.18, b: 1.12, r: 1.08, q: 1.22, k: 1.32 };
const MODEL_HEIGHT = { p: 1.84, n: 2.38, b: 2.06, r: 2.0, q: 2.05, k: 2.12 };
export const PIECE_NAMES = {
  p: { vi: 'Lính Lê Dương', en: 'Legionary' },
  n: { vi: 'Kỵ Binh', en: 'Equestrian' },
  b: { vi: 'Tư Tế Chiêm Tinh', en: 'Augur' },
  r: { vi: 'Hộ Vệ Tháp Thành', en: 'Tower Guardian' },
  q: { vi: 'Nữ Hoàng Chiến Binh', en: 'War Empress' },
  k: { vi: 'Hoàng Đế', en: 'Emperor' },
};

// ---------- shared body parts ----------
function legs(R, { r = 0.075, greaves = true, boots = true } = {}) {
  for (const s of ['L', 'R']) {
    const x = s === 'L' ? 0.1 : -0.1;
    R.limb('cloth', 'thigh.' + s, [x, 0.97, 0], [x, 0.54, 0.01], r * 1.15, r * 0.95, 10);
    R.ball('cloth', 'shin.' + s, [x, 0.53, 0.01], r * 0.95, { seg: 8 });
    R.limb(greaves ? 'secondary' : 'cloth', 'shin.' + s, [x, 0.53, 0.01], [x, 0.11, 0], r * 1.0, r * 0.8, 10);
    if (boots) R.box('dark', 'foot.' + s, [x, 0.05, 0.05], [0.11, 0.09, 0.26]);
  }
}
function arms(R, { r = 0.058, bracers = 'secondary', pauldron = 'primary', pr = 0.11 } = {}) {
  for (const s of ['L', 'R']) {
    const x = s === 'L' ? 1 : -1;
    R.limb('cloth', 'upperarm.' + s, [0.22 * x, 1.49, 0], [0.24 * x, 1.21, 0], r * 1.1, r, 9);
    R.ball('cloth', 'forearm.' + s, [0.24 * x, 1.2, 0], r * 0.95, { seg: 8 });
    R.limb(bracers, 'forearm.' + s, [0.24 * x, 1.2, 0], [0.24 * x, 0.96, 0], r * 1.05, r * 0.85, 9);
    R.ball('dark', 'hand.' + s, [0.24 * x, 0.91, 0.0], r * 0.85, { seg: 8 });
    if (pauldron) R.ball(pauldron, 'upperarm.' + s, [0.23 * x, 1.5, 0], pr, { scale: [1.15, 0.75, 1.1], seg: 12, thetaLen: Math.PI * 0.6 });
  }
}
function cuirass(R, { slot = 'primary', w = 1, belt = 'dark' } = {}) {
  // muscle cuirass from waist to shoulders
  R.lathe(slot, 'chest', [[0.0, -0.2], [0.17 * w, -0.2], [0.19 * w, -0.05], [0.21 * w, 0.1], [0.2 * w, 0.2], [0.12 * w, 0.27], [0.0, 0.28]],
    [0, 1.32, 0], { seg: 16, scale: [1.0, 1.0, 0.72] });
  R.lathe(slot, 'spine', [[0.0, -0.14], [0.16 * w, -0.14], [0.17 * w, 0.06], [0.0, 0.06]], [0, 1.12, 0], { seg: 14, scale: [1, 1, 0.72] });
  R.cyl(belt, 'hips', [0, 1.02, 0], 0.17 * w, 0.17 * w, 0.06, { seg: 14, scale: [1, 1, 0.75] });
}
function pteruges(R, slot, { len = 0.22, n = 12, w = 1 } = {}) {
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2;
    const x = Math.sin(a) * 0.17 * w, z = Math.cos(a) * 0.13 * w;
    R.box(slot, 'hips', [x, 0.98 - len / 2, z], [0.065, len, 0.02], [0, a, 0]);
  }
}
function capeMesh(R, { width = 0.46, len = 1.05, top = 1.5 } = {}) {
  const g = new THREE.PlaneGeometry(width, len, 4, Math.max(4, Math.round(8 * R.detail)));
  // curve it slightly around the back
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i);
    p.setZ(i, -Math.pow(x / width, 2) * 0.25 - (0.5 - y / len) * 0.05);
  }
  g.computeVertexNormals();
  R.addWeighted('cape', g, (x, y, z) => {
    const t = Math.min(1, Math.max(0, (top - y) / len));
    if (t < 0.35) return [['chest', 1 - t / 0.35], ['cape.1', t / 0.35]];
    return [['cape.1', 1 - (t - 0.35) / 0.65], ['cape.2', (t - 0.35) / 0.65]];
  }, { pos: [0, top - len / 2, -0.2] });
}
function head(R, { visor = true } = {}) {
  R.limb('cloth', 'neck', [0, 1.52, 0], [0, 1.66, 0], 0.055, 0.05, 8);
  R.ball('dark', 'head', [0, 1.75, 0.01], 0.105, { seg: 12, scale: [0.95, 1.12, 1.02] });
  if (visor) {
    // face guard with dark eye slit: reads as a helmeted warrior, avoids uncanny faces
    R.ball('secondary', 'head', [0, 1.74, 0.025], 0.11, { seg: 12, scale: [1, 1.1, 1], phiLen: Math.PI, rot: [0, -Math.PI / 2, 0] });
    R.box('dark', 'head', [0, 1.765, 0.118], [0.13, 0.022, 0.03]);
    R.box('dark', 'head', [0, 1.715, 0.12], [0.018, 0.06, 0.02]);
    eyes(R, 1.766, 0.131);
  }
}
// two small team-coloured eyes glowing in the visor slit: a stylised face that reads in close-ups (V3 battle panel)
function eyes(R, y, z, bone = 'head') {
  for (const x of [-0.034, 0.034]) R.ball('glow', bone, [x, y, z], 0.013, { seg: 8, scale: [1.5, 0.75, 0.6] });
}
function galeaHelmet(R, slot, crestSlot) {
  R.ball(slot, 'head', [0, 1.78, 0], 0.125, { seg: 14, thetaLen: Math.PI * 0.58, scale: [1, 1.05, 1.08] });
  R.torus(slot, 'head', [0, 1.745, 0], 0.122, 0.012, { rot: [Math.PI / 2, 0, 0], scale: [1, 1.08, 1] });
  R.box(slot, 'head', [0.105, 1.7, 0.03], [0.02, 0.1, 0.09]);
  R.box(slot, 'head', [-0.105, 1.7, 0.03], [0.02, 0.1, 0.09]);
  if (crestSlot) R.box(crestSlot, 'head', [0, 1.94, -0.01], [0.035, 0.1, 0.26]);
}

// ---------- weapons ----------
function gladius(R, hand = 'R', slot = 'secondary', len = 0.42) {
  const x = hand === 'R' ? -0.24 : 0.24;
  R.box('dark', 'hand.' + hand, [x, 0.91, 0.02], [0.03, 0.03, 0.1]);
  R.box('primary', 'hand.' + hand, [x, 0.91, 0.08], [0.11, 0.025, 0.025]);
  R.box(slot, 'hand.' + hand, [x, 0.91, 0.1 + len / 2], [0.055, 0.012, len]);
  R.cone(slot, 'hand.' + hand, [x, 0.91, 0.1 + len + 0.04], 0.028, 0.08, { seg: 4, rot: [Math.PI / 2, 0, 0] });
}
function spear(R, hand = 'R', len = 1.9, tipSlot = 'secondary') {
  const x = hand === 'R' ? -0.24 : 0.24;
  R.limb('dark', 'hand.' + hand, [x, 0.25, 0.02], [x, 0.25 + len, 0.02], 0.018, 0.018, 6);
  R.cone(tipSlot, 'hand.' + hand, [x, 0.25 + len + 0.12, 0.02], 0.04, 0.26, { seg: 4 });
  R.torus('primary', 'hand.' + hand, [x, 0.25 + len - 0.02, 0.02], 0.025, 0.01, { rot: [Math.PI / 2, 0, 0] });
}
function scutum(R, slot, emblem) {
  // tall curved rectangular shield on the left forearm
  R.cyl(slot, 'forearm.L', [0.27, 1.04, 0.05], 0.36, 0.36, 0.62, { seg: 12, open: true, thetaStart: -0.5, thetaLen: 1.0, rot: [0, 0, 0] , scale: [1, 1, 0.55] });
  R.cyl(slot, 'forearm.L', [0.27, 1.04, 0.05], 0.355, 0.355, 0.62, { seg: 12, open: true, thetaStart: -0.5, thetaLen: 1.0, scale: [1, 1, 0.55] });
  R.ball(emblem, 'forearm.L', [0.27, 1.04, 0.255], 0.06, { seg: 10, scale: [1, 1, 0.5] });
}
function roundShield(R, slot, rim, r = 0.26, bone = 'forearm.L') {
  R.cyl(slot, bone, [0.34, 1.07, 0.04], r, r, 0.035, { seg: 18, rot: [0, 0, Math.PI / 2] });
  R.torus(rim, bone, [0.36, 1.07, 0.04], r, 0.018, { seg: 18, rot: [0, Math.PI / 2, 0] });
  R.ball(rim, bone, [0.37, 1.07, 0.04], 0.055, { seg: 10, scale: [0.6, 1, 1] });
}

// ---------- archetypes ----------
function buildPawn(R) {
  legs(R, { r: 0.07 });
  cuirass(R, { slot: 'secondary', w: 0.95 });
  R.box('primary', 'chest', [0, 1.34, 0.14], [0.26, 0.04, 0.02]);  // lorica bands
  R.box('primary', 'chest', [0, 1.26, 0.14], [0.26, 0.04, 0.02]);
  pteruges(R, 'dark', { len: 0.2, n: 10, w: 0.95 });
  R.cyl('cloth', 'hips', [0, 0.93, 0], 0.18, 0.2, 0.16, { seg: 14, scale: [1, 1, 0.75] });
  arms(R, { r: 0.055, pr: 0.1, pauldron: 'secondary' });
  head(R);
  galeaHelmet(R, 'primary', 'cape');
  gladius(R, 'R');
  scutum(R, 'cape', 'primary');
}

function buildRook(R) {
  legs(R, { r: 0.1 });
  cuirass(R, { slot: 'primary', w: 1.35 });
  R.box('secondary', 'chest', [0, 1.3, 0.2], [0.36, 0.32, 0.04]);
  pteruges(R, 'secondary', { len: 0.26, n: 14, w: 1.3 });
  R.cyl('cloth', 'hips', [0, 0.92, 0], 0.23, 0.26, 0.18, { seg: 14, scale: [1, 1, 0.75] });
  // massive arms
  for (const s of ['L', 'R']) {
    const x = s === 'L' ? 1 : -1;
    R.limb('primary', 'upperarm.' + s, [0.24 * x, 1.49, 0], [0.26 * x, 1.21, 0], 0.085, 0.075, 10);
    R.limb('secondary', 'forearm.' + s, [0.26 * x, 1.2, 0], [0.26 * x, 0.96, 0], 0.08, 0.07, 10);
    R.ball('dark', 'hand.' + s, [0.26 * x, 0.9, 0], 0.07, { seg: 8 });
    R.ball('primary', 'upperarm.' + s, [0.27 * x, 1.52, 0], 0.15, { scale: [1.1, 0.8, 1.1], thetaLen: Math.PI * 0.6 });
  }
  // great helm with crenellated crown — rook silhouette
  R.limb('cloth', 'neck', [0, 1.52, 0], [0, 1.66, 0], 0.07, 0.065, 8);
  R.cyl('primary', 'head', [0, 1.76, 0], 0.13, 0.13, 0.24, { seg: 14 });
  R.box('dark', 'head', [0, 1.78, 0.125], [0.16, 0.025, 0.03]);
  eyes(R, 1.781, 0.139);
  R.cyl('secondary', 'head', [0, 1.9, 0], 0.15, 0.13, 0.05, { seg: 14 });
  for (let i = 0; i < 6; i++) {
    const a = i / 6 * Math.PI * 2;
    R.box('secondary', 'head', [Math.sin(a) * 0.125, 1.96, Math.cos(a) * 0.125], [0.06, 0.08, 0.05], [0, a, 0]);
  }
  // tower on the back (battlements) — readable from the top camera
  R.cyl('cloth', 'chest', [0, 1.55, -0.26], 0.17, 0.19, 0.6, { seg: 12 });
  R.cyl('secondary', 'chest', [0, 1.88, -0.26], 0.2, 0.19, 0.06, { seg: 12 });
  for (let i = 0; i < 8; i++) {
    const a = i / 8 * Math.PI * 2;
    R.box('secondary', 'chest', [Math.sin(a) * 0.18, 1.95, -0.26 + Math.cos(a) * 0.18], [0.07, 0.09, 0.05], [0, a, 0]);
  }
  R.box('dark', 'chest', [0, 1.6, -0.08], [0.06, 0.14, 0.02]);
  // war hammer (right hand)
  R.limb('dark', 'hand.R', [-0.26, 0.6, 0.02], [-0.26, 1.35, 0.02], 0.022, 0.022, 6);
  R.box('secondary', 'hand.R', [-0.26, 1.38, 0.02], [0.12, 0.13, 0.28]);
  R.box('primary', 'hand.R', [-0.26, 1.38, 0.17], [0.09, 0.09, 0.04]);
}

function buildBishop(R) {
  // long robe hides the legs; legs still exist for walking under the hem
  legs(R, { r: 0.065, greaves: false });
  R.addWeighted('cloth', new THREE.CylinderGeometry(0.17, 0.3, 0.92, R.seg(16), 4, true), (x, y) => {
    const t = Math.min(1, Math.max(0, (1.06 - y) / 0.92));
    return [['hips', 1 - t * 0.6], ['thigh.L', t * 0.3], ['thigh.R', t * 0.3]];
  }, { pos: [0, 0.6, 0], scale: [1, 1, 0.85] });
  cuirass(R, { slot: 'cloth', w: 0.95, belt: 'primary' });
  R.box('primary', 'chest', [0, 1.3, 0.15], [0.07, 0.5, 0.02]);   // stole
  R.box('secondary', 'spine', [0, 1.06, 0.14], [0.24, 0.05, 0.02]);
  arms(R, { r: 0.06, bracers: 'cloth', pauldron: 'secondary', pr: 0.1 });
  head(R, { visor: true });
  // tall split mitre — bishop silhouette
  R.add('primary', new THREE.CylinderGeometry(0.07, 0.12, 0.34, R.seg(12), 1), 'head', { pos: [0, 1.98, 0], scale: [1, 1, 0.8] });
  R.ball('primary', 'head', [0, 2.15, 0], 0.075, { seg: 10, scale: [1, 1.4, 0.8] });
  R.box('dark', 'head', [0, 2.1, 0.0], [0.17, 0.02, 0.17], [Math.PI / 4, 0, 0]);
  R.ball('glow', 'head', [0, 2.27, 0], 0.03, { seg: 8 });
  // staff with orb (right hand)
  R.limb('secondary', 'hand.R', [-0.24, 0.1, 0.06], [-0.24, 1.7, 0.06], 0.02, 0.016, 6);
  R.torus('primary', 'hand.R', [-0.24, 1.78, 0.06], 0.07, 0.014, { rot: [0, 0, 0] });
  R.ball('glow', 'hand.R', [-0.24, 1.78, 0.06], 0.05, { seg: 10 });
}

function buildQueen(R) {
  legs(R, { r: 0.068 });
  cuirass(R, { slot: 'primary', w: 0.92 });
  R.add('cloth', new THREE.CylinderGeometry(0.17, 0.27, 0.52, R.seg(16), 2, true), 'hips', { pos: [0, 0.8, 0], scale: [1, 1, 0.85] });
  pteruges(R, 'secondary', { len: 0.24, n: 12, w: 0.95 });
  arms(R, { r: 0.054, pr: 0.1 });
  head(R, { visor: true });
  // hair/veil + spiked coronet — queen silhouette
  R.ball('cape', 'head', [0, 1.78, -0.04], 0.12, { seg: 12, scale: [1, 1.15, 1.1] });
  R.cyl('primary', 'head', [0, 1.88, 0], 0.115, 0.105, 0.07, { seg: 16 });
  for (let i = 0; i < 8; i++) {
    const a = i / 8 * Math.PI * 2;
    const x = Math.sin(a) * 0.11, z = Math.cos(a) * 0.11;
    R.cone('primary', 'head', [x, 1.98, z], 0.022, 0.14, { seg: 5 });
    R.ball('glow', 'head', [x, 2.06, z], 0.018, { seg: 6 });
  }
  R.ball('glow', 'head', [0, 1.88, 0.11], 0.025, { seg: 8 });
  capeMesh(R, { width: 0.44, len: 1.15 });
  spear(R, 'R', 1.75, 'secondary');
}

function buildKing(R) {
  legs(R, { r: 0.08 });
  cuirass(R, { slot: 'primary', w: 1.1 });
  R.ball('secondary', 'chest', [0, 1.38, 0.15], 0.07, { seg: 10, scale: [1, 1, 0.4] }); // gorgoneion boss
  R.add('cloth', new THREE.CylinderGeometry(0.19, 0.28, 0.45, R.seg(16), 2, true), 'hips', { pos: [0, 0.83, 0], scale: [1, 1, 0.85] });
  pteruges(R, 'primary', { len: 0.26, n: 14, w: 1.1 });
  arms(R, { r: 0.062, pr: 0.13 });
  head(R, { visor: true });
  // tall closed crown with cross-orb finial — king silhouette
  R.cyl('primary', 'head', [0, 1.9, 0], 0.125, 0.115, 0.1, { seg: 16 });
  for (let i = 0; i < 4; i++) {
    const a = i / 4 * Math.PI * 2;
    R.torus('primary', 'head', [0, 1.95, 0], 0.11, 0.014, { arc: Math.PI, rot: [0, a, 0], seg: 10 });
  }
  R.ball('secondary', 'head', [0, 2.06, 0], 0.035, { seg: 8 });
  R.box('primary', 'head', [0, 2.13, 0], [0.025, 0.12, 0.025]);
  R.box('primary', 'head', [0, 2.14, 0], [0.08, 0.025, 0.025]);
  R.torus('glow', 'head', [0, 1.85, 0], 0.122, 0.008, { rot: [Math.PI / 2, 0, 0] });
  capeMesh(R, { width: 0.56, len: 1.25 });
  R.ball('cape', 'chest', [0, 1.5, -0.1], 0.2, { seg: 12, scale: [1.3, 0.45, 0.8], thetaLen: Math.PI * 0.5 }); // mantle
  // longsword (right) + round shield (left)
  gladius(R, 'R', 'secondary', 0.62);
  roundShield(R, 'cape', 'primary', 0.24);
}

function buildKnight(R) {
  // ---- horse ----
  const H = 'horse.body';
  R.ball('cloth', H, [0, 1.15, 0.0], 0.34, { seg: 14, scale: [0.72, 0.78, 2.0] });
  R.cyl('cape', H, [0, 1.12, 0.02], 0.27, 0.3, 0.5, { seg: 14, open: true, scale: [1, 1, 2.3] }); // caparison
  R.box('dark', H, [0, 1.44, -0.05], [0.36, 0.08, 0.42]);         // saddle
  R.box('primary', H, [0, 1.5, 0.15], [0.3, 0.1, 0.05]);
  R.limb('cloth', 'horse.neck', [0, 1.3, 0.56], [0, 1.78, 0.78], 0.15, 0.11, 12);
  R.box('secondary', 'horse.neck', [0, 1.6, 0.7], [0.06, 0.46, 0.12], [0.45, 0, 0]); // mane plate
  R.limb('cloth', 'horse.head', [0, 1.83, 0.76], [0, 1.68, 1.12], 0.1, 0.07, 10);
  R.box('primary', 'horse.head', [0, 1.79, 0.95], [0.15, 0.1, 0.32], [0.4, 0, 0]);  // chamfron
  R.cone('primary', 'horse.head', [0, 1.98, 0.86], 0.025, 0.16, { seg: 5, rot: [-0.3, 0, 0] });
  R.cone('dark', 'horse.head', [0.06, 1.93, 0.76], 0.025, 0.08, { seg: 4 });
  R.cone('dark', 'horse.head', [-0.06, 1.93, 0.76], 0.025, 0.08, { seg: 4 });
  R.limb('dark', 'horse.tail', [0, 1.27, -0.75], [0, 0.8, -0.95], 0.05, 0.03, 6);
  for (const [s, x, z, bodyY] of [['FL', 0.2, 0.55, 1.03], ['FR', -0.2, 0.55, 1.03], ['BL', 0.2, -0.6, 1.07], ['BR', -0.2, -0.6, 1.07]]) {
    R.limb('cloth', 'leg.' + s + '.u', [x, bodyY, z], [x, bodyY - 0.5, z], 0.075, 0.055, 8);
    R.limb('cloth', 'leg.' + s + '.l', [x, bodyY - 0.5, z], [x, 0.08, z], 0.05, 0.04, 8);
    R.cyl('dark', 'leg.' + s + '.l', [x, 0.05, z + 0.01], 0.055, 0.06, 0.1, { seg: 8 });
  }
  // ---- rider (seated) ----
  const y0 = 1.53; // rider hips height
  for (const s of ['L', 'R']) {
    const x = s === 'L' ? 0.12 : -0.12;
    R.limb('cloth', 'thigh.' + s, [x, y0, 0.0], [x + Math.sign(x) * 0.12, y0 - 0.12, 0.3], 0.07, 0.06, 8);
    R.limb('secondary', 'shin.' + s, [x + Math.sign(x) * 0.12, y0 - 0.12, 0.3], [x + Math.sign(x) * 0.14, y0 - 0.52, 0.22], 0.058, 0.048, 8);
    R.box('dark', 'shin.' + s, [x + Math.sign(x) * 0.14, y0 - 0.56, 0.27], [0.09, 0.07, 0.2]);
  }
  // rider torso: reuse humanoid helpers by shifting (bones are at y0-based offsets)
  const dy = y0 - 1.0;
  R.lathe('primary', 'chest', [[0.0, -0.2], [0.16, -0.2], [0.18, -0.05], [0.2, 0.1], [0.19, 0.2], [0.11, 0.27], [0.0, 0.28]], [0, 1.32 + dy, 0], { seg: 14, scale: [1, 1, 0.72] });
  R.lathe('primary', 'spine', [[0.0, -0.14], [0.15, -0.14], [0.16, 0.06], [0.0, 0.06]], [0, 1.12 + dy, 0], { seg: 12, scale: [1, 1, 0.72] });
  for (const s of ['L', 'R']) {
    const x = s === 'L' ? 1 : -1;
    R.limb('cloth', 'upperarm.' + s, [0.22 * x, 1.49 + dy, 0], [0.24 * x, 1.21 + dy, 0.05], 0.058, 0.052, 8);
    R.limb('secondary', 'forearm.' + s, [0.24 * x, 1.2 + dy, 0.05], [0.24 * x, 0.96 + dy, 0.12], 0.055, 0.045, 8);
    R.ball('dark', 'hand.' + s, [0.24 * x, 0.92 + dy, 0.13], 0.048, { seg: 8 });
    R.ball('secondary', 'upperarm.' + s, [0.23 * x, 1.5 + dy, 0], 0.1, { scale: [1.15, 0.75, 1.1], thetaLen: Math.PI * 0.6 });
  }
  R.limb('cloth', 'neck', [0, 1.52 + dy, 0], [0, 1.66 + dy, 0], 0.05, 0.048, 8);
  R.ball('dark', 'head', [0, 1.75 + dy, 0.01], 0.1, { seg: 12, scale: [0.95, 1.12, 1.02] });
  // crested helmet with horsehair plume (sweeps back) — knight reads as horse+plume
  R.ball('primary', 'head', [0, 1.78 + dy, 0], 0.122, { seg: 12, thetaLen: Math.PI * 0.62, scale: [1, 1.08, 1.08] });
  R.ball('secondary', 'head', [0, 1.74 + dy, 0.02], 0.112, { seg: 12, scale: [1, 1.1, 1], phiLen: Math.PI, rot: [0, -Math.PI / 2, 0] });
  R.box('dark', 'head', [0, 1.765 + dy, 0.12], [0.13, 0.02, 0.03]);
  eyes(R, 1.766 + dy, 0.133);
  R.box('cape', 'head', [0, 1.94 + dy, -0.08], [0.04, 0.1, 0.34], [-0.25, 0, 0]);
  // cape over the horse's back
  const g = new THREE.PlaneGeometry(0.42, 0.75, 3, 6);
  g.computeVertexNormals();
  R.addWeighted('cape', g, (x, y) => {
    const t = Math.min(1, Math.max(0, (2.05 - y) / 0.75));
    return [['cape.1', 1 - t], ['cape.2', t]];
  }, { pos: [0, 1.68, -0.24], rot: [0.5, 0, 0] });
  // lance (right) + round shield (left)
  R.limb('secondary', 'hand.R', [-0.24, 0.92 + dy - 0.1, 0.13 - 0.55], [-0.24, 0.92 + dy + 0.35, 0.13 + 0.95], 0.02, 0.014, 6);
  R.cone('secondary', 'hand.R', [-0.24, 0.92 + dy + 0.4, 0.13 + 1.08], 0.03, 0.18, { seg: 4, rot: [1.24, 0, 0] });
  R.cyl('cape', 'forearm.L', [0.32, 1.08 + dy, 0.12], 0.2, 0.2, 0.03, { seg: 16, rot: [0, 0, Math.PI / 2] });
  R.torus('primary', 'forearm.L', [0.335, 1.08 + dy, 0.12], 0.2, 0.014, { seg: 16, rot: [0, Math.PI / 2, 0] });
}

const BUILDERS = { p: buildPawn, r: buildRook, n: buildKnight, b: buildBishop, q: buildQueen, k: buildKing };

function baseDisc(R, color) {
  // team pedestal under every piece (readable square occupancy from any camera)
  // r 0.5 (was 0.62): smaller pedestals clutter the foreground of low close shots less (QA V3 camera notes)
  R.cyl('primary', 'root', [0, 0.03, 0], 0.5, 0.53, 0.06, { seg: 24 });
  R.torus('glow', 'root', [0, 0.065, 0], 0.48, 0.014, { seg: 24, rot: [Math.PI / 2, 0, 0] });
}

export const LOD_LEVELS = [{ detail: 1.0, dist: 0 }, { detail: 0.55, dist: 11 }, { detail: 0.32, dist: 22 }];

// Build a full character instance: returns { object, skeleton, bones, meshes, materials, stats }.
export function buildCharacter(type, color, { lods = true } = {}) {
  const defs = type === 'n' ? HORSE_RIDER : HUMANOID;
  const materials = makeMaterials(color);
  let skeleton = null;
  const levels = lods ? LOD_LEVELS : [LOD_LEVELS[0]];
  const meshes = [], stats = [];
  for (const L of levels) {
    const R = new RigBuilder(defs, L.detail);
    BUILDERS[type](R);
    baseDisc(R, color);
    if (!skeleton) skeleton = R.buildSkeleton();
    const mesh = R.buildMesh(skeleton, materials, SLOTS);
    meshes.push(mesh);
    stats.push({ detail: L.detail, triangles: Math.round(R.tris), vertices: mesh.geometry.attributes.position.count });
  }
  const scale = PIECE_HEIGHT[type] / MODEL_HEIGHT[type];
  const object = new THREE.Group();
  object.name = `${color}${type}`;
  const holder = new THREE.Group();          // scaled model space
  holder.scale.set(scale * 1.12, scale, scale * 1.12);   // slightly heroic (broader) build
  object.add(holder);
  holder.add(skeleton.bones[0]);
  if (lods) {
    const lod = new THREE.LOD();
    meshes.forEach((m, i) => lod.addLevel(m, levels[i].dist));
    holder.add(lod);
  } else holder.add(meshes[0]);
  const bones = Object.fromEntries(skeleton.bones.map(b => [b.name, b]));
  const rest = Object.fromEntries(skeleton.bones.map(b => [b.name, b.position.clone()]));
  return { object, holder, skeleton, bones, rest, meshes, materials, stats, scale, type, color, height: PIECE_HEIGHT[type] };
}
