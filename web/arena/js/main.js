// Entry point of the deterministic arena page. The capture script calls:
//   await window.setup(episode)  -> builds scene for that episode (16:9 or 9:16)
//   window.renderAt(t)           -> renders the frame at time t (seconds), returns JPEG data URL
// No requestAnimationFrame loop, no wall clock, no Math.random: frames are reproducible.
import * as THREE from 'three';
import { buildEnvironment, ENVIRONMENTS } from './environment.js';
import { buildBoard } from './board.js';
import { buildCharacter, PALETTES, PIECE_NAMES } from './characters.js';
import { buildMedieval } from './medieval.js';
import { Choreographer } from './choreo.js';
import { CameraDirector, SHOT_TYPES } from './camera.js';
import { HUD } from './hud.js';
import { FX } from './fx.js';
import { BoardView } from './boardView.js';
import { buildSteel } from './steel.js';
import { buildSteelStage } from './steelStage.js';
import { CLIPS, toAnimationClip, samplePose, applyPose, clipFor } from './clips.js';
import { sqToVec, seg, smooth, clamp } from './util.js';

let S = null;

function piecewise(track, t, def) {
  if (!track || !track.length) return def;
  if (t <= track[0][0]) return track[0][1];
  for (let i = 0; i < track.length - 1; i++) {
    const [t0, v0] = track[i], [t1, v1] = track[i + 1];
    if (t <= t1) return v0 + (v1 - v0) * smooth((t - t0) / Math.max(1e-6, t1 - t0));
  }
  return track[track.length - 1][1];
}

window.setup = async function (ep) {
  const W = ep.width || 1920, H = ep.height || 1080;
  const canvas = document.createElement('canvas');
  canvas.width = W; canvas.height = H;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: ep.antialias !== false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1);
  renderer.setSize(W, H, false);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.shadowMap.enabled = ep.shadows !== false;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  const scene = new THREE.Scene();
  // boardView.set === 'steel': bộ quân thép trên bàn gỗ sẫm (bàn 3D ở giữa khung hình); còn lại giữ nguyên quân và bối cảnh cũ
  const thep = ep.boardView?.set === 'steel';
  const env = thep ? buildSteelStage(scene, renderer) : buildEnvironment(scene, renderer, ep.env || 'colosseum', { ...(ep.tune || {}), boardStage: !!ep.boardView });
  renderer.toneMappingExposure = ep.exposure || env.def.exposure;
  const board = buildBoard(thep ? 'steel' : ep.boardView ? 'view' : 'marble', (thep && ep.boardView.vien) || 0.5, !!ep.boardView?.ro);
  scene.add(board.group);
  const camera = new THREE.PerspectiveCamera(36, W / H, 0.1, 6000);
  const director = new CameraDirector(camera, W / H);
  const fx = new FX(scene);
  fx.setScale(H, director.baseFov);

  const chars = {};
  for (const p of ep.pieces || []) {
    const ch = thep ? buildSteel(p.type, p.color, ep.boardView.chien === 2 ? 2 : true) : ep.boardView ? buildMedieval(p.type, p.color) : buildCharacter(p.type, p.color, { lods: ep.lods !== false });
    ch.id = p.id;
    chars[p.id] = ch;
    scene.add(ch.object);
    if (p.square) ch.object.position.copy(sqToVec(p.square));
  }
  const choreo = new Choreographer(ep, chars, fx, PALETTES);
  const hud = new HUD(W, H, ep.hud || {});
  // board view (left panel of the long video): one steady high camera that always shows the whole board
  const view = ep.boardView ? new BoardView(ep, chars, scene, fx, ep.boardView === true ? {} : ep.boardView) : null;
  if (view) fx.setScale(H, view.fov);
  S = { ep, W, H, renderer, scene, env, board, camera, director, fx, chars, choreo, hud, canvas, view };
  // warm-up: compile every shader once so the first captured frame is not special
  renderer.compile(scene, camera);
  window.ready = true;
  return { pieces: Object.keys(chars).length, env: ep.env || 'colosseum', triangles: renderer.info.render.triangles };
};

function shotAt(t) {
  const shots = S.ep.shots || [];
  for (const s of shots) if (t >= s.t0 && t < s.t1) return s;
  return shots.length ? shots[shots.length - 1] : { t0: 0, t1: 1, shot: 'broadcast_white', params: {} };
}

function overlaysAt(t) {
  const out = [];
  for (const o of S.ep.overlays || []) {
    if (t < o.t0 || t > o.t1) continue;
    const f = clamp((t - o.t0) / 0.25) * clamp((o.t1 - t) / 0.25);
    out.push({ ...o, opacity: (o.opacity ?? (o.type === 'arrow' ? 0.82 : 0.45)) * f });
  }
  return out;
}

// Máy cận cảnh tự canh khung (canCanh.vua, bật riêng từng tập; WCL092 trượt cảnh đánh vì ô này cắt mất nạn nhân): đo thân và vũ khí
// của cả hai quân ở vài mốc quanh lúc trúng đòn, thử các hướng nhìn phía trước bàn, lấy hướng mà hai quân ít che nhau nhất rồi đứng
// vừa đủ xa để thấy trọn cả hai. Mỗi pha đánh chỉ tính một lần, máy không giật.
function diemThan(id, buoc = 9) {
  const out = [], v = new THREE.Vector3();
  S.chars[id].object.updateMatrixWorld(true);
  S.chars[id].object.traverseVisible((o) => {
    if (!o.isMesh || !o.geometry?.attributes.position) return;
    o.skeleton?.update();
    for (let i = 0, n = o.geometry.attributes.position.count; i < n; i += buoc) out.push(o.getVertexPosition(i, v).clone().applyMatrix4(o.matrixWorld));
  });
  return out;
}
function datMayVua(f, cam, C, t, k) {
  const { choreo, view, camera } = S, nho = (S.mayVua ||= new Map());
  if (!nho.has(f)) {
    const tI = choreo.actions[f.a].find((a) => a.kind === 'attack' && a.t0 === f.t0).tImpact;
    const mau = (S.view.giap ? [0, 0.1, 0.2, 0.5] : [0, 0.1, 0.18, 0.28]).map((d) => { choreo.apply(tI + d); view.frame(camera, tI + d, choreo); return [diemThan(f.a), diemThan(f.v)]; });
    // C.on (chỉ Short): nhịp lấy đà trước cú đánh cũng phải nằm trọn trong khung
    const da = C.on ? [-0.85, -0.7, -0.55, -0.4, -0.25, -0.12].flatMap((d) => { choreo.apply(tI + d); view.frame(camera, tI + d, choreo); return [[diemThan(f.a), diemThan(f.v)]]; }) : [];
    choreo.apply(t); view.frame(camera, t, choreo);
    const moi = [...mau, ...da].flat(2), hop = new THREE.Box3().setFromPoints(moi), giua = hop.getCenter(new THREE.Vector3());
    const tg = Math.tan(cam.fov * Math.PI / 360), le = 0.95, q = new THREE.Vector3();
    let tot = null;
    for (let g = -100; g <= 100; g += 8) for (const cao of [0.36, 0.5, 0.64]) {
      const h = new THREE.Vector3(Math.sin(g * Math.PI / 180) * Math.cos(cao), Math.sin(cao), Math.cos(g * Math.PI / 180) * Math.cos(cao));
      const nhin = giua.clone(); let xa = 6, bien;
      const chieu = (p) => { q.copy(p).applyMatrix4(cam.matrixWorldInverse); return [q.x / (-q.z * tg * cam.aspect), q.y / (-q.z * tg)]; };
      for (let l = 0; l < 5; l++) {   // dời tâm nhìn rồi lùi máy tới khi mọi điểm nằm trong khung
        cam.position.copy(nhin).addScaledVector(h, xa); cam.lookAt(nhin); cam.updateMatrixWorld(true);
        bien = [9, -9, 9, -9]; for (const p of moi) { const [x, y] = chieu(p); bien = [Math.min(bien[0], x), Math.max(bien[1], x), Math.min(bien[2], y), Math.max(bien[3], y)]; }
        const px = new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 0), py = new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 1);
        nhin.addScaledVector(px, (bien[0] + bien[1]) / 2 * xa * tg * cam.aspect).addScaledVector(py, (bien[2] + bien[3]) / 2 * xa * tg);
        xa *= Math.max((bien[1] - bien[0]) / 2, (bien[3] - bien[2]) / 2) / le;
      }
      let che = 0;   // phần hai quân đè lên nhau trong khung, dù quân nào đứng trước
      for (const [A, V] of [...mau.slice(1), ...da.slice(1)]) {
        const [oA, oV] = [A, V].map((ds) => new Set(ds.map((p) => { const [x, y] = chieu(p); return `${Math.round(x * 22)},${Math.round(y * 14)}`; })));
        let chung = 0; for (const m of oV) if (oA.has(m)) chung++;
        che += chung / Math.min(oA.size, oV.size) / 3;
      }
      const c = (S.view.giap ? 2.8 : 1.4) * che + 0.11 * xa + 0.001 * Math.abs(g);
      if (!tot || c < tot.c) tot = { c, che, xa, g, cao, h: h.clone(), nhin: nhin.clone() };
    }
    // C.on: cùng hướng nhìn đó, năm khung nối nhau. rong: từ lúc quân lao tới; gan: vung đòn; cham: áp sát lúc trúng đòn; sat: nới ra theo quân thua ngã;
    // sau: chỉ còn quân thắng. Mép trên chừa chỗ cho hộp phụ đề và dải tối (QL04: phụ đề cắt đầu Xe, máy áp sớm cắt quân đang ngã).
    if (C.on) {
      const TREN = 0.84, DUOI = -0.95, NGANG = 0.95, vM = S.chars[f.v].materials.primary;
      const om = (diem, nhin0, xa0) => {
        const nhin = nhin0.clone(), px = new THREE.Vector3(), py = new THREE.Vector3(); let xa = xa0;
        for (let l = 0; l < 9; l++) {
          cam.position.copy(nhin).addScaledVector(tot.h, xa); cam.lookAt(nhin); cam.updateMatrixWorld(true);
          const b = [9, -9, 9, -9]; for (const p of diem) { q.copy(p).applyMatrix4(cam.matrixWorldInverse); const x = q.x / (-q.z * tg * cam.aspect), y = q.y / (-q.z * tg); b[0] = Math.min(b[0], x); b[1] = Math.max(b[1], x); b[2] = Math.min(b[2], y); b[3] = Math.max(b[3], y); }
          px.setFromMatrixColumn(cam.matrixWorld, 0); py.setFromMatrixColumn(cam.matrixWorld, 1);
          const ti = Math.max((b[1] - b[0]) / 2 / NGANG, (b[3] - b[2]) / (TREN - DUOI));
          nhin.addScaledVector(px, (b[0] + b[1]) / 2 * xa * tg * cam.aspect).addScaledVector(py, ((b[2] + b[3]) / 2 - (TREN + DUOI) / 2 * ti) * xa * tg); xa *= ti;
        }
        return { nhin, xa };
      };
      const nga = [], thang = []; let tan = 0;
      for (let d = 0.3; d <= 1.9; d += 0.2) {
        choreo.apply(tI + d); view.frame(camera, tI + d, choreo); const con = S.chars[f.v].object.visible && vM.opacity > 0.3;
        if (con) { tan = d; if (d < 0.9) nga.push(...diemThan(f.a), ...diemThan(f.v)); }
        if (d > 0.8) thang.push(...diemThan(f.a));
      }
      choreo.apply(t); view.frame(camera, t, choreo);
      const rong = om(moi, tot.nhin, tot.xa), sat = om([...mau.flat(2), ...nga], tot.nhin, tot.xa), sau = om(thang, sat.nhin, sat.xa);
      const cham = om(mau.slice(0, 3).flat(2), tot.nhin, tot.xa), gan = om([...da.slice(3), mau[0]].flat(2), tot.nhin, tot.xa); Object.assign(tot, rong); tot.cham = cham; tot.gan = gan; tot.sat = { ...sat, tI }; tot.sau = { nhin: sau.nhin, xa: Math.max(sau.xa, sat.xa * 0.66), t0: tI + Math.max(0.5, tan) };
    }
    nho.set(f, tot);
  }
  const m = nho.get(f); S.mayVuaCuoi = { g: m.g, cao: m.cao, xa: +m.xa.toFixed(2), che: +m.che.toFixed(3) };
  if (m.sat) {
    const em = (x) => x * x * (3 - 2 * x), u = em(clamp((t - m.sat.tI + 0.17) / 0.19)), w = em(clamp((t - m.sau.t0) / 0.9)), v = em(clamp((t - m.sat.tI - 0.14) / 0.3)), g = em(clamp((t - m.sat.tI + 0.7) / 0.32)), nhin = m.nhin.clone().lerp(m.gan.nhin, g).lerp(m.cham.nhin, u).lerp(m.sat.nhin, v).lerp(m.sau.nhin, w);
    cam.position.copy(nhin).addScaledVector(m.h, (((m.xa + (m.gan.xa - m.xa) * g) * (1 - u) + m.cham.xa * u) * (1 - v) + m.sat.xa * v) * (1 - w) + m.sau.xa * w); cam.lookAt(nhin); cam.updateMatrixWorld(true);
    return nhin;
  }
  cam.position.copy(m.nhin).addScaledVector(m.h, m.xa * (1.06 - 0.06 * k)); cam.lookAt(m.nhin); cam.updateMatrixWorld(true);
  return m.nhin.clone();
}

// Ô cận cảnh (giao diện 3.2): lúc ăn quân, một máy thứ hai đứng ngang hai quân đang đánh. Máy chính vẫn đứng yên, thấy trọn bàn.
// Hình nằm ở dải thêm vào dưới đáy lớp 3D; bước ghép cắt dải đó đặt vào cột phải. Ngoài các cửa sổ thời gian, dải để đen.
// Chân dung quân vừa đi (cua có thêm mã quân): máy thấp trước mặt, đi theo quân rồi vòng nhẹ và tiến gần. Từ trên cao quân chủ yếu là
// đế tròn; ô này cho thấy mặt, tay và giáp ở mỗi nước, không chỉ lúc ăn quân.
function datMayChanDung(id, cam, k, C) {
  if (C.on) {   // Short: đo quân thật (kể cả mũ, sừng, vũ khí), chừa mép trên cho phụ đề; lúc quân quay theo hướng đi thì máy vòng ra phía mặt nó
    const ch = S.chars[id], p = ch.object.position, nho = (S.coChanDung ||= new Map());
    if (!nho.has(id)) { let cao = 0, ngang = 0; for (const q of diemThan(id)) { cao = Math.max(cao, q.y - p.y); ngang = Math.max(ngang, Math.hypot(q.x - p.x, q.z - p.z)); } nho.set(id, { cao: cao + 0.06, ngang }); }
    const { cao: c, ngang } = nho.get(id), P = S.view.plies.find((q) => q.moves.some((m) => m.id === id) && Math.abs(q.t0 - C.luc) < 1e-3), [u, v] = P.doan[P.moves.findIndex((m) => m.id === id)];
    const em = (x) => x * x * (3 - 2 * x), g0 = (p.x > 0 ? -1 : 1) * 0.35, di = Math.atan2(v.x - u.x, v.z - u.z), ben = Math.sign(di) || Math.sign(g0), gT = Math.abs(di) > 3.0 ? Math.sign(g0) * 1.25 : Math.max(-1.25, Math.min(1.25, di - 0.45 * ben));
    const w = em(clamp(k / 0.3)) * (1 - em(clamp((k - 0.68) / 0.3))), g = g0 + (gT - g0) * w, nang = 0.3, t = Math.tan(cam.fov * Math.PI / 360);
    const nua = (c * Math.cos(nang) + 2 * ngang * Math.sin(nang)) / 2, xa = Math.max(nua / 0.84, ngang / 0.9 / cam.aspect) / t * (1.1 - 0.08 * k), y = p.y + c * 0.5 + 0.09 * nua;
    cam.position.set(p.x + Math.sin(g) * Math.cos(nang) * xa, y + Math.sin(nang) * xa, p.z + Math.cos(g) * Math.cos(nang) * xa); cam.lookAt(p.x, y, p.z); cam.updateMatrixWorld(true);
    return new THREE.Vector3(p.x, 0, p.z);
  }
  const ch = S.chars[id], p = ch.object.position, h = ch.height ?? 1.1, tam = new THREE.Vector3(p.x, 0, p.z), g = (p.x > 0 ? -1 : 1) * (0.5 - 0.22 * k);
  const xa = (h * 0.62 + 0.12) / Math.tan(cam.fov * Math.PI / 360) * (1.08 - 0.1 * k), cao = 0.3;
  cam.position.set(p.x + Math.sin(g) * Math.cos(cao) * xa, p.y + h * 0.5 + Math.sin(cao) * xa, p.z + Math.cos(g) * Math.cos(cao) * xa); cam.lookAt(p.x, p.y + h * 0.5, p.z); cam.updateMatrixWorld(true);
  return tam;
}
function canCanh(t, chinh) {
  const { ep, W, H, renderer, scene, choreo, board } = S, C = ep.canCanh, c = (S.ghep ||= Object.assign(document.createElement('canvas'), { width: W, height: H + C.h })), g = c.getContext('2d');
  g.drawImage(chinh, 0, 0); g.fillStyle = '#000'; g.fillRect(0, H, W, C.h);
  const cua = C.cua.find(([a, b]) => t >= a && t <= b); if (!cua) return c;
  const chan = cua[3], f = chan ? { a: chan, v: chan } : choreo.giaoDau.find((x) => Math.abs(x.t0 - cua[2]) < 1e-3); if (!f || (chan && !S.chars[chan]?.object.visible)) return c;
  // trục nhìn ngang: từ chỗ quân tấn công lao tới, đến chỗ nạn nhân đang ngã. Lấy thẳng P→N thì khi nạn nhân ngã quặt lại, hai quân
  // chồng lên nhau trong ô (WCL052, 19…Qxa1+)
  if (S.view.ro) { S.view.can = true; choreo.apply(t); S.view.frame(S.camera, t, choreo); }
  let tam, cam = (S.camCan ||= new THREE.PerspectiveCamera(26, C.w / C.h, 0.1, 200)); const k = clamp((t - cua[0]) / (cua[1] - cua[0]));
  if (chan) tam = datMayChanDung(chan, cam, k, { ...C, luc: cua[2] }); else {
  const truc = f.V.clone().lerp(f.N, 0.6).sub(f.P.clone().lerp(f.V, 0.5)).setY(0); tam = f.V.clone().lerp(f.N, 0.42).lerp(f.P, 0.12); truc.normalize();
  let ngang = new THREE.Vector3(-truc.z, 0, truc.x); if (ngang.z < -0.05 || (Math.abs(ngang.z) <= 0.05 && ngang.x < 0)) ngang.negate();
  const huong = ngang.clone().multiplyScalar(Math.cos(0.52)).addScaledVector(truc, -0.12).setY(Math.sin(0.52)).normalize();
  cam.position.copy(tam).setY(0.6).addScaledVector(huong, (S.chars[f.a].type === 'p' && S.chars[f.v].type === 'p' ? 5.7 : 6.5) - 0.45 * k); cam.lookAt(tam.x, 0.62, tam.z); cam.updateMatrixWorld(true);
  if (C.vua) Object.assign(tam, datMayVua(f, cam, C, t, k));
  }
  // quân khác đứng giữa máy và hai quân đang đánh thì không vẽ trong ô này
  const an = [], D = cam.position.clone().sub(tam).setY(0).normalize(), viTri = cam.position.clone(), quay = cam.quaternion.clone(), giua = tam.clone();
  const chanMay = (id, ch) => {
    const q = ch.object.position.clone().sub(tam).setY(0), truoc = q.dot(D), lech = q.clone().addScaledVector(D, -truoc).length();
    const gan = S.view.giap && ch.object.position.distanceTo(cam.position) < Math.max(S.chars[f.a].object.position.distanceTo(cam.position), S.chars[f.v].object.position.distanceTo(cam.position)) + 0.25 && lech < 3.2;   // bản 2: quân ngoài cuộc không chắn hai quân đang đánh
    return gan || (truoc > 0.25 && lech < 2.6) || (C.on && lech < 1.8 && truoc > -3.4);   // Short: cũng không vẽ quân đứng ngay sau lưng hai quân đang đánh, dính vào nhau thành một khối (QL04, Vua đen sau Hậu)
  };
  const ngoai = () => Object.entries(S.chars).filter(([id, ch]) => ch.object.visible && id !== f.a && id !== f.v);
  let co = null;   // C.on (chỉ Short): chốt một lần cho cả cửa sổ quân nào không vẽ, để không quân nào chớp hiện chớp mất giữa cảnh
  if (C.on) {
    const nho = (S.anCan ||= new Map()), khoa = cua[0];
    if (!nho.has(khoa)) {
      const ds = new Set();
      for (let x = cua[0]; x <= cua[1]; x += 0.1) { choreo.apply(x); S.view.frame(S.camera, x, choreo); if (!chan && C.vua) { Object.assign(tam, datMayVua(f, cam, C, x, clamp((x - cua[0]) / (cua[1] - cua[0])))); D.copy(cam.position).sub(tam).setY(0).normalize(); } for (const [id, ch] of ngoai()) if (chanMay(id, ch)) ds.add(id); }
      choreo.apply(t); S.view.frame(S.camera, t, choreo); nho.set(khoa, ds); cam.position.copy(viTri); cam.quaternion.copy(quay); tam.copy(giua); D.copy(viTri).sub(giua).setY(0).normalize(); cam.updateMatrixWorld(true);
    }
    co = nho.get(khoa);
  }
  for (const [id, ch] of ngoai()) {
    if (co ? co.has(id) : chanMay(id, ch)) { ch.object.visible = false; an.push(ch.object); if (ch.bong?.visible) { ch.bong.visible = false; an.push(ch.bong); } }
  }
  if (ep.boardView?.ro) for (const ch of Object.values(S.chars)) if (ch.color === 'b' && ch.bong?.visible) { ch.bong.visible = false; an.push(ch.bong); }   // quầng kem chỉ dành cho bàn nhìn từ trên
  board.hideCoords(); if (S.view.sao) S.view.sao.quaternion.copy(cam.quaternion);
  // cỡ hạt tính theo máy này; mây bụi quay mặt về máy chính nên bỏ
  if (S.view.bui?.visible) { S.view.bui.visible = false; an.push(S.view.bui); }
  for (const v of S.view.vet) if (v.hop.visible) { v.hop.visible = false; an.push(v.hop); }
  S.fx.setScale(C.h, 26);
  const vien = Object.values(S.chars).flatMap((ch) => ['primary', 'mane', 'cape'].map((m) => ch.materials[m].userData.vien?.value).filter(Boolean)), cu = vien.map((v) => v.clone()); vien.forEach((v) => v.multiplyScalar(0.35));   // nhìn gần thì viền sáng dịu lại
  renderer.setViewport(0, 0, C.w, C.h); renderer.setScissor(0, 0, C.w, C.h); renderer.setScissorTest(true);
  const dXa = Math.max(...[f.a, f.v].map((i) => S.chars[i].object.position.distanceTo(cam.position)));
  if (S.view.giap) scene.fog = new THREE.Fog(0x140d09, dXa + 0.55, dXa + 4.6);   // hậu cảnh chìm dần: hai quân đang đánh tách hẳn ra
  renderer.render(scene, cam); scene.fog = null;
  g.drawImage(renderer.domElement, 0, H - C.h, C.w, C.h, 0, H, C.w, C.h);
  renderer.setScissorTest(false); renderer.setViewport(0, 0, W, H); S.fx.setScale(H, S.view.fov); vien.forEach((v, i) => v.copy(cu[i])); for (const o of an) o.visible = true; S.view.can = false;
  return c;
}

// Máy riêng cho Short dọc (plan.mayRieng = [{t, pos, tgt, fov}]): nhìn gần quân thép, đi êm giữa các mốc. Video dài không bật.
function datMayRieng(t) {
  const { camera, H, fx, view } = S, M = S.ep.mayRieng, i = Math.max(0, M.findLastIndex((m) => t >= m.t)), a = M[i], b = M[i + 1] || a;
  const k = a === b ? 0 : clamp((t - a.t) / (b.t - a.t)), u = k * k * (3 - 2 * k), giua = (x, y) => x.map((v, j) => v + (y[j] - v) * u);
  camera.position.set(...giua(a.pos, b.pos)); camera.fov = a.fov + (b.fov - a.fov) * u; camera.near = 0.1;
  camera.lookAt(new THREE.Vector3(...giua(a.tgt, b.tgt))); camera.updateProjectionMatrix(); camera.updateMatrixWorld(true);
  fx.setScale(H, camera.fov); if (view.bui) view.bui.visible = false; if (view.sao) view.sao.quaternion.copy(camera.quaternion);
}

window.renderAt = function (t, quality = 0.9) {
  const { renderer, scene, camera, director, env, board, fx, choreo, hud } = S;
  env.update(t);
  if (env.crowd) env.crowd.uCrowd.value = piecewise(S.ep.crowd, t, 0.15);
  choreo.apply(t);
  board.setOverlays(overlaysAt(t));
  fx.update(t);
  const s = shotAt(t);
  const u = (t - s.t0) / Math.max(1e-6, s.t1 - s.t0);
  const ctx = { piecePos: (id) => (id && S.chars[id] && S.chars[id].object.visible) ? S.chars[id].object.position.clone() : null };
  if (S.view) S.view.frame(camera, t, choreo);
  else director.apply(s.shot, u, s.t1 - s.t0, s.params || {}, ctx);
  const hidden = S.ep.ghostOccluders && !S.view ? ghostOccluders(s.params || {}) : [];
  const ghosts = hidden.length;
  if (S.view && S.ep.mayRieng) { datMayRieng(t); board.hideCoords(); }
  else if (S.view) board.viewCoords();
  else if (S.ep.coords === 'near') board.nearCoords(camera.position);
  else if (S.ep.coords === 'none') board.hideCoords();
  renderer.render(scene, camera);
  for (const o of hidden) o.visible = true;     // hidden for this frame only
  // V3 battle panel: the 3D layer is composited into the broadcast frame, so it carries no HUD of its own
  let out = S.ep.noHud ? renderer.domElement : hud.compose(renderer.domElement, t);
  if (S.ep.canCanh && S.view) out = canCanh(t, out);
  const cov = director.boardCoverage();
  window.lastStats = { t, shot: s.shot, boardInside: cov.inside, boardArea: cov.area, triangles: renderer.info.render.triangles, calls: renderer.info.render.calls,
    cam: camera.position.toArray().map(v => +v.toFixed(2)), ghosts, ...(S.mayVuaCuoi && { mayVua: S.mayVuaCuoi }),
    subj: [s.params?.piece, s.params?.victim].filter(Boolean).map(id => S.chars[id]?.object.position.toArray().map(v => +v.toFixed(2))) };
  return out.toDataURL('image/jpeg', quality);
};

// V3 battle panel: a warrior standing between the lens and the subjects of the shot (mover, victim), or so close
// to the lens that it fills a corner of the frame, is left out of this frame only, so the action is never hidden.
// (A dithered ghost read as the capture dissolve on screen, so occluders are hidden, not faded.) Deterministic:
// depends only on the camera and piece positions at time t. Returns the objects hidden; renderAt restores them.
const _v = new THREE.Vector3(), _a = new THREE.Vector3(), _b = new THREE.Vector3();
function ghostOccluders(params) {
  const cam = S.camera.position;
  const subj = [params.piece, params.victim].map(id => id && S.chars[id]).filter(c => c && c.object.visible);
  if (!subj.length) return [];
  const out = [];
  const dNear = Math.min(...subj.map(sc => _a.copy(sc.object.position).setY(0.55 * (sc.height ?? 1.1)).distanceTo(cam)));
  const inView = (p) => { const n = p.clone().project(S.camera); return n.z < 1 && Math.abs(n.x) < 1.25 && n.y > -1.45 && n.y < 1.2; };
  for (const [id, ch] of Object.entries(S.chars)) {
    if (!ch.object.visible || subj.includes(ch)) continue;
    const h = ch.height ?? 1.1;
    _v.copy(ch.object.position).setY(0.55 * h);
    const dOcc = _v.distanceTo(cam);
    // fills the frame edge (a blur of armour or a base disc in a corner), or stands in front of the subjects
    let hide = dOcc < 1.25 || (dOcc < dNear - 0.35 && (inView(_v) || inView(ch.object.position.clone().setY(0.05))));
    for (const sc of subj) {
      if (hide) break;
      _a.copy(sc.object.position).setY(0.55 * (sc.height ?? 1.1));
      const dS = _a.distanceTo(cam);
      if (dOcc >= dS - 0.25) continue;                      // behind or beside the subject: leave it
      _b.copy(_a).sub(cam).normalize();
      const along = _v.clone().sub(cam).dot(_b);
      const perp = _v.clone().sub(cam).addScaledVector(_b, -along).length();
      if (perp < 0.42 + 0.06 * (dS - dOcc)) hide = true;
    }
    if (hide) { ch.object.visible = false; out.push(ch.object); }
  }
  return out;
}

// V3 sync probe: impact times the choreographer actually uses (compared with timeline.json by QA)
window.impactProbe = function () {
  const out = [];
  for (const [id, acts] of Object.entries(S.choreo.actions)) for (const a of acts) if (a.kind === 'victim') out.push({ victim: id, t0: a.t0, tImpact: a.tImpact });
  return out.sort((a, b) => a.t0 - b.t0);
};

// ---------- character library tools (gallery stills + GLB export) ----------
window.setupGallery = async function ({ width = 1920, height = 1080, env = 'colosseum', mode = 'lineup', tune = {} } = {}) {
  const pieces = [];
  const types = ['r', 'n', 'b', 'q', 'k', 'p'];
  types.forEach((t, i) => { pieces.push({ id: 'w' + t, type: t, color: 'w', square: 'abcdefgh'[i + 1] + '3' }); pieces.push({ id: 'b' + t, type: t, color: 'b', square: 'abcdefgh'[i + 1] + '6' }); });
  const ep = { width, height, env, pieces, plies: [], duration: 10, shots: [{ t0: 0, t1: 100, shot: 'broadcast_white', params: {} }], hud: { plates: false, brand: false }, tune };
  return window.setup(ep);
};

window.posePieces = function (clipName, t) {
  for (const ch of Object.values(S.chars)) applyPose(ch, samplePose(clipFor(ch.type, clipName), t));
};

window.renderCustom = function (pos, tgt, fov, quality = 0.92) {
  const { renderer, scene, camera } = S;
  camera.position.set(...pos); camera.fov = fov; camera.lookAt(new THREE.Vector3(...tgt)); camera.updateProjectionMatrix();
  renderer.render(scene, camera);
  return renderer.domElement.toDataURL('image/jpeg', quality);
};

window.libraryManifest = async function () {
  const { GLTFExporter } = await import('three/addons/exporters/GLTFExporter.js');
  const out = [];
  for (const color of ['w', 'b']) for (const type of ['p', 'n', 'b', 'r', 'q', 'k']) {
    const ch = buildCharacter(type, color, { lods: true });
    const clips = [];
    const names = type === 'n' ? Object.keys(CLIPS.horse) : Object.keys(CLIPS.human);
    for (const n of names) clips.push(toAnimationClip(clipFor(type, n), type));
    clips.push(toAnimationClip(clipFor(type, 'attack'), type));
    // export LOD0 only (with skeleton + clips) as the interchange GLB
    const scene = new THREE.Scene();
    const root = new THREE.Group(); root.name = `CHR_${color.toUpperCase()}_${type.toUpperCase()}`;
    root.add(ch.skeleton.bones[0]); root.add(ch.meshes[0]);
    scene.add(root);
    const glb = await new GLTFExporter().parseAsync(scene, { binary: true, animations: clips, onlyVisible: false });
    const bytes = new Uint8Array(glb);
    let bin = ''; for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
    out.push({
      type, color, name_vi: PIECE_NAMES[type].vi, name_en: PIECE_NAMES[type].en, palette: PALETTES[color].name,
      bones: ch.skeleton.bones.length, lods: ch.stats, clips: clips.map(c => ({ name: c.name, duration: c.duration, tracks: c.tracks.length })),
      glb_b64: btoa(bin),
    });
  }
  return out;
};

window.SHOT_TYPES = SHOT_TYPES;
window.ENVIRONMENTS = ENVIRONMENTS;
window.pageReady = true;

// Character close-up for look development: camera in front of piece `id` (its facing + yaw offset), at `dist`
// metres, looking at `look` (fraction of the piece height). Deterministic like renderAt.
window.renderPortrait = function (id, { yaw = 0.5, dist = 2.2, camH = 0.75, look = 0.62, fov = 36, t = 0, quality = 0.92, solo = false } = {}) {
  const { renderer, scene, camera, env, choreo } = S;
  env.update(t); choreo.apply(t);
  const ch = S.chars[id];
  const p = ch.object.position, h = ch.height ?? 1.1;
  const a = ch.object.rotation.y + yaw;
  camera.fov = fov; camera.aspect = S.W / S.H;
  camera.position.set(p.x + Math.sin(a) * dist, camH * h + 0.05, p.z + Math.cos(a) * dist);
  camera.lookAt(p.x, look * h, p.z);
  camera.updateProjectionMatrix();
  const hid = solo ? Object.values(S.chars).filter(c => c !== ch && c.object.visible) : [];
  for (const c of hid) c.object.visible = false;
  renderer.render(scene, camera);
  for (const c of hid) c.object.visible = true;
  return renderer.domElement.toDataURL('image/jpeg', quality);
};
