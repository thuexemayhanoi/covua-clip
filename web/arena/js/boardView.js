// Góc "bàn cờ" cho ô 3D bên trái: máy đặt cao, đứng yên, thấy trọn bàn 8x8 trong mọi nước (docs: CAMERA_BIBLE.md).
// Quân là chiến binh trung cổ (medieval.js); đi, đánh, trúng đòn và nhịp va chạm vẫn của biên đạo (choreo.js).
// Hàm thuần của t: không đọc đồng hồ, không Math.random.
import * as THREE from 'three';
import { sqToVec, smooth, seg } from './util.js';
import { rutVuKhi } from './steel.js';
import { KIEU_NGA } from './choreo.js';

const LAM = 0x1f6fe0, DO = 0xff2a1a;                              // bàn vàng: vệt nước đi màu lam mới nổi
const phang = (color, opacity = 1) => new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthWrite: false, toneMapped: false, fog: false });

const TREN = new THREE.Vector3(0, 1, 0);

// Vệt chém của bộ quân thép: dải lưỡi liềm quét từ trên đầu xuống nạn nhân, sáng nhất ở mũi, tắt dần về đuôi.
function vetChem() {
  const n = 28, pos = [], mau = [], idx = [];
  for (let i = 0; i <= n; i++) {
    const v = i / n, g = (118 - 128 * v) * Math.PI / 180, day = 0.2 * Math.sin(Math.PI * Math.min(1, 0.08 + v * 0.86));
    for (const r of [0.86, 0.86 - day]) { pos.push(0, 0.62 + r * Math.sin(g), 0.05 + r * Math.cos(g)); const s = v * v * (r === 0.86 ? 1 : 0.45); mau.push(s, s * 0.93, s * 0.74); }
    if (i < n) idx.push(2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 1, 2 * i + 3, 2 * i + 2);
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(mau, 3)); g.setIndex(idx);
  const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, toneMapped: false, fog: false }));
  m.visible = false; m.frustumCulled = false; m.renderOrder = 8; m.rotation.order = 'YXZ'; m.userData.n = idx.length; return m;
}

// mỗi loại quân một đường chém: [độ nghiêng, độ lớn]
const CHEM = { p: [-1.15, 1.0], n: [-0.1, 1.6], b: [-0.75, 1.35], q: [-0.75, 1.5], k: [-0.35, 1.65] };

function tiaSao() {
  const n = 11, pos = [], mau = [];
  for (let i = 0; i < n; i++) {
    const a = i / n * 2 * Math.PI + 0.2, L = [0.62, 0.36, 0.5][i % 3], w = 0.1;
    pos.push(Math.cos(a) * L, Math.sin(a) * L, 0, Math.cos(a - w * 2.2) * 0.07, Math.sin(a - w * 2.2) * 0.07, 0, Math.cos(a + w * 2.2) * 0.07, Math.sin(a + w * 2.2) * 0.07, 0);
    mau.push(1, 0.6, 0.2, 1, 0.95, 0.8, 1, 0.95, 0.8);
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(mau, 3));
  const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthTest: false, depthWrite: false, side: THREE.DoubleSide, toneMapped: false, fog: false }));
  m.visible = false; m.frustumCulled = false; m.renderOrder = 9; return m;
}

// Lúc trúng đòn: mảnh giáp văng ra và bụi cuộn dưới chân; lúc quân bị ăn tan đi thêm một lớp bụi nữa cho dứt khoát.
const SO_MANH = 18, SO_BUI = 22, ngau = (i, k) => { const s = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return s - Math.floor(s); };
function manhGiap() {
  const m = new THREE.InstancedMesh(new THREE.TetrahedronGeometry(0.085).scale(1, 0.45, 1.3), new THREE.MeshStandardMaterial({ color: 0xffffff, metalness: 0.75, roughness: 0.3, emissive: 0x6a4a20, emissiveIntensity: 0.6 }), SO_MANH);
  m.visible = false; m.frustumCulled = false; m.castShadow = false; return m;
}
function damBui() {
  const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'), gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, 'rgba(255,255,255,0.9)'); gr.addColorStop(0.5, 'rgba(255,255,255,0.42)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
  const m = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), color: 0xd9c49c, transparent: true, depthWrite: false, toneMapped: false, fog: false }), SO_BUI);
  m.visible = false; m.frustumCulled = false; m.renderOrder = 7; return m;
}

export class BoardView {
  constructor(ep, chars, scene, fx, opts = {}) {
    this.ep = ep; this.chars = chars; this.thep = opts.set === 'steel';
    scene.fog = null;                                             // máy đứng xa: sương của bối cảnh làm bạc màu bàn cờ
    this.elev = opts.elev ?? 52; this.fov = opts.fov ?? 11; this.day = opts.day ?? 0.86; this.mep = opts.vien ? 4 + opts.vien : 4.42;
    this.gian = opts.gian ?? 1 / Math.sin(this.elev * Math.PI / 180);
    for (const p of ep.pieces) {
      const ch = chars[p.id], cot = 'abcdefgh'.indexOf((p.square || ep.plies.find(q => q.promotion?.toId === p.id)?.promotion.square || 'a1')[0]);
      // Đứng yên thì cả hai phe quay mặt về người xem, Mã đứng nghiêng quay vào giữa bàn, để nhìn nhỏ vẫn nhận ra quân;
      // tính theo cột xuất phát nên cả ván không đổi bên.
      ch.xoay = (p.color === 'w' ? Math.PI : 0) + (p.type === 'n' ? (cot > 3 ? -1 : 1) * 1.35 : 0.28);
    }
    this.plies = ep.plies.map((P) => ({
      ...P,
      doan: P.moves.map(m => [sqToVec(m.from), sqToVec(m.to)]),
    }));
    const oVuong = (c, op, thu) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), phang(c, op)); m.renderOrder = thu; m.visible = false; scene.add(m); return m; };
    this.vet = [0, 1].map(() => {                                // nhập thành có hai quân cùng đi
      const hop = new THREE.Group(); hop.visible = false; scene.add(hop);
      const nen = new THREE.Mesh(new THREE.PlaneGeometry(0.26, 1).rotateX(-Math.PI / 2).translate(0, 0, 0.5), phang(0x0c2348, 0.55));
      const lop = new THREE.Mesh(new THREE.PlaneGeometry(0.15, 1).rotateX(-Math.PI / 2).translate(0, 0.004, 0.5), phang(LAM, 0.95));
      nen.renderOrder = 4; lop.renderOrder = 5; hop.add(nen, lop);
      return { hop, goc: oVuong(LAM, 0.62, 2), dich: oVuong(LAM, 0.85, 3) };
    });
    this.chieu = oVuong(DO, 0.85, 3);
    if (this.thep) { this.chem = vetChem(); this.chem2 = vetChem(); this.sao = tiaSao(); this.manh = manhGiap(); this.bui = damBui(); scene.add(this.chem, this.chem2, this.sao, this.manh, this.bui);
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
    for (const a of acts || []) if (a.kind === 'attack') { const D = a.t1 - a.t0; k = Math.max(k, smooth(seg(t, a.t0 + 0.08 * D, a.t0 + 0.2 * D)) * (1 - smooth(seg(t, a.t0 + 0.74 * D, a.t0 + 0.86 * D)))); }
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
  }

  roiDen(t, choreo) {
    let k = 0;
    for (const P of this.plies) {
      if (!P.capture || t < P.t0 || t > P.t1) continue;
      const a = choreo.actions[P.moves[0].id].find(q => q.kind === 'attack' && q.t0 === P.t0), D = a.t1 - a.t0, V = sqToVec(P.capture.square).lerp(a.the.P, 0.4);
      k = smooth(seg(t, a.t0 + 0.12 * D, a.t0 + 0.34 * D)) * (1 - smooth(seg(t, a.t0 + 0.74 * D, a.t0 + 0.97 * D)));
      this.roi.position.set(V.x - 1.5, 11, V.z + 5); this.roi.target.position.copy(V); this.roi.target.updateMatrixWorld();
    }
    for (const [d, i] of this.dens) d.intensity = i * (1 - 0.3 * k);
    this.canhNen.environmentIntensity = this.nenEnv * (1 - 0.1 * k); this.roi.intensity = 1.7 * k;
  }

  // Tia thép toé hình sao ở đúng điểm chạm, luôn quay mặt về máy; đòn của Xe to nhất.
  toeLua(camera, t, choreo) {
    this.sao.visible = false;
    for (const P of this.plies) {
      if (!P.capture || t < P.t0 || t > P.t1) continue;
      const a = choreo.actions[P.moves[0].id].find(q => q.kind === 'attack' && q.t0 === P.t0), s = t - a.tImpact;
      if (s < 0 || s > 0.14) return;
      const V = sqToVec(P.capture.square);
      this.sao.visible = true; this.sao.position.copy(V).addScaledVector(a.the.nga, 0.3).setY(0.5 * this.chars[P.capture.id].height + 0.12);
      this.sao.quaternion.copy(camera.quaternion); this.sao.scale.setScalar(({ p: 0.9, r: 1.6, q: 1.4 }[this.chars[P.moves[0].id].type] ?? 1.2) * (0.45 + 0.55 * smooth(seg(s, 0, 0.05)))); this.sao.material.opacity = 1 - smooth(seg(s, 0.04, 0.14));   // chớp tắt nhanh: QA WCL051 r2, chớp che mất chỗ vũ khí chạm
      return;
    }
  }

  vang(camera, t, choreo) {
    this.manh.visible = this.bui.visible = false;
    for (const P of this.plies) {
      if (!P.capture || t < P.t0 || t > P.t1) continue;
      const a = choreo.actions[P.moves[0].id].find(q => q.kind === 'attack' && q.t0 === P.t0), D = a.t1 - a.t0, s = t - a.tImpact, V = sqToVec(P.capture.square);
      if (s < 0) return;
      const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), O = new THREE.Vector3(), C = new THREE.Vector3(), goc = Math.atan2(a.the.dir.x, a.the.dir.z), manh = this.chars[P.moves[0].id].type === 'r' ? 1.3 : 1;
      if (s < 0.75) {
        this.manh.visible = true; this.manh.material.color.set(this.chars[P.capture.id].color === 'w' ? 0xe9e2d2 : 0x8a6a3a);
        for (let i = 0; i < SO_MANH; i++) {
          const g = goc + (ngau(i, 1) - 0.5) * 2.6, v = (0.9 + 1.5 * ngau(i, 2)) * manh, y = 0.6 + (1.3 + 1.7 * ngau(i, 3)) * s - 5.2 * s * s;
          O.set(V.x + Math.sin(g) * v * s, Math.max(0.05, y), V.z + Math.cos(g) * v * s); Q.setFromEuler(new THREE.Euler(9 * s + i, 7 * s * ngau(i, 4), 11 * s));
          C.setScalar((0.8 + 0.7 * ngau(i, 5)) * (1 - smooth(seg(s, 0.45, 0.75)))); this.manh.setMatrixAt(i, M.compose(O, Q, C));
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

  // Xe húc bằng đầu húc nên không có vệt chém
  quetChem(t, choreo) {
    this.chem.visible = this.chem2.visible = false;
    for (const P of this.plies) {
      if (!P.capture || t < P.t0 || t > P.t1 || this.chars[P.moves[0].id].type === 'r') continue;
      const a = choreo.actions[P.moves[0].id].find(q => q.kind === 'attack' && q.t0 === P.t0), k = seg(t, a.tImpact - 0.1, a.tImpact + 0.03), mo = 1 - smooth(seg(t, a.tImpact + 0.05, a.tImpact + 0.24));
      if (k <= 0 || mo <= 0) return;
      const loai = this.chars[P.moves[0].id].type;
      this.chem.visible = true; this.chem.material.opacity = mo;
      this.chem.position.set(a.the.P.x, 0, a.the.P.z).addScaledVector(a.the.dir, 0.12); this.chem.rotation.set(0, Math.atan2(a.the.dir.x, a.the.dir.z), CHEM[loai][0]); this.chem.scale.setScalar(CHEM[loai][1]);
      this.chem.geometry.setDrawRange(0, Math.ceil(this.chem.userData.n / 6 * k) * 6);
      if (loai === 'q') {   // Hậu chém hai nhát bắt chéo
        const k2 = seg(t, a.tImpact, a.tImpact + 0.12); this.chem2.visible = k2 > 0; this.chem2.material.opacity = mo; this.chem2.position.copy(this.chem.position);
        this.chem2.rotation.set(0, this.chem.rotation.y, 0.75); this.chem2.scale.copy(this.chem.scale); this.chem2.geometry.setDrawRange(0, Math.ceil(this.chem2.userData.n / 6 * k2) * 6);
      }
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
        v.hop.children.forEach((m, j) => { m.material.opacity = [0.55, 0.95][j] * (1 - an); });
        v.hop.scale.z = Math.max(l, 0.01); v.hop.visible = l > 0.01 && an < 0.99;
        v.goc.position.set(q[0].x, 0.02, q[0].z); v.dich.position.set(q[1].x, 0.022, q[1].z); v.dich.visible = giao ? t > den - 0.45 : t >= den; v.dich.material.opacity = giao ? 0.85 * smooth(seg(t, den - 0.45, den - 0.2)) : 0.85;   // ô đang bị đánh chiếm sáng lên ngay từ lúc vung đòn: QA WCL060 không nhận ra ô nào bị ăn
      });
      const vua = P.check && P.kingSq ? sqToVec(P.kingSq) : null;
      this.chieu.visible = !!vua && t >= den;
      if (vua) { this.chieu.position.set(vua.x, 0.024, vua.z); this.chieu.material.opacity = 0.8 + 0.15 * Math.sin((t - den) * Math.PI * 3); }
    } else { this.vet.forEach(v => { v.hop.visible = v.goc.visible = v.dich.visible = false; }); this.chieu.visible = false; }
    if (this.chem) { this.roiDen(t, choreo); this.quetChem(t, choreo); this.toeLua(camera, t, choreo); this.vang(camera, t, choreo); }
    for (const [id, ch] of Object.entries(this.chars)) {
      if (!ch.object.visible) continue;
      const op = ch.materials.primary.opacity;
      if (ch.net) ch.net.opacity = op;
      for (const m of [...Object.values(ch.materials), ch.net]) if (m) m.transparent = op < 1;
      for (const m of ch.meshes || []) if (m.material !== ch.net && !(ch.net && m.material[0] === ch.net)) m.castShadow = op > 0.5;   // quân tan đi thì bóng cũng đi
      if (ch.vuKhi) rutVuKhi(ch, this.rut(t, choreo.actions[id]));
      this.nga(ch, ch.xoay * this.dungYen(id, t, choreo.actions[id]), t, choreo);
    }
  }
}
