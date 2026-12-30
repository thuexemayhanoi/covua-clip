// Marble 8x8 board with coordinates on the frame, square highlights and move arrows.
import * as THREE from 'three';
import { FILES, sqToXZ, mulberry32 } from './util.js';

const MARBLE = { light: ['#d9c49c', '#d4bf96', '#dcc8a2'], dark: ['#2e4a3b', '#2a4536', '#33503f'] };   // travertine, verde antico
// Board view of the left panel: honey yellow wood chosen by the owner. Both squares are darker than the ivory army and
// lighter than the charcoal one; pale cream squares hid the white pieces.
const BOARD_VIEW = { light: ['#edca6c', '#e9c668', '#f1ce70'], dark: ['#bd8430', '#b9802c', '#c18834'], grain: true };

// Bàn của bộ quân thép: gỗ óc chó sẫm và kem, viền gỗ nâu đỏ có chỉ vàng, bốn sao vàng ở góc.
const STEEL = { light: ['#cfad78', '#c9a671', '#d5b480'], dark: ['#5a3620', '#54321d', '#603a23'], grain: true, chi: true };
// Short xem trên điện thoại: ô nâu sáng hơn hẳn quân đen, ô kem đủ ấm để quân trắng nổi lên (QL04, QL07 trượt mục điện thoại vì quân đen chìm vào ô nâu).
const STEEL_RO = { light: ['#d2ae78', '#cda871', '#d8b480'], dark: ['#87542f', '#824f2b', '#8c5933'], grain: true, chi: true };
const O_CO = { marble: MARBLE, view: BOARD_VIEW, steel: STEEL };

function boardSquares(kind = MARBLE, size = 2048, seed = 7) {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const g = c.getContext('2d');
  const s = size / 8;
  const rnd = mulberry32(seed);
  const { light, dark } = kind;
  for (let r = 0; r < 8; r++) for (let f = 0; f < 8; f++) {
    const isLight = (r + f) % 2 === 1;  // a1 dark
    const pal = isLight ? light : dark;
    g.fillStyle = pal[Math.floor(rnd() * pal.length)];
    // canvas y=0 is rank 8 (far side)
    g.fillRect(f * s, (7 - r) * s, s, s);
    // veins
    g.save();
    g.beginPath(); g.rect(f * s, (7 - r) * s, s, s); g.clip();
    for (let v = 0; kind.grain && v < 26; v++) {
      g.strokeStyle = isLight ? `rgba(150,95,20,${0.03 + rnd() * 0.08})` : `rgba(80,42,5,${0.04 + rnd() * 0.12})`;
      g.lineWidth = 0.8 + rnd() * 2.6;
      const x = f * s + rnd() * s, y = (7 - r) * s, k = (rnd() - 0.5) * s * 0.12;
      g.beginPath(); g.moveTo(x, y); g.bezierCurveTo(x + k, y + s * 0.33, x - k, y + s * 0.66, x + k * 0.5, y + s); g.stroke();
    }
    for (let v = 0; !kind.grain && v < 5; v++) {
      g.strokeStyle = isLight ? `rgba(150,135,110,${0.10 + rnd() * 0.18})` : `rgba(200,225,205,${0.06 + rnd() * 0.12})`;
      g.lineWidth = 0.6 + rnd() * 2.2;
      g.beginPath();
      let x = f * s + rnd() * s, y = (7 - r) * s;
      g.moveTo(x, y);
      for (let k = 0; k < 10; k++) { x += (rnd() - 0.5) * s * 0.35; y += s / 10; g.lineTo(x, y); }
      g.stroke();
    }
    g.restore();
    // bevel line
    g.strokeStyle = 'rgba(0,0,0,0.25)'; g.lineWidth = 2;
    g.strokeRect(f * s + 1, (7 - r) * s + 1, s - 2, s - 2);
  }
  if (kind.chi) {                                                // chỉ vàng mảnh giữa các ô
    g.strokeStyle = 'rgba(214,160,72,0.55)'; g.lineWidth = 3;
    for (let i = 0; i <= 8; i++) { g.beginPath(); g.moveTo(i * s, 0); g.lineTo(i * s, size); g.moveTo(0, i * s); g.lineTo(size, i * s); g.stroke(); }
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return t;
}

function frameTexture(kind, vien = 0.5, size = 2304) {
  // 9x9 units: 0.5 border around the 8x8 board
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const g = c.getContext('2d');
  const u = size / (8 + 2 * vien);
  const grad = g.createLinearGradient(0, 0, size, size);
  for (const [k, c1] of kind === 'steel' ? [[0, '#54271a'], [0.5, '#6a3222'], [1, '#451f15']] : [[0, '#3b2414'], [0.5, '#4a2e19'], [1, '#2e1b10']]) grad.addColorStop(k, c1);
  g.fillStyle = grad; g.fillRect(0, 0, size, size);
  g.strokeStyle = '#c9a046'; g.lineWidth = u * 0.06;
  if (vien < 0.5) {                                               // viền mỏng: một đường vàng ôm sát mép, không hoa góc
    g.lineWidth = u * 0.035; g.strokeRect(u * 0.05, u * 0.05, size - u * 0.1, size - u * 0.1);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
  }
  g.strokeRect(u * 0.12, u * 0.12, size - u * 0.24, size - u * 0.24);
  g.lineWidth = u * 0.03;
  g.strokeRect(u * 0.46, u * 0.46, size - u * 0.92, size - u * 0.92);
  if (kind === 'steel') {
    g.fillStyle = '#d8a544';
    for (const [x, y] of [[0.29, 0.29], [8.71, 0.29], [0.29, 8.71], [8.71, 8.71]]) {
      g.beginPath(); for (let i = 0; i < 16; i++) { const a = i / 16 * Math.PI * 2, r = u * (i % 2 ? 0.045 : i % 4 ? 0.09 : 0.15); g.lineTo(x * u + Math.sin(a) * r, y * u - Math.cos(a) * r); } g.closePath(); g.fill();
    }
  }
  // coordinates are not painted on the frame (they would read upside down or sideways from most
  // camera angles); coordLabels() adds upright camera-facing sprites instead
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return t;
}

function labelSprite(ch) {
  const c = document.createElement('canvas');
  c.width = c.height = 128;
  const g = c.getContext('2d');
  g.font = 'bold 96px "DejaVu Serif", serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.lineJoin = 'round'; g.lineWidth = 14; g.strokeStyle = 'rgba(20,12,4,0.9)';
  g.strokeText(ch, 64, 70); g.fillStyle = '#f2cf6a'; g.fillText(ch, 64, 70);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  // drawn over the pieces: from the 9:16 camera the rank-8 figures otherwise hide the far file letters (QA vision)
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthWrite: false, depthTest: false, fog: false, toneMapped: false }));
  sp.scale.set(0.36, 0.36, 1);
  sp.renderOrder = 20;
  return sp;
}

// a-h along both file edges, 1-8 along both rank edges; sprites always face the camera and stay upright
// viền mỏng hơn 0,2 ô thì chữ nằm phẳng trong góc ô cờ như bàn 2D; mỏng vừa thì chữ nhỏ lại cho lọt viền
function coordLabels(vien = 0.5) {
  const grp = new THREE.Group();
  grp.name = 'coords';
  const y = 0.2, e = 4.26;
  for (let i = 0; i < 8; i++) {
    const x = -3.5 + i;                       // file a..h  (sqToXZ: a-file at x=-3.5)
    for (const z of [e, -e]) { const s = labelSprite(FILES[i]); s.position.set(x, y, z); s.userData.fileEdge = Math.sign(z); grp.add(s); }
    const z = 3.5 - i;                        // rank 1..8 (rank 1 at z=+3.5, nearest the white camera)
    for (const xx of [-e, e]) { const s = labelSprite(String(i + 1)); s.position.set(xx, y, z); s.userData.rankEdge = Math.sign(xx); grp.add(s); }
  }
  if (vien < 0.5) for (const s of [...grp.children]) {
    const { fileEdge: fe, rankEdge: re } = s.userData;
    if (vien >= 0.2) { s.scale.multiplyScalar(vien * 4.4); s.position.y = 0.02; if (fe) s.position.z = fe * (4 + vien * 0.52); else s.position.x = re * (4 + vien * 0.52); continue; }
    const m = new THREE.Mesh(new THREE.PlaneGeometry(0.3, 0.3).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: s.material.map, transparent: true, depthWrite: false, depthTest: false, toneMapped: false }));
    m.renderOrder = 20; m.userData = s.userData;
    if (fe) m.position.set(s.position.x + 0.38, 0.026, fe * 3.86); else m.position.set(re * 3.86, 0.026, s.position.z - 0.38);
    grp.remove(s); grp.add(m);
  }
  return grp;
}

export function buildBoard(kind = 'marble', vien = 0.5, ro = false) {
  const group = new THREE.Group();
  group.name = 'board';
  const frame = new THREE.Mesh(new THREE.BoxGeometry(8 + 2 * vien, 0.16, 8 + 2 * vien),
    [new THREE.MeshStandardMaterial({ color: 0x3a2414, roughness: 0.6, metalness: 0.2 }),
     new THREE.MeshStandardMaterial({ color: 0x3a2414, roughness: 0.6, metalness: 0.2 }),
     new THREE.MeshStandardMaterial({ map: frameTexture(kind, vien), roughness: 0.45, metalness: 0.25 }),
     new THREE.MeshStandardMaterial({ color: 0x2a190e }),
     new THREE.MeshStandardMaterial({ color: 0x3a2414, roughness: 0.6, metalness: 0.2 }),
     new THREE.MeshStandardMaterial({ color: 0x3a2414, roughness: 0.6, metalness: 0.2 })]);
  frame.position.y = -0.08 - (vien < 0.5 ? 0.03 : 0.001);       // viền mỏng: khung thấp hẳn dưới mặt ô, máy ở xa không bị sọc
  frame.receiveShadow = true;
  group.add(frame);
  const squares = new THREE.Mesh(new THREE.PlaneGeometry(8, 8),
    new THREE.MeshStandardMaterial({ map: boardSquares(ro ? STEEL_RO : O_CO[kind]), roughness: 0.5, metalness: 0.0, envMapIntensity: 0.18 }));
  squares.rotation.x = -Math.PI / 2;
  squares.position.y = 0.002;
  squares.receiveShadow = true;
  group.add(squares);
  const coords = coordLabels(vien);
  group.add(coords);

  // highlight tiles (pool) and arrows (created on demand, cached by key)
  const hlGeom = new THREE.PlaneGeometry(0.96, 0.96);
  hlGeom.rotateX(-Math.PI / 2);
  const highlights = [];
  for (let i = 0; i < 12; i++) {
    const m = new THREE.Mesh(hlGeom, new THREE.MeshBasicMaterial({ color: 0xffd24a, transparent: true, opacity: 0.0, depthWrite: false }));
    m.position.y = 0.006; m.visible = false; m.renderOrder = 2;
    group.add(m); highlights.push(m);
  }
  const arrows = new Map();
  const arrowGroup = new THREE.Group();
  group.add(arrowGroup);

  function arrowMesh(from, to, color) {
    const key = `${from}${to}${color}`;
    if (arrows.has(key)) return arrows.get(key);
    const [x0, z0] = sqToXZ(from), [x1, z1] = sqToXZ(to);
    const dx = x1 - x0, dz = z1 - z0;
    const len = Math.hypot(dx, dz);
    const shape = new THREE.Shape();
    const w = 0.1, hw = 0.26, hl = 0.42;
    const L = len - 0.18;
    shape.moveTo(0, -w); shape.lineTo(L - hl, -w); shape.lineTo(L - hl, -hw); shape.lineTo(L, 0);
    shape.lineTo(L - hl, hw); shape.lineTo(L - hl, w); shape.lineTo(0, w); shape.closePath();
    const g = new THREE.ShapeGeometry(shape);
    g.rotateX(-Math.PI / 2);
    const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.8, depthWrite: false }));
    m.position.set(x0, 0.03, z0);
    m.rotation.y = -Math.atan2(dz, dx);
    m.renderOrder = 3;
    m.visible = false;
    arrowGroup.add(m);
    arrows.set(key, m);
    return m;
  }

  function setOverlays(list) {
    // list: [{type:'hl', sq, color, opacity} | {type:'arrow', from, to, color, opacity}]
    let h = 0;
    for (const m of arrows.values()) m.visible = false;
    for (const o of list) {
      if (o.type === 'hl' && h < highlights.length) {
        const m = highlights[h++];
        const [x, z] = sqToXZ(o.sq);
        m.position.x = x; m.position.z = z;
        m.material.color.set(o.color);
        m.material.opacity = o.opacity;
        m.visible = o.opacity > 0.01;
      } else if (o.type === 'arrow') {
        const m = arrowMesh(o.from, o.to, o.color);
        m.material.opacity = o.opacity;
        m.visible = o.opacity > 0.01;
      }
    }
    for (; h < highlights.length; h++) highlights[h].visible = false;
  }
  // chess-diagram convention: one row of file letters and one column of rank numbers, on the edges nearest the
  // camera. The far row is drawn over the rank-8 figures from most angles (QA vision: "labels over the pieces' feet").
  // An edge is dropped only when the camera clearly faces it from the other side.
  function nearCoords(cam) {
    const ax = Math.abs(cam.x), az = Math.abs(cam.z);
    for (const sp of coords.children) {
      const fe = sp.userData.fileEdge, re = sp.userData.rankEdge;
      if (fe) sp.visible = !(az > 0.5 * ax && fe !== Math.sign(cam.z));
      else if (re) sp.visible = !(ax > 0.5 * az && re !== Math.sign(cam.x));
    }
  }
  function hideCoords() { for (const sp of coords.children) sp.visible = false; }
  // board view: file letters on the near edge, rank numbers on the left edge, like the 2D board in the middle
  function viewCoords() { for (const sp of coords.children) sp.visible = sp.userData.fileEdge === 1 || sp.userData.rankEdge === -1; }
  return { group, setOverlays, nearCoords, hideCoords, viewCoords };
}
