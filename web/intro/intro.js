// Mở màn 10 giây của kênh cờ vua: hai đạo quân thép trung cổ dàn trận, xông trận, đấu tay đôi rồi thành bàn cờ và tên kênh.
// Cùng kiểu với mở màn kênh cờ tướng; mọi mốc cắt cảnh và nhát đánh bám theo nhạc 10 giây chủ kênh giao (xem NHAC).
// Hàm thuần của t: không đọc đồng hồ, không Math.random.
import * as THREE from 'three';
import { buildSteel, khoiThep, rutVuKhi } from '../arena/js/steel.js';
import { buildBoard } from '../arena/js/board.js';
import { FX } from '../arena/js/fx.js';
import { clipOf, samplePose, blendPose, applyPose } from '../arena/js/clips.js';
import { mulberry32, hashStr, clamp, smooth, seg, easeOut, noiseCanvas } from '../arena/js/util.js';

// giây trong nhạc: đầu các ô nhịp 0 · 1,6 · 3,2 · 4,8 · 6,4; ngưng 7,8–8,3; cú nổ 8,35; nhịp 8,60 và 8,92; nốt chốt 9,37
export const NHAC = { cat: [0, 1.6, 3.2, 4.8, 6.4, 7.05, 7.8, 8.52], thuong: 6.8, guom: 7.37, vua: 8.33, chu: [8.6, 8.92, 9.37] };
const TRONG = [0, 0.32, 1.6, 2.4, 3.2, 3.86, 4.8, 5.42, 5.69, 6.4, 6.8, 7.05, 7.37, 7.54, 8.33, 8.6, 8.92, 9.37];
const TEN = 'CỜ VUA 3D', CHU = ['CỜ', 'VUA', '3D'], PHONG = '"Noto Serif Display","Noto Serif","DejaVu Serif",serif';
const PI = Math.PI, V = (x, y, z) => new THREE.Vector3(x, y, z), lerp = (a, b, u) => a + (b - a) * u;
const HANG = ['r', 'n', 'b', 'q', 'k', 'b', 'n', 'r'], BAR = 66;
let S = null;

// ---------------------------------------------------------------- bối cảnh: đồng trống giữa hai tòa thành, trời chiều
function troi(scene) {
  const m = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, uniforms: { sun: { value: V(-0.62, 0.2, -0.76).normalize() } },
    vertexShader: 'varying vec3 d; void main(){ d = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `varying vec3 d; uniform vec3 sun;
      float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
      float fb(vec2 p){ float s = 0., a = .5; for (int i = 0; i < 5; i++) { s += a * n(p); p = p * 2.03 + 7.1; a *= .5; } return s; }
      void main(){ vec3 q = normalize(d); float y = max(q.y, 0.);
        vec3 c = mix(vec3(1., .74, .42), vec3(.93, .55, .33), smoothstep(0., .16, y)); c = mix(c, vec3(.36, .36, .55), smoothstep(.1, .42, y)); c = mix(c, vec3(.13, .17, .36), smoothstep(.35, .95, y));
        float s = max(dot(q, sun), 0.); c += vec3(1., .7, .35) * (pow(s, 8.) * .35 + pow(s, 90.) * .8) + vec3(1., .95, .8) * smoothstep(.9985, .9992, s) * 2.;
        vec2 p = q.xz / (q.y + .12) * 1.5; float m = smoothstep(.48, .8, fb(p * vec2(1., 2.2))) * smoothstep(.02, .16, y); c = mix(c, mix(vec3(1., .8, .55), vec3(.75, .5, .5), smoothstep(.1, .5, y)) * (1. + .5 * s), m * .75);
        gl_FragColor = vec4(c, 1.); #include <colorspace_fragment>
      }`.replace('#include <colorspace_fragment>', '\n#include <colorspace_fragment>\n') });
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(300, 32, 20), m); mesh.frustumCulled = false; scene.add(mesh); return mesh;
}
function dat(scene) {
  const co = noiseCanvas(512, 21, (u, v, f) => { const n = f(u * 2, v * 2), k = f(u * 7 + 3, v * 7); const a = Math.min(1, Math.max(0, (n - 0.42) * 5)); return [lerp(118, 156, a) * (0.7 + 0.5 * k), lerp(112, 122, a) * (0.7 + 0.5 * k), lerp(52, 74, a) * (0.7 + 0.5 * k)]; });
  co.repeat.set(26, 26);
  const g = new THREE.Mesh(new THREE.PlaneGeometry(260, 260).rotateX(-PI / 2), new THREE.MeshStandardMaterial({ map: co, roughness: 1 })); g.position.y = -0.03; g.receiveShadow = true; scene.add(g);
  // sân đá kẻ ô như bàn cờ khổng lồ giữa trận địa
  const c = document.createElement('canvas'); c.width = c.height = 1536; const x = c.getContext('2d'), rnd = mulberry32(5), o = 1536 / 12;
  for (let i = 0; i < 12; i++) for (let j = 0; j < 12; j++) {
    const k = 0.9 + rnd() * 0.18, m = (i + j) % 2 ? [214, 178, 104] : [142, 98, 48]; x.fillStyle = `rgb(${m.map((v) => Math.round(v * k)).join(',')})`; x.fillRect(i * o, j * o, o, o);
    for (let n = 0; n < 22; n++) { x.fillStyle = `rgba(${rnd() < 0.5 ? '40,25,10' : '255,235,190'},${rnd() * 0.07})`; x.beginPath(); x.ellipse(i * o + rnd() * o, j * o + rnd() * o, 4 + rnd() * 26, 3 + rnd() * 12, rnd() * 3, 0, 7); x.fill(); }
    x.strokeStyle = 'rgba(50,30,12,.75)'; x.lineWidth = 5; x.strokeRect(i * o, j * o, o, o); x.strokeStyle = 'rgba(255,235,190,.16)'; x.lineWidth = 2; x.strokeRect(i * o + 5, j * o + 5, o - 10, o - 10);
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  const s = new THREE.Mesh(new THREE.PlaneGeometry(13.8, 13.8).rotateX(-PI / 2), new THREE.MeshStandardMaterial({ map: t, roughness: 0.78 })); s.receiveShadow = true; scene.add(s);
  const v = new THREE.Mesh(new THREE.RingGeometry(6.9 * Math.SQRT2, 6.9 * Math.SQRT2 + 0.55, 4, 1, PI / 4).rotateX(-PI / 2), new THREE.MeshStandardMaterial({ color: 0x9d8a6a, roughness: 0.9 })); v.position.y = 0.012; v.receiveShadow = true; scene.add(v);
}
function nui(scene) {
  for (const [r, h, c, seed] of [[150, 26, 0xc98d6a, 3], [118, 17, 0xa06e5c, 8], [86, 9.5, 0x6b5648, 15]]) {
    const n = 160, pos = [], idx = [], rnd = mulberry32(seed), ph = [0, 1, 2, 3, 4].map(() => rnd() * 7);
    for (let i = 0; i <= n; i++) { const a = (i / n) * PI * 2, y = h * (0.45 + 0.28 * Math.sin(a * 3 + ph[0]) + 0.2 * Math.sin(a * 7 + ph[1]) + 0.12 * Math.sin(a * 17 + ph[2]) + 0.05 * Math.sin(a * 41 + ph[3])); pos.push(Math.sin(a) * r, -1, Math.cos(a) * r, Math.sin(a) * r, Math.max(1, y), Math.cos(a) * r); if (i < n) idx.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx);
    scene.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide, fog: false })));
  }
}
// tòa thành: tường răng cưa, tháp tròn mái nhọn, tháp chính, cờ
function thanh(scene, z, sang, co) {
  const g = new THREE.Group(), da = noiseCanvas(256, sang ? 31 : 32, (u, v, f) => { const hang = Math.floor(v * 3), x = u * 1.5 + (hang % 2) * 0.5, m = (v * 3) % 1 < 0.08 || x % 1 < 0.05 ? 0.7 : 1, n = 0.82 + 0.36 * f(u * 3, v * 3), b = sang ? [226, 205, 168] : [108, 106, 124]; return b.map((q) => Math.min(255, q * n * m)); });
  const vl = (x, y) => { const t = da.clone(); t.needsUpdate = true; t.repeat.set(x, y); return new THREE.MeshStandardMaterial({ map: t, roughness: 0.95 }); }, tuong = vl(9, 1.2), thap = vl(2.4, 2), mai = new THREE.MeshStandardMaterial({ color: sang ? 0xd8952a : 0x2c3354, roughness: 0.6 }), vang = new THREE.MeshStandardMaterial({ color: sang ? 0xf4c65a : 0xcfd6e4, roughness: 0.4, metalness: 0.4 }), toi = new THREE.MeshStandardMaterial({ color: 0x1a120c, roughness: 1 });
  const rang = [], them = (x, y, zz, w = 0.7, d = 0.6, ry = 0) => rang.push(new THREE.Matrix4().compose(V(x, y, zz), new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), ry), V(w, 0.8, d)));
  const W = new THREE.Mesh(new THREE.BoxGeometry(46, 5.4, 1.8), tuong); W.position.y = 2.7; g.add(W); for (let x = -22.6; x <= 22.6; x += 1.32) them(x, 5.8, 0.6);
  const tron = (x, zz, r, h, mh) => { const t = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.94, r * 1.06, h, 22), thap); t.position.set(x, h / 2, zz); const v = new THREE.Mesh(new THREE.CylinderGeometry(r * 1.16, r, 0.8, 22), thap); v.position.set(x, h + 0.2, zz); g.add(t, v); for (let i = 0; i < 10; i++) { const a = (i / 10) * PI * 2; them(x + Math.sin(a) * r * 1.05, h + 0.9, zz + Math.cos(a) * r * 1.05, r * 0.34, r * 0.22, a); }
    const m = new THREE.Mesh(new THREE.ConeGeometry(r * 1.02, mh, 22), mai); m.position.set(x, h + 0.7 + mh / 2, zz); const q = new THREE.Mesh(new THREE.SphereGeometry(0.17, 10, 8), vang); q.position.set(x, h + 0.75 + mh, zz); g.add(m, q); co.push([x, h + 0.7 + mh, zz + z, sang, 1.7]);
    for (const k of [0.45, 0.72]) { const s = new THREE.Mesh(new THREE.BoxGeometry(0.28, 1.0, 0.2), toi); s.position.set(x, h * k, zz + (z < 0 ? r : -r)); g.add(s); } };
  for (const x of [-23, -11, 11, 23]) tron(x, 0, 2.1, 8.4 + (Math.abs(x) < 12 ? 1.6 : 0), 3.8);
  const s = z < 0 ? -1 : 1, K = new THREE.Mesh(new THREE.BoxGeometry(10, 13, 8), vl(4, 3)); K.position.set(0, 6.5, s * 7); g.add(K); for (let x = -4.6; x <= 4.7; x += 1.32) for (const zz of [3.2, 10.8]) them(x, 13.4, s * zz);
  for (const x of [-5, 5]) for (const zz of [3, 11]) tron(x, s * zz, 1.35, 15.5, 4.2); tron(0, s * 7, 1.9, 19, 5.4);
  // cổng thành
  const cg = new THREE.Shape(); cg.moveTo(-1.7, 0); cg.lineTo(1.7, 0); cg.lineTo(1.7, 2.3); cg.absarc(0, 2.3, 1.7, 0, PI, false); cg.lineTo(-1.7, 0); const cua = new THREE.Mesh(new THREE.ShapeGeometry(cg, 16), toi); cua.position.set(0, 0, s < 0 ? 0.94 : -0.94); if (s > 0) cua.rotation.y = PI; g.add(cua);
  for (const x of [-3, 3]) tron(x, s * -0.3, 1.25, 7.6, 3.2);
  const R = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), tuong, rang.length); rang.forEach((m, i) => R.setMatrixAt(i, m)); g.add(R);
  g.position.z = z; scene.add(g);
}
function cay(scene) {
  const rnd = mulberry32(77), n = 150, than = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.12, 0.2, 1, 6), new THREE.MeshStandardMaterial({ color: 0x4a3120, roughness: 1 }), n), la = [0, 1, 2].map(() => new THREE.InstancedMesh(new THREE.ConeGeometry(1, 1.5, 9), new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1 }), n)), m = new THREE.Matrix4(), q = new THREE.Quaternion(), c = new THREE.Color();
  for (let i = 0; i < n; i++) {
    const s = rnd() < 0.5 ? -1 : 1, x = s * (17 + rnd() * 34), z = (rnd() - 0.5) * 62, k = 1.5 + rnd() * 1.7; than.setMatrixAt(i, m.compose(V(x, k * 0.4, z), q, V(k * 0.8, k, k * 0.8))); c.setHSL(0.27 + rnd() * 0.07, 0.3, 0.085 + rnd() * 0.05);
    la.forEach((l, j) => { l.setMatrixAt(i, m.compose(V(x, k * (1.2 + j * 0.72), z), q, V(k * (0.95 - j * 0.24), k * 0.95, k * (0.95 - j * 0.24)))); l.setColorAt(i, c); });
  }
  scene.add(than, ...la);
}
function leu(scene) {   // lều trận sọc màu ở hai bên
  const soc = (a, b) => { const c = document.createElement('canvas'); c.width = 512; c.height = 8; const g = c.getContext('2d'); for (let i = 0; i < 16; i++) { g.fillStyle = i % 2 ? a : b; g.fillRect(i * 32, 0, 32, 8); } const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return new THREE.MeshStandardMaterial({ map: t, roughness: 0.9, side: THREE.DoubleSide }); };
  const M = { w: soc('#f6ecd4', '#d99a2b'), b: soc('#22242f', '#aab2c4') };
  for (const [x, z, k, s] of [[-11.5, 10.5, 1.2, 'w'], [11.8, 9.2, 1, 'w'], [-14.5, 6.4, 0.9, 'w'], [14.6, 13, 1.25, 'w'], [11.5, -10.2, 1.2, 'b'], [-11.6, -9.4, 1, 'b'], [14.4, -6.2, 0.9, 'b'], [-14.8, -13, 1.25, 'b']]) {
    const g = new THREE.Group(), a = new THREE.Mesh(new THREE.CylinderGeometry(1.5, 1.7, 1.7, 24, 1, true), M[s]), b = new THREE.Mesh(new THREE.ConeGeometry(1.95, 1.7, 24, 1, true), M[s]); a.position.y = 0.85; b.position.y = 2.5; a.castShadow = b.castShadow = true; g.add(a, b); g.position.set(x, 0, z); g.scale.setScalar(k); scene.add(g);
  }
}
const LAY = 'uniform float uT; attribute float aP;\n', PHAT = (truc) => `vec3 transformed = position; float gx = ${truc}; transformed.z += sin(gx * 5.0 - uT * 9.0 + aP * 6.28) * 0.16 * gx; transformed.y += sin(gx * 3.0 - uT * 6.0 + aP * 4.0) * 0.06 * gx;`;
function coPhuon(scene, ds, uT) {   // cờ đuôi nheo thêu chữ thập, bay theo gió
  const ve = (nen, chu) => { const c = document.createElement('canvas'); c.width = 256; c.height = 160; const g = c.getContext('2d'); g.fillStyle = nen; g.fillRect(0, 0, 256, 160); g.fillStyle = chu; g.fillRect(0, 0, 256, 13); g.fillRect(0, 147, 256, 13); g.fillRect(78, 28, 26, 104); g.fillRect(40, 60, 102, 26); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; };
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), ra = [];
  for (const sang of [true, false]) {
    const d = ds.filter((c) => c[3] === sang), cot = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.035, 0.045, 1, 7), new THREE.MeshStandardMaterial({ color: 0x5a3b20, roughness: 0.8 }), d.length);
    d.forEach(([x, y, z, , k], i) => cot.setMatrixAt(i, m.compose(V(x, y + k * 0.8, z), q, V(k, k * 1.6, k)))); cot.frustumCulled = false; scene.add(cot);
    let g = new THREE.PlaneGeometry(1.5, 0.9, 18, 4).translate(0.75, 0, 0); const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i); p.setX(i, x > 1.05 ? 1.05 + (x - 1.05) * Math.min(1, Math.abs(y) / 0.45 + 0.05) : x); }
    g = g.clone(); g.setAttribute('aP', new THREE.InstancedBufferAttribute(new Float32Array(d.map((_, i) => (i * 0.37) % 1)), 1));
    const mt = new THREE.MeshStandardMaterial({ map: ve(sang ? '#f7ecd2' : '#1d2030', sang ? '#d8932a' : '#c9d0de'), side: THREE.DoubleSide, roughness: 0.85 }); mt.onBeforeCompile = (sh) => { sh.uniforms.uT = uT; sh.vertexShader = LAY + sh.vertexShader.replace('#include <begin_vertex>', PHAT('position.x')); };
    const I = new THREE.InstancedMesh(g, mt, d.length); d.forEach(([x, y, z, , k], i) => I.setMatrixAt(i, m.compose(V(x, y + k * 1.28, z), q, V(k, k, k)))); I.castShadow = true; I.frustumCulled = false; scene.add(I); ra.push([cot, I]);
  }
  return ra;
}
function quanDong(scene, uT) {   // hàng trăm lính đứng sau hai cánh quân, nhấp nhô theo tiếng trống
  const nhom = {};
  for (const [c, s] of [['w', 1], ['b', -1]]) {
    const vt = [], rnd = mulberry32(c === 'w' ? 9 : 10); for (let h = 0; h < 6; h++) for (let i = -12; i <= 12; i++) vt.push([i * 0.98 + (rnd() - 0.5) * 0.22 + (h % 2) * 0.45, s * (6.4 + h * 1.12 + rnd() * 0.25)]);
    const mt = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.42, metalness: 0.45, envMapIntensity: 1.6 }), g = khoiThep('p', c); g.setAttribute('aP', new THREE.InstancedBufferAttribute(new Float32Array(vt.map(() => rnd())), 1));
    mt.onBeforeCompile = (sh) => { sh.uniforms.uT = uT; sh.vertexShader = LAY + sh.vertexShader.replace('#include <begin_vertex>', 'vec3 transformed = position; transformed.y += 0.07 * pow(abs(sin(uT * 3.927 + aP * 0.9)), 6.0);'); };
    const I = new THREE.InstancedMesh(g, mt, vt.length), m = new THREE.Matrix4(), q = new THREE.Quaternion();
    vt.forEach(([x, z], i) => I.setMatrixAt(i, m.compose(V(x, 0, z), q.setFromAxisAngle(V(0, 1, 0), (s > 0 ? PI : 0) + (rnd() - 0.5) * 0.25), V(1, 1, 1).multiplyScalar(0.96 + rnd() * 0.1)))); I.castShadow = false; I.receiveShadow = true; I.frustumCulled = false; scene.add(I); nhom[c] = I;
  }
  return nhom;
}

// quay gần nên thép phải ra thép: phản chiếu rõ, nhám ít hơn ô 3D nhìn từ xa
const thepBong = (u) => { for (const k of ['primary', 'cape', 'mane']) { const m = u.materials[k], w = u.color === 'w'; m.metalness = w ? 0.8 : 0.92; m.roughness = w ? 0.24 : 0.27; m.envMapIntensity = w ? 1.5 : 2.6; m.color.set(w ? 0xf4e4c2 : 0x6a5a52); } return u; };
// bụi đất: hạt mờ đục (không cộng sáng) bốc lên sau chân quân lúc xông trận
function bui(scene, n = 420) {
  const g = new THREE.BufferGeometry(), a = { position: new Float32Array(n * 3), co: new Float32Array(n), mo: new Float32Array(n) }; g.setAttribute('position', new THREE.BufferAttribute(a.position, 3)); g.setAttribute('co', new THREE.BufferAttribute(a.co, 1)); g.setAttribute('mo', new THREE.BufferAttribute(a.mo, 1));
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { k: { value: 1 } }, vertexShader: 'attribute float co; attribute float mo; uniform float k; varying float vM; void main(){ vM = mo; vec4 p = modelViewMatrix * vec4(position, 1.0); gl_PointSize = co * k / max(0.2, -p.z); gl_Position = projectionMatrix * p; }',
    fragmentShader: 'varying float vM; void main(){ float d = length(gl_PointCoord - 0.5) * 2.0, a = vM * pow(max(0.0, 1.0 - d), 1.4); if (a < 0.004) discard; gl_FragColor = vec4(mix(vec3(0.62, 0.45, 0.29), vec3(0.86, 0.68, 0.46), gl_PointCoord.y < 0.5 ? 1.0 : 0.6), a); }' });
  const P = new THREE.Points(g, m); P.frustumCulled = false; P.renderOrder = 4; scene.add(P);
  return { P, n, dat(ds, k) { ds.slice(0, n).forEach(([x, y, z, c, o], i) => { a.position.set([x, y, z], i * 3); a.co[i] = c; a.mo[i] = o; }); for (const t of Object.values(g.attributes)) t.needsUpdate = true; g.setDrawRange(0, Math.min(n, ds.length)); m.uniforms.k.value = k; } };
}

window.setup = async function ({ width: W = 1920, height: H = 1080 } = {}) {
  await document.fonts.ready;
  const canvas = document.createElement('canvas'); canvas.width = W; canvas.height = H;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1); renderer.setSize(W, H, false); renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
  const scene = new THREE.Scene(), uT = { value: 0 }, co = []; scene.fog = new THREE.FogExp2(0xe0a070, 0.015);
  const bau = new THREE.Scene(); troi(bau); { const d = new THREE.Mesh(new THREE.CircleGeometry(280, 24).rotateX(-PI / 2), new THREE.MeshBasicMaterial({ color: 0x5a4630 })); d.position.y = -4; bau.add(d);
    const tam = (w, h, mau, k, x, y, z) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(mau).multiplyScalar(k), side: THREE.DoubleSide, fog: false })); m.position.set(x, y, z); m.lookAt(0, 0, 0); bau.add(m); };   // dải sáng hẹp cho thép có vệt phản chiếu sắc
    tam(22, 90, 0xfff4e0, 9, -90, 40, 50); tam(14, 90, 0xcfe0ff, 7, 95, 35, 20); tam(120, 10, 0xffffff, 8, 0, 90, 30); tam(14, 80, 0xffd9a0, 8, -70, 30, -80); tam(14, 80, 0xffd9a0, 7, 75, 30, -75); }
  scene.environment = new THREE.PMREMGenerator(renderer).fromScene(bau, 0.02).texture; scene.environmentIntensity = 0.62;
  troi(scene); dat(scene); nui(scene); thanh(scene, -31, false, co); thanh(scene, 31, true, co); cay(scene); leu(scene);
  for (const [s, sang] of [[1, true], [-1, false]]) for (let i = 0; i < 7; i++) co.push([(i - 3) * 3.3 + 0.5, 0, s * (6.9 + (i % 2) * 2.4), sang, 1.5]);
  const [coTrang] = coPhuon(scene, co, uT), dong = quanDong(scene, uT);
  const nang = new THREE.DirectionalLight(0xffc98a, 3.4); nang.castShadow = true; nang.shadow.mapSize.set(2048, 2048); nang.shadow.bias = -0.0005; nang.shadow.normalBias = 0.025; Object.assign(nang.shadow.camera, { left: -8, right: 8, top: 8, bottom: -8, near: 1, far: 60 }); scene.add(nang, nang.target);
  const phu = new THREE.DirectionalLight(0xdfe4ff, 1.9); phu.position.set(-9, 7, 6); scene.add(phu, new THREE.HemisphereLight(0xffe2c0, 0x6a5236, 0.75));
  const camera = new THREE.PerspectiveCamera(38, W / H, 0.05, 600), fx = new FX(scene, 2600), quan = [];
  for (const [c, s] of [['w', 1], ['b', -1]]) for (let i = 0; i < 16; i++) {
    const type = i < 8 ? 'p' : HANG[i - 8], u = thepBong(buildSteel(type, c)); u.s = s; u.i = i; u.x = ((i % 8) - 3.5) * 1.15; u.d = i < 8 ? 2.3 : 3.7; u.ph = (hashStr(c + i) % 1000) / 1000; u.object.traverse((o) => { o.frustumCulled = false; }); quan.push(u); scene.add(u.object);
  }
  // mưa tên lúc xông trận
  const ten = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.02, 0.02, 0.95, 5).rotateX(PI / 2), new THREE.MeshStandardMaterial({ color: 0x3b2515, roughness: 0.7 }), 46); ten.frustumCulled = false; scene.add(ten);
  // bàn cờ khung kết: đúng bàn và quân thép của ô 3D ở giữa khung hình
  const ban = new THREE.Group(), b = buildBoard('steel', 0.28); b.hideCoords(); ban.add(b.group); const boc = new THREE.Mesh(new THREE.BoxGeometry(9.5, 0.5, 9.5), new THREE.MeshStandardMaterial({ color: 0x4a2c16, roughness: 0.55 })); boc.position.y = -0.34; boc.castShadow = boc.receiveShadow = true; ban.add(boc); ban.position.y = 0.62; ban.visible = false; scene.add(ban);
  const co2 = []; for (const c of ['w', 'b']) for (let i = 0; i < 16; i++) { const type = i < 8 ? 'p' : HANG[i - 8], u = thepBong(buildSteel(type, c)), f = i % 8; u.dat = V(f - 3.5, 0.004, (c === 'w' ? 1 : -1) * (i < 8 ? 2.5 : 3.5)); u.cho = 0.03 + Math.abs(f - 3.5) * 0.035 + (i < 8 ? 0.1 : 0) + (c === 'b' ? 0.06 : 0); applyPose(u, samplePose(clipOf(u, 'idle'), 0)); u.holder.rotation.y = type === 'n' ? (f > 3 ? -1 : 1) * 1.25 : 0.2 * (f > 3 ? -1 : 1); u.object.traverse((o) => { o.frustumCulled = false; }); ban.add(u.object); co2.push(u); }
  // tia lửa, vòng sáng, bụi: mọi mốc trùng tiếng nhạc
  const no = (t, p, to = 1) => { fx.add('flash', t, p, 0xfff1c8, 7 + t * 100 | 0); fx.add('sparks', t, p, 0xffc060, 11 + t * 90 | 0); fx.add('sparks', t + 0.02, p, 0xffe6b0, 5 + t * 70 | 0); if (to) { fx.add('ring', t, p, 0xffe6a8, 3); fx.add('shock', t, p.clone().setY(0.05), 0xd8c39a, 9); } };
  for (let k = 0; k < 6; k++) no(6.08 + k * 0.045, V(((k * 5) % 8 - 3.5) * 1.15, 0.62, 0), 0);
  no(NHAC.thuong, V(0, 0.92, 0)); no(NHAC.guom, V(0, 0.8, 0)); no(7.62, V(0.05, 0.9, 0), 0); no(NHAC.vua, V(0, 1.12, 0));
  for (let k = 0; k < 30; k++) fx.add('shock', 4.85 + k * 0.05, V(((k * 37) % 90) / 10 - 4.5, 0.05, (k % 2 ? 1 : -1) * (3.6 - k * 0.1)), 0xb8946a, 40 + k);
  for (let k = 0; k < 8; k++) fx.add('shock', 6.42 + k * 0.05, V(0, 0.05, (k % 2 ? 1 : -1) * (2.6 - k * 0.22)), 0xb8946a, 90 + k);
  const giay = document.createElement('canvas'); giay.width = W; giay.height = H;
  const loe = new THREE.PointLight(0xffc46a, 0, 5, 1.6); scene.add(loe); const dam = bui(scene);   // đèn chớp ở điểm chạm thép
  S = { phu, loe, dam, W, H, renderer, scene, camera, fx, quan, dong, coTrang, ten, ban, co2, uT, nang, giay, g: giay.getContext('2d', { willReadFrequently: false }) };
  renderer.compile(scene, camera); return { quan: quan.length + co2.length };
};

const tim = (c, type, k = 0) => S.quan.filter((u) => u.color === c && u.type === type)[k];
const dung = (u, x, z, xoay = 0) => { u.object.visible = true; rutVuKhi(u, 1); u.object.position.set(x, 0, z); u.object.rotation.y = (u.s > 0 ? PI : 0) + xoay; };
const tuThe = (u, clip, ct, sang = null, w = 0) => { let p = samplePose(clipOf(u, clip), ct); if (sang) p = blendPose(p, samplePose(...sang), w); applyPose(u, p); };
const nghiem = (u, t) => { dung(u, u.x, u.s * u.d); tuThe(u, 'idle', t + u.ph * 2.4); };
const danh = (u, t, cham) => { const a = clipOf(u, 'attack'); applyPose(u, samplePose(a, clamp(a.impact + (t - cham), 0, a.duration))); };
// đánh nhau ở hậu cảnh: từng cặp lính thay phiên đâm và đỡ
const loan = (t, k = 1, ben = 1) => S.quan.filter((u) => u.type === 'p' || (u.type === 'n' && k > 1)).forEach((u) => { const x = 1.7 + Math.abs(u.x) * 0.95 + (u.x > 0 ? 0.55 : 0), pha = (t * 1.15 + ((u.i * 0.31) % 1)) % 1.7, a = u.s > 0 ? pha : (pha + 0.85) % 1.7; dung(u, ben * x, u.s * 0.62); if (a < 1) danh(u, a, 0.5); else tuThe(u, 'react', (a - 1) * 0.9); });

function chuVang(g, chu, cx, cy, co, k, mo, quet) {   // chữ vàng kim viền sẫm, đóng từ to về cỡ thật, có vệt sáng quét qua
  g.save(); g.translate(cx, cy); g.scale(k, k); g.globalAlpha = mo; g.font = `900 ${co}px ${PHONG}`; g.textAlign = 'center'; g.textBaseline = 'alphabetic'; g.lineJoin = 'round';
  g.shadowColor = 'rgba(0,0,0,.85)'; g.shadowBlur = 34; g.shadowOffsetY = 8; g.lineWidth = co * 0.13; g.strokeStyle = '#1c0f05'; g.strokeText(chu, 0, 0); g.shadowColor = 'transparent';
  g.lineWidth = co * 0.055; g.strokeStyle = '#7a4a12'; g.strokeText(chu, 0, 0);
  const m = g.createLinearGradient(0, -co * 0.78, 0, co * 0.04); m.addColorStop(0, '#fff6cf'); m.addColorStop(0.42, '#f6c84e'); m.addColorStop(0.52, '#b9741c'); m.addColorStop(0.62, '#e9ab3a'); m.addColorStop(1, '#ffe9a6'); g.fillStyle = m; g.fillText(chu, 0, 0);
  if (quet !== null) { const x = quet - cx, s = g.createLinearGradient(x - 90, 0, x + 90, 40); s.addColorStop(0, 'rgba(255,255,255,0)'); s.addColorStop(0.5, 'rgba(255,255,255,.85)'); s.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = s; g.fillText(chu, 0, 0); }
  g.restore();
}
function nhan(g, W, H) {   // hai dải đen điện ảnh và tên kênh nhỏ ở dải dưới, như mở màn kênh cờ tướng
  g.fillStyle = '#000'; g.fillRect(0, 0, W, BAR); g.fillRect(0, H - BAR, W, BAR); g.fillStyle = '#f4cf86'; g.font = `800 32px ${PHONG}`; g.textBaseline = 'alphabetic'; g.textAlign = 'left';
  const w = [...TEN].map((c) => g.measureText(c).width + 7), L = w.reduce((a, b) => a + b, -7), y = H - BAR / 2; let x = (W - L) / 2; [...TEN].forEach((c, i) => { g.fillText(c, x, y + 12); x += w[i]; });
  for (const s of [-1, 1]) { const cx = W / 2 + s * (L / 2 + 70); g.fillStyle = '#8a6a35'; g.fillRect(cx - 44, y - 1, 88, 2); g.fillStyle = '#f4cf86'; g.save(); g.translate(cx, y); g.rotate(PI / 4); g.fillRect(-5, -5, 10, 10); g.restore(); }
}

function dungCanh(t) {
  const { H, renderer, scene, camera, fx, quan, dong, coTrang, ten, ban, co2, uT, nang } = S, N = NHAC;
  uT.value = t; quan.forEach((u) => { u.object.visible = false; u.holder.rotation.x = 0; }); ten.visible = ban.visible = S.dam.P.visible = false; dong.w.visible = dong.b.visible = true;
  const truoc = t < 1.6 || t >= N.cat[7] - 1e-6; coTrang.forEach((m) => { m.visible = !truoc; }); if (truoc) dong.w.visible = false;   // máy đứng phía Trắng: cờ và hàng quân sau lưng che khung
  const c = N.cat.findLastIndex((x) => t >= x - 1e-6), u0 = N.cat[c], u1 = N.cat[c + 1] ?? 10, k = clamp((t - u0) / (u1 - u0)), e = smooth(k);
  let pos, tgt, fov = 38, roll = 0;
  if (c === 0) {                                                   // sau lưng Vua Trắng, máy bay lên: hai đạo quân, tòa thành bên kia
    quan.forEach((u) => nghiem(u, t));
    pos = V(lerp(1.5, 0.2, e), lerp(1.15, 2.9, e), lerp(6.0, 8.4, e)); tgt = V(lerp(0.4, 0, e), lerp(1.15, 1.5, e), -4); fov = lerp(44, 48, e);
  } else if (c === 1 || c === 2) {                                 // lia dọc hàng quân: Trắng rồi Đen, hai chiều ngược nhau
    const s = c === 1 ? 1 : -1; quan.filter((u) => u.s === s).forEach((u) => nghiem(u, t)); const x = s * lerp(-4.6, 0.4, k);
    pos = V(x, lerp(0.8, 1.05, e), s * -0.35); tgt = V(x + s * 1.55, lerp(0.72, 0.92, e), s * 2.75); fov = 44; roll = s * 0.025;
    if (c === 2) { pos = V(lerp(2.6, 1.1, e), lerp(0.34, 0.5, e), lerp(0.1, -0.75, e)); tgt = V(lerp(0.5, 0.35, e), lerp(0.95, 1.0, e), -3.4); fov = lerp(48, 40, e); roll = -0.04; }
  } else if (c === 3) {                                            // xông trận, tên bay rợp đầu
    const q = t - 4.8, ds = [];
    const cho = (u, q) => { const nhanh = { p: 2.35, n: 3.2, r: 1.5, b: 1.9, q: 2.2, k: 2.0 }[u.type], r = Math.max(0, q + 0.12 - 0.1 * u.ph), di = nhanh * (r < 0.24 ? r * r / 0.48 : r - 0.12); return [di, Math.max(u.type === 'p' ? 0.5 : u.type === 'n' ? 0.66 : 1.5, u.d + 0.95 - di)]; };
    quan.forEach((u) => {
      const [di, z] = cho(u, q), x = u.x + (u.type === 'n' ? 0.575 : 0), chay = clipOf(u, 'xong'), nhip = di / 0.8 + u.ph, k = clamp(q * 6), cham = z < 0.7 ? smooth(seg(q, 1.1, 1.3)) : 0;
      dung(u, x, u.s * z); tuThe(u, 'idle', t, [chay, nhip * chay.duration], k); if (cham && u.type !== 'r') applyPose(u, blendPose(samplePose(chay, nhip * chay.duration), samplePose(clipOf(u, 'giao'), 0.5), cham));
      u.object.position.y = 0.16 * k * (1 - cham) * Math.abs(Math.sin(nhip * PI)); u.holder.rotation.x = 0.26 * k * (1 - cham);   // chồm tới, nhún theo từng nhịp phi
      for (let e = Math.floor(q / 0.07) * 0.07; e > q - 0.75 && e > 0; e -= 0.07) { const [d0, z0] = cho(u, e), g = q - e, h = ((u.i * 13 + Math.round(e / 0.07) * 7) % 11) / 11; if (d0 > 0.05) ds.push([x + (h - 0.5) * 0.5, 0.1 + 0.55 * g + 0.15 * h, u.s * (z0 + 0.35 + 0.3 * h), 0.7 + 1.9 * g, 0.62 * (1 - g / 0.75) * Math.min(1, g * 9)]); }
    });
    S.dam.P.visible = true; ds.sort((a, b) => (b[4] - a[4])); S.dam.dat(ds, H / (2 * Math.tan(0.4)));
    ten.visible = true; const m = new THREE.Matrix4(), o = new THREE.Object3D(), rnd = mulberry32(55); for (let i = 0; i < 46; i++) { const x = rnd() * 8.5 - 2.6, s = i % 2 ? 1 : -1, v = (q + 0.45 - rnd() * 1.1) / 1.15, z0 = s * (6 + rnd() * 3), z1 = -s * (2 + rnd() * 3), h = 4.2 + rnd() * 1.6; if (v < 0 || v > 1) { ten.setMatrixAt(i, m.makeScale(0, 0, 0)); continue; } o.position.set(x, 0.9 + 4 * h * v * (1 - v), lerp(z0, z1, v)); o.lookAt(x, o.position.y + 4 * h * (1 - 2 * v), o.position.z + (z1 - z0)); o.updateMatrix(); ten.setMatrixAt(i, o.matrix); } ten.instanceMatrix.needsUpdate = true;
    pos = V(lerp(-6.3, -5.0, k), lerp(1.7, 0.75, e), lerp(0.9, 0.12, e)); tgt = V(0, lerp(0.35, 0.72, e), 0); fov = lerp(56, 46, e); roll = -0.03;
  } else if (c === 4) {                                            // hai kỵ sĩ đấu thương
    const h = N.thuong, q = t - h, xa = Math.max(0, -q) * 6.4; loan(t);
    for (const u of [tim('w', 'n'), tim('b', 'n')]) { dung(u, u.s * -0.34, u.s * (1.04 + xa + (q > 0 ? -0.1 * smooth(q * 4) : 0))); const cl = clipOf(u, 'xong'); const p = samplePose(cl, xa / 1.5 * cl.duration); applyPose(u, blendPose(p, samplePose(clipOf(u, 'giao'), clamp(q * 3)), smooth(seg(q, -0.14, -0.01)))); }
    pos = V(lerp(-3.5, -2.9, k), lerp(0.62, 0.86, k), lerp(-0.9, 0.35, k)); tgt = V(0, 0.82, 0); fov = 44; roll = 0.035;
  } else if (c === 5) {                                            // hai Hậu đọ kiếm, quay từ phía đối diện cảnh hai kỵ sĩ
    const h = t < 7.5 ? N.guom : 7.62, q = t - h; loan(t, 1, -1);
    for (const u of [tim('w', 'q'), tim('b', 'q')]) { dung(u, u.s * 0.05, u.s * (0.8 + Math.max(0, N.guom - t) * 1.7 - 0.05 * smooth(q * 8))); const a = clipOf(u, 'attack'), lay = samplePose(a, a.impact - 0.18), ra = t < 7.5 ? 0 : 0.45 * smooth(seg(t, 7.47, 7.54)) * (1 - smooth(seg(t, 7.55, 7.62))); applyPose(u, blendPose(blendPose(lay, samplePose(clipOf(u, 'giao'), clamp(q * 2)), smooth(seg(t, N.guom - 0.14, N.guom))), lay, ra)); }
    pos = V(lerp(2.25, 1.85, k), lerp(0.62, 0.8, k), lerp(0.95, 0.35, k)); tgt = V(0, lerp(0.84, 0.92, k), 0); fov = lerp(44, 42, k); roll = 0.06;
  } else if (c === 6) {                                            // nhạc ngưng: hai Vua giơ kiếm nhìn nhau, rồi chém đúng cú nổ
    const q = t - N.vua; loan(7.8 + (t - 7.8) * 0.25);
    for (const u of [tim('w', 'k'), tim('b', 'k')]) {
      dung(u, u.s * 0.05, u.s * lerp(1.5, 0.97, smooth(seg(q, -0.53, -0.04))) - u.s * 0.05 * smooth(seg(q, 0, 0.16))); u.object.position.y = 0.1 * Math.abs(Math.sin(seg(q, -0.53, -0.05) * PI * 2)); u.holder.rotation.x = 0.16 * smooth(seg(q, -0.5, -0.1));
      const gio = samplePose(clipOf(u, 'gio'), clamp(q + 0.53)); applyPose(u, blendPose(gio, samplePose(clipOf(u, 'giao'), clamp(q * 6)), smooth(seg(q, -0.2, 0))));
    }
    pos = V(lerp(-3.0, -2.3, e), lerp(0.5, 0.78, e), lerp(0.5, 0.1, e)); tgt = V(0, lerp(1.0, 1.1, e), 0); fov = lerp(52, 48, e); roll = lerp(0.05, -0.02, e);
  } else {                                                         // thành bàn cờ: quân rơi xuống ô, tên kênh đóng theo ba nhịp
    ban.visible = true; dong.b.visible = false; const q = t - N.cat[7];
    for (const u of co2) { const v = clamp((q - u.cho + 0.12) / 0.2), r = Math.max(0, q - u.cho - 0.08); u.object.visible = v > 0; u.object.position.copy(u.dat); u.object.position.y += 2.6 * (1 - v * v) + 0.12 * Math.abs(Math.sin(r * 16)) * Math.exp(-9 * r); }
    const a = lerp(-0.34, 0.1, easeOut(clamp(q / 1.7))), d = lerp(8.6, 10.7, easeOut(clamp(q / 0.5))) + 0.2 * q; pos = V(Math.sin(a) * d * 0.86, 8.6 + 0.1 * q, Math.cos(a) * d * 0.86); tgt = V(0, -0.5, 0.95); fov = 47;
  }
  let r = 0; for (const b of TRONG) if (t >= b) r = Math.max(r, Math.exp(-(t - b) * 11) * (t < 4.8 ? 0.35 : t >= 8.3 ? 1.2 : 0.8));
  const a = 0.03 * r; pos.x += a * Math.sin(t * 97); pos.y += a * Math.cos(t * 83);
  camera.position.copy(pos); camera.fov = fov; camera.updateProjectionMatrix(); camera.lookAt(tgt); camera.rotateZ(roll + 0.15 * a * Math.sin(t * 71));
  S.phu.intensity = c === 0 ? 3.4 : 1.9; S.phu.position.set(c === 5 ? 9 : -9, 7, c === 0 ? 14 : 6);
  nang.target.position.set(c === 1 || c === 2 ? tgt.x : 0, 0, c === 1 ? 2.8 : c === 2 ? -2.8 : 0); nang.position.copy(nang.target.position).add(c === 2 ? V(-11, 11, 13) : c === 7 ? V(-12, 15, 9) : V(-14, 11, -9 + (c === 1 ? -4 : 0)));
  let l = 0; for (const [b, y] of [[6.1, 0.6], [N.thuong, 0.92], [N.guom, 0.95], [7.62, 0.95], [N.vua, 1.1]]) if (t >= b && c < 7) { l = Math.max(l * 0.2, 9 * Math.exp(-(t - b) * 9)); S.loe.position.set(c === 5 ? 0.45 : -0.45, y, 0); } S.loe.intensity = l;
  fx.setScale(H, fov); fx.update(t); renderer.toneMappingExposure = (c === 7 ? 1.12 : 1.3) * (1 + 0.08 * r); renderer.render(scene, camera);
  return c;
}

window.renderAt = function (t, quality = 0.93) {
  const { W, H, renderer, giay, g } = S, N = NHAC, i0 = N.cat.findLastIndex((x) => t >= x - 1e-6), nhanh = i0 === 3 || (i0 === 4 && t < N.thuong) || (i0 === 6 && t < N.vua), n = nhanh ? 5 : 1; let c = 0;
  for (let i = 0; i < n; i++) {                                    // nhoè chuyển động: 5 lát trong nửa khung (màn trập 180 độ)
    c = dungCanh(Math.min(t + i / n / 110, (N.cat[i0 + 1] ?? 10) - 1e-4)); g.globalAlpha = 1 / (i + 1); g.drawImage(renderer.domElement, 0, 0);
  }
  // lớp chữ, tối góc và chớp sáng
  g.globalAlpha = 1; const v = g.createRadialGradient(W / 2, H / 2, H * 0.42, W / 2, H / 2, H * 1.05); v.addColorStop(0, 'rgba(10,5,0,0)'); v.addColorStop(1, 'rgba(10,5,0,.62)'); g.fillStyle = v; g.fillRect(0, 0, W, H);
  if (c < 7) { if (t < 0.3) { g.fillStyle = `rgba(0,0,0,${1 - t / 0.3})`; g.fillRect(0, 0, W, H); } nhan(g, W, H); } else {
    const b = BAR * (1 - easeOut(clamp((t - N.cat[7]) / 0.3))); if (b > 0.5) { g.fillStyle = '#000'; g.fillRect(0, 0, W, b); g.fillRect(0, H - b, W, b); }
    const n = g.createLinearGradient(0, H * 0.62, 0, H); n.addColorStop(0, 'rgba(12,6,2,0)'); n.addColorStop(0.5, 'rgba(12,6,2,.6)'); n.addColorStop(1, 'rgba(12,6,2,.88)'); g.fillStyle = n; g.fillRect(0, H * 0.62, W, H * 0.38);
    const cs = 214; g.font = `900 ${cs}px ${PHONG}`; const w = CHU.map((x) => g.measureText(x).width), kc = cs * 0.3, L = w.reduce((p, q) => p + q, kc * 2); let x = (W - L) / 2; const y = H - 78;
    CHU.forEach((chu, i) => { const q = t - N.chu[i]; if (q >= -1e-6) { const p = easeOut(clamp(q / 0.13)); chuVang(g, chu, x + w[i] / 2, y, cs, lerp(1.9, 1, p) * (1 + 0.012 * Math.max(0, q)), clamp(0.35 + q * 9), t > 9.45 ? lerp(-150, W + 250, (t - 9.45) / 0.55) : null); } x += w[i] + kc; });
    if (t >= N.chu[2]) { const p = easeOut(clamp((t - N.chu[2]) / 0.22)); for (const s of [-1, 1]) { const x0 = W / 2 + s * (L / 2 + 60), d = 210 * p; g.fillStyle = '#f4cf86'; g.beginPath(); g.moveTo(x0, y - cs * 0.36); g.lineTo(x0 + s * d * 0.5, y - cs * 0.36 - 5); g.lineTo(x0 + s * d, y - cs * 0.36); g.lineTo(x0 + s * d * 0.5, y - cs * 0.36 + 5); g.fill(); g.save(); g.translate(x0 + s * d * 0.5, y - cs * 0.36); g.rotate(PI / 4); g.fillRect(-13 * p, -13 * p, 26 * p, 26 * p); g.restore(); } }
  }
  const chop = t >= N.vua && t < N.cat[7] + 0.22 ? (t < N.cat[7] ? 0.45 * Math.exp(-(t - N.vua) * 30) : 0.9 * Math.exp(-(t - N.cat[7]) * 14)) : t >= N.chu[2] ? 0.32 * Math.exp(-(t - N.chu[2]) * 16) : 0; if (chop > 0.01) { g.fillStyle = `rgba(255,240,205,${chop})`; g.fillRect(0, 0, W, H); }
  window.lastStats = { t, canh: c, triangles: renderer.info.render.triangles, calls: renderer.info.render.calls };
  return giay.toDataURL('image/jpeg', quality);
};
window.pageReady = true;
