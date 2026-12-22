// Five arena environments; the Roman Colosseum is the flagship. All geometry is
// procedural and original. Every environment keeps the same 8x8 board on a stone dais.
import * as THREE from 'three';
import { Sky } from 'three/addons/objects/Sky.js';
import { mulberry32, noiseCanvas } from './util.js';

export const ENVIRONMENTS = {
  colosseum: { vi: 'Đấu Trường La Mã', sunElev: 32, sunAzim: 215, turbidity: 6, rayleigh: 1.6, fog: 0xd8b98c, fogD: 0.0065, exposure: 0.82, keyColor: 0xffe2b8, key: 2.6, hemi: [0xbcd2ff, 0x5a4026, 0.9], kind: 'colosseum' },
  sunset_temple: { vi: 'Đền Hoàng Hôn', sunElev: 6, sunAzim: 250, turbidity: 9, rayleigh: 2.6, fog: 0xc88a5a, fogD: 0.009, exposure: 0.8, keyColor: 0xffb27a, key: 2.8, hemi: [0x9c8cc8, 0x4a2a1a, 0.8], kind: 'temple' },
  mountain_fortress: { vi: 'Pháo Đài Núi Tuyết', sunElev: 18, sunAzim: 140, turbidity: 3, rayleigh: 1.0, fog: 0xa9b8c8, fogD: 0.012, exposure: 0.8, keyColor: 0xe8f0ff, key: 2.3, hemi: [0xbfd6ff, 0x3a3e46, 1.0], kind: 'fortress' },
  desert_ruins: { vi: 'Tàn Tích Sa Mạc', sunElev: 58, sunAzim: 190, turbidity: 10, rayleigh: 1.2, fog: 0xe3c79a, fogD: 0.006, exposure: 0.75, keyColor: 0xfff0d8, key: 3.0, hemi: [0xd6e4ff, 0x8a6a3e, 0.8], kind: 'ruins' },
  opera_house: { vi: 'Nhà Hát Opera', sunElev: 52, sunAzim: 205, turbidity: 2, rayleigh: 0.4, fog: 0x1a0d08, fogD: 0.011, exposure: 1.05, keyColor: 0xffe2b8, key: 3.0, hemi: [0x9a7458, 0x1a0e08, 0.7], kind: 'opera' },
  night_hall: { vi: 'Đại Sảnh Đêm Đuốc', sunElev: -8, sunAzim: 200, turbidity: 2, rayleigh: 0.4, fog: 0x10131c, fogD: 0.018, exposure: 1.15, keyColor: 0x9db8ff, key: 1.4, hemi: [0x3a4a7a, 0x2a1808, 0.85], kind: 'night' },
};

function stoneMat(seed, base = [176, 160, 136], repeat = 4, rough = 0.85) {
  const tex = noiseCanvas(256, seed, (u, v, fbm) => {
    const n = fbm(u * 2, v * 2);
    const k = 0.78 + n * 0.4;
    return [base[0] * k, base[1] * k, base[2] * k].map(x => Math.min(255, x));
  });
  tex.repeat.set(repeat, repeat);
  return new THREE.MeshStandardMaterial({ map: tex, roughness: rough, metalness: 0 });
}

function arcadeTexture(seed, color = [214, 196, 160]) {
  // one bay = arch opening; three storeys of arches, alpha-tested
  const c = document.createElement('canvas');
  c.width = 128; c.height = 384;
  const g = c.getContext('2d');
  const rnd = mulberry32(seed);
  g.fillStyle = `rgb(${color.join(',')})`; g.fillRect(0, 0, 128, 384);
  for (let i = 0; i < 400; i++) { g.fillStyle = `rgba(0,0,0,${rnd() * 0.06})`; g.fillRect(rnd() * 128, rnd() * 384, 6, 3); }
  g.globalCompositeOperation = 'destination-out';
  for (let s = 0; s < 3; s++) {
    const y0 = s * 128;
    g.beginPath();
    g.moveTo(26, y0 + 118); g.lineTo(26, y0 + 58); g.arc(64, y0 + 58, 38, Math.PI, 0); g.lineTo(102, y0 + 118); g.closePath();
    g.fill();
  }
  g.globalCompositeOperation = 'source-over';
  g.fillStyle = 'rgba(80,60,40,0.55)';
  for (let s = 0; s < 3; s++) { g.fillRect(0, s * 128 + 118, 128, 10); g.fillRect(6, s * 128 + 20, 10, 98); g.fillRect(112, s * 128 + 20, 10, 98); }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping;
  return t;
}

function dais(group) {
  const m1 = stoneMat(11, [168, 150, 124], 3, 0.8);
  const m2 = stoneMat(12, [148, 132, 110], 3, 0.85);
  const steps = [[13.5, 0.25, -0.795, m2], [12.2, 0.25, -0.545, m1], [10.8, 0.25, -0.295, m2], [9.8, 0.13, -0.095, m1]];
  for (const [w, h, y, m] of steps) {
    const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, w), m);
    b.position.y = y; b.receiveShadow = true; b.castShadow = false;
    group.add(b);
  }
}

function brazier(group, x, z, flames, height = 1.5) {
  const stone = new THREE.MeshStandardMaterial({ color: 0x8a7a62, roughness: 0.8 });
  const bronze = new THREE.MeshStandardMaterial({ color: 0x8a5a2a, metalness: 1, roughness: 0.4 });
  const pillar = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.28, height, 12), stone);
  pillar.position.set(x, -0.92 + height / 2, z); pillar.castShadow = true; group.add(pillar);
  const bowl = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.2, 0.3, 14), bronze);
  bowl.position.set(x, -0.92 + height + 0.15, z); group.add(bowl);
  const flame = new THREE.Mesh(new THREE.ConeGeometry(0.28, 0.9, 10, 1, true),
    new THREE.MeshBasicMaterial({ color: 0xffa040, transparent: true, opacity: 0.85, depthWrite: false, blending: THREE.AdditiveBlending }));
  flame.position.set(x, -0.92 + height + 0.68, z);
  group.add(flame);
  const core = new THREE.Mesh(new THREE.ConeGeometry(0.16, 0.55, 8, 1, true),
    new THREE.MeshBasicMaterial({ color: 0xfff0a0, transparent: true, opacity: 0.9, depthWrite: false, blending: THREE.AdditiveBlending }));
  core.position.set(x, -0.92 + height + 0.55, z);
  group.add(core);
  flames.push({ flame, core, seed: x * 13.1 + z * 7.7, baseY: flame.position.y });
}

function banners(group, radius, y, count) {
  for (let i = 0; i < count; i++) {
    const a = (i + 0.5) / count * Math.PI * 2;
    const white = Math.cos(a) > 0;  // +z half = white's side
    const col = white ? (i % 2 ? 0xa3191c : 0xd8a945) : (i % 2 ? 0x4a1a68 : 0x1d0f2a);
    const m = new THREE.Mesh(new THREE.PlaneGeometry(1.4, 3.2, 1, 4), new THREE.MeshStandardMaterial({ color: col, roughness: 0.85, side: THREE.DoubleSide }));
    m.position.set(Math.sin(a) * (radius - 0.05), y, Math.cos(a) * (radius - 0.05));
    m.lookAt(0, y, 0);
    group.add(m);
    const trim = new THREE.Mesh(new THREE.PlaneGeometry(1.4, 0.18), new THREE.MeshStandardMaterial({ color: white ? 0xffd27a : 0xb46cff, emissive: white ? 0x553300 : 0x2a0a40, side: THREE.DoubleSide }));
    trim.position.set(Math.sin(a) * (radius - 0.07), y - 1.45, Math.cos(a) * (radius - 0.07));
    trim.lookAt(0, y - 1.45, 0);
    group.add(trim);
  }
}

function crowd(group, rings, rnd, { arc0 = null, arcLen = Math.PI * 2, palette: pal = null, scale = 1 } = {}) {
  // instanced spectators on the tiers; a vertex-shader bob reacts to uCrowd (captures, mates)
  const body = new THREE.BoxGeometry(0.42, 0.75, 0.32); body.translate(0, 0.37, 0);
  const headG = new THREE.BoxGeometry(0.24, 0.26, 0.24); headG.translate(0, 0.9, 0);
  const geo = new THREE.BufferGeometry();
  const merged = [body, headG];
  // manual merge (both indexed, same attributes)
  const pos = [], nor = [], idx = [];
  let off = 0;
  for (const g of merged) {
    pos.push(...g.attributes.position.array); nor.push(...g.attributes.normal.array);
    for (const i of g.index.array) idx.push(i + off);
    off += g.attributes.position.count;
  }
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  geo.setIndex(idx);
  const mat = new THREE.MeshLambertMaterial({ color: 0xffffff });
  const uniforms = { uTime: { value: 0 }, uCrowd: { value: 0.2 } };
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = uniforms.uTime; sh.uniforms.uCrowd = uniforms.uCrowd;
    sh.vertexShader = 'uniform float uTime; uniform float uCrowd;\n' + sh.vertexShader.replace('#include <begin_vertex>',
      `#include <begin_vertex>
       float hsh = fract(sin(float(gl_InstanceID) * 12.9898) * 43758.5453);
       transformed.y += max(0.0, sin(uTime * (6.0 + hsh * 4.0) + hsh * 40.0)) * uCrowd * (0.12 + 0.25 * hsh);`);
  };
  let total = rings.reduce((s, r) => s + r.n, 0);
  const inst = new THREE.InstancedMesh(geo, mat, total);
  const palette = [0xb03a2e, 0xe0d4b8, 0x6b4f3a, 0x8a7a5e, 0x3a5f8a, 0xd8a945, 0x5e3a6b, 0xcfc6b0, 0x7a2a2a, 0x2f4a3a];
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3();
  const col = new THREE.Color();
  let k = 0;
  for (const r of rings) {
    for (let i = 0; i < r.n; i++) {
      const a = arc0 === null ? (i + rnd() * 0.4) / r.n * Math.PI * 2 : arc0 + Math.PI + (i + rnd() * 0.4) / r.n * arcLen;
      p.set(Math.sin(a) * r.r, r.y, Math.cos(a) * r.r);
      q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), a + Math.PI);
      const sc = (0.85 + rnd() * 0.3) * scale;
      s.set(sc, sc, sc);
      m4.compose(p, q, s);
      inst.setMatrixAt(k, m4);
      // seat the home crowd by side: warm colours near white, cool near black
      let c = (pal || palette)[Math.floor(rnd() * (pal || palette).length)];
      if (!pal && rnd() < 0.35) c = Math.cos(a) > 0 ? (rnd() < 0.5 ? 0xa3191c : 0xd8a945) : (rnd() < 0.5 ? 0x4a1a68 : 0x2a2c31);
      inst.setColorAt(k, col.setHex(c));
      k++;
    }
  }
  inst.instanceMatrix.needsUpdate = true;
  if (inst.instanceColor) inst.instanceColor.needsUpdate = true;
  group.add(inst);
  return uniforms;
}

function colosseum(group, rnd, flames) {
  const R0 = 21;
  const sand = noiseCanvas(512, 21, (u, v, fbm) => { const n = fbm(u * 3, v * 3); const k = 0.78 + n * 0.32; return [196 * k, 164 * k, 118 * k]; });
  sand.repeat.set(14, 14);
  const ground = new THREE.Mesh(new THREE.CircleGeometry(R0 + 0.5, 96), new THREE.MeshStandardMaterial({ map: sand, roughness: 0.95 }));
  ground.rotation.x = -Math.PI / 2; ground.position.y = -0.92; ground.receiveShadow = true;
  group.add(ground);
  // podium wall
  const wallM = stoneMat(31, [184, 166, 138], 1, 0.8); wallM.map.repeat.set(24, 1); wallM.side = THREE.BackSide;
  const wall = new THREE.Mesh(new THREE.CylinderGeometry(R0, R0, 3.6, 128, 1, true), wallM);
  wall.position.y = -0.92 + 1.8; group.add(wall);
  const coping = new THREE.Mesh(new THREE.TorusGeometry(R0, 0.22, 6, 128), new THREE.MeshStandardMaterial({ color: 0xc8b898, roughness: 0.7 }));
  coping.rotation.x = Math.PI / 2; coping.position.y = 2.7; group.add(coping);
  banners(group, R0, 0.9, 24);
  // cavea (seating tiers)
  const prof = [];
  const tiers = 16;
  for (let i = 0; i <= tiers; i++) {
    const r = R0 + 1 + i * 1.35, y = 2.7 + i * 1.05;
    prof.push(new THREE.Vector2(r, y), new THREE.Vector2(r + 1.35, y));
    if (i < tiers) prof.push(new THREE.Vector2(r + 1.35, y + 1.05));
  }
  const caveaM = stoneMat(41, [170, 154, 128], 1, 0.9); caveaM.map.repeat.set(40, 6); caveaM.side = THREE.DoubleSide;
  const cavea = new THREE.Mesh(new THREE.LatheGeometry(prof, 128), caveaM);
  group.add(cavea);
  const rings = [];
  for (let i = 0; i < tiers; i += 1) {
    if (i % 4 === 3) continue; // aisles / praecinctiones
    rings.push({ r: R0 + 1.6 + i * 1.35, y: 2.7 + i * 1.05 + 1.05, n: Math.round(120 + i * 8) });
  }
  const crowdU = crowd(group, rings, rnd);
  // outer arcade façade (3 storeys of arches, alpha-tested)
  const Rf = R0 + 1 + tiers * 1.35 + 1.0;
  const arc = arcadeTexture(51); arc.repeat.set(72, 1);
  const facade = new THREE.Mesh(new THREE.CylinderGeometry(Rf, Rf, 15, 144, 1, true),
    new THREE.MeshStandardMaterial({ map: arc, alphaTest: 0.5, side: THREE.DoubleSide, roughness: 0.85 }));
  facade.position.y = 2.7 + tiers * 1.05 + 7.5 - 6; group.add(facade);
  const attic = new THREE.Mesh(new THREE.CylinderGeometry(Rf, Rf, 3.2, 144, 1, true), stoneMat(52, [200, 184, 156], 1, 0.85));
  attic.material.map.repeat.set(30, 1); attic.material.side = THREE.DoubleSide;
  attic.position.y = 2.7 + tiers * 1.05 + 7.5 + 1.6 - 6 + 6; group.add(attic);
  // velarium sails between masts (partial canopy)
  for (let i = 0; i < 12; i++) {
    if (i % 3 === 0) continue;
    const a0 = i / 12 * Math.PI * 2, a1 = (i + 0.85) / 12 * Math.PI * 2;
    const g = new THREE.BufferGeometry();
    const yTop = attic.position.y + 1.6, yIn = yTop - 2.5;
    const v = [Math.sin(a0) * Rf, yTop, Math.cos(a0) * Rf, Math.sin(a1) * Rf, yTop, Math.cos(a1) * Rf,
      Math.sin(a1) * (Rf - 14), yIn, Math.cos(a1) * (Rf - 14), Math.sin(a0) * (Rf - 14), yIn, Math.cos(a0) * (Rf - 14)];
    g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
    g.setIndex([0, 1, 2, 0, 2, 3]); g.computeVertexNormals();
    const sail = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: i % 2 ? 0xd9c7a2 : 0xa8322a, side: THREE.DoubleSide, roughness: 0.9 }));
    group.add(sail);
  }
  for (const [x, z] of [[7.2, 7.2], [-7.2, 7.2], [7.2, -7.2], [-7.2, -7.2]]) brazier(group, x, z, flames);
  // emperor's box (pulvinar) on black's far side and a gate on white's side
  const box = new THREE.Mesh(new THREE.BoxGeometry(6, 2.2, 2), new THREE.MeshStandardMaterial({ color: 0x7a1a1a, roughness: 0.7 }));
  box.position.set(0, 4.2, -(R0 + 1.4)); group.add(box);
  const gate = new THREE.Mesh(new THREE.BoxGeometry(4.5, 3.2, 0.3), new THREE.MeshStandardMaterial({ color: 0x1a1410, roughness: 0.9 }));
  gate.position.set(0, 0.7, R0 - 0.1); group.add(gate);
  return { crowd: crowdU };
}

// Board view of the left panel looks down on the floor behind the board: a processional carpet between braziers and
// two standards fills it, instead of a bare field of sand.
function boardStage(group, flames, night) {
  const z0 = -6.9, L = night ? 5.4 : 15;   // night hall: up to the middle column, it has its own fires and banners
  const flat = (w, x, y, c) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, L).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: c, roughness: 0.95 }));
    m.position.set(x, y, z0 - L / 2); m.receiveShadow = true; group.add(m);
  };
  flat(3.4, 0, -0.9, 0x9a1418);
  for (const x of [-1.5, 1.5]) flat(0.16, x, -0.89, 0xe0b04a);
  if (night) return;
  for (const z of [-8.1, -11.6]) for (const x of [-2.7, 2.7]) brazier(group, x, z, flames, 1.1);
  const wood = new THREE.MeshStandardMaterial({ color: 0x4a2e19, roughness: 0.7 }), trim = new THREE.MeshStandardMaterial({ color: 0xe0b04a, roughness: 0.5, metalness: 0.2, side: THREE.DoubleSide });
  for (const x of [-4.9, 4.9]) {
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.09, 4.6, 10), wood); pole.position.set(x, 1.38, -9.3); pole.castShadow = true;
    const bar = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 2.2, 8).rotateZ(Math.PI / 2), trim); bar.position.set(x, 3.45, -9.2);
    const cloth = new THREE.Mesh(new THREE.PlaneGeometry(1.9, 3.0), new THREE.MeshStandardMaterial({ color: 0x4a2480, roughness: 0.9, side: THREE.DoubleSide })); cloth.position.set(x, 1.9, -9.12); cloth.rotation.x = -0.14; cloth.castShadow = true;
    const hem = new THREE.Mesh(new THREE.PlaneGeometry(1.9, 0.2), trim); hem.position.set(x, 0.45, -8.9); hem.rotation.x = -0.14;
    group.add(pole, bar, cloth, hem);
  }
}

function columnRing(group, radius, n, height, mat, rnd, broken = false) {
  const shaft = new THREE.CylinderGeometry(0.42, 0.48, 1, 16);
  const cap = new THREE.BoxGeometry(1.2, 0.35, 1.2);
  for (let i = 0; i < n; i++) {
    const a = i / n * Math.PI * 2;
    const h = broken ? height * (0.25 + rnd() * 0.75) : height;
    const c = new THREE.Mesh(shaft, mat);
    c.scale.y = h; c.position.set(Math.sin(a) * radius, -0.92 + h / 2, Math.cos(a) * radius); c.castShadow = true;
    group.add(c);
    if (!broken || h > height * 0.95) {
      const k = new THREE.Mesh(cap, mat); k.position.set(c.position.x, -0.92 + h + 0.17, c.position.z); group.add(k);
    }
  }
}

function temple(group, rnd, flames) {
  const floor = new THREE.Mesh(new THREE.CircleGeometry(40, 64), stoneMat(61, [196, 170, 140], 10, 0.7));
  floor.rotation.x = -Math.PI / 2; floor.position.y = -0.92; floor.receiveShadow = true; group.add(floor);
  const m = stoneMat(62, [220, 200, 170], 1, 0.6);
  columnRing(group, 15, 20, 9, m, rnd);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(15, 0.6, 6, 64), m);
  ring.rotation.x = Math.PI / 2; ring.position.y = 8.6; group.add(ring);
  for (const [x, z] of [[7.2, 7.2], [-7.2, 7.2], [7.2, -7.2], [-7.2, -7.2]]) brazier(group, x, z, flames);
  banners(group, 14.2, 3, 10);
  return {};
}

function fortress(group, rnd, flames) {
  const floor = new THREE.Mesh(new THREE.CircleGeometry(60, 64), stoneMat(71, [150, 152, 158], 12, 0.9));
  floor.rotation.x = -Math.PI / 2; floor.position.y = -0.92; floor.receiveShadow = true; group.add(floor);
  const wm = stoneMat(72, [120, 122, 130], 1, 0.9); wm.map.repeat.set(20, 2); wm.side = THREE.DoubleSide;
  const wall = new THREE.Mesh(new THREE.CylinderGeometry(18, 18, 7, 64, 1, true), wm);
  wall.position.y = 2.6; group.add(wall);
  for (let i = 0; i < 48; i++) {
    const a = i / 48 * Math.PI * 2;
    const b = new THREE.Mesh(new THREE.BoxGeometry(1.2, 1.2, 0.8), wm);
    b.position.set(Math.sin(a) * 18, 6.7, Math.cos(a) * 18); b.lookAt(0, 6.7, 0); group.add(b);
  }
  const snow = new THREE.MeshStandardMaterial({ color: 0xe8eef8, roughness: 0.9 });
  const rock = new THREE.MeshStandardMaterial({ color: 0x5a6070, roughness: 1 });
  for (let i = 0; i < 14; i++) {
    const a = i / 14 * Math.PI * 2 + rnd() * 0.3;
    const h = 30 + rnd() * 40, r = 18 + rnd() * 16;
    const mtn = new THREE.Mesh(new THREE.ConeGeometry(r, h, 7), rock);
    mtn.position.set(Math.sin(a) * 120, -1 + h / 2, Math.cos(a) * 120); group.add(mtn);
    const cap = new THREE.Mesh(new THREE.ConeGeometry(r * 0.35, h * 0.35, 7), snow);
    cap.position.set(mtn.position.x, -1 + h - h * 0.175, mtn.position.z); group.add(cap);
  }
  for (const [x, z] of [[7.2, 7.2], [-7.2, 7.2], [7.2, -7.2], [-7.2, -7.2]]) brazier(group, x, z, flames);
  banners(group, 17.8, 3.2, 12);
  return {};
}

function ruins(group, rnd, flames) {
  const sand = noiseCanvas(512, 81, (u, v, fbm) => { const n = fbm(u * 2, v * 2); const k = 0.8 + n * 0.35; return [228 * k, 196 * k, 140 * k]; });
  sand.repeat.set(20, 20);
  const floor = new THREE.Mesh(new THREE.CircleGeometry(90, 64), new THREE.MeshStandardMaterial({ map: sand, roughness: 1 }));
  floor.rotation.x = -Math.PI / 2; floor.position.y = -0.92; floor.receiveShadow = true; group.add(floor);
  const m = stoneMat(82, [214, 186, 144], 1, 0.85);
  columnRing(group, 14, 16, 8, m, rnd, true);
  for (let i = 0; i < 18; i++) {
    const b = new THREE.Mesh(new THREE.BoxGeometry(1 + rnd() * 2, 0.6 + rnd(), 1 + rnd() * 2), m);
    const a = rnd() * Math.PI * 2, r = 16 + rnd() * 20;
    b.position.set(Math.sin(a) * r, -0.6, Math.cos(a) * r); b.rotation.y = rnd() * 3; group.add(b);
  }
  for (const [x, z] of [[7.2, 7.2], [-7.2, 7.2], [7.2, -7.2], [-7.2, -7.2]]) brazier(group, x, z, flames);
  return {};
}

function nightHall(group, rnd, flames) {
  const floor = new THREE.Mesh(new THREE.CircleGeometry(30, 64), stoneMat(91, [110, 100, 92], 10, 0.5));
  floor.rotation.x = -Math.PI / 2; floor.position.y = -0.92; floor.receiveShadow = true; group.add(floor);
  const m = stoneMat(92, [150, 136, 120], 1, 0.7);
  columnRing(group, 13, 16, 10, m, rnd);
  for (let i = 0; i < 8; i++) {
    const a = (i + 0.5) / 8 * Math.PI * 2;
    brazier(group, Math.sin(a) * 9.5, Math.cos(a) * 9.5, flames, 1.4);
  }
  banners(group, 12.4, 3.5, 12);
  // stars
  const sg = new THREE.BufferGeometry(); const sp = [];
  for (let i = 0; i < 1500; i++) {
    const a = rnd() * Math.PI * 2, e = Math.acos(rnd() * 0.95);
    sp.push(Math.sin(e) * Math.cos(a) * 400, Math.cos(e) * 400, Math.sin(e) * Math.sin(a) * 400);
  }
  sg.setAttribute('position', new THREE.Float32BufferAttribute(sp, 3));
  group.add(new THREE.Points(sg, new THREE.PointsMaterial({ color: 0xffffff, size: 1.5, sizeAttenuation: false, fog: false })));
  return {};
}


// ---------- opera house (V3 pass 7): the Opera Game was played in a box at the Paris opera in 1858 ----------
function canvasTex(w, h, paint, repeatX = 1) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const g = c.getContext('2d'); paint(g, w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping; t.repeat.set(repeatX, 1); t.anisotropy = 4;
  return t;
}
function velvet(g, w, h, rnd, base = [122, 16, 22]) {
  g.fillStyle = `rgb(${base.join(',')})`; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 300; i++) { g.fillStyle = `rgba(0,0,0,${rnd() * 0.12})`; g.fillRect(rnd() * w, 0, 1 + rnd() * 3, h); }
}
function gold(g, x, y, w, h) {
  const gr = g.createLinearGradient(0, y, 0, y + h);
  gr.addColorStop(0, '#f3d98a'); gr.addColorStop(0.5, '#b98a34'); gr.addColorStop(1, '#6e4c18');
  g.fillStyle = gr; g.fillRect(x, y, w, h);
}
function operaHouse(group, rnd, flames, { boardStage = false } = {}) {
  // polished parquet stage floor
  const wood = noiseCanvas(512, 131, (u, v, fbm) => {
    const plank = Math.floor(v * 4) % 2 ? 0.92 : 1.0;
    const n = fbm(u * 0.6, v * 12); const k = (0.75 + 0.35 * n) * plank;
    return [96 * k, 54 * k, 30 * k];
  });
  wood.repeat.set(10, 10);
  const floor = new THREE.Mesh(new THREE.CircleGeometry(40, 96), new THREE.MeshStandardMaterial({ map: wood, roughness: 0.32, metalness: 0 }));
  floor.rotation.x = -Math.PI / 2; floor.position.y = -0.92; floor.receiveShadow = true; group.add(floor);
  // horseshoe of boxes: four tiers, each a velvet parapet with gold rails and a lamp-lit box behind
  const parapet = canvasTex(256, 128, (g, w, h) => {
    velvet(g, w, h, rnd, [118, 18, 24]);
    gold(g, 0, 0, w, 16); gold(g, 0, h - 12, w, 12); gold(g, 0, 0, 12, h); gold(g, w - 12, 0, 12, h);
    g.strokeStyle = '#d8b45a'; g.lineWidth = 5; g.beginPath(); g.ellipse(w / 2, h / 2 + 2, 34, 26, 0, 0, Math.PI * 2); g.stroke();
    g.fillStyle = '#c99a3e'; g.beginPath(); g.arc(w / 2, h / 2 + 2, 10, 0, Math.PI * 2); g.fill();
  }, 1);
  const interior = canvasTex(256, 256, (g, w, h) => {
    const gr = g.createRadialGradient(w / 2, h * 0.35, 4, w / 2, h * 0.4, w * 0.75);
    gr.addColorStop(0, '#ffd9a0'); gr.addColorStop(0.08, '#c26a34'); gr.addColorStop(0.4, '#4a1a12'); gr.addColorStop(1, '#1a0806');
    g.fillStyle = gr; g.fillRect(0, 0, w, h);
    gold(g, 0, 0, 14, h); gold(g, w - 14, 0, 14, h); gold(g, 0, 0, w, 12);
  }, 1);
  const lampGlow = canvasTex(256, 256, (g, w, h) => {
    g.fillStyle = '#000'; g.fillRect(0, 0, w, h);
    const gr = g.createRadialGradient(w / 2, h * 0.35, 2, w / 2, h * 0.35, w * 0.32);
    gr.addColorStop(0, '#ffcf8a'); gr.addColorStop(0.3, '#7a3a14'); gr.addColorStop(1, '#000');
    g.fillStyle = gr; g.fillRect(0, 0, w, h);
  }, 1);
  const tiers = 4, R0 = 17.5, arc0 = 0.62, arcLen = Math.PI * 2 - 2 * arc0;   // open towards the stage at -z
  for (let k = 0; k < tiers; k++) {
    const r = R0 + k * 0.9, y = 0.6 + k * 3.1, nBox = 26 + k * 2;
    const intT = interior.clone(); intT.repeat.set(nBox, 1); intT.needsUpdate = true;
    const glowT = lampGlow.clone(); glowT.repeat.set(nBox, 1); glowT.needsUpdate = true;
    const inner = new THREE.Mesh(new THREE.CylinderGeometry(r + 1.2, r + 1.2, 2.6, 160, 1, true, arc0 + Math.PI, arcLen),
      new THREE.MeshStandardMaterial({ map: intT, emissiveMap: glowT, emissive: 0xffffff, emissiveIntensity: 1.6, roughness: 0.9, side: THREE.BackSide }));
    inner.position.y = y + 1.9; group.add(inner);
    const parT = parapet.clone(); parT.repeat.set(nBox, 1); parT.needsUpdate = true;
    const front = new THREE.Mesh(new THREE.CylinderGeometry(r, r, 1.1, 160, 1, true, arc0 + Math.PI, arcLen),
      new THREE.MeshStandardMaterial({ map: parT, roughness: 0.75, side: THREE.BackSide }));
    front.position.y = y + 0.05; group.add(front);
    const floorRing = new THREE.Mesh(new THREE.RingGeometry(r, r + 1.2, 160, 1, arc0 + Math.PI / 2, arcLen),
      new THREE.MeshStandardMaterial({ color: 0x2a0c0a, roughness: 0.9, side: THREE.DoubleSide }));
    floorRing.rotation.x = -Math.PI / 2; floorRing.position.y = y + 0.6; group.add(floorRing);
  }
  // audience in the boxes (formal dress), reacting to captures like the arena crowd
  const rings = [];
  for (let k = 0; k < tiers; k++) rings.push({ r: R0 + k * 0.9 + 0.55, y: 0.6 + k * 3.1 + 0.62, n: 70 + k * 8 });
  const crowdU = crowd(group, rings, rnd, { arc0: arc0 + 0.06, arcLen: arcLen - 0.12, palette: [0x15151a, 0x1e1a18, 0x7a1a2a, 0x2a3a6a, 0xd8c8a8, 0x14141a, 0x5a2a5a, 0xc9a24a, 0x101014, 0x3a2418], scale: 0.85 });
  // stage side (-z): gilded proscenium and a deep red velvet curtain with folds
  const curtainG = new THREE.PlaneGeometry(30, 16, 160, 1);
  const cp = curtainG.attributes.position;
  for (let i = 0; i < cp.count; i++) cp.setZ(i, Math.sin(cp.getX(i) * 2.6) * 0.32 + Math.sin(cp.getX(i) * 7.1) * 0.08);
  curtainG.computeVertexNormals();
  const curtainM = new THREE.MeshPhysicalMaterial({ color: 0x8a0f16, roughness: 0.85, sheen: 1, sheenRoughness: 0.35, sheenColor: new THREE.Color(0xff8a7a), side: THREE.DoubleSide });
  const curtain = new THREE.Mesh(curtainG, curtainM); curtain.position.set(0, 7.1, boardStage ? -7.7 : -19.5); group.add(curtain);
  const goldM = new THREE.MeshStandardMaterial({ color: 0xc9a24a, metalness: 1, roughness: 0.32 });
  for (const sx of [-1, 1]) {
    const col = new THREE.Mesh(new THREE.BoxGeometry(1.4, 16, 1.2), goldM); col.position.set(sx * 15.6, 7.1, -19.2); group.add(col);
  }
  const lintel = new THREE.Mesh(new THREE.BoxGeometry(33, 1.6, 1.2), goldM); lintel.position.set(0, 15.4, -19.2); group.add(lintel);
  // dark coffered ceiling with a gold ring, and a crystal chandelier over the board
  const ceil = new THREE.Mesh(new THREE.CircleGeometry(26, 64), new THREE.MeshStandardMaterial({ color: 0x24140c, roughness: 0.8, side: THREE.DoubleSide }));
  ceil.rotation.x = Math.PI / 2; ceil.position.y = 14.8; if (!boardStage) group.add(ceil);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(9, 0.25, 8, 96), goldM); ring.rotation.x = Math.PI / 2; ring.position.y = 14.6; if (!boardStage) group.add(ring);
  const crystal = new THREE.MeshStandardMaterial({ color: 0xfff4dc, emissive: 0xffd9a0, emissiveIntensity: 2.2, roughness: 0.2 });
  const chand = new THREE.Group(); chand.position.set(0, 11.2, 0);
  for (const [rr, yy, n] of [[1.6, 0, 18], [1.1, 0.6, 12], [0.6, 1.15, 8]]) {
    const tor = new THREE.Mesh(new THREE.TorusGeometry(rr, 0.05, 6, 48), goldM); tor.rotation.x = Math.PI / 2; tor.position.y = yy; chand.add(tor);
    for (let i = 0; i < n; i++) {
      const a = i / n * Math.PI * 2;
      const c = new THREE.Mesh(new THREE.SphereGeometry(0.09, 8, 6), crystal); c.position.set(Math.sin(a) * rr, yy + 0.08, Math.cos(a) * rr); chand.add(c);
    }
  }
  const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 3.6, 8), goldM); stem.position.y = 3.0; chand.add(stem);
  if (!boardStage) group.add(chand);   // board view: the lens is above the ceiling, no roof and no chandelier
  if (boardStage) {
    // board view of the left panel: the curtain comes down right behind the dais, with a gold fringe and two candelabra
    const fg = new THREE.PlaneGeometry(30, 0.5, 160, 1), fp = fg.attributes.position;
    for (let i = 0; i < fp.count; i++) fp.setZ(i, cp.getZ(i % 161) + 0.03);
    fg.computeVertexNormals();
    const fringe = new THREE.Mesh(fg, new THREE.MeshStandardMaterial({ color: 0xe0b04a, roughness: 0.5, metalness: 0.25, side: THREE.DoubleSide }));
    fringe.position.set(0, -0.65, -7.7); group.add(fringe);
    for (const x of [-3.9, 3.9]) candelabrum(group, x, -6.9, goldM, crystal);
  }
  // footlight candelabra at the dais corners (warm practical lights in the frame)
  for (const [x, z] of [[7.2, 7.2], [-7.2, 7.2], [7.2, -7.2], [-7.2, -7.2]]) candelabrum(group, x, z, goldM, crystal);
  return { crowd: crowdU };
}

function candelabrum(group, x, z, goldM, crystal) {
  const post = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.18, 2.2, 12), goldM); post.position.set(x, -0.92 + 1.1, z); group.add(post);
  const base = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.42, 0.18, 16), goldM); base.position.set(x, -0.83, z); group.add(base);
  for (let i = 0; i < 5; i++) {
    const a = i / 5 * Math.PI * 2, rr = i === 0 ? 0 : 0.32;
    const px = x + Math.sin(a) * rr * (i ? 1 : 0), pz = z + Math.cos(a) * rr * (i ? 1 : 0);
    const cup = new THREE.Mesh(new THREE.SphereGeometry(i ? 0.11 : 0.14, 10, 8), crystal);
    cup.position.set(px, -0.92 + 2.3 + (i ? 0 : 0.15), pz); group.add(cup);
  }
}

export function buildEnvironment(scene, renderer, name = 'colosseum', tune = {}) {
  // accept the full key (sunset_temple) or the short kind (temple); unknown names are an error, not a silent fallback
  const E = ENVIRONMENTS[name] || Object.values(ENVIRONMENTS).find((e) => e.kind === name);
  if (!E) throw new Error(`unknown environment '${name}'; use one of ${Object.keys(ENVIRONMENTS).join(', ')}`);
  const group = new THREE.Group(); group.name = 'env:' + name;
  const rnd = mulberry32(1234);
  const flames = [];
  const sky = new Sky(); sky.scale.setScalar(4500);
  const sun = new THREE.Vector3().setFromSphericalCoords(1, THREE.MathUtils.degToRad(90 - E.sunElev), THREE.MathUtils.degToRad(E.sunAzim));
  sky.material.uniforms.sunPosition.value.copy(sun);
  sky.material.uniforms.turbidity.value = E.turbidity;
  sky.material.uniforms.rayleigh.value = E.rayleigh;
  sky.material.uniforms.mieCoefficient.value = 0.005;
  sky.material.uniforms.mieDirectionalG.value = 0.8;
  // image-based lighting from the sky (so metals read as metal)
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene();
  envScene.add(sky.clone());
  if (E.kind === 'night') envScene.background = new THREE.Color(0x0a0d18);
  if (E.kind === 'opera') {
    // reflections of a lamp-lit auditorium: dark warm surround with rows of warm box lamps and the chandelier
    envScene.clear();
    envScene.background = new THREE.Color(0x1c0f08);
    for (let k = 0; k < 4; k++) {
      const band = new THREE.Mesh(new THREE.CylinderGeometry(60, 60, 2.5, 48, 1, true), new THREE.MeshBasicMaterial({ color: new THREE.Color(0xffb36a).multiplyScalar(1.4 - k * 0.2), side: THREE.BackSide }));
      band.position.y = -4 + k * 9; envScene.add(band);
    }
    const ch = new THREE.Mesh(new THREE.SphereGeometry(8, 16, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color(0xfff0d0).multiplyScalar(4) }));
    ch.position.set(0, 55, 0); envScene.add(ch);
    const red = new THREE.Mesh(new THREE.PlaneGeometry(90, 50), new THREE.MeshBasicMaterial({ color: new THREE.Color(0x8a1016).multiplyScalar(0.8), side: THREE.DoubleSide }));
    red.position.set(0, 10, -70); envScene.add(red);
  }
  if (tune.envPanels && E.kind !== 'opera') {
    // studio-style reflections for the V3 close-ups: a large warm panel on the sun side, a cooler one opposite,
    // two thin strips overhead and a dark floor, so armour and gold show shaped highlights instead of a flat sheen
    const sunDir = new THREE.Vector3().setFromSphericalCoords(1, THREE.MathUtils.degToRad(90 - Math.max(15, E.sunElev)), THREE.MathUtils.degToRad(E.sunAzim));
    const panel = (w, h, col, pos) => {
      const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: col, side: THREE.DoubleSide }));
      m.position.copy(pos); m.lookAt(0, 0, 0); envScene.add(m);
    };
    panel(60, 40, new THREE.Color(0xffd9a8).multiplyScalar(5.0), sunDir.clone().multiplyScalar(90));
    panel(50, 30, new THREE.Color(0xb8cfff).multiplyScalar(1.6), sunDir.clone().multiplyScalar(-90).setY(30));
    panel(120, 6, new THREE.Color(0xffffff).multiplyScalar(3.0), new THREE.Vector3(0, 80, 25));
    panel(120, 6, new THREE.Color(0xffffff).multiplyScalar(2.2), new THREE.Vector3(0, 80, -25));
    const floor = new THREE.Mesh(new THREE.CircleGeometry(400, 24), new THREE.MeshBasicMaterial({ color: 0x1c140c, side: THREE.DoubleSide }));
    floor.rotation.x = -Math.PI / 2; floor.position.y = -2; envScene.add(floor);
  }
  const envRT = pmrem.fromScene(envScene, 0.02);
  scene.environment = envRT.texture;
  scene.environmentIntensity = tune.envIntensity ?? (E.kind === 'night' ? 0.08 : 0.14);
  if (E.kind === 'night') scene.background = new THREE.Color(0x070a12);
  else if (E.kind === 'opera') scene.background = new THREE.Color(0x0e0705);
  else scene.add(sky);
  scene.fog = new THREE.FogExp2(E.fog, E.fogD);

  const keyDir = E.sunElev > 0 ? sun.clone() : new THREE.Vector3(0.4, 0.8, -0.3).normalize();
  const key = new THREE.DirectionalLight(E.keyColor, E.key * (tune.keyScale ?? 1));
  key.position.copy(keyDir).multiplyScalar(30);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  Object.assign(key.shadow.camera, { left: -7.5, right: 7.5, top: 7.5, bottom: -7.5, near: 1, far: 80 });
  key.shadow.bias = -0.0006; key.shadow.normalBias = 0.02;
  key.target.position.set(0, 0, 0);
  scene.add(key, key.target);
  const hemi = new THREE.HemisphereLight(E.hemi[0], E.hemi[1], E.hemi[2] * (tune.hemiScale ?? 0.5));
  scene.add(hemi);
  const rim = new THREE.DirectionalLight(E.kind === 'night' ? 0xffa050 : E.kind === 'opera' ? 0xbcd4ff : 0xfff0e0, E.kind === 'night' ? 1.4 : E.kind === 'opera' ? 1.6 : 0.9);
  rim.position.set(-keyDir.x * 20, 14, -keyDir.z * 20);
  rim.intensity *= tune.rimScale ?? 1;
  scene.add(rim);
  if (E.kind === 'opera') {
    // chandelier glow over the board plus a low warm bounce from the parquet; the auditorium itself stays dark
    const chand = new THREE.PointLight(0xffd29a, tune.chandelier ?? 60, 0, 2);
    chand.position.set(0, 10.5, 0); scene.add(chand);
    const bounce = new THREE.DirectionalLight(0xff9a5a, 0.35); bounce.position.set(0, -6, 4);
    if (!tune.boardStage) scene.add(bounce);   // from the high camera it is a mirror glare on every flat side (brown knights)
  }
  if (E.kind === 'night') {
    // warm brazier light hanging over the board: the arena stays dark, the pieces read in their team colours
    // (the first night render showed both armies as near-silhouettes in close shots)
    const brazier = new THREE.PointLight(0xffc489, tune.brazier ?? 90, 0, 2);
    brazier.position.set(0, 7.5, 0);
    scene.add(brazier);
  }

  dais(group);
  const builders = { colosseum, temple, fortress, ruins, night: nightHall, opera: operaHouse };
  const extra = builders[E.kind](group, rnd, flames, tune) || {};
  if (tune.boardStage && E.kind !== 'opera') boardStage(group, flames, E.kind === 'night');
  scene.add(group);
  return {
    def: E, group, key, flames, crowd: extra.crowd || null,
    update(t) {
      for (const f of flames) {
        const s = 1 + Math.sin(t * 13.0 + f.seed) * 0.08 + Math.sin(t * 7.3 + f.seed * 2.1) * 0.06;
        f.flame.scale.set(1, s, 1); f.core.scale.set(1, 2 - s, 1);
        f.flame.rotation.y = t * 1.7 + f.seed;
      }
      if (this.crowd) this.crowd.uTime.value = t;
    },
  };
}
