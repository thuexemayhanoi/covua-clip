// Góc "bàn cờ" cho ô 3D bên trái: máy đặt cao, đứng yên, thấy trọn bàn 8x8 trong mọi nước (docs: CAMERA_BIBLE.md).
// Chiến binh, biên đạo và nhịp va chạm giữ nguyên; mô-đun này chỉ đặt máy quay, đế quân, biển hình quân và vệt nước đi.
// Hàm thuần của t: không đọc đồng hồ, không Math.random.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { sqToVec, smooth, seg, clamp } from './util.js';
import { pieceImage31 } from '../../broadcast/js/pieces31.js';

const VANG = 0xffd83a, DO = 0xff2a1a;
export const DE_CAO = 0.13;
// quay ngang so với hướng địch (độ) để lộ dáng: Trắng quay lưng về máy nên quay nhiều hơn, Mã luôn nghiêng hẳn
const XOAY = { w: { p: 74, n: 76, b: 74, r: 70, q: 74, k: 74 }, b: { p: 32, n: 66, b: 24, r: 24, q: 24, k: 20 } };
// to hơn bản quay cận: quân nhỏ trong ô 528 px vẫn nhận ra; đầu to để thấy mũ, vương miện
const TO = { p: 1.24, n: 1.16, b: 1.2, r: 1.2, q: 1.18, k: 1.16 };
const DAU = 1.32;
// sáng hơn và ít kim loại hơn: nhìn từ xa giáp kim loại chỉ phản chiếu khán phòng tối nên quân bị sạm
const SON = {
  w: { primary: 0xf0c04e, secondary: 0xc4ccda, cloth: 0xfff4d8, cape: 0xd22a24, hide: 0xf6f0e4, dark: 0x6b4a30 },
  b: { primary: 0x2a2e3a, secondary: 0x8d97ad, cloth: 0x5a2f8f, cape: 0x35205c, hide: 0x2c2a30, dark: 0x17161c },
};
const MAU = {
  w: { de: 0xf3ead6, vien: 0xe0a93a, bang: '#c9862b', khung: 0xfff1c9 },
  b: { de: 0x20222b, vien: 0xaab6cc, bang: '#d6dce8', khung: 0x20222b },
};
const HINH = {
  id: 'boardview', scale: 1.0,
  white: { top: '#ffffff', bottom: '#f1ead9', outline: '#1a1008', line: '#1a1008', outline_w: 8, line_w: 2.6 },
  black: { top: '#2b2b2f', bottom: '#050507', outline: '#ffffff', line: '#c8ccd6', outline_w: 6, line_w: 1.8, detail_k: 0.9 },
};
const phang = (color, opacity = 1) => new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthWrite: false, toneMapped: false, fog: false });

const KHOI = {};
function deQuan(color) {
  const g = (KHOI.de ||= {
    than: new THREE.LatheGeometry([[0, 0], [0.43, 0], [0.43, 0.05], [0.405, 0.066], [0.375, 0.07], [0.36, 0.118], [0.34, DE_CAO], [0, DE_CAO]].map(([r, y]) => new THREE.Vector2(r, y)), 40),
    vien: mergeGeometries([[0.417, 0.058, 0.022], [0.35, 0.126, 0.018]].map(([r, y, k]) => new THREE.TorusGeometry(r, k, 6, 40).rotateX(Math.PI / 2).translate(0, y, 0))),
  });
  const mat = (c, metalness) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.45, metalness });
  const than = new THREE.Mesh(g.than, mat(MAU[color].de, 0)), vien = new THREE.Mesh(g.vien, mat(MAU[color].vien, 0.3));
  than.castShadow = true; than.receiveShadow = vien.receiveShadow = true;
  return [than, vien];
}

const ANH = {};
function anhQuan(type, color) {
  if (ANH[color + type]) return ANH[color + type];
  const c = document.createElement('canvas'); c.width = c.height = 192; const g = c.getContext('2d');
  g.fillStyle = MAU[color].bang; g.fillRect(0, 0, 192, 192);
  g.drawImage(pieceImage31(type, color, 184, HINH), 4, 4);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return (ANH[color + type] = t);
}

// Biển trước đế vẽ đúng hình quân của bàn 2D ở giữa, luôn ngửa mặt về máy quay kể cả lúc quân đi.
function bienQuan(type, color, nghieng) {
  const nhom = new THREE.Group(), dat = new THREE.Group(); nhom.add(dat);
  dat.position.set(0, 0.17, 0.4); dat.rotation.x = -nghieng;
  const khung = new THREE.Mesh((KHOI.khung ||= new THREE.BoxGeometry(0.47, 0.47, 0.05)), new THREE.MeshStandardMaterial({ color: MAU[color].khung, roughness: 0.5 }));
  const hinh = new THREE.Mesh((KHOI.hinh ||= new THREE.PlaneGeometry(0.41, 0.41).translate(0, 0, 0.03)), new THREE.MeshBasicMaterial({ map: anhQuan(type, color), toneMapped: false, fog: false }));
  khung.castShadow = true; dat.add(khung, hinh);
  for (const m of [khung, hinh]) { m.material.depthTest = false; m.material.transparent = true; m.renderOrder = 8; }
  nhom.userData.mat = [khung, hinh];
  return nhom;
}

export class BoardView {
  constructor(ep, chars, scene, fx, opts = {}) {
    this.ep = ep; this.chars = chars;
    this.elev = opts.elev ?? 57; this.fov = opts.fov ?? 38; this.push = opts.push ?? 0.65; this.day = opts.day ?? 0.86;
    for (const p of ep.pieces) {
      const ch = chars[p.id], cot = 'abcdefgh'.indexOf((p.square || ep.plies.find(q => q.promotion?.toId === p.id)?.promotion.square || 'a1')[0]);
      ch.holder.position.y = DE_CAO; ch.holder.scale.multiplyScalar(TO[p.type]);
      if (ch.bones.head) ch.bones.head.scale.setScalar(DAU);
      const m = ch.materials;
      for (const [k, c] of Object.entries(SON[p.color])) m[k].color.set(c);
      for (const k of ['primary', 'secondary']) { m[k].metalness = 0.3; m[k].roughness = p.color === 'w' ? 0.45 : 0.68; }
      ch.deBan = deQuan(p.color); ch.object.add(...ch.deBan);
      ch.bien = bienQuan(p.type, p.color, (90 - this.elev + 12) * Math.PI / 180); ch.object.add(ch.bien); ch.deBan.push(...ch.bien.userData.mat);
      // quay về phía giữa bàn, tính theo cột xuất phát nên cả ván không đổi bên
      ch.xoay = (p.color === 'w' ? -1 : 1) * (cot > 3 ? -1 : 1) * XOAY[p.color][p.type] * Math.PI / 180;
    }
    this.plies = ep.plies.map((P, i) => ({
      ...P, het: ep.plies[i + 1] ? ep.plies[i + 1].t0 : Infinity,
      doan: P.moves.map(m => [sqToVec(m.from), sqToVec(m.to)]),
    }));
    const o = (r0, r1, c, y, thu) => { const m = new THREE.Mesh(new THREE.RingGeometry(r0, r1, 56), phang(c)); m.rotation.x = -Math.PI / 2; m.position.y = y; m.renderOrder = thu; m.visible = false; scene.add(m); return m; };
    this.vet = [0, 1].map(() => {                                // nhập thành có hai quân cùng đi
      const hop = new THREE.Group(); hop.visible = false; scene.add(hop);
      const nen = new THREE.Mesh(new THREE.PlaneGeometry(0.26, 1).rotateX(-Math.PI / 2).translate(0, 0, 0.5), phang(0x3a2400, 0.55));
      const lop = new THREE.Mesh(new THREE.PlaneGeometry(0.15, 1).rotateX(-Math.PI / 2).translate(0, 0.004, 0.5), phang(VANG, 0.95));
      nen.renderOrder = 4; lop.renderOrder = 5; hop.add(nen, lop);
      return { hop, goc: o(0, 0.17, VANG, 0.036, 6), dich: o(0.45, 0.56, VANG, 0.04, 6) };
    });
    this.chieu = o(0.47, 0.62, DO, 0.045, 7);
  }

  // Lùi máy tới khi trọn bàn cùng quân ở hàng xa nằm trong khung; mép gần đặt ở độ cao `day` của khung.
  canh(camera, dir) {
    camera.fov = this.fov; camera.near = 1; camera.updateProjectionMatrix();
    const goc = [[-4.42, 0, 4.42], [4.42, 0, 4.42], [-4.42, 1.6, -3.5], [4.42, 1.6, -3.5]].map(q => new THREE.Vector3(...q));
    let d = 16, cz = 0;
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

  // 1 = đứng thế tượng (quay nghiêng), 0 = đang đi, đánh hoặc bị đánh
  dungYen(id, t, acts) {
    let w = 1;
    for (const a of acts || []) {
      if (a.kind === 'hold') { if (a.faceKing) w = Math.min(w, 1 - smooth(seg(t, a.t0, a.t0 + 0.6))); continue; }
      if (t < a.t0 - 0.3 || t > a.t1 + 0.6) continue;
      w = Math.min(w, Math.max(1 - smooth(seg(t, a.t0 - 0.1, a.t0 + 0.2)), smooth(seg(t, a.t1 - 0.05, a.t1 + 0.45))));
    }
    return w;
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
        v.goc.position.set(q[0].x, 0.036, q[0].z); v.dich.position.set(q[1].x, 0.04, q[1].z); v.dich.visible = t >= den;
        v.dich.scale.setScalar(1 + 0.16 * Math.exp(-3 * Math.max(0, t - den)));
      });
      const vua = P.check && P.kingSq ? sqToVec(P.kingSq) : null;
      this.chieu.visible = !!vua && t >= den;
      if (vua) { this.chieu.position.set(vua.x, 0.045, vua.z); this.chieu.scale.setScalar(1 + 0.07 * Math.sin((t - den) * Math.PI * 3)); }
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
      for (const m of ch.deBan) { m.material.opacity = op; m.material.transparent = op < 1 || !m.material.depthTest; }
      ch.bien.rotation.y = -ch.object.rotation.y;
      ch.holder.rotation.y = ch.xoay * this.dungYen(id, t, choreo.actions[id]);
    }
    return k;
  }
}
