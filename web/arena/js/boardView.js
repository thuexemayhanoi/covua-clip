// Góc "bàn cờ" cho ô 3D bên trái: máy đặt cao, đứng yên, thấy trọn bàn 8x8 trong mọi nước (docs: CAMERA_BIBLE.md).
// Quân là tượng cổ điển to, ít chi tiết (statues.js); vị trí, nhịp va chạm và hiệu ứng vẫn của biên đạo (choreo.js).
// Hàm thuần của t: không đọc đồng hồ, không Math.random.
import * as THREE from 'three';
import { sqToVec, smooth, seg, clamp } from './util.js';
import { buildStatue } from './statues.js';

const VANG = 0xffd83a, DO = 0xff2a1a;
// Trắng ngà điểm vàng, Đen than điểm bạc. Mặt bàn (board.js) có độ sáng nằm giữa hai màu ấy nên phe nào, đứng ô nào cũng nổi;
// nét viền ngược màu tách quân đứng sát nhau. `sang` bù cho quân trắng khỏi xám trong bối cảnh tối.
const TUONG = {
  w: { than: 0xfffaf0, diem: 0xe9a01c, net: 0x3a2814, sang: 0.2 },
  b: { than: 0x18191f, diem: 0xc3cad6, net: 0xd5dbe6, sang: 0 },
};
const phang = (color, opacity = 1) => new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthWrite: false, toneMapped: false, fog: false });

const TREN = new THREE.Vector3(0, 1, 0);

export class BoardView {
  constructor(ep, chars, scene, fx, opts = {}) {
    this.ep = ep; this.chars = chars;
    scene.fog = null;                                             // máy đứng xa: sương của bối cảnh làm bạc màu bàn cờ
    this.elev = opts.elev ?? 52; this.fov = opts.fov ?? 11; this.push = opts.push ?? 0.4; this.day = opts.day ?? 0.86;
    this.gian = opts.gian ?? 1 / Math.sin(this.elev * Math.PI / 180);
    for (const p of ep.pieces) {
      const ch = chars[p.id], cot = 'abcdefgh'.indexOf((p.square || ep.plies.find(q => q.promotion?.toId === p.id)?.promotion.square || 'a1')[0]);
      ch.holder.visible = false;                                  // chiến binh quá nhiều chi tiết cho ô 528 px
      ch.tuong = buildStatue(p.type, TUONG[p.color], scene.environment); ch.object.add(ch.tuong.object);
      // Mã đứng nghiêng, mặt quay về giữa bàn, tính theo cột xuất phát nên cả ván không đổi bên
      ch.xoay = p.type === 'n' ? (cot > 3 ? -1 : 1) * (p.color === 'w' ? -1 : 1) * Math.PI / 2 : 0;
    }
    this.plies = ep.plies.map((P, i) => ({
      ...P, het: ep.plies[i + 1] ? ep.plies[i + 1].t0 : Infinity,
      doan: P.moves.map(m => [sqToVec(m.from), sqToVec(m.to)]),
    }));
    const oVuong = (c, op, thu) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), phang(c, op)); m.renderOrder = thu; m.visible = false; scene.add(m); return m; };
    this.vet = [0, 1].map(() => {                                // nhập thành có hai quân cùng đi
      const hop = new THREE.Group(); hop.visible = false; scene.add(hop);
      const nen = new THREE.Mesh(new THREE.PlaneGeometry(0.26, 1).rotateX(-Math.PI / 2).translate(0, 0, 0.5), phang(0x3a2400, 0.55));
      const lop = new THREE.Mesh(new THREE.PlaneGeometry(0.15, 1).rotateX(-Math.PI / 2).translate(0, 0.004, 0.5), phang(VANG, 0.95));
      nen.renderOrder = 4; lop.renderOrder = 5; hop.add(nen, lop);
      return { hop, goc: oVuong(VANG, 0.62, 2), dich: oVuong(VANG, 0.9, 3) };
    });
    this.chieu = oVuong(DO, 0.85, 3);
  }

  // Lùi máy tới khi trọn bàn cùng quân ở hàng xa nằm trong khung; mép gần đặt ở độ cao `day` của khung.
  canh(camera, dir) {
    camera.fov = this.fov; camera.near = 1; camera.updateProjectionMatrix();
    // kéo dọc khung hình đúng phần bị góc nghiêng ép dẹt: ô cờ hiện vuông như bàn 2D, quân vẫn thấy dáng đứng
    camera.projectionMatrix.elements[5] *= this.gian; camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
    const goc = [[-4.42, 0, 4.42], [4.42, 0, 4.42], [-4.42, 1.6, -3.5], [4.42, 1.6, -3.5]].map(q => new THREE.Vector3(...q));
    let d = 70, cz = 0;
    for (let i = 0; i < 90; i++) {
      const tg = new THREE.Vector3(0, 0, cz);
      camera.position.copy(tg).addScaledVector(dir, d); camera.lookAt(tg); camera.updateMatrixWorld(true);
      let x = 0, lo = 9, hi = -9;
      for (const q of goc) { const n = q.clone().project(camera); x = Math.max(x, Math.abs(n.x)); lo = Math.min(lo, n.y); hi = Math.max(hi, n.y); }
      cz -= (lo + this.day) * 1.4;
      d *= 1 + (Math.max(x / 0.992, (hi + this.day) / (this.day + 0.96)) - 1) * 0.5;
    }
    return { d, tg: new THREE.Vector3(0, 0, cz) };
  }

  dat(camera, dir, k, dich) {
    let { d, tg } = this.pose;
    if (k > 0) {
      const m = dich.clone().setY(0.35); m.x = clamp(m.x, -2.3, 2.3); m.z = clamp(m.z, -2.8, 2.6);
      tg = tg.clone().lerp(m, 0.6 * k); d *= 1 - 0.34 * k;
    }
    camera.position.copy(tg).addScaledVector(dir, d); camera.lookAt(tg); camera.updateMatrixWorld(true);
    return tg;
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

  // Vua bị chiếu hết đổ về phía còn trống nhất quanh nó (Vua dài gần hai ô), để không đè lên quân khác.
  huongDo(P, choreo) {
    const co = new Set(this.ep.pieces.filter(p => choreo.lifetimes[p.id].gone > P.t1 && choreo.lifetimes[p.id].born <= P.t1).map(p => choreo.squareAt(p.id, P.t1 + 0.01)));
    const c = P.kingSq.charCodeAt(0), h = +P.kingSq[1]; let tot = null, it = 9;
    const o = (dx, dz, n) => { const x = c + dx * n, y = h - dz * n; return x < 97 || x > 104 || y < 1 || y > 8 ? 0.6 : co.has(String.fromCharCode(x) + y) ? 2 / n : 0; };
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [1, 1], [-1, 1], [0, -1], [1, -1], [-1, -1]]) {
      const d = o(dx, dz, 1) + o(dx, dz, 2); if (d < it - 1e-9) { it = d; tot = new THREE.Vector3(dx, 0, dz).normalize(); }
    }
    return tot;
  }

  // Quân tượng không có tay chân: lấy đà, bổ tới đúng lúc va chạm; quân bị ăn đổ ngửa ra sau; Vua bị chiếu hết đổ xuống.
  // Vị trí, hướng, thời điểm và độ mờ vẫn là của biên đạo; ở đây chỉ thêm nghiêng, nhích và nhấc quân.
  dangTuong(ch, xoay, t, choreo) {
    let nga = 0, toi = 0, cao = 0, huong = null;
    for (const a of choreo.actions[ch.id] || []) {
      if (a.kind === 'attack') {
        const ti = a.tImpact, da = smooth(seg(t, ti - 0.5, ti - 0.16)) * (1 - smooth(seg(t, ti - 0.16, ti))), bo = smooth(seg(t, ti - 0.16, ti)) * (1 - smooth(seg(t, ti + 0.1, ti + 0.5)));
        nga += -0.3 * da + 0.5 * bo; toi += -0.12 * da + Math.max(0.1, a.pair.reach - 0.66) * bo;
        cao += 0.16 * da + 0.1 * Math.sin(Math.PI * seg(t, a.t0, ti - 0.5));
      } else if (a.kind === 'victim') {
        const u = seg(t, a.tImpact, a.tImpact + 0.42), s = Math.max(0, t - a.tImpact - 0.42);
        nga -= 1.42 * (u * u - 0.1 * Math.abs(Math.sin(s * 12)) * Math.exp(-5 * s));
      } else if (a.kind === 'walk' || a.kind === 'castle_rook') cao += 0.1 * Math.sin(Math.PI * seg(t, a.t0, a.t1));
      else if (a.kind === 'hold' && a.clip === 'yield') {
        const P = this.plies.find(q => q.mate && q.kingId === ch.id);
        P.do ||= this.huongDo(P, choreo); huong = P.do; nga = 1.45 * smooth(seg(t, a.t0 + 0.5, a.t0 + 1.3));
      }
    }
    // nghiêng quanh mép đế chạm bàn, không quanh tâm, để đế không chìm xuống mặt bàn
    const h = huong ? huong.clone().applyAxisAngle(TREN, -ch.object.rotation.y) : new THREE.Vector3(0, 0, Math.sign(nga) || 1);
    const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(h.z, 0, -h.x), Math.abs(nga)), mep = h.clone().multiplyScalar(0.4);
    const g = ch.tuong.object;
    g.position.copy(mep).sub(mep.clone().applyQuaternion(q)); g.position.y += cao; g.position.z += toi;
    g.quaternion.copy(q).multiply(new THREE.Quaternion().setFromAxisAngle(TREN, xoay));
  }

  frame(camera, t, choreo) {
    const el = this.elev * Math.PI / 180, dir = new THREE.Vector3(0, Math.sin(el), Math.cos(el));
    this.pose ||= this.canh(camera, dir);
    let P = null;
    for (const p of this.plies) if (t >= p.t0) P = p;
    let k = 0, dich = null;
    if (P) {
      const den = P.capture ? choreo.actions[P.moves[0].id].find(a => a.kind === 'attack' && a.t0 === P.t0).tImpact : P.t1;
      dich = P.doan[0][1];
      this.vet.forEach((v, i) => {
        const q = P.doan[i];
        v.hop.visible = v.goc.visible = v.dich.visible = !!q; if (!q) return;
        const L = q[0].distanceTo(q[1]), l = L * smooth(seg(t, P.t0, den));
        v.hop.position.copy(q[0]).setY(0.03); v.hop.rotation.y = Math.atan2(q[1].x - q[0].x, q[1].z - q[0].z);
        v.hop.scale.z = Math.max(l, 0.01); v.hop.visible = l > 0.01;
        v.goc.position.set(q[0].x, 0.02, q[0].z); v.dich.position.set(q[1].x, 0.022, q[1].z); v.dich.visible = t >= den;
      });
      const vua = P.check && P.kingSq ? sqToVec(P.kingSq) : null;
      this.chieu.visible = !!vua && t >= den;
      if (vua) { this.chieu.position.set(vua.x, 0.024, vua.z); this.chieu.material.opacity = 0.8 + 0.15 * Math.sin((t - den) * Math.PI * 3); }
      if (P.capture) {                                           // ăn quân: tiến nhẹ vào chỗ giao chiến rồi lùi về, không cắt cảnh
        if (P.muc === undefined) {                               // tiến tới đâu ô đi, ô đến và Vua bị chiếu vẫn còn trong khung
          P.muc = 0; const can = [...P.doan[0], ...(vua ? [vua] : [])];
          for (let j = this.push; j > 0.05; j -= 0.05) {
            this.dat(camera, dir, j, dich);
            if (can.every(q => [0, 1].every(y => { const n = q.clone().setY(y).project(camera); return Math.abs(n.x) < 0.88 && Math.abs(n.y) < 0.9; }))) { P.muc = j; break; }
          }
        }
        const ve = Math.min(den + 2.4, P.het - 0.05), lui = ve - 0.8;
        if (lui >= den + 0.35) k = P.muc * smooth(seg(t, den - 0.45, den + 0.15)) * (1 - smooth(seg(t, lui, ve)));
      }
    } else { this.vet.forEach(v => { v.hop.visible = v.goc.visible = v.dich.visible = false; }); this.chieu.visible = false; }
    this.dat(camera, dir, k, dich);
    for (const [id, ch] of Object.entries(this.chars)) {
      if (!ch.object.visible) continue;
      const op = ch.materials.primary.opacity;
      for (const m of ch.tuong.materials) { m.opacity = op; m.transparent = op < 1; }
      this.dangTuong(ch, ch.xoay * this.dungYen(id, t, choreo.actions[id]), t, choreo);
    }
    return k;
  }
}
