// Character library: 6 original piece archetypes x 2 colour schemes = 12 templates.
// All geometry is procedural and original (no third-party meshes): Roman-inspired
// legionary (pawn), tower guardian (rook), equestrian (knight), augur (bishop),
// war empress (queen), emperor (king). Each template = Skeleton + SkinnedMesh x 3 LODs.
import * as THREE from 'three';
import { RigBuilder, HUMANOID, HORSE_RIDER } from './rig.js';
import { noiseCanvas } from './util.js';
import { faceGeometry, muscleLimb, cuirassGeometry, capeGeometry, horseBodyGeometry, horseHeadGeometry, skirtGeometry } from './sculpt.js';

export const PALETTES = {
  w: {
    name: 'Imperial Gold',
    primary: { color: 0xc9952e, metalness: 1.0, roughness: 0.3 },    // gold
    secondary: { color: 0xc9ced6, metalness: 1.0, roughness: 0.24 }, // silver
    cloth: { color: 0xe9dcbc, metalness: 0.0, roughness: 0.86 },      // ivory wool
    cape: { color: 0xb01c1f, metalness: 0.0, roughness: 0.82 },       // red cape
    dark: { color: 0x4a3222, metalness: 0.0, roughness: 0.58 },       // brown leather
    skin: { color: 0xc98e68, metalness: 0.0, roughness: 0.5 },
    hair: { color: 0x5a3a22, metalness: 0.0, roughness: 0.75 },
    hide: { color: 0xd9d3c8, metalness: 0.0, roughness: 0.55 },       // grey-white horse
    glow: 0xffc860,
    sheen: 0xfff2d8,
    base: 0xd8a945,
  },
  b: {
    name: 'Obsidian Bronze',
    primary: { color: 0x3c4049, metalness: 1.0, roughness: 0.3 },     // blued black steel
    secondary: { color: 0xa86a36, metalness: 1.0, roughness: 0.3 },   // bronze
    cloth: { color: 0x5b2380, metalness: 0.0, roughness: 0.86 },      // deep purple wool
    cape: { color: 0x2c1440, metalness: 0.0, roughness: 0.82 },       // dark violet cape
    dark: { color: 0x1c1512, metalness: 0.0, roughness: 0.55 },       // black leather
    skin: { color: 0xc98e68, metalness: 0.0, roughness: 0.5 },        // same skin tone on both sides
    hair: { color: 0x1d1611, metalness: 0.0, roughness: 0.75 },
    hide: { color: 0x2b211b, metalness: 0.0, roughness: 0.5 },        // black-brown horse
    glow: 0x8fb4e0,   // cold steel: warm gold vs cold steel tells the sides apart without a magenta ring
    sheen: 0xc8a8ff,
    base: 0x2e3440,
  },
};

const SLOTS = ['primary', 'secondary', 'cloth', 'cape', 'dark', 'glow', 'skin', 'hair', 'hide', 'eye'];

// Shared surface textures (seeded, made once): hammered metal, woven cloth, grained leather, skin pores.
// Metal and cloth no longer share one plastic sheen (QA V3: "gold, wood and cloth reflect the same").
let TEX = null;
function textures() {
  if (TEX) return TEX;
  const lin = (t) => { t.colorSpace = THREE.NoColorSpace; return t; };
  const metal = lin(noiseCanvas(256, 401, (u, v, fbm) => { const n = fbm(u * 3, v * 3); const k = 150 + 90 * n; return [k, k, k]; }));
  metal.repeat.set(2, 2);
  const weave = lin(noiseCanvas(256, 402, (u, v, fbm) => {
    const a = Math.sin(u * 64 * Math.PI) * 0.5 + 0.5, b = Math.sin(v * 64 * Math.PI) * 0.5 + 0.5;
    const k = 120 + 70 * (((Math.floor(u * 32) + Math.floor(v * 32)) % 2) ? a : b) + 50 * fbm(u * 6, v * 6);
    return [k, k, k];
  }));
  weave.repeat.set(3, 3);
  const grain = lin(noiseCanvas(256, 403, (u, v, fbm) => { const n = fbm(u * 10, v * 10); const k = 110 + 120 * n * n; return [k, k, k]; }));
  grain.repeat.set(2, 2);
  TEX = { metal, weave, grain };
  return TEX;
}

export function makeMaterials(color) {
  const P = PALETTES[color];
  const T = textures();
  const mats = {};
  for (const s of ['primary', 'secondary']) {
    mats[s] = new THREE.MeshStandardMaterial({ ...P[s], alphaHash: true, envMapIntensity: 1.25, roughnessMap: T.metal, bumpMap: T.metal, bumpScale: 0.6 });
  }
  mats.cloth = new THREE.MeshPhysicalMaterial({ ...P.cloth, alphaHash: true, sheen: 1.0, sheenRoughness: 0.45, sheenColor: new THREE.Color(P.sheen),
    bumpMap: T.weave, bumpScale: 1.2, envMapIntensity: 0.6 });
  mats.cape = new THREE.MeshPhysicalMaterial({ ...P.cape, side: THREE.DoubleSide, alphaHash: true, sheen: 1.0, sheenRoughness: 0.35,
    sheenColor: new THREE.Color(P.sheen).multiplyScalar(0.7), bumpMap: T.weave, bumpScale: 0.8, envMapIntensity: 0.6 });
  mats.dark = new THREE.MeshStandardMaterial({ ...P.dark, alphaHash: true, bumpMap: T.grain, bumpScale: 1.0, roughnessMap: T.grain, envMapIntensity: 0.8 });
  mats.skin = new THREE.MeshPhysicalMaterial({ ...P.skin, alphaHash: true, sheen: 0.35, sheenRoughness: 0.6, sheenColor: new THREE.Color(0xffc8a8),
    bumpMap: T.grain, bumpScale: 0.15, envMapIntensity: 0.5 });
  mats.hair = new THREE.MeshStandardMaterial({ ...P.hair, alphaHash: true, bumpMap: T.weave, bumpScale: 1.5 });
  mats.hide = new THREE.MeshPhysicalMaterial({ ...P.hide, alphaHash: true, sheen: 0.6, sheenRoughness: 0.4, sheenColor: new THREE.Color(0xfff4e0), envMapIntensity: 0.7 });
  mats.eye = new THREE.MeshStandardMaterial({ color: 0xf1ece2, roughness: 0.2, metalness: 0, alphaHash: true });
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

// ---------- shared body parts (V3 pass 7: sculpted, muscled, with faces) ----------
// Weights for parts spanning the spine/chest joint (cuirass): blend by height so the torso bends smoothly.
const torsoW = (yS, yC) => (x, y) => { const t = Math.min(1, Math.max(0, (y - yS) / (yC - yS))); return [['spine', 1 - t], ['chest', t]]; };

function legs(R, { r = 0.075, greaves = true, boots = true, bare = false } = {}) {
  for (const s of ['L', 'R']) {
    const x = s === 'L' ? 0.1 : -0.1;
    R.add('cloth', muscleLimb([x, 0.99, 0], [x, 0.55, 0.012], r * 1.45, r * 1.0, { belly: 0.14, at: 0.3, seg: R.seg(14) }), 'thigh.' + s);
    R.ball(greaves ? 'secondary' : 'skin', 'shin.' + s, [x, 0.535, 0.03], r * 0.98, { seg: 10, scale: [1, 0.9, 0.9] });   // knee
    R.add(bare ? 'skin' : 'cloth', muscleLimb([x, 0.53, 0.012], [x, 0.12, -0.005], r * 1.08, r * 0.7, { belly: 0.24, at: 0.28, seg: R.seg(12) }), 'shin.' + s);
    if (greaves) R.add('secondary', muscleLimb([x, 0.5, 0.03], [x, 0.16, 0.015], r * 1.12, r * 0.86, { belly: 0.2, at: 0.3, seg: R.seg(12), flat: 0.95 }), 'shin.' + s);
    if (boots) {
      R.ball('dark', 'foot.' + s, [x, 0.06, 0.06], 0.075, { seg: 10, scale: [0.85, 0.7, 1.9] });
      R.cyl('dark', 'foot.' + s, [x, 0.12, 0.0], r * 0.78, r * 0.8, 0.09, { seg: 10 });
    }
  }
}

function hand(R, s, x, y, z, r = 0.058, slot = 'dark') {
  // gauntlet: palm + finger block + thumb, reads as a fist at close range
  R.ball(slot, 'hand.' + s, [x, y, z], r * 0.95, { seg: 10, scale: [0.78, 1.0, 0.95] });
  R.ball(slot, 'hand.' + s, [x, y - r * 0.75, z + r * 0.12], r * 0.72, { seg: 8, scale: [0.85, 0.9, 1.0] });
  R.ball(slot, 'hand.' + s, [x + (s === 'L' ? -1 : 1) * r * 0.55, y - r * 0.2, z + r * 0.5], r * 0.34, { seg: 6, scale: [1, 1.5, 1] });
}

function arms(R, { r = 0.06, bracers = 'secondary', pauldron = 'primary', pr = 0.12, bare = true, dy = 0, dz = 0 } = {}) {
  for (const s of ['L', 'R']) {
    const x = s === 'L' ? 1 : -1;
    R.ball(bare ? 'skin' : 'cloth', 'upperarm.' + s, [0.225 * x, 1.49 + dy, 0], r * 1.25, { seg: 10 });   // deltoid under the pauldron
    R.add(bare ? 'skin' : 'cloth', muscleLimb([0.228 * x, 1.48 + dy, 0], [0.245 * x, 1.21 + dy, dz * 0.4], r * 1.28, r * 0.95, { belly: 0.24, at: 0.42, seg: R.seg(12) }), 'upperarm.' + s);
    R.ball(bare ? 'skin' : 'cloth', 'forearm.' + s, [0.245 * x, 1.2 + dy, dz * 0.4], r * 0.98, { seg: 8 });
    R.add(bare ? 'skin' : 'cloth', muscleLimb([0.245 * x, 1.2 + dy, dz * 0.4], [0.245 * x, 0.96 + dy, dz], r * 1.12, r * 0.72, { belly: 0.22, at: 0.25, seg: R.seg(11) }), 'forearm.' + s);
    if (bracers) R.add(bracers, muscleLimb([0.245 * x, 1.13 + dy, dz * 0.6], [0.245 * x, 0.97 + dy, dz], r * 1.12, r * 0.92, { belly: 0.06, seg: R.seg(11) }), 'forearm.' + s);
    hand(R, s, 0.245 * x, 0.915 + dy, dz, r * 0.98);
    if (pauldron) {
      R.ball(pauldron, 'upperarm.' + s, [0.235 * x, 1.52 + dy, 0], pr, { scale: [1.2, 0.72, 1.15], seg: 14, thetaLen: Math.PI * 0.58 });
      R.ball(pauldron, 'upperarm.' + s, [0.25 * x, 1.46 + dy, 0], pr * 0.92, { scale: [1.12, 0.6, 1.08], seg: 14, thetaLen: Math.PI * 0.5 });
    }
  }
}

function cuirass(R, { slot = 'primary', w = 1, belt = 'dark', dy = 0, pecs = 1 } = {}) {
  // muscle cuirass from waist to shoulders: pectorals, sternum and abdominal plates are modelled in the metal
  const g = cuirassGeometry(0.97 + dy, w, R.detail, { pecs });
  g.scale(1, 0.9, 1); g.translate(0, (0.97 + dy) * 0.1, 0);
  R.addWeighted(slot, g, torsoW(1.12 + dy, 1.36 + dy));
  R.cyl(belt, 'hips', [0, 1.0 + dy, 0], 0.172 * w, 0.175 * w, 0.065, { seg: 16, scale: [1, 1, 0.76] });
  R.box('primary', 'hips', [0, 1.0 + dy, 0.13 * w], [0.08, 0.055, 0.02]);   // belt buckle
}

function pteruges(R, slot, { len = 0.22, n = 12, w = 1 } = {}) {
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2;
    const x = Math.sin(a) * 0.175 * w, z = Math.cos(a) * 0.135 * w;
    R.box(slot, 'hips', [x, 0.975 - len / 2, z], [0.06, len, 0.016], [0.08 * Math.cos(a), a, 0]);
    R.box('primary', 'hips', [x * 1.02, 0.975 - len + 0.012, z * 1.02], [0.062, 0.02, 0.02], [0, a, 0]);   // metal tip
  }
}

function capeMesh(R, { width = 0.46, len = 1.05, top = 1.5 } = {}) {
  const g = capeGeometry(width, len, R.detail);
  R.addWeighted('cape', g, (x, y, z) => {
    const t = Math.min(1, Math.max(0, (top - y) / len));
    if (t < 0.35) return [['chest', 1 - t / 0.35], ['cape.1', t / 0.35]];
    return [['cape.1', 1 - (t - 0.35) / 0.65], ['cape.2', (t - 0.35) / 0.65]];
  }, { pos: [0, top - len / 2, -0.2] });
}

// Sculpted head with a face: skull, brow, eye sockets with eyes, nose, cheekbones, mouth, chin, ears.
// expr: stern | fierce | calm. beard / hair options; returns the head centre for helmets and crowns.
function head(R, { y = 1.765, z = 0.012, r = 0.118, expr = 'stern', beard = null, hair = 'short', neckR = 0.064 } = {}) {
  R.add('skin', muscleLimb([0, y - 0.25, -0.005], [0, y - 0.09, 0.0], neckR * 1.15, neckR, { belly: 0.05, seg: R.seg(12) }), 'neck');
  const F = faceGeometry(r, R.detail, { expr });
  R.add('skin', F.geom, 'head', { pos: [0, y, z] });
  const P = (X, Y, dz = 0) => { const q = F.at(X, Y); return [q[0], y + q[1], z + q[2] + dz]; };
  // nose: a wedge on the sculpted bridge (reads at small sizes where the displacement alone does not)
  const n0 = P(0, -0.12);
  R.add('skin', new THREE.ConeGeometry(r * 0.13, r * 0.42, 4), 'head', { pos: [0, n0[1], n0[2] - r * 0.02], rot: [0.32, Math.PI / 4, 0], scale: [1, 1, 0.75] });
  R.ball('skin', 'head', [0, n0[1] - r * 0.18, n0[2] + r * 0.04], r * 0.11, { seg: 8, scale: [1.3, 0.8, 0.9] });   // nose tip
  const m0 = P(0, -0.5);
  R.box('dark', 'head', [0, m0[1], m0[2] - r * 0.01], [r * 0.42, r * 0.055, r * 0.06]);                              // mouth
  for (const sx of [-1, 1]) {
    const e = P(sx * 0.31, 0.05);
    R.ball('eye', 'head', [e[0], e[1], e[2] - r * 0.06], r * 0.15, { seg: 10, scale: [1.2, 0.72, 0.75] });
    R.ball('dark', 'head', [e[0] * 0.96, e[1] - r * 0.005, e[2] + r * 0.035], r * 0.075, { seg: 8, scale: [1, 1, 0.4] });   // iris
    R.box('skin', 'head', [e[0], e[1] + r * 0.1, e[2] - r * 0.02], [r * 0.36, r * 0.07, r * 0.1], [0, 0, sx * F.browTilt * 0.5]);  // upper lid
    const b = P(sx * 0.31, 0.25);
    R.box('hair', 'head', [b[0], b[1], b[2] + r * 0.01], [r * 0.44, r * 0.1, r * 0.12], [0, 0, sx * F.browTilt]);
    R.ball('skin', 'head', [sx * r * 0.87, y - r * 0.05, z - r * 0.1], r * 0.2, { seg: 8, scale: [0.45, 1.25, 0.8] });   // ear
  }
  if (hair === 'short') R.ball('hair', 'head', [0, y + r * 0.12, z - r * 0.12], r * 1.02, { seg: 14, thetaLen: Math.PI * 0.5, scale: [0.9, 1.0, 1.0], rot: [-0.5, 0, 0] });
  if (hair === 'long') {
    R.ball('hair', 'head', [0, y + r * 0.1, z - r * 0.1], r * 1.06, { seg: 14, thetaLen: Math.PI * 0.55, scale: [0.92, 1.04, 1.04], rot: [-0.55, 0, 0] });
    R.add('hair', muscleLimb([0, y - r * 0.2, z - r * 0.95], [0, y - r * 3.6, z - r * 1.5], r * 0.75, r * 0.35, { belly: 0.15, at: 0.2, seg: R.seg(10), flat: 0.6 }), 'head');
  }
  if (beard) {
    const bs = beard === 'full' ? 1.0 : 0.72;
    R.ball('hair', 'head', [0, y - r * 0.62, z + r * 0.42], r * 0.62 * bs, { seg: 12, scale: [1.25, 1.15, 0.8], thetaStart: 0 });
    R.box('hair', 'head', [0, y - r * 0.36, z + r * 0.86], [r * 0.6, r * 0.12, r * 0.12]);   // moustache
  }
  return { y, z, r };
}

function galeaHelmet(R, slot, crestSlot, H) {
  const { y, z, r } = H;
  R.ball(slot, 'head', [0, y + r * 0.22, z - r * 0.04], r * 1.14, { seg: 16, thetaLen: Math.PI * 0.5, scale: [0.95, 1.0, 1.05] });
  R.torus('secondary', 'head', [0, y + r * 0.22, z - r * 0.04], r * 1.09, r * 0.09, { rot: [Math.PI / 2, 0, 0], scale: [0.95, 1.05, 1] });
  R.box(slot, 'head', [0, y + r * 0.42, z + r * 1.0], [r * 1.5, r * 0.16, r * 0.35], [0.25, 0, 0]);              // brow guard
  for (const sx of [-1, 1]) R.box(slot, 'head', [sx * r * 0.92, y - r * 0.28, z + r * 0.35], [r * 0.12, r * 0.95, r * 0.75], [0, sx * 0.25, 0]);   // cheek guards
  R.box(slot, 'head', [0, y - r * 0.15, z - r * 1.05], [r * 1.4, r * 0.5, r * 0.12], [-0.3, 0, 0]);             // neck guard
  if (crestSlot) {
    R.box('secondary', 'head', [0, y + r * 1.25, z - r * 0.05], [r * 0.18, r * 0.22, r * 1.9]);
    R.ball(crestSlot, 'head', [0, y + r * 1.62, z - r * 0.1], r * 0.95, { seg: 12, scale: [0.22, 0.55, 1.15] });
  }
}

// ---------- weapons ----------
function gladius(R, hand = 'R', slot = 'secondary', len = 0.42) {
  const x = hand === 'R' ? -0.245 : 0.245;
  R.cyl('dark', 'hand.' + hand, [x, 0.9, 0.04], 0.016, 0.016, 0.1, { seg: 8, rot: [Math.PI / 2, 0, 0] });
  R.ball('primary', 'hand.' + hand, [x, 0.9, -0.015], 0.028, { seg: 8 });
  R.box('primary', 'hand.' + hand, [x, 0.9, 0.1], [0.12, 0.03, 0.03]);
  R.add(slot, bladeGeometry(len, 0.058), 'hand.' + hand, { pos: [x, 0.9, 0.115] });
}
function bladeGeometry(len, wd) {
  // leaf blade with a raised spine and a point (lathe flattened to a blade)
  const pts = [[0.001, 0], [wd * 0.5, 0.02], [wd * 0.42, len * 0.35], [wd * 0.55, len * 0.72], [wd * 0.3, len * 0.92], [0.001, len * 1.05]].map(([r, y]) => new THREE.Vector2(r, y));
  const g = new THREE.LatheGeometry(pts, 6);
  g.scale(1, 1, 0.2);
  g.rotateX(Math.PI / 2);
  g.computeVertexNormals();
  return g;
}
function spear(R, hand = 'R', len = 1.9, tipSlot = 'secondary') {
  const x = hand === 'R' ? -0.245 : 0.245;
  R.limb('dark', 'hand.' + hand, [x, 0.25, 0.02], [x, 0.25 + len, 0.02], 0.019, 0.017, 8);
  R.add(tipSlot, bladeGeometry(0.3, 0.07), 'hand.' + hand, { pos: [x, 0.25 + len - 0.02, 0.02], rot: [-Math.PI / 2, 0, 0] });
  R.torus('primary', 'hand.' + hand, [x, 0.25 + len - 0.02, 0.02], 0.024, 0.01, { rot: [Math.PI / 2, 0, 0] });
}
function scutum(R, slot, emblem) {
  // tall curved rectangular shield on the left forearm, with a metal rim and boss
  R.cyl(slot, 'forearm.L', [0.28, 1.04, 0.05], 0.36, 0.36, 0.62, { seg: 14, open: true, thetaStart: -0.5, thetaLen: 1.0, scale: [1, 1, 0.55] });
  R.cyl(slot, 'forearm.L', [0.28, 1.04, 0.05], 0.355, 0.355, 0.62, { seg: 14, open: true, thetaStart: -0.5, thetaLen: 1.0, scale: [1, 1, 0.55] });
  // gold rim along the top and bottom edges and a vertical spine (no face-like arcs)
  for (const dy of [-0.3, 0.3]) R.cyl('primary', 'forearm.L', [0.28, 1.04 + dy, 0.05], 0.365, 0.365, 0.022, { seg: 14, open: true, thetaStart: -0.5, thetaLen: 1.0, scale: [1, 1, 0.56] });
  R.box('primary', 'forearm.L', [0.28 + 0.36 * Math.sin(0) , 1.04, 0.05 + 0.36 * 0.56], [0.03, 0.6, 0.02]);
  R.ball(emblem, 'forearm.L', [0.28, 1.04, 0.255], 0.07, { seg: 12, scale: [1, 1, 0.55] });
}
function roundShield(R, slot, rim, r = 0.26, bone = 'forearm.L') {
  R.cyl(slot, bone, [0.34, 1.07, 0.04], r, r, 0.035, { seg: 22, rot: [0, 0, Math.PI / 2] });
  R.torus(rim, bone, [0.36, 1.07, 0.04], r, 0.02, { seg: 22, rot: [0, Math.PI / 2, 0] });
  R.ball(rim, bone, [0.37, 1.07, 0.04], 0.06, { seg: 12, scale: [0.6, 1, 1] });
  R.torus(rim, bone, [0.362, 1.07, 0.04], r * 0.6, 0.01, { seg: 18, rot: [0, Math.PI / 2, 0] });
}

// ---------- archetypes ----------
function buildPawn(R) {
  legs(R, { r: 0.072 });
  cuirass(R, { slot: 'secondary', w: 0.97 });
  for (const yy of [1.36, 1.29, 1.22]) R.box('primary', 'chest', [0, yy, 0.155], [0.27, 0.025, 0.02]);  // lorica bands
  pteruges(R, 'dark', { len: 0.2, n: 10, w: 0.97 });
  R.cyl('cloth', 'hips', [0, 0.93, 0], 0.18, 0.21, 0.16, { seg: 16, scale: [1, 1, 0.76] });
  arms(R, { r: 0.06, pr: 0.11, pauldron: 'secondary' });
  const H = head(R, { expr: 'fierce' });
  galeaHelmet(R, 'primary', 'cape', H);
  gladius(R, 'R');
  scutum(R, 'cape', 'primary');
}

function buildRook(R) {
  legs(R, { r: 0.1 });
  cuirass(R, { slot: 'primary', w: 1.3, pecs: 1.3 });
  R.box('secondary', 'chest', [0, 1.3, 0.21], [0.34, 0.26, 0.03]);
  pteruges(R, 'secondary', { len: 0.26, n: 14, w: 1.3 });
  R.cyl('cloth', 'hips', [0, 0.92, 0], 0.23, 0.26, 0.18, { seg: 16, scale: [1, 1, 0.76] });
  arms(R, { r: 0.082, pr: 0.155, bracers: 'secondary', pauldron: 'primary' });
  // open great helm with a nasal bar over a bearded face; crenellated crown keeps the rook silhouette
  const H = head(R, { expr: 'stern', beard: 'full', neckR: 0.08, r: 0.122 });
  const { y, z, r } = H;
  R.cyl('primary', 'head', [0, y + r * 0.55, z - r * 0.05], r * 1.12, r * 1.14, r * 1.05, { seg: 18 });
  R.box('primary', 'head', [0, y + r * 0.02, z + r * 1.06], [r * 0.16, r * 0.75, r * 0.12]);                  // nasal
  for (const sx of [-1, 1]) R.box('primary', 'head', [sx * r * 0.95, y - r * 0.15, z + r * 0.2], [r * 0.16, r * 0.9, r * 0.8]);
  R.cyl('secondary', 'head', [0, y + r * 1.15, z - r * 0.05], r * 1.25, r * 1.12, r * 0.38, { seg: 18 });
  for (let i = 0; i < 6; i++) {
    const a = i / 6 * Math.PI * 2;
    R.box('secondary', 'head', [Math.sin(a) * r * 1.05, y + r * 1.55, z - r * 0.05 + Math.cos(a) * r * 1.05], [r * 0.5, r * 0.55, r * 0.4], [0, a, 0]);
  }
  // tower on the back (battlements): readable from the top camera
  // in the armour's colour with metal bands and an arrow slit: from behind it reads as a tower, not a blank roll
  R.cyl('primary', 'chest', [0, 1.55, -0.26], 0.14, 0.16, 0.52, { seg: 16 });
  for (const yy of [1.38, 1.6]) R.cyl('secondary', 'chest', [0, yy, -0.26], 0.165 - (yy - 1.38) * 0.05, 0.168 - (yy - 1.38) * 0.05, 0.035, { seg: 16 });
  R.box('dark', 'chest', [0, 1.7, -0.405], [0.035, 0.12, 0.02]);
  R.cyl('secondary', 'chest', [0, 1.83, -0.26], 0.175, 0.15, 0.06, { seg: 16 });
  for (let i = 0; i < 8; i++) {
    const a = i / 8 * Math.PI * 2;
    R.box('secondary', 'chest', [Math.sin(a) * 0.155, 1.9, -0.26 + Math.cos(a) * 0.155], [0.065, 0.085, 0.045], [0, a, 0]);
  }
  // war hammer (right hand)
  R.limb('dark', 'hand.R', [-0.245, 0.6, 0.02], [-0.245, 1.35, 0.02], 0.024, 0.024, 8);
  R.box('secondary', 'hand.R', [-0.245, 1.38, 0.02], [0.13, 0.14, 0.3]);
  R.box('primary', 'hand.R', [-0.245, 1.38, 0.18], [0.1, 0.1, 0.04]);
  R.cone('secondary', 'hand.R', [-0.245, 1.38, -0.2], 0.05, 0.14, { seg: 6, rot: [-Math.PI / 2, 0, 0] });
}

function buildBishop(R) {
  // long robe hides the legs; legs still exist for walking under the hem
  legs(R, { r: 0.068, greaves: false });
  R.addWeighted('cloth', new THREE.CylinderGeometry(0.18, 0.31, 0.92, R.seg(20), 6, true), (x, y) => {
    const t = Math.min(1, Math.max(0, (1.06 - y) / 0.92));
    return [['hips', 1 - t * 0.6], ['thigh.L', t * 0.3], ['thigh.R', t * 0.3]];
  }, { pos: [0, 0.6, 0], scale: [1, 1, 0.86] });
  R.torus('primary', 'hips', [0, 0.16, 0], 0.305, 0.012, { rot: [Math.PI / 2, 0, 0], scale: [1, 0.86, 1], seg: 20 });   // hem trim
  cuirass(R, { slot: 'cloth', w: 0.97, belt: 'primary', pecs: 0.4 });
  R.box('primary', 'chest', [0, 1.3, 0.16], [0.075, 0.55, 0.02]);   // stole
  for (const yy of [1.45, 1.3, 1.15]) R.ball('glow', 'chest', [0, yy, 0.175], 0.014, { seg: 6 });
  arms(R, { r: 0.062, bracers: 'primary', pauldron: 'secondary', pr: 0.105, bare: false });
  const H = head(R, { expr: 'calm', beard: 'full', hair: 'short' });
  const { y, z, r } = H;
  // tall split mitre: bishop silhouette
  R.add('primary', new THREE.CylinderGeometry(r * 0.62, r * 1.05, r * 2.6, R.seg(16), 1), 'head', { pos: [0, y + r * 1.9, z - r * 0.05], scale: [1, 1, 0.8] });
  R.ball('primary', 'head', [0, y + r * 3.3, z - r * 0.05], r * 0.62, { seg: 12, scale: [1, 1.5, 0.8] });
  R.box('dark', 'head', [0, y + r * 2.95, z - r * 0.05], [r * 1.4, r * 0.16, r * 1.4], [Math.PI / 4, 0, 0]);
  R.box('secondary', 'head', [0, y + r * 1.9, z + r * 0.78], [r * 0.18, r * 2.4, r * 0.05]);
  R.ball('glow', 'head', [0, y + r * 4.2, z - r * 0.05], r * 0.25, { seg: 8 });
  // staff with orb (right hand)
  R.limb('secondary', 'hand.R', [-0.245, 0.1, 0.06], [-0.245, 1.7, 0.06], 0.021, 0.017, 8);
  R.torus('primary', 'hand.R', [-0.245, 1.78, 0.06], 0.075, 0.015, { rot: [0, 0, 0] });
  R.ball('glow', 'hand.R', [-0.245, 1.78, 0.06], 0.052, { seg: 12 });
}

function buildQueen(R) {
  legs(R, { r: 0.068 });
  cuirass(R, { slot: 'primary', w: 0.92, pecs: 0.5 });
  R.add('cloth', new THREE.CylinderGeometry(0.17, 0.28, 0.54, R.seg(20), 3, true), 'hips', { pos: [0, 0.79, 0], scale: [1, 1, 0.86] });
  pteruges(R, 'secondary', { len: 0.24, n: 12, w: 0.95 });
  arms(R, { r: 0.056, pr: 0.1 });
  const H = head(R, { expr: 'stern', hair: 'long', r: 0.112, neckR: 0.056 });
  const { y, z, r } = H;
  // spiked coronet: queen silhouette
  R.cyl('primary', 'head', [0, y + r * 0.95, z - r * 0.08], r * 1.0, r * 0.95, r * 0.55, { seg: 18 });
  for (let i = 0; i < 8; i++) {
    const a = i / 8 * Math.PI * 2;
    const x = Math.sin(a) * r * 0.96, zz = z - r * 0.08 + Math.cos(a) * r * 0.96;
    R.cone('primary', 'head', [x, y + r * 1.75, zz], r * 0.2, r * 1.2, { seg: 5 });
    R.ball('glow', 'head', [x, y + r * 2.4, zz], r * 0.15, { seg: 6 });
  }
  R.ball('glow', 'head', [0, y + r * 0.95, z + r * 0.92], r * 0.2, { seg: 8 });
  capeMesh(R, { width: 0.46, len: 1.15 });
  spear(R, 'R', 1.75, 'secondary');
}

function buildKing(R) {
  legs(R, { r: 0.082 });
  cuirass(R, { slot: 'primary', w: 1.1, pecs: 1.1 });
  R.ball('secondary', 'chest', [0, 1.38, 0.165], 0.07, { seg: 12, scale: [1, 1, 0.4] }); // gorgoneion boss
  R.add('cloth', new THREE.CylinderGeometry(0.19, 0.29, 0.46, R.seg(20), 3, true), 'hips', { pos: [0, 0.83, 0], scale: [1, 1, 0.86] });
  pteruges(R, 'primary', { len: 0.26, n: 14, w: 1.1 });
  arms(R, { r: 0.065, pr: 0.135 });
  const H = head(R, { expr: 'stern', beard: 'full', hair: 'short', r: 0.12 });
  const { y, z, r } = H;
  // tall closed crown with cross finial: king silhouette
  R.cyl('primary', 'head', [0, y + r * 1.05, z - r * 0.05], r * 1.08, r * 1.0, r * 0.85, { seg: 20 });
  for (let i = 0; i < 4; i++) {
    const a = i / 4 * Math.PI * 2;
    R.torus('primary', 'head', [0, y + r * 1.45, z - r * 0.05], r * 0.95, r * 0.12, { arc: Math.PI, rot: [0, a, 0], seg: 12 });
  }
  R.ball('secondary', 'head', [0, y + r * 2.4, z - r * 0.05], r * 0.3, { seg: 10 });
  R.box('primary', 'head', [0, y + r * 2.95, z - r * 0.05], [r * 0.2, r * 0.95, r * 0.2]);
  R.box('primary', 'head', [0, y + r * 3.05, z - r * 0.05], [r * 0.65, r * 0.2, r * 0.2]);
  R.torus('glow', 'head', [0, y + r * 0.7, z - r * 0.05], r * 1.08, r * 0.07, { rot: [Math.PI / 2, 0, 0] });
  capeMesh(R, { width: 0.58, len: 1.25 });
  R.ball('cape', 'chest', [0, 1.52, -0.08], 0.21, { seg: 14, scale: [1.3, 0.45, 0.8], thetaLen: Math.PI * 0.5 }); // mantle
  R.ball('cape', 'chest', [0, 1.56, -0.02], 0.18, { seg: 14, scale: [1.45, 0.3, 1.1], thetaLen: Math.PI * 0.5 }); // fur collar
  gladius(R, 'R', 'secondary', 0.62);
  roundShield(R, 'cape', 'primary', 0.24);
}

function buildKnight(R) {
  // ---- horse: modelled barrel, arched neck with mane, long head with muzzle and ears, jointed legs ----
  const H = 'horse.body';
  R.add('hide', horseBodyGeometry(R.detail), H, { pos: [0, 1.15, 0] });
  // barding skirt (caparison) hung below the belly line, gold hem top and bottom; the hide shows above it
  R.add('cape', skirtGeometry(0.29, 0.32, 0.28, R.detail), H, { pos: [0, 1.07, 0.02], scale: [1, 1, 2.3] });
  R.torus('primary', H, [0, 1.21, 0.02], 0.3, 0.012, { rot: [Math.PI / 2, 0, 0], scale: [1, 2.3, 1], seg: 32 });
  R.box('cape', H, [0, 1.405, -0.05], [0.5, 0.04, 0.6], [0, 0, 0]);   // saddle cloth
  R.box('dark', H, [0, 1.44, -0.05], [0.38, 0.08, 0.44]);           // saddle
  R.box('primary', H, [0, 1.5, 0.16], [0.32, 0.12, 0.05]);           // pommel
  R.box('primary', H, [0, 1.49, -0.27], [0.34, 0.12, 0.05]);         // cantle
  const neck = muscleLimb([0, 1.26, 0.56], [0, 1.84, 0.8], 0.17, 0.085, { belly: 0.08, at: 0.35, seg: R.seg(14) });
  neck.scale(0.66, 1, 1);
  R.add('hide', neck, 'horse.neck');
  for (let i = 0; i < 10; i++) {                                     // mane: tufts along the crest
    const t = i / 9, yy = 1.34 + t * 0.52, zz = 0.47 + t * 0.27;
    R.box('hair', 'horse.neck', [0, yy, zz - 0.1], [0.045, 0.11, 0.075], [0.55 - t * 0.3, 0, 0]);
  }
  const hr = 0.75;   // head pitch: muzzle down and forward
  R.add('hide', horseHeadGeometry(R.detail), 'horse.head', { pos: [0, 1.8, 0.95], rot: [hr, 0, 0] });
  const hp = (d, up = 0) => [0, 1.8 - Math.sin(hr) * d + Math.cos(hr) * up, 0.95 + Math.cos(hr) * d + Math.sin(hr) * up];
  R.ball('dark', 'horse.head', hp(0.25, -0.01), 0.075, { seg: 12, scale: [1.2, 1.05, 1.1] });              // dark muzzle
  R.box('primary', 'horse.head', hp(0.02, 0.095), [0.11, 0.025, 0.34], [hr, 0, 0]);                      // chamfron plate
  R.cone('primary', 'horse.head', hp(-0.12, 0.14), 0.022, 0.14, { seg: 6, rot: [-0.3, 0, 0] });
  for (const sx of [-1, 1]) {
    const e = hp(-0.1, 0.03), ear = hp(-0.24, 0.1);
    R.cone('hide', 'horse.head', [sx * 0.06, ear[1] + 0.05, ear[2]], 0.03, 0.12, { seg: 6, rot: [-0.25, 0, sx * -0.3] });   // ears
    R.ball('dark', 'horse.head', [sx * 0.105, e[1], e[2]], 0.022, { seg: 8, scale: [0.6, 1, 1.2] });                      // eyes
    R.box('dark', 'horse.head', [sx * 0.1, hp(0.08)[1], hp(0.08)[2]], [0.012, 0.03, 0.3], [hr, 0, 0]);                    // bridle strap
  }
  R.add('hair', muscleLimb([0, 1.3, -0.74], [0, 0.72, -0.94], 0.045, 0.075, { belly: 0.35, at: 0.6, seg: R.seg(10) }), 'horse.tail');
  for (const [s, x, z, bodyY] of [['FL', 0.18, 0.55, 1.03], ['FR', -0.18, 0.55, 1.03], ['BL', 0.18, -0.6, 1.07], ['BR', -0.18, -0.6, 1.07]]) {
    const back = s[0] === 'B';
    const kz = z + (back ? -0.05 : 0.02), ru = back ? 0.125 : 0.105;
    R.add('hide', muscleLimb([x, bodyY + 0.12, z], [x, bodyY - 0.5, kz], ru, 0.048, { belly: 0.2, at: 0.2, seg: R.seg(12), rings: 9 }), 'leg.' + s + '.u');
    R.ball('hide', 'leg.' + s + '.l', [x, bodyY - 0.5, kz], 0.05, { seg: 10, scale: [0.9, 1.1, 1] });   // knee / hock
    R.add('hide', muscleLimb([x, bodyY - 0.5, kz], [x, 0.14, z], 0.046, 0.036, { belly: 0.04, seg: R.seg(10) }), 'leg.' + s + '.l');
    R.ball('hide', 'leg.' + s + '.l', [x, 0.13, z + 0.012], 0.044, { seg: 8, scale: [0.95, 1, 1.15] });  // fetlock
    R.cyl('dark', 'leg.' + s + '.l', [x, 0.055, z + 0.025], 0.046, 0.062, 0.1, { seg: 12 });             // hoof
  }
  // ---- rider (seated) ----
  const y0 = 1.53; // rider hips height
  const dy = y0 - 1.0;
  for (const s of ['L', 'R']) {
    const x = s === 'L' ? 0.12 : -0.12, sx = Math.sign(x);
    R.add('cloth', muscleLimb([x, y0, 0.0], [x + sx * 0.12, y0 - 0.12, 0.3], 0.08, 0.06, { belly: 0.12, seg: R.seg(10) }), 'thigh.' + s);
    R.add('secondary', muscleLimb([x + sx * 0.12, y0 - 0.12, 0.3], [x + sx * 0.14, y0 - 0.52, 0.22], 0.064, 0.048, { belly: 0.18, seg: R.seg(10) }), 'shin.' + s);
    R.ball('dark', 'shin.' + s, [x + sx * 0.14, y0 - 0.56, 0.27], 0.07, { seg: 10, scale: [0.85, 0.7, 1.7] });
  }
  cuirass(R, { slot: 'primary', w: 0.95, dy });
  arms(R, { r: 0.058, pr: 0.105, pauldron: 'secondary', dy, dz: 0.12 });
  const Hd = head(R, { y: 1.765 + dy, expr: 'fierce', hair: 'short' });
  galeaHelmet(R, 'primary', null, Hd);
  // horsehair plume sweeping back: knight reads as horse + plume
  R.ball('cape', 'head', [0, Hd.y + Hd.r * 1.6, Hd.z - Hd.r * 0.9], Hd.r * 1.3, { seg: 12, scale: [0.22, 0.55, 1.4], rot: [-0.25, 0, 0] });
  // cape over the horse's back
  const g = capeGeometry(0.42, 0.75, R.detail, 3);
  R.addWeighted('cape', g, (x, y) => {
    const t = Math.min(1, Math.max(0, (2.05 - y) / 0.75));
    return [['cape.1', 1 - t], ['cape.2', t]];
  }, { pos: [0, 1.68, -0.24], rot: [0.5, 0, 0] });
  // lance (right) + round shield (left)
  R.limb('secondary', 'hand.R', [-0.245, 0.92 + dy - 0.1, 0.12 - 0.55], [-0.245, 0.92 + dy + 0.35, 0.12 + 0.95], 0.021, 0.015, 8);
  R.cone('secondary', 'hand.R', [-0.245, 0.92 + dy + 0.4, 0.12 + 1.08], 0.032, 0.2, { seg: 6, rot: [1.24, 0, 0] });
  R.cyl('cape', 'forearm.L', [0.33, 1.08 + dy, 0.12], 0.2, 0.2, 0.03, { seg: 20, rot: [0, 0, Math.PI / 2] });
  R.torus('primary', 'forearm.L', [0.345, 1.08 + dy, 0.12], 0.2, 0.016, { seg: 20, rot: [0, Math.PI / 2, 0] });
  R.ball('primary', 'forearm.L', [0.35, 1.08 + dy, 0.12], 0.05, { seg: 10, scale: [0.6, 1, 1] });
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
