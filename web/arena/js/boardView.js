// Góc "bàn cờ" cho ô 3D bên trái: máy đặt cao, đứng yên, thấy trọn bàn 8x8 trong mọi nước (docs: CAMERA_BIBLE.md).
// Quân là chiến binh trung cổ (medieval.js); đi, đánh, trúng đòn và nhịp va chạm vẫn của biên đạo (choreo.js).
// Hàm thuần của t: không đọc đồng hồ, không Math.random.
import * as THREE from 'three';
import { sqToVec, smooth, seg, hashStr } from './util.js';
import { rutVuKhi, CO_VU_KHI } from './steel.js';
import { KIEU_NGA } from './choreo.js';

const LAM = 0x1f6fe0, DO = 0xff2a1a;                              // bàn vàng: vệt nước đi màu lam mới nổi
const phang = (color, opacity = 1) => new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthWrite: false, toneMapped: false, fog: false });

const trong = (x) => Math.max(-3.9, Math.min(3.9, x));           // giữ trong 8x8 ô
const TREN = new THREE.Vector3(0, 1, 0);

function tiaSao() {
  const n = 11, pos = [], mau = [];
  for (let i = 0; i < n; i++) {
    const a = i / n * 2 * Math.PI + 0.2, L = [0.62, 0.36, 0.5][i % 3], w = 0.1;
    pos.push(Math.cos(a) * L, Math.sin(a) * L, 0, Math.cos(a - w * 2.2) * 0.07, Math.sin(a - w * 2.2) * 0.07, 0, Math.cos(a + w * 2.2) * 0.07, Math.sin(a + w * 2.2) * 0.07, 0);
    mau.push(1, 0.6, 0.2, 1, 0.95, 0.8, 1, 0.95, 0.8);
    const m = Math.PI / n * 1.02; pos.push(0, 0, 0, Math.cos(a - m) * 0.08, Math.sin(a - m) * 0.08, 0, Math.cos(a + m) * 0.08, Math.sin(a + m) * 0.08, 0); mau.push(1, 1, 0.95, 1, 0.95, 0.8, 1, 0.95, 0.8);   // lõi sáng đặc
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(mau, 3));
  const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthTest: false, depthWrite: false, side: THREE.DoubleSide, toneMapped: false, fog: false }));
  m.visible = false; m.frustumCulled = false; m.renderOrder = 9; return m;
}

// Vệt lưỡi kiếm: lưỡi liềm màu lửa nằm trên mặt phẳng ngang, mở 95 độ, dừng ngay ở lưỡi kiếm (+z).
function nhatChem() {
  const n = 36, pos = [], mau = [], idx = [], R = 1;
  for (let i = 0; i <= n; i++) {
    const v = i / n, g = (-92 + 95 * v) * Math.PI / 180, day = 0.27 * Math.pow(v, 0.7) * Math.sqrt(Math.max(0, 1 - Math.pow(v, 9))) + 0.004, s = 0.25 + 0.75 * v;
    for (const [k, c] of [[0, [1, 0.5, 0.08]], [0.25, [1, 0.82, 0.4]], [1, [0.9, 0.2, 0]]]) { const q = R - day * k; pos.push(Math.sin(g) * q, 0, Math.cos(g) * q); mau.push(...c.map((x) => x * s * (k === 1 ? 0.12 : 1))); }
    if (i < n) for (const j of [0, 1]) { const a = 3 * i + j; idx.push(a, a + 1, a + 3, a + 1, a + 4, a + 3); }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(mau, 3)); g.setIndex(idx);
  const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, toneMapped: false, fog: false }));
  m.visible = false; m.frustumCulled = false; m.renderOrder = 9; m.userData.n = idx.length; return m;
}
// Vệt đâm của Tốt: dải sáng thẳng, thuôn về phía sau, chỉ theo mũi kiếm (+z)
function vetDam() {
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-0.11, 0, 1.15, 0.11, 0, 1.15, 0, 0, -0.5, 0, 0, 1.5], 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute([1, 0.6, 0.15, 1, 0.6, 0.15, 0, 0, 0, 1, 0.95, 0.7], 3)); g.setIndex([0, 1, 2, 0, 3, 1]);
  const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, toneMapped: false, fog: false }));
  m.visible = false; m.frustumCulled = false; m.renderOrder = 9; return m;
}
// bóng tiếp xúc: đĩa tối mờ dần ngay dưới đế, để quân đứng hẳn trên bàn. sang: quầng kem cho quân đen ở Short, tách khỏi nền gỗ
function bongDe(sang = false) {
  const c = document.createElement('canvas'); c.width = c.height = 96; const g = c.getContext('2d'), gr = g.createRadialGradient(48, 48, 20, 48, 48, 48);
  gr.addColorStop(0, sang ? 'rgba(255,236,196,0.95)' : 'rgba(0,0,0,0.85)'); gr.addColorStop(0.45, sang ? 'rgba(255,232,186,0.62)' : 'rgba(0,0,0,0.5)'); gr.addColorStop(1, sang ? 'rgba(255,232,186,0)' : 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, 96, 96);
  return new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false, toneMapped: false, fog: false });
}

// Lúc trúng đòn: mảnh giáp văng ra và bụi cuộn dưới chân; lúc quân bị ăn tan đi thêm một lớp bụi nữa cho dứt khoát.
const SO_MANH = 26, SO_BUI = 30, ngau = (i, k) => { const s = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return s - Math.floor(s); };
function manhGiap() {   // tia lửa: kim sáng dài, đầu trắng đuôi cam, nằm dọc theo đường bay
  const g = new THREE.BufferGeometry(), w = 0.017;
  g.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0.1, -w, 0, 0.02, w, 0, 0.02, 0, 0, -0.17, 0, w, 0.03, 0, -w, 0.03], 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute([1, 1, 0.85, 1, 0.85, 0.4, 1, 0.85, 0.4, 1, 0.25, 0, 1, 0.85, 0.4, 1, 0.85, 0.4], 3)); g.setIndex([0, 1, 2, 1, 3, 2, 0, 4, 5, 4, 3, 5]);
  const m = new THREE.InstancedMesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide, toneMapped: false, fog: false }), SO_MANH);
  m.visible = false; m.frustumCulled = false; m.castShadow = false; return m;
}
function damBui() {
  const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'), gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, 'rgba(255,255,255,0.9)'); gr.addColorStop(0.5, 'rgba(255,255,255,0.42)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
  const m = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), color: 0xd9c49c, transparent: true, depthWrite: false, toneMapped: false, fog: false }), SO_BUI);
  m.visible = false; m.frustumCulled = false; m.renderOrder = 7; return m;
}

// Cảnh đánh bản 2 (opts.chien === 2): mảnh giáp mang màu của nạn nhân bật ra, rơi xuống, nảy một lần rồi nằm lại tới khi quân tan.
const SO_GIAP = 9;
function manhThep() {
  const m = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.13, 0.17, 0.17, 5, 1, true, -0.55, 1.1).translate(0, 0, -0.14), new THREE.MeshStandardMaterial({ metalness: 0.85, roughness: 0.3, envMapIntensity: 2.6, side: THREE.DoubleSide }), SO_GIAP);
  m.visible = false; m.frustumCulled = false; m.castShadow = true; return m;
}
// Thép của bản 2: lưỡi kiếm xám có rãnh giữa (trước trắng bệt như giấy), quân đen sáng hơn và viền rõ hơn để không chìm vào ô gỗ tối.
function thepMoi(ch) {
  const m = ch.materials;
  m.blade.color.set(0xa9b4c4); m.blade.metalness = 0.88; m.blade.roughness = 0.3; m.blade.envMapIntensity = 2.0; m.blade.emissiveIntensity = 0.1;
  if (ch.color === 'b') { m.primary.color.set(0x5b6376); m.mane.color.set(0x414858); if (m.cape.metalness > 0.5) m.cape.color.set(0x474e5e); for (const s of ['primary', 'mane', 'cape']) m[s].userData.vien.value.multiplyScalar(1.3); }
  if (ch.color === 'w') for (const s of ['primary', 'mane', 'cape']) if (m[s].metalness > 0.5) {   // thép Trắng luôn sáng: trước đây có góc phản chiếu nền tối, Mã Trắng lẫn với Mã Đen
    m[s].metalness = 0.88; m[s].roughness = 0.27; m[s].color.set(0xdde2ea); m[s].envMapIntensity = 1.6; m[s].emissive.set(0xdfe6f2); m[s].emissiveIntensity = 0.09; m[s].userData.baseEmissive = m[s].emissive.clone();
  }
  if (ch.type === 'n') { m.mane.color.copy(m.trim.color); m.mane.emissive.copy(m.trim.color); m.mane.emissiveIntensity = 0.12; m.mane.userData.baseEmissive = m.mane.emissive.clone(); m.mane.userData.vien.value.multiplyScalar(0.12); if (ch.color === 'b') m.primary.color.set(0x6d778c); }   // bờm màu viền của phe: từ trên cao nhận ra ngay đầu ngựa
  if (ch.type === 'b') { m.cape.metalness = 0.1; m.cape.envMapIntensity = 0.8; m.cape.emissive.set(0x0f6e62); m.cape.emissiveIntensity = 0.22; }   // áo lễ xanh ngọc của giám mục, khác thân trơn của Tốt
  if (m.cape.metalness < 0.5) { m.cape.color.set({ k: 0x9c1226, b: 0x0d6156 }[ch.type] ?? 0x5e2ba0); m.cape.roughness = 0.82; m.cape.emissive.multiplyScalar(0.3); m.cape.userData.baseEmissive = m.cape.emissive.clone(); m.cape.userData.vai.value = 1; }   // nhung có nếp gấp, không còn mảng phẳng như nhựa
  if (ch.vuKhi && 'pqkn'.includes(ch.type)) {
    const L = ch.vuKhi.children[0]; L.geometry.computeBoundingBox(); const b = L.geometry.boundingBox, w = b.max.x - b.min.x, h = b.max.y - b.min.y, d = b.max.z - b.min.z;
    const ranh = new THREE.Mesh(new THREE.BoxGeometry(w * 0.2, h * 0.66, d * 1.12).translate(0, b.min.y + h * 0.36, (b.max.z + b.min.z) / 2), new THREE.MeshStandardMaterial({ color: 0x3a4250, metalness: 0.7, roughness: 0.45 }));
    ranh.frustumCulled = false; L.add(ranh); L.scale.z = 1.5;
  }
}

const VIEN_DANH = new THREE.Color(1.7, 1.25, 0.35), VIEN_TRUNG = new THREE.Color(1.6, 0.34, 0.12);
const CO_RO = { p: 1.36, n: 1.24, b: 1.18, r: 1.1, q: 1.08, k: 1.08 };   // Short: Tốt, Mã, Tượng to thêm để nhận ra ở cỡ điện thoại
const THAP = { n: 0.4, b: 0.38, r: 0.3, q: 0.3, k: 0.38 }, NGA_MA = 0.8;
const CO_BAN = { p: 1.2, n: 1.08, b: 1.08, r: 1.06, q: 1.06, k: 1.06 };
export class BoardView {
  constructor(ep, chars, scene, fx, opts = {}) {
    this.ep = ep; this.chars = chars; this.thep = opts.set === 'steel';
    scene.fog = null;                                             // máy đứng xa: sương của bối cảnh làm bạc màu bàn cờ
    this.elev = opts.elev ?? 52; this.fov = opts.fov ?? 11; this.day = opts.day ?? 0.86; this.mep = opts.vien ? 4 + opts.vien : 4.42;
    this.ten = !!opts.ten; this.ro = !!opts.ro; this.can = false; this.gian = opts.gian ?? 1 / Math.sin(this.elev * Math.PI / 180);
    for (const p of ep.pieces) {
      const ch = chars[p.id], cot = 'abcdefgh'.indexOf((p.square || ep.plies.find(q => q.promotion?.toId === p.id)?.promotion.square || 'a1')[0]);
      // Đứng yên thì cả hai phe quay mặt về người xem, Mã đứng nghiêng quay vào giữa bàn, để nhìn nhỏ vẫn nhận ra quân;
      // tính theo cột xuất phát nên cả ván không đổi bên.
      // Quân trên bàn đấu to hơn trong mở màn một chút, Tốt nhiều nhất, để ở cỡ điện thoại vẫn nhận ra (QA WCL053).
      if (this.thep) ch.holder.scale.setScalar(ch.coBan = (opts.ro ? CO_RO : CO_BAN)[p.type]);
      if (this.thep && opts.chien === 2) thepMoi(ch);
      ch.xoay = (p.color === 'w' ? Math.PI : 0) + (p.type === 'n' ? (cot > 3 ? -1 : 1) * 1.35 : 0.28);
    }
    this.plies = ep.plies.map((P) => ({
      ...P,
      doan: P.moves.map(m => [sqToVec(m.from), sqToVec(m.to)]),
    }));
    const oVuong = (c, op, thu) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), phang(c, op)); m.renderOrder = thu - 10; m.visible = false; scene.add(m); return m; };   // vẽ trước quân đang tan: quân mờ hết vẫn ghi độ sâu nên từng khoét mất một mảng ô xanh
    this.vet = [0, 1].map(() => {                                // nhập thành có hai quân cùng đi
      const hop = new THREE.Group(); hop.visible = false; scene.add(hop);
      const nen = new THREE.Mesh(new THREE.PlaneGeometry(0.26, 1).rotateX(-Math.PI / 2).translate(0, 0, 0.5), phang(0x0c2348, 0.55));
      const lop = new THREE.Mesh(new THREE.PlaneGeometry(0.15, 1).rotateX(-Math.PI / 2).translate(0, 0.004, 0.5), phang(LAM, 0.95));
      nen.renderOrder = 4; lop.renderOrder = 5; hop.add(nen, lop);
      if (this.ten) {                                            // mũi tên to vẽ đè lên quân, đủ thấy trên điện thoại (chỉ Short bật)
        const tam = (w, l, mau, op, y) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-w, y, 0, 0, y, l, w, y, 0], 3)); return new THREE.Mesh(g, phang(mau, op)); };
        const dauNen = tam(0.4, 0.56, 0x061a3a, 0.8, 0.001), dau = tam(0.29, 0.42, 0x2f9bff, 1, 0.005); dauNen.position.z = -0.06; hop.userData.dau = new THREE.Group(); hop.userData.dau.add(dauNen, dau); hop.add(hop.userData.dau);
        nen.scale.x = 1.25; lop.scale.x = 1.5; lop.material.color.set(0x2f9bff); hop.userData.than = [nen, lop];
        [nen, dauNen, lop, dau].forEach((m, j) => { m.material.depthTest = false; m.material.side = THREE.DoubleSide; m.renderOrder = 20 + j; });
      }
      return { hop, goc: oVuong(LAM, 0.62, 2), dich: oVuong(LAM, 0.85, 3) };
    });
    this.chieu = oVuong(DO, 0.85, 3);
    if (this.thep) { this.sao = tiaSao(); this.manh = manhGiap(); this.bui = damBui(); this.nhat = nhatChem(); this.nhat2 = nhatChem(); this.dam = vetDam(); scene.add(this.nhat, this.nhat2, this.dam); scene.add(this.sao, this.manh, this.bui);
      if (opts.chien === 2) {
        this.giap = manhThep(); scene.add(this.giap); this.roiVK = new THREE.Group(); scene.add(this.roiVK);
        this.vong = new THREE.Mesh(new THREE.RingGeometry(0.93, 1, 64).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xffd9a0, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false, fog: false }));
        this.vong.renderOrder = 5; scene.add(this.vong);
      }
      const de = new THREE.PlaneGeometry(1.24, 1.24).rotateX(-Math.PI / 2), mau = bongDe();
      const mauSang = opts.ro ? bongDe(true) : null;
      for (const ch of Object.values(chars)) { ch.bong = new THREE.Mesh(de, (opts.ro && ch.color === 'b' ? mauSang : mau).clone()); ch.bong.renderOrder = 6; ch.bong.visible = false; scene.add(ch.bong); }
      // đèn rọi cặp đang đánh, phần còn lại của bàn dịu xuống
      this.canhNen = scene; this.nenEnv = scene.environmentIntensity; this.dens = []; scene.traverse((o) => { if (o.isLight) this.dens.push([o, o.intensity]); });
      this.roi = new THREE.SpotLight(0xfff0d6, 0, 0, 0.17, 0.75, 0); scene.add(this.roi, this.roi.target);
    }
  }

  // Lùi máy tới khi trọn bàn cùng quân ở hàng xa nằm trong khung; mép gần đặt ở độ cao `day` của khung. Đặt một lần rồi đứng
  // yên cả ván: không tiến, không lùi, không cắt cảnh (chủ repo chọn 23/12/2026).
  canh(camera, dir) {
    camera.fov = this.fov; camera.near = 1; camera.updateProjectionMatrix();
    // kéo dọc khung hình đúng phần bị góc nghiêng ép dẹt: ô cờ hiện vuông như bàn 2D, quân vẫn thấy dáng đứng
    camera.projectionMatrix.elements[5] *= this.gian; camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
    const goc = [[-this.mep, 0, this.mep], [this.mep, 0, this.mep], [-this.mep, 1.6, -3.5], [this.mep, 1.6, -3.5]].map(q => new THREE.Vector3(...q));
    let d = 70, cz = 0;
    for (let i = 0; i < 90; i++) {
      const tg = new THREE.Vector3(0, 0, cz);
      camera.position.copy(tg).addScaledVector(dir, d); camera.lookAt(tg); camera.updateMatrixWorld(true);
      let x = 0, lo = 9, hi = -9;
      for (const q of goc) { const n = q.clone().project(camera); x = Math.max(x, Math.abs(n.x)); lo = Math.min(lo, n.y); hi = Math.max(hi, n.y); }
      cz -= (lo + this.day) * 1.4;
      d *= 1 + (Math.max(x / 0.992, (hi + this.day) / (this.day + 0.96)) - 1) * 0.5;
    }
  }

  // 1 = đứng yên (Mã quay nghiêng), 0 = đang đi, đánh hoặc bị đánh (quay mặt theo hướng của biên đạo)
  dungYen(id, t, acts) {
    let w = 1;
    for (const a of acts || []) {
      if (a.kind === 'hold') { if (a.faceKing) w = Math.min(w, 1 - smooth(seg(t, a.t0, a.t0 + 0.6))); continue; }
      if (t < a.t0 - 0.3 || t > a.t1 + 0.6) continue;
      w = Math.min(w, Math.max(1 - smooth(seg(t, a.t0 - 0.1, a.t0 + 0.2)), smooth(seg(t, a.t1 - 0.05, a.t1 + 0.45))));
    }
    return w;
  }

  // bộ quân thép: vũ khí rút ra khi bắt đầu xông tới, cất đi trước khi bước vào ô (0..1)
  rut(t, acts) {
    let k = 0;
    for (const a of acts || []) if (a.kind === 'attack' || (this.giap && a.kind === 'victim' && t < a.tImpact)) { const D = a.t1 - a.t0; k = Math.max(k, smooth(seg(t, a.t0 + 0.08 * D, a.t0 + 0.2 * D)) * (1 - smooth(seg(t, a.t0 + 0.74 * D, a.t0 + 0.86 * D)))); }
    return k;
  }

  // Vua bị chiếu hết đổ về phía còn trống nhất quanh nó (Vua dài gần hai ô), để không đè lên quân khác.
  huongDo(P, choreo) {
    const co = new Set(this.ep.pieces.filter(p => choreo.lifetimes[p.id].gone > P.t1 && choreo.lifetimes[p.id].born <= P.t1).map(p => choreo.squareAt(p.id, P.t1 + 0.01)));
    const c = P.kingSq.charCodeAt(0), h = +P.kingSq[1]; let tot = null, it = 9;
    const o = (dx, dz, n) => { const x = c + dx * n, y = h - dz * n; return x < 97 || x > 104 || y < 1 || y > 8 ? 0.6 : co.has(String.fromCharCode(x) + y) ? 2 / n : 0; };
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [1, 1], [-1, 1], [0, -1], [1, -1], [-1, -1]]) {
      const d = o(dx, dz, 1) + o(dx, dz, 2); if (d < it - 1e-9) { it = d; tot = new THREE.Vector3(this.thep && dz && dx && o(dx, 0, 1) > 1 ? dx * 0.42 : dx, 0, dz).normalize(); }   // quân thép to đế: chếch bớt để không quẹt quân đứng cạnh
    }
    return tot;
  }

  // Quân bị ăn ngã ngửa, Vua bị chiếu hết đổ xuống: nghiêng cả quân lẫn đế quanh mép đế chạm bàn để đế không chìm xuống mặt bàn.
  // Đi, đánh, thời điểm và độ mờ là của biên đạo.
  nga(ch, xoay, t, choreo) {
    let nga = 0, huong = null, lech = 0;
    for (const a of choreo.actions[ch.id] || []) {
      if (a.kind === 'victim') {
        const [, , vong, lau] = this.thep ? KIEU_NGA[ch.type] : [0, 0, 0, 0.42], u = seg(t, a.tImpact, a.tImpact + lau), s = Math.max(0, t - a.tImpact - lau);
        if (a.the) { lech = a.the.gocNga; xoay += (lech < 0 ? -1 : 1) * vong * (1 - (1 - u) * (1 - u)); }
        if (this.giap) { const n0 = { p: 0.52, b: 0.4, k: 0.4, r: 0.72 }[a.att] ?? 0.45; nga -= n0 * (1 - (1 - seg(t, a.tImpact, a.tImpact + 0.08)) ** 2) + (1.42 - n0) * (seg(t, a.tImpact + 0.26, a.tImpact + 0.62) ** 2 - 0.08 * Math.abs(Math.sin(Math.max(0, t - a.tImpact - 0.62) * 12)) * Math.exp(-5 * Math.max(0, t - a.tImpact - 0.62)) * (t > a.tImpact + 0.62)); continue; }   // bản 2: đế chỉ bật nghiêng, thân gập; sau đó mới đổ
        nga -= 1.42 * ((this.thep ? 0.55 * u + 0.45 * u * u : u * u) - 0.1 * Math.abs(Math.sin(s * 12)) * Math.exp(-5 * s));
      } else if (a.kind === 'hold' && a.clip === 'yield') {
        const P = this.plies.find(q => q.mate && q.kingId === ch.id);
        P.do ||= this.huongDo(P, choreo); huong = P.do; nga = 1.45 * smooth(seg(t, a.t0 + 0.5, a.t0 + 1.3));
      }
    }
    const h = huong ? huong.clone().applyAxisAngle(TREN, -ch.object.rotation.y) : new THREE.Vector3(0, 0, Math.sign(nga) || 1).applyAxisAngle(TREN, lech);
    const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(h.z, 0, -h.x), Math.abs(nga)), mep = h.clone().multiplyScalar(0.4);
    ch.holder.position.copy(mep).sub(mep.clone().applyQuaternion(q));
    ch.holder.quaternion.copy(q).multiply(new THREE.Quaternion().setFromAxisAngle(TREN, xoay));
    // Short, bàn nhìn từ trên: Mã ngả ra sau cho thấy trọn đầu ngựa nghiêng như hình trên bàn 2D; quân cao hạ thấp để không che quân đứng sau.
    // Cảnh cận (this.can) thì mọi quân đứng thẳng, đúng cỡ (QL04 trượt mục điện thoại: Mã chỉ là khối kim loại nằm ngang, mũ Tượng che Tốt).
    if (this.ro) {
      const w = this.can ? 0 : 1 - Math.min(1, Math.abs(nga) * 3);
      const co = ch.coBan * (ch.type === 'n' ? 1 - 0.1 * w : 1); ch.holder.scale.set(co, co * (1 - w * (THAP[ch.type] ?? 0)), co);
      if (ch.type === 'n' && w > 0) {
        const A = new THREE.Quaternion().setFromAxisAngle(TREN, -ch.object.rotation.y), n = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(-1, 0, 0), NGA_MA * w);
        ch.holder.quaternion.premultiply(A.clone().multiply(n).multiply(A.clone().invert())); ch.holder.position.add(new THREE.Vector3(0, 0.26 * w, 0.27 * w).applyQuaternion(A));
      }
    }
  }

  roiDen(t, choreo) {
    let k = 0;
    for (const P of this.plies) {
      if (!P.capture || t < P.t0 || t > P.t1) continue;
      const a = choreo.actions[P.moves[0].id].find(q => q.kind === 'attack' && q.t0 === P.t0), D = a.t1 - a.t0, V = sqToVec(P.capture.square).lerp(a.the.P, 0.4);
      k = smooth(seg(t, a.t0 + 0.12 * D, a.t0 + 0.34 * D)) * (1 - smooth(seg(t, a.t0 + 0.74 * D, a.t0 + 0.97 * D)));
      this.roi.position.set(V.x - 1.5, 11, V.z + 5); this.roi.target.position.copy(V); this.roi.target.updateMatrixWorld();
    }
    for (const [d, i] of this.dens) d.intensity = i * (1 - (this.giap ? 0.62 : 0.3) * k);
    this.canhNen.environmentIntensity = this.nenEnv * (1 - (this.giap ? 0.42 : 0.1) * k); this.roi.intensity = (this.giap ? 4.2 : 1.7) * k;   // bản 2: bàn cờ tối hẳn xuống, cặp đang đánh nằm trong vòng đèn
  }

  // Tia thép toé hình sao ở đúng điểm chạm, luôn quay mặt về máy; đòn của Xe to nhất.
  toeLua(camera, t, choreo) {
    this.sao.visible = false;
    for (const P of this.plies) {
      if (!P.capture || t < P.t0 || t > P.t1) continue;
      const a = choreo.actions[P.moves[0].id].find(q => q.kind === 'attack' && q.t0 === P.t0), s = t - a.tImpact;
      if (s < 0 || s > (this.giap ? 0.24 : 0.09)) return;
      const V = sqToVec(P.capture.square);
      this.sao.visible = true; this.sao.position.copy(V).addScaledVector(a.the.nga, 0.3).setY(0.5 * this.chars[P.capture.id].height + 0.12);
      this.sao.quaternion.copy(camera.quaternion); this.sao.scale.setScalar(({ p: 0.9, r: 1.6, q: 1.4 }[this.chars[P.moves[0].id].type] ?? 1.2) * (0.45 + 0.55 * smooth(seg(s, 0, 0.05)))); this.sao.material.opacity = 1 - smooth(seg(s, 0.04, 0.09)); if (this.giap) { this.sao.position.copy(V).addScaledVector(a.the.dir, -0.3).setY(0.58 * this.chars[P.capture.id].height); this.sao.scale.multiplyScalar(1.15 - 1.2 * seg(s, 0.05, 0.24)); this.sao.material.opacity = 1 - smooth(seg(s, 0.1, 0.24)); }   // chớp tắt nhanh: QA WCL051 r2, chớp che mất chỗ vũ khí chạm
      return;
    }
  }

  vang(camera, t, choreo) {
    this.manh.visible = this.bui.visible = false;
    for (const P of this.plies) {
      if (!P.capture || t < P.t0 || t > P.t1) continue;
      const a = choreo.actions[P.moves[0].id].find(q => q.kind === 'attack' && q.t0 === P.t0), D = a.t1 - a.t0, s = t - a.tImpact, V = sqToVec(P.capture.square);
      if (s < 0) return;
      const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), O = new THREE.Vector3(), C = new THREE.Vector3(), manh = this.chars[P.moves[0].id].type === 'r' ? 1.3 : 1;
      if (s < 0.75) {
        this.manh.visible = true;
        const F = new THREE.Vector3(0, 0, 1), goc = Math.atan2(a.the.nga.x, a.the.nga.z), cho = (i, s) => {
          const g = goc + (ngau(i, 1) - 0.5) * 3.4, xa = (1.0 + 1.0 * ngau(i, 2)) * manh * (1 - Math.exp(-6.5 * s)), y = 0.25 + (1.0 + 1.4 * ngau(i, 3)) * s - 5 * s * s;
          return new THREE.Vector3(trong(V.x + a.the.nga.x * 0.28 + Math.sin(g) * xa), Math.max(0.05, y), trong(V.z + a.the.nga.z * 0.28 + Math.cos(g) * xa));
        };
        for (let i = 0; i < SO_MANH; i++) {
          O.copy(cho(i, s)); const h = cho(i, s + 0.02).sub(O); if (h.lengthSq() > 1e-8) Q.setFromUnitVectors(F, h.normalize());
          const co = (0.9 + 0.9 * ngau(i, 5)) * (1 - smooth(seg(s, 0.25, 0.6))); C.set(co, co, co * (0.5 + 1.1 * Math.exp(-4 * s))); this.manh.setMatrixAt(i, M.compose(O, Q, C));
        }
        this.manh.instanceMatrix.needsUpdate = true;
      }
      const tan = t - (a.t0 + 0.68 * D), s2 = tan > 0 ? tan : s, song = tan > 0 ? 0.3 * D : 0.62, k = seg(s2, 0, song);
      if (k < 1) {   // bụi: vòng thứ nhất ở chỗ trúng đòn, vòng thứ hai ở chỗ quân nằm xuống rồi tan
        this.bui.visible = true; this.bui.material.opacity = (tan > 0 ? 0.5 : 0.62) * (1 - k * k);
        const T = V.clone().addScaledVector(a.the.dir, tan > 0 ? 0.5 : 0.05); if (tan > 0) T.copy(V).addScaledVector(a.the.nga, a.the.xa + 0.35);
        for (let i = 0; i < SO_BUI; i++) {
          const g = i / SO_BUI * 2 * Math.PI + ngau(i, 6) * 0.5, b = (0.16 + 0.62 * Math.sqrt(k)) * (0.75 + 0.5 * ngau(i, 7)) * manh;
          O.set(T.x + Math.sin(g) * b, 0.12 + 0.34 * k * ngau(i, 8), T.z + Math.cos(g) * b); C.setScalar(0.3 + 0.42 * k);
          this.bui.setMatrixAt(i, M.compose(O, camera.quaternion, C));
        }
        this.bui.instanceMatrix.needsUpdate = true;
      }
      return;
    }
  }

  // vũ khí của nạn nhân tuột khỏi tay lúc trúng đòn: bay xoay vòng, rơi xuống bàn rồi nằm lại; vòng sóng dưới chân cho thấy lực đánh
  tuotVuKhi(t, choreo) {
    this.vong.visible = false; for (const o of this.roiVK.children) o.visible = false;
    for (const P of this.plies) {
      if (!P.capture || t < P.t0 || t > P.t1) continue;
      const a = choreo.actions[P.moves[0].id].find(q => q.kind === 'attack' && q.t0 === P.t0), D = a.t1 - a.t0, s = t - a.tImpact, v = this.chars[P.capture.id], V = sqToVec(P.capture.square);
      const loai = this.chars[P.moves[0].id].type;
      if (s < 0) return;
      const k = seg(s, 0, loai === 'r' || loai === 'k' ? 0.55 : 0.42); this.vong.visible = k < 1; this.vong.material.color.set({ p: 0xffa860, n: 0xffe0b0, b: 0x7cc8ff, r: 0xff6a2a, q: 0xd08cff, k: 0xffe07a }[loai]);
      this.vong.position.copy(V).setY(0.045); this.vong.scale.setScalar(0.35 + (loai === 'r' || loai === 'k' ? 1.2 : 0.85) * (1 - (1 - k) * (1 - k))); this.vong.material.opacity = 0.75 * (1 - k);
      const het = 1 - smooth(seg(t, a.t0 + 0.7 * D, a.t0 + 0.84 * D)); if (!v.vuKhi || v.type === 'r' || het <= 0) return;
      if (!P.vk) { P.vk = v.vuKhi.clone(); P.vk.traverse((o) => { if (o.isMesh) o.castShadow = true; }); this.roiVK.add(P.vk); }
      const h = a.the.dir.clone().applyAxisAngle(TREN, hashStr(P.capture.id) % 2 ? 0.75 : -0.75), G = 8, y0 = 0.62 * v.height, vy = 2.3, roi = (vy + Math.sqrt(vy * vy + 2 * G * (y0 - 0.07))) / G, q = Math.min(s, roi), con = roi - q;
      P.vk.visible = true; P.vk.position.set(trong(V.x + h.x * (0.5 + 1.6 * q)), Math.max(0.07, y0 + vy * q - 0.5 * G * q * q), trong(V.z + h.z * (0.5 + 1.6 * q)));
      P.vk.rotation.set(Math.PI / 2 + con * 6.5, Math.atan2(h.x, h.z) + con * 4, 0, 'YXZ'); P.vk.scale.setScalar(Math.max(0.001, 1.15 * CO_VU_KHI[v.type] * 0.75 * het));
      return;
    }
  }

  vangGiap(t, choreo) {
    this.giap.visible = false;
    for (const P of this.plies) {
      if (!P.capture || t < P.t0 || t > P.t1) continue;
      const a = choreo.actions[P.moves[0].id].find(q => q.kind === 'attack' && q.t0 === P.t0), D = a.t1 - a.t0, s = t - a.tImpact, het = 1 - smooth(seg(t, a.t0 + 0.7 * D, a.t0 + 0.84 * D));
      if (s < 0 || het <= 0) return;
      const V = sqToVec(P.capture.square), v = this.chars[P.capture.id], goc = Math.atan2(a.the.nga.x, a.the.nga.z), G = 8, y0 = 0.5 * v.height;
      const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), O = new THREE.Vector3(), C = new THREE.Vector3(), E = new THREE.Euler();
      this.giap.visible = true;
      for (let i = 0; i < SO_GIAP; i++) {
        const g = goc + (i / (SO_GIAP - 1) - 0.5) * 3.6 + 0.4 * (ngau(i, 11) - 0.5), v0 = 1.5 + 1.4 * ngau(i, 12), vy = 1.3 + 1.7 * ngau(i, 13), roi = (vy + Math.sqrt(vy * vy + 2 * G * (y0 - 0.05))) / G;
        const xa = s < roi ? v0 * s : v0 * roi + 0.22 * v0 * (1 - Math.exp(-6 * (s - roi))), nay = Math.max(0, s - roi), y = s < roi ? y0 + vy * s - 0.5 * G * s * s : 0.05 + 0.16 * Math.abs(Math.sin(nay * 11)) * Math.exp(-6 * nay);
        O.set(trong(V.x + a.the.nga.x * 0.15 + Math.sin(g) * (0.34 + xa)), y, trong(V.z + a.the.nga.z * 0.15 + Math.cos(g) * (0.34 + xa)));
        const q = Math.min(s, roi + 0.15); E.set(1.5 * Math.PI / 3 + (roi + 0.15 - q) * (7 + 5 * ngau(i, 14)), 6 * ngau(i, 15) + (roi + 0.15 - q) * 6, (roi + 0.15 - q) * 5); Q.setFromEuler(E);
        C.setScalar((1.15 + 0.7 * ngau(i, 16)) * het); this.giap.setMatrixAt(i, M.compose(O, Q, C)); this.giap.setColorAt(i, v.materials[i % 3 === 2 ? 'trim' : 'primary'].color);
      }
      this.giap.instanceMatrix.needsUpdate = true; this.giap.instanceColor.needsUpdate = true;
      return;
    }
  }

  // Vệt lưỡi kiếm nằm ngang ở tầm tay, tâm là quân tấn công, mép ngoài là mũi kiếm; Hậu hai nhát ngược chiều. Xe húc thì không có.
  nhatNgang(t, choreo) {
    this.nhat.visible = this.nhat2.visible = this.dam.visible = false;
    for (const P of this.plies) {
      if (!P.capture || t < P.t0 || t > P.t1) continue;
      const a = choreo.actions[P.moves[0].id].find(q => q.kind === 'attack' && q.t0 === P.t0), s = t - a.tImpact, ch = this.chars[P.moves[0].id];
      if (s < -0.07 || s > 0.4 || ch.type === 'r') return;
      const co = { p: 1.0, n: 1.25, b: 1.2, q: 1.35, k: 1.4 }[ch.type], goc = Math.atan2(a.the.dir.x, a.the.dir.z);
      if (ch.type === 'p') { const k = seg(s, -0.05, 0.04); this.dam.visible = k > 0; this.dam.position.copy(ch.object.position).setY(0.5); this.dam.rotation.set(0, goc, 0); this.dam.scale.set(1, 1, 0.4 + 0.75 * k); this.dam.material.opacity = 0.85 * (1 - smooth(seg(s, 0.1, 0.3))); return; }
      const dung = ch.type === 'b' || ch.type === 'k';   // bổ từ trên xuống: lưỡi liềm dựng đứng
      const dat = (m, dau, s0, cao) => { const k = seg(s, s0, s0 + 0.09); m.visible = k > 0; if (!m.visible) return; m.position.copy(ch.object.position).setY(cao); m.rotation.set(0, goc, dung ? -Math.PI / 2 : 0, 'YXZ'); m.scale.set(co * dau, 1, co); m.material.opacity = 0.95 * (1 - smooth(seg(s, 0.12, 0.34))); m.geometry.setDrawRange(0, Math.ceil(m.userData.n / 12 * k) * 12); };
      dat(this.nhat, 1, -0.07, 0.5); if (ch.type === 'q') dat(this.nhat2, -1, 0.02, 0.62);
      return;
    }
  }

  frame(camera, t, choreo) {
    const el = this.elev * Math.PI / 180, dir = new THREE.Vector3(0, Math.sin(el), Math.cos(el));
    if (!this.daDat) { this.canh(camera, dir); this.daDat = true; }
    let P = null;
    for (const p of this.plies) if (t >= p.t0) P = p;
    if (P) {
      const den = P.capture ? choreo.actions[P.moves[0].id].find(a => a.kind === 'attack' && a.t0 === P.t0).tImpact : P.t1;
      this.vet.forEach((v, i) => {
        const q = P.doan[i];
        v.hop.visible = v.goc.visible = v.dich.visible = !!q; if (!q) return;
        const L = q[0].distanceTo(q[1]), giao = this.thep && P.capture && t < P.t1 - 0.12 * (P.t1 - P.t0), l = Math.max(0, L - (giao ? 0.62 : 0)) * smooth(seg(t, P.t0, den));   // đang giao đấu: vệt lam dừng trước nạn nhân, không đè lên
        v.hop.position.copy(q[0]).setY(0.03); v.hop.rotation.y = Math.atan2(q[1].x - q[0].x, q[1].z - q[0].z);
        const an = giao ? smooth(seg(t, den - 0.35, den - 0.12)) : 0;   // vào đòn thì vệt lam tắt, chỉ còn ô xuất phát: QA WCL060, vệt xuyên chân quân
        if (this.ten) {
          const huong = q[1].clone().sub(q[0]).setY(0).normalize(), da = this.chars[P.moves[i].id].object.position.clone().sub(q[0]).setY(0).dot(huong);   // mũi tên đi sau lưng quân, không đè lên quân đang chạy
          const dai = Math.max(0, Math.min(l - (giao ? 0.05 : 0.44), da - (t < den ? 0.62 : 0.44))) + 0.3, u = 0.92 * (1 - an);   // từ giữa ô đi tới sát chân quân ở ô đến
          v.hop.position.addScaledVector(huong, -0.3); v.hop.scale.z = 1; for (const m of v.hop.userData.than) { m.scale.z = Math.max(0.01, dai - 0.4); m.material.opacity = u; }
          v.hop.userData.dau.position.z = dai - 0.42; for (const m of v.hop.userData.dau.children) m.material.opacity = u;
          v.hop.visible = dai > 0.55 && an < 0.99;
        } else {
        v.hop.children.forEach((m, j) => { m.material.opacity = [0.55, 0.95][j] * (1 - an); });
        v.hop.scale.z = Math.max(l, 0.01); v.hop.visible = l > 0.01 && an < 0.99;
        }
        v.goc.position.set(q[0].x, 0.02, q[0].z); v.dich.position.set(q[1].x, 0.022, q[1].z); v.dich.visible = giao ? t > den - 0.45 : t >= den; v.dich.material.opacity = giao ? 0.85 * smooth(seg(t, den - 0.45, den - 0.2)) : 0.85;   // ô đang bị đánh chiếm sáng lên ngay từ lúc vung đòn: QA WCL060 không nhận ra ô nào bị ăn
      });
      const vua = P.check && P.kingSq ? sqToVec(P.kingSq) : null;
      this.chieu.visible = !!vua && t >= den;
      if (vua) { this.chieu.position.set(vua.x, 0.024, vua.z); this.chieu.material.opacity = 0.8 + 0.15 * Math.sin((t - den) * Math.PI * 3); }
    } else { this.vet.forEach(v => { v.hop.visible = v.goc.visible = v.dich.visible = false; }); this.chieu.visible = false; }
    if (this.thep) { this.roiDen(t, choreo); this.nhatNgang(t, choreo); this.toeLua(camera, t, choreo); this.vang(camera, t, choreo); if (this.giap) { this.vangGiap(t, choreo); this.tuotVuKhi(t, choreo); } }
    for (const [id, ch] of Object.entries(this.chars)) {
      if (ch.bong) ch.bong.visible = false;
      if (!ch.object.visible) continue;
      const op = ch.materials.primary.opacity;
      if (ch.net) ch.net.opacity = op;
      for (const m of [...Object.values(ch.materials), ch.net]) if (m) m.transparent = op < 1;
      for (const m of ch.meshes || []) if (m.material !== ch.net && !(ch.net && m.material[0] === ch.net)) m.castShadow = op > 0.5;   // quân tan đi thì bóng cũng đi
      let nong = 0, danh = 0, sangV = 0;
      if (this.giap) for (const a of choreo.actions[id] || []) if (a.the && t > a.t0 && t < a.t1) { const D = a.t1 - a.t0; danh = a.kind === 'attack' ? 1 : -1; sangV = smooth(seg(t, a.t0 + 0.1 * D, a.t0 + 0.3 * D)) * (1 - smooth(seg(t, a.t0 + 0.76 * D, a.t0 + 0.92 * D))); }
      for (const a of choreo.actions[id] || []) if (this.thep && a.kind === 'victim' && t >= a.tImpact && t < a.tImpact + 0.45) {   // trúng đòn: giáp loé nóng đỏ rồi nguội
        nong = (this.giap ? 0.12 : 1.25) * (1 - smooth(seg(t, a.tImpact + 0.08, a.tImpact + 0.45)));
      }
      if (this.thep) {
        for (const s of ['primary', 'mane']) ch.materials[s].userData.nong.value.set(0, ({ p: 0.42, n: 0.62 }[ch.type] ?? 0.56), 0.16, nong);
        ch.bong.visible = op > 0.05; ch.bong.material.opacity = 0.72 * op * this.dungYen(id, t, choreo.actions[id]) * (1 - Math.min(1, ch.object.position.y * 1.2)); ch.bong.position.set(ch.object.position.x + 0.05, 0.026, ch.object.position.z + 0.04); ch.bong.scale.setScalar(ch.object.scale.x);
      }
      if (this.giap) { const w = this.dungYen(id, t, choreo.actions[id]); ch.bones.head?.rotateX(-0.3 * w); if (ch.type !== 'n') ch.bones.chest?.rotateX(-0.12 * w); }   // ngửa mặt về máy đặt cao: thấy mặt nạ và ngực giáp
      if (ch.vuKhi) rutVuKhi(ch, this.rut(t, choreo.actions[id]), CO_VU_KHI[ch.type] * (this.giap && ch.type !== 'r' ? (danh > 0 ? 1.12 : 0.8) : 1));
      if (this.giap) for (const s of ['primary', 'mane', 'cape']) {   // viền sáng lúc giao đấu: vàng là quân đánh, đỏ cam là quân trúng đòn; nhìn từ trên biết ngay ai đánh ai
        const v = ch.materials[s].userData.vien?.value; if (!v) continue;
        const goc = (ch.vienGoc ||= {}); goc[s] ||= v.clone(); v.copy(goc[s]); if (sangV) v.lerp(danh > 0 ? VIEN_DANH : VIEN_TRUNG, 0.85 * sangV);
      }
      this.nga(ch, ch.xoay * this.dungYen(id, t, choreo.actions[id]), t, choreo);
    }
  }
}
