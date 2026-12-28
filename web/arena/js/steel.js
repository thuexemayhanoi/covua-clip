// Bộ quân "thép trung cổ" cho bàn 3D ở giữa khung hình (mẫu của chủ repo, 12/2026): sáu bức tượng lùn không chân đứng trên đế
// tròn có vòng vàng và đinh tán, mặt là khe tối với hai đốm mắt sáng. Trắng = thép ngà viền vàng, Đen = sắt nâu đen viền đồng.
// Vua = mũ tháp có thập tự, râu dài · Hậu = vương miện năm chóp, tóc dài · Tượng = giám mục mũ nhọn lệch
// Mã = đầu ngựa trên thân giáp · Xe = tháp khoanh tay · Tốt = mũ trụ lật tấm che
// Hình học tự viết bằng mã, không dùng lưới ngoài. Khớp xương đặt đúng ở tư thế đứng nên không cần STANCE.
// Vũ khí nằm sẵn trong tay phải, chỉ hiện ra lúc đánh (BoardView.frame gọi rutVuKhi), để lúc đứng yên đúng như ảnh mẫu.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { RigBuilder } from './rig.js';

const PI = Math.PI, V = (x, y, z) => new THREE.Vector3(x, y, z);

// ---------------------------------------------------------------- khớp (toạ độ tuyệt đối; bên trái của quân là +x)
const TAY = (vai, y, tx = 0.075) => ({ vai: [vai, y, 0], khuyu: [vai + tx, y - 0.15, 0.02], ban: [vai - 0.045, y - 0.2, 0.19] });
const KHOP = {
  k: { chest: 0.56, head: 0.8, tay: TAY(0.185, 0.66) },
  q: { chest: 0.52, head: 0.79, tay: TAY(0.17, 0.62) },
  b: { chest: 0.52, head: 0.76, tay: TAY(0.17, 0.62) },
  n: { chest: 0.4, head: 0.62, tay: TAY(0.165, 0.5) },
  p: { chest: 0.38, head: 0.55, tay: TAY(0.16, 0.45) },
  r: { chest: 0.46, head: 0.72, tay: { vai: [0.225, 0.6, 0.03], khuyu: [0.262, 0.47, 0.16], ban: [-0.07, 0.5, 0.275] } },
};
function xuong(type) {
  const { chest, head, tay: { vai, khuyu, ban } } = KHOP[type];
  const T = { root: [0, 0, 0], hips: [0, 0.2, 0], spine: [0, 0.3, 0], chest: [0, chest, 0], head: [0, head, 0] };
  const cha = { root: null, hips: 'root', spine: 'hips', chest: 'spine', head: 'chest' };
  for (const [s, k] of [['L', 1], ['R', -1]]) {
    T[`upperarm.${s}`] = [vai[0] * k, vai[1], vai[2]]; cha[`upperarm.${s}`] = 'chest';
    T[`forearm.${s}`] = [khuyu[0] * k, khuyu[1], khuyu[2]]; cha[`forearm.${s}`] = `upperarm.${s}`;
    // Xe khoanh tay: cẳng tay trái nằm trên, nhích lên và ra trước để hai tay không chui vào nhau
    T[`hand.${s}`] = [ban[0] * k, ban[1] + (type === 'r' ? 0.03 * k : 0), ban[2] + (type === 'r' ? 0.03 * k : 0)]; cha[`hand.${s}`] = `forearm.${s}`;
  }
  T['cape.1'] = [0, chest + 0.1, -0.16]; cha['cape.1'] = 'chest'; T['cape.2'] = [0, 0.32, -0.24]; cha['cape.2'] = 'cape.1';
  return Object.keys(T).map((n) => [n, cha[n], cha[n] ? T[n].map((x, i) => x - T[cha[n]][i]) : T[n]]);
}

// ---------------------------------------------------------------- khối dựng tay
const mem = (pts, n) => new THREE.CatmullRomCurve3(pts.map(([r, y]) => V(r, y, 0)), false, 'catmullrom', 0.5).getPoints(n).map((p) => [Math.max(0, p.x), p.y]);

function luoi(nu, nv, f, kin = false) {                          // lưới (u,v) -> điểm; kin: nối vòng theo u
  const pos = [], idx = [], m = nv + 1;
  for (let i = 0; i <= nu; i++) for (let j = 0; j <= nv; j++) pos.push(...f(i / nu, j / nv));
  for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) { const a = i * m + j, b = a + m; idx.push(a, b, a + 1, b, b + 1, a + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
  if (kin) {                                                     // hai mép trùng nhau: lấy chung pháp tuyến để không lộ đường nối
    const n = g.attributes.normal;
    for (let j = 0; j <= nv; j++) { const a = j, b = nu * m + j, s = V(n.getX(a) + n.getX(b), n.getY(a) + n.getY(b), n.getZ(a) + n.getZ(b)).normalize(); n.setXYZ(a, ...s); n.setXYZ(b, ...s); }
  }
  return g;
}
// thân uốn trong mặt phẳng đứng yz (cổ, đầu ngựa, bờm): mỗi điểm [y, z, nửa rộng x, nửa dày]
function uon(ds, dai = 18, vong = 16) {
  const c = new THREE.CatmullRomCurve3(ds.map(([y, z]) => V(0, y, z))), k = new THREE.CatmullRomCurve3(ds.map(([, , a, b]) => V(a, b, 0)));
  return lat(luoi(vong, dai, (u, v) => {
    const p = c.getPoint(v), t = c.getTangent(v), r = k.getPoint(v), a = u * 2 * PI, dau = v < 0.001 || v > 0.999 ? 0 : 1;
    const nx = V(0, -t.z, t.y);                                  // vuông góc với trục, trong mặt phẳng yz
    return [Math.cos(a) * r.x * dau, p.y + nx.y * Math.sin(a) * r.y * dau, p.z + nx.z * Math.sin(a) * r.y * dau];
  }, true));
}
function lat(g) { const i = g.index.array, n = g.attributes.normal.array; for (let k = 0; k < i.length; k += 3) [i[k], i[k + 1]] = [i[k + 1], i[k]]; for (let k = 0; k < n.length; k++) n[k] = -n[k]; return g; }
function khoiCung(r0, r1, h, a0, a1) {                            // một răng thành: cung vành khuyên đùn lên theo y
  const s = new THREE.Shape(); s.absarc(0, 0, r1, a0, a1, false); s.absarc(0, 0, r0, a1, a0, true); s.closePath();
  const g = new THREE.ExtrudeGeometry(s, { depth: h - 0.02, bevelEnabled: true, bevelThickness: 0.01, bevelSize: 0.008, bevelSegments: 2, curveSegments: 6 });
  return g.rotateX(-PI / 2).translate(0, 0.01, 0);
}
const ong = (pts, r, seg = 24) => new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), seg, r, 7);

class Tuong extends RigBuilder {
  constructor(type) { super(xuong(type), 1); this.type = type; this.K = KHOP[type]; }
  dat(slot, g, bone) { return this.add(slot, g, bone); }
  de() {                                                         // đế tròn: gờ dưới, thân đế, vòng vàng, đinh tán
    this.lathe('primary', 'root', [[0, 0], [0.35, 0], [0.368, 0.012], [0.368, 0.045], [0.352, 0.06], [0.335, 0.064], [0.33, 0.07], [0.325, 0.135], [0.3, 0.146], [0, 0.146]], [0, 0, 0], { seg: 36 });
    this.torus('trim', 'root', [0, 0.138, 0], 0.318, 0.0125, { seg: 40, rot: [PI / 2, 0, 0] });
    for (let i = 0; i < 12; i++) { const a = (i + 0.5) / 12 * 2 * PI; this.ball('trim', 'root', [Math.sin(a) * 0.33, 0.1, Math.cos(a) * 0.33], 0.0165, { seg: 7 }); }
  }
  than(ho, seg = 30) {                                           // áo giáp hình chuông: uốn mềm theo hông, bụng, ngực
    const g = new THREE.LatheGeometry(mem(ho, 22).map(([r, y]) => new THREE.Vector2(r, y)), seg), c = this.K.chest;
    this.addWeighted('primary', g, (x, y) => {
      const lop = [['root', 0.14], ['hips', 0.24], ['spine', (0.3 + c) / 2], ['chest', c]];
      for (let i = 0; i < 3; i++) if (y < lop[i + 1][1]) { const k = THREE.MathUtils.smoothstep(y, lop[i][1], lop[i + 1][1]); return [[lop[i][0], 1 - k], [lop[i + 1][0], k]]; }
      return [['chest', 1]];
    });
    // đai lưng và các gân vàng chạy dọc tà giáp: chia thân trơn thành từng tấm giáp
    const duong = mem(ho, 22), bk = (y) => { for (let i = 1; i < duong.length; i++) if (duong[i][1] >= y) { const [a, b] = [duong[i - 1], duong[i]]; return THREE.MathUtils.lerp(a[0], b[0], (y - a[1]) / Math.max(1e-6, b[1] - a[1])); } return duong.at(-1)[0]; };
    this.bk = bk;
    const yDai = this.yDai = { k: 0.47, q: 0.42, b: 0.42, n: 0.36, p: 0.34, r: 0.36 }[this.type];
    this.torus('trim', 'spine', [0, yDai, 0], bk(yDai) + 0.004, 0.0125, { seg: 34, rot: [PI / 2, 0, 0] });
    if (this.type === 'r') this.torus('trim', 'chest', [0, 0.68, 0], bk(0.68) + 0.003, 0.011, { seg: 34, rot: [PI / 2, 0, 0] });
    for (let i = 0; i < 8; i++) {
      const a = (i + 0.5) / 8 * 2 * PI, pts = Array.from({ length: 7 }, (_, j) => { const y = 0.165 + (yDai - 0.165) * j / 6, q = bk(y) + 0.003; return V(Math.sin(a) * q, y, Math.cos(a) * q); });
      this.addWeighted('trim', ong(pts, 0.0075, 14), (x, y) => { const k = THREE.MathUtils.smoothstep(y, 0.14, 0.24); return [['root', 1 - k], ['hips', k]]; });
    }
  }
  tay(r = 0.052, vaiGiap = 0) {
    const { vai, khuyu, ban } = this.K.tay;
    for (const [s, k] of [['L', 1], ['R', -1]]) {
      const xe = this.type === 'r', S = [vai[0] * k, vai[1], vai[2]], E = [khuyu[0] * k, khuyu[1], khuyu[2]], H = [ban[0] * k, ban[1] + (xe ? 0.03 * k : 0), ban[2] + (xe ? 0.03 * k : 0)];
      const ua = `upperarm.${s}`, fa = `forearm.${s}`, d = V(...H).sub(V(...E)).normalize(), o = (t) => V(...E).lerp(V(...H), t).toArray();
      this.ball('primary', ua, S, r * 1.12); this.limb('primary', ua, S, E, r * 1.1, r, 12); this.ball('primary', fa, E, r * 1.02);
      this.limb('primary', fa, E, o(0.9), r, r * 1.02, 12);
      const q = new THREE.Quaternion().setFromUnitVectors(V(0, 0, 1), d), cuff = new THREE.TorusGeometry(r * 1.04, 0.0105, 7, 18).applyQuaternion(q).translate(...o(0.62)); this.dat('primary', cuff, fa);
      const nam = new THREE.SphereGeometry(r * 1.2, 14, 10).scale(1, 0.95, 1.28).applyQuaternion(q).translate(...H); this.dat('primary', nam, `hand.${s}`);
      if (vaiGiap) {                                             // giáp vai: chỏm cầu dẹt có gờ
        const g = new THREE.SphereGeometry(vaiGiap, 18, 9, 0, 2 * PI, 0, PI * 0.52), g2 = new THREE.TorusGeometry(vaiGiap * 0.99, 0.0115, 7, 22).rotateX(PI / 2), M = new THREE.Matrix4().compose(V(S[0] + 0.012 * k, S[1] - 0.012, S[2]), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, -0.42 * k)), V(1, 0.88, 1.05));
        this.dat('primary', g.applyMatrix4(M), ua); this.dat('trim', g2.applyMatrix4(M), ua);
      }
    }
  }
  mat(tam, r, y0 = 0.42, y1 = 0.56, rong = 0.95) {               // khe mắt tối và hai đốm sáng trên mặt cầu bán kính r
    this.matMui = { tam, r, y0, y1, rong };
    this.dat('slit', new THREE.SphereGeometry(r * 1.012, 24, 6, PI / 2 - rong, 2 * rong, PI * y0, PI * (y1 - y0)).translate(...tam), 'head');
    const th = PI * (y0 + y1) / 2;
    for (const a of [-0.36, 0.36]) this.ball('glow', 'head', [tam[0] + Math.sin(a) * Math.sin(th) * r * 1.02, tam[1] + Math.cos(th) * r * 1.02, tam[2] + Math.cos(a) * Math.sin(th) * r * 1.02], r * 0.105, { seg: 9 });
  }
  vanh(y, r, h, n, bone = 'head') {                              // mũ tháp: vành loe và răng thành
    this.lathe('primary', bone, [[0, y], [r * 0.86, y], [r * 0.95, y + 0.012], [r, y + h * 0.42], [r * 1.02, y + h * 0.6], [r * 0.84, y + h * 0.6], [r * 0.82, y + h * 0.4], [0, y + h * 0.4]], [0, 0, 0], { seg: 32 });
    for (let i = 0; i < n; i++) { const a = PI / 2 + i / n * 2 * PI, w = PI / n * 0.62; this.dat('primary', khoiCung(r * 0.84, r * 1.015, h * 0.46, a - w, a + w).translate(0, y + h * 0.57, 0), bone); }
  }
  choang(yTren, rTren, yDuoi, rDuoi, goc = 1.75) {               // áo choàng sau lưng, có nếp, treo từ vai xuống sát đế
    const g = luoi(30, 14, (u, v) => {
      const a = PI + (u - 0.5) * 2 * (goc - 0.35 * v), nep = Math.sin(u * 26) * 0.012 * (0.3 + v) + 0.012 * v * Math.sin(u * 9 + 1);
      const r = THREE.MathUtils.lerp(rTren, rDuoi, Math.pow(v, 0.8)) + nep, y = THREE.MathUtils.lerp(yTren, yDuoi, v);
      return [Math.sin(a) * r, y, Math.cos(a) * r * (1 - 0.06 * v)];
    });
    const y1 = 0.32;
    this.addWeighted('cape', g, (x, y) => { const k = THREE.MathUtils.clamp((yTren - y) / (yTren - y1), 0, 1), m = THREE.MathUtils.clamp((y1 + 0.08 - y) / 0.2, 0, 1); return [['chest', 1 - Math.min(1, k * 1.6)], ['cape.1', Math.min(1, k * 1.6) * (1 - m)], ['cape.2', Math.min(1, k * 1.6) * m]]; });
  }
  khan(yCo, rCo, yVai, rVai, dai = 0.05) {                       // khăn vai có nếp: từ cổ toả ra, trước ngực trễ xuống
    const g = lat(luoi(48, 10, (u, v) => {
      const a = u * 2 * PI, truoc = Math.max(0, Math.cos(a)), r = THREE.MathUtils.lerp(rCo, rVai, Math.sin(v * PI / 2)) + 0.007 * Math.sin(a * 11) * v, y = THREE.MathUtils.lerp(yCo, yVai, v * v) - dai * truoc * v * v;
      return [Math.sin(a) * r, y, Math.cos(a) * r * 0.86];
    }, true));
    this.dat('cape', lat(g), 'chest');
  }
}

const DUNG = {
  k(R) {
    R.de(); R.than([[0.315, 0.14], [0.31, 0.19], [0.25, 0.26], [0.2, 0.38], [0.17, 0.5], [0.175, 0.62], [0.13, 0.7], [0.08, 0.74]]);
    R.tay(0.056); R.choang(0.68, 0.235, 0.05, 0.4); R.khan(0.77, 0.115, 0.61, 0.262, 0.07);
    const c = [0, 0.865, 0]; R.ball('primary', 'head', c, 0.145, { seg: 22, scale: [1, 1.05, 1] }); R.mat(c, 0.147, 0.4, 0.55);
    for (const a of [-1, 1]) R.ball('primary', 'head', [0.115 * a, 0.81, -0.02], 0.075, { scale: [0.75, 1.5, 1], rot: [0, 0, 0.18 * a] });   // tóc hai bên
    for (let i = 0; i < 9; i++) { const u = (i - 4) / 4, L = 0.115 - 0.045 * Math.abs(u); R.ball('primary', 'head', [u * 0.118, 0.8 - L * 0.55, 0.128 - 0.055 * u * u], 0.036, { scale: [0.9, L / 0.05, 0.95], rot: [-0.12, 0, -0.3 * u], seg: 12 }); }
    for (const a of [-1, 1]) R.ball('primary', 'head', [0.045 * a, 0.822, 0.15], 0.034, { scale: [1.5, 0.62, 0.8], rot: [0, 0, -0.35 * a] });   // ria
    const vien = new THREE.OctahedronGeometry(0.05).scale(0.9, 1.15, 0.6).translate(0, 0.6, 0.235); R.dat('trim', vien, 'chest');
    R.vanh(0.935, 0.178, 0.17, 6); R.torus('trim', 'head', [0, 0.952, 0], 0.166, 0.02, { seg: 32, rot: [PI / 2, 0, 0] });
    R.ball('primary', 'head', [0, 0.99, 0], 0.12, { scale: [1, 0.55, 1] });
    R.box('trim', 'head', [0, 1.165, 0], [0.056, 0.23, 0.05]); R.box('trim', 'head', [0, 1.19, 0], [0.18, 0.056, 0.05]);
  },
  q(R) {
    R.de(); R.than([[0.31, 0.14], [0.3, 0.17], [0.23, 0.27], [0.15, 0.42], [0.125, 0.52], [0.15, 0.6], [0.11, 0.67], [0.055, 0.71]]);
    R.tay(0.05, 0.082);
    for (let i = 0; i < 18; i++) { const a = i / 18 * 2 * PI; R.ball('primary', 'chest', [Math.sin(a) * 0.092, 0.7, Math.cos(a) * 0.092], 0.026, { scale: [0.75, 1.25, 1], seg: 8 }); }   // cổ áo xếp
    R.lathe('primary', 'chest', [[0.07, 0.69], [0.13, 0.675], [0.15, 0.645], [0.12, 0.64]], [0, 0, 0], { seg: 26 });
    R.dat('trim', new THREE.OctahedronGeometry(0.028).scale(0.9, 1.2, 0.6).translate(0, 0.625, 0.148), 'chest');
    const c = [0, 0.835, 0]; R.ball('primary', 'head', c, 0.12, { seg: 22, scale: [1, 1.06, 1] }); R.mat(c, 0.122, 0.38, 0.52);
    R.choang(0.9, 0.125, 0.2, 0.31, 1.45);                       // suối tóc phủ lưng
    for (const a of [-1, 1]) R.limb('primary', 'head', [0.108 * a, 0.9, 0.0], [0.15 * a, 0.7, -0.03], 0.036, 0.04, 9);
    const n = 5, y = 0.905, r0 = 0.12, r1 = 0.162, cao = (a) => 0.075 + 0.085 * Math.pow(Math.abs(Math.cos(a * n / 2)), 1.5);
    const mat = (k) => luoi(60, 6, (u, v) => { const a = u * 2 * PI, r = THREE.MathUtils.lerp(r0, r1, Math.pow(v, 1.3)) - k; return [Math.sin(a) * r, y + v * cao(a), Math.cos(a) * r]; }, true);
    R.dat('trim', mat(0), 'head'); R.dat('trim', lat(mat(0.014)), 'head');
    R.torus('trim', 'head', [0, y + 0.006, 0], r0 + 0.006, 0.013, { seg: 30, rot: [PI / 2, 0, 0] });
    for (let i = 0; i < n; i++) { const a = i / n * 2 * PI; R.ball('trim', 'head', [Math.sin(a) * r1, y + 0.178, Math.cos(a) * r1], 0.026, { seg: 11 }); }
    R.ball('primary', 'head', [0, 0.93, 0], 0.105, { scale: [1, 0.6, 1] });
  },
  b(R) {
    R.de(); R.than([[0.31, 0.14], [0.3, 0.17], [0.235, 0.26], [0.17, 0.4], [0.145, 0.52], [0.155, 0.6], [0.11, 0.67], [0.07, 0.7]]);
    R.tay(0.05); R.choang(0.64, 0.215, 0.07, 0.385, 1.5); R.khan(0.71, 0.1, 0.575, 0.24, 0.03);
    R.lathe('cape', 'chest', [[0.09, 0.66], [0.118, 0.68], [0.142, 0.755], [0.15, 0.762], [0.15, 0.748], [0.13, 0.69], [0.125, 0.66]], [0, 0, 0], { seg: 26 });
    for (const x of [-0.055, 0, 0.055]) R.ball('trim', 'chest', [x, 0.585 + Math.abs(x) * 0.25, 0.212 - Math.abs(x) * 0.25], x ? 0.015 : 0.02, { seg: 9 });
    const c = [0, 0.8, 0]; R.ball('primary', 'head', c, 0.118, { seg: 22 }); R.mat(c, 0.12, 0.36, 0.5);
    // mũ giám mục: phồng ở giữa, chóp nhọn lệch về sau; đường rãnh vàng chạy chéo từ gáy vòng lên chóp
    const ho = new THREE.CatmullRomCurve3([[0.118, 0], [0.142, 0.05], [0.152, 0.12], [0.13, 0.22], [0.072, 0.31], [0.012, 0.36]].map(([r, h]) => V(r, h, 0)));
    const mu = (a, v, phong = 0) => { const p = ho.getPoint(v), r = p.x + phong; return V(Math.sin(a) * r, 0.848 + p.y, Math.cos(a) * r * 0.92 - 0.05 * v * v); };
    R.dat('primary', luoi(30, 18, (u, v) => mu(u * 2 * PI, v).toArray(), true), 'head');
    R.dat('trim', ong(Array.from({ length: 12 }, (_, i) => mu(-1.75 + 2.35 * Math.sin(i / 11 * PI / 2), 0.03 + 0.95 * i / 11, 0.003)), 0.018, 40), 'head');
    R.dat('trim', ong(Array.from({ length: 25 }, (_, i) => mu(i / 24 * 2 * PI, 0.012, 0.002)), 0.017, 48), 'head');
  },
  n(R) {
    R.de(); R.than([[0.31, 0.14], [0.3, 0.17], [0.23, 0.25], [0.165, 0.34], [0.15, 0.42], [0.158, 0.5], [0.125, 0.57], [0.1, 0.6]]);
    R.tay(0.05, 0.08);
    R.dat('trim', ong(Array.from({ length: 25 }, (_, i) => { const a = i / 24 * 2 * PI; return V(Math.sin(a) * 0.137, 0.555 - 0.05 * Math.pow(Math.max(0, Math.cos(a)), 3), Math.cos(a) * 0.137); }), 0.0095, 48), 'chest');
    R.dat('primary', uon([[0.5, -0.01, 0.12, 0.13], [0.62, -0.02, 0.115, 0.135], [0.76, -0.035, 0.098, 0.12], [0.9, -0.01, 0.088, 0.108], [1.0, 0.045, 0.08, 0.09], [1.03, 0.09, 0.05, 0.05]]), 'head');   // cổ
    R.dat('primary', uon([[1.035, -0.0, 0.05, 0.05], [1.0, 0.045, 0.088, 0.095], [0.95, 0.12, 0.082, 0.088], [0.885, 0.2, 0.062, 0.064], [0.835, 0.262, 0.06, 0.058], [0.81, 0.295, 0.045, 0.042]]), 'head');   // đầu
    R.ball('primary', 'head', [0, 0.935, 0.07], 0.075, { scale: [1.12, 1.1, 1.1] });                 // má
    for (const a of [-1, 1]) {
      R.add('primary', new THREE.ConeGeometry(0.03, 0.115, 9), 'head', { pos: [0.044 * a, 1.095, 0.005], rot: [-0.12, 0, -0.16 * a], scale: [1, 1, 0.62] });
      R.ball('slit', 'head', [0.08 * a, 0.985, 0.095], 0.0215, { scale: [0.6, 1, 1.15] }); R.ball('glow', 'head', [0.092 * a, 0.99, 0.101], 0.0085, { seg: 7 });
      R.ball('slit', 'head', [0.045 * a, 0.845, 0.285], 0.0125, { scale: [0.7, 1.3, 1] });
      R.dat('trim', ong([V(0.09 * a, 1.0, 0.02), V(0.098 * a, 0.93, 0.03), V(0.085 * a, 0.875, 0.06)], 0.0085, 12), 'head');
      R.dat('trim', ong([V(0.097 * a, 0.945, 0.03), V(0.086 * a, 0.91, 0.13), V(0.068 * a, 0.865, 0.2)], 0.0085, 14), 'head');
      R.ball('trim', 'head', [0.098 * a, 0.945, 0.03], 0.017, { seg: 9 }); R.ball('trim', 'head', [0.07 * a, 0.865, 0.2], 0.0165, { seg: 9 });
    }
    { const T = V(0, -0.74, 0.67).normalize(), q = new THREE.Quaternion().setFromUnitVectors(V(0, 0, 1), T); R.dat('trim', new THREE.TorusGeometry(0.0665, 0.0085, 7, 26).applyQuaternion(q).translate(0, 0.872, 0.213), 'head'); }
    for (let i = 0; i < 8; i++) {                                 // bờm: từng lọn cuộn ra sau
      const v = i / 7, y = 1.075 - 0.46 * v, z = -0.045 - 0.105 * Math.sin(v * 2.1 + 0.35);
      for (const a of [-1, 1]) R.ball('mane', 'head', [0.022 * a, y, z], 0.05, { scale: [0.72, 0.62, 1.5], rot: [-0.55 - 0.35 * v, 0.3 * a, 0], seg: 10 });
    }
    R.ball('mane', 'head', [0, 1.07, 0.045], 0.036, { scale: [0.8, 0.6, 1.7], rot: [0.55, 0, 0], seg: 10 });
  },
  r(R) {
    R.de(); R.than([[0.31, 0.14], [0.3, 0.17], [0.262, 0.24], [0.228, 0.38], [0.21, 0.55], [0.202, 0.72], [0.2, 0.86], [0.19, 0.89]], 34);
    R.tay(0.054, 0.08);
    // mặt tháp là hình trụ: khe mắt là dải cong ôm mặt trụ, có gờ quanh khe
    const r = 0.204, k = 0.78, y0 = 0.75, y1 = 0.825;
    R.dat('slit', luoi(20, 1, (u, v) => { const a = (u - 0.5) * 2 * k; return [Math.sin(a) * (r + 0.004), y0 + (y1 - y0) * v, Math.cos(a) * (r + 0.004)]; }), 'chest');
    const vien = []; for (let i = 0; i <= 12; i++) { const a = -k + 2 * k * i / 12; vien.push(V(Math.sin(a) * (r + 0.004), y1, Math.cos(a) * (r + 0.004))); } for (let i = 12; i >= 0; i--) { const a = -k + 2 * k * i / 12; vien.push(V(Math.sin(a) * (r + 0.004), y0, Math.cos(a) * (r + 0.004))); } vien.push(vien[0].clone());
    R.dat('primary', ong(vien, 0.0095, 80), 'chest');
    for (const a of [-0.32, 0.32]) R.ball('glow', 'chest', [Math.sin(a) * (r + 0.005), (y0 + y1) / 2, Math.cos(a) * (r + 0.005)], 0.0155, { seg: 9 });
    R.vanh(0.87, 0.258, 0.19, 7, 'chest'); R.torus('trim', 'chest', [0, 0.885, 0], 0.238, 0.0105, { seg: 38, rot: [PI / 2, 0, 0] });
  },
  p(R) {
    R.de(); R.than([[0.31, 0.14], [0.295, 0.17], [0.215, 0.25], [0.15, 0.33], [0.135, 0.4], [0.145, 0.46], [0.11, 0.52], [0.075, 0.54]]);
    R.tay(0.05, 0.08);
    R.lathe('primary', 'chest', [[0.07, 0.545], [0.125, 0.53], [0.145, 0.5], [0.12, 0.49]], [0, 0, 0], { seg: 24 });
    const c = [0, 0.665, 0], r = 0.152; R.ball('primary', 'head', c, r, { seg: 24 }); R.mat(c, r, 0.41, 0.56, 1.05);
    // tấm che mặt lật lên: dải cong nhọn ở mũi, bốn khe thở, chốt vàng hai bên
    const M = new THREE.Matrix4().makeRotationX(-0.42).setPosition(...c);
    const che = (u, v, p = 0) => { const a = (u - 0.5) * 2 * 1.62, mui = Math.pow(Math.max(0, Math.cos(a)), 2.2), rr = r + 0.014 + p + 0.052 * mui; return [Math.sin(a) * rr, (0.012 + (0.05 + 0.055 * Math.max(0, Math.cos(a))) * (v * 2 - 1)) + 0.022, Math.cos(a) * rr]; };
    R.dat('primary', luoi(34, 6, (u, v) => che(u, v)).applyMatrix4(M), 'head'); R.dat('primary', lat(luoi(34, 6, (u, v) => che(u, v, -0.012))).applyMatrix4(M), 'head');
    for (const v of [0, 1]) R.dat('trim', ong(Array.from({ length: 21 }, (_, i) => V(...che(i / 20, v, 0))), 0.0085, 44).applyMatrix4(M), 'head');
    for (const x of [-0.42, -0.14, 0.14, 0.42]) { const u = 0.5 + x / 3.24; R.dat('slit', luoi(3, 4, (a, v) => che(u + (a - 0.5) * 0.035, 0.24 + 0.52 * v, 0.0025)).applyMatrix4(M), 'head'); }
    for (const a of [-1, 1]) R.ball('trim', 'head', [0.166 * a, 0.672, 0], 0.021, { seg: 9 });
  },
};

// Bản 2: đế và váy thu nhỏ, vai nở ra, để từ trên cao thấy dáng người đội mũ chứ không phải một chiếc đĩa tròn (QA QL03 lần 3).
function dangNguoi(R) {
  for (const gs of Object.values(R.parts)) for (const g of gs) {
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { const y = p.getY(i), k = THREE.MathUtils.lerp(0.8, 1.13, THREE.MathUtils.smoothstep(y, 0.12, 0.46)) * THREE.MathUtils.lerp(1, 1 / 1.13, THREE.MathUtils.smoothstep(y, R.K.head - 0.06, R.K.head + 0.04)); p.setX(i, p.getX(i) * k); p.setZ(i, p.getZ(i) * k); }
    p.needsUpdate = true;   // giữ pháp tuyến cũ: tính lại thì hở đường nối của khối tiện
  }
}

// Bàn đấu (không phải mở màn): thêm dấu nhận quân đọc được ở cỡ 45 điểm ảnh. QA WCL059: Vua và Hậu khó phân biệt, Tốt hai bên cùng hình.
const THEM = {
  k(R) {                                                         // thập tự to và dày, hai đầu loe
    R.box('trim', 'head', [0, 1.175, 0], [0.08, 0.26, 0.07]); R.box('trim', 'head', [0, 1.2, 0], [0.25, 0.078, 0.07]);
    for (const a of [-1, 1]) R.box('trim', 'head', [0.128 * a, 1.2, 0], [0.036, 0.12, 0.075]);
    R.box('trim', 'head', [0, 1.305, 0], [0.12, 0.036, 0.075]);
  },
  q(R) {                                                         // vương miện xoè rộng: bảy tia dài, đầu tia là ngọc
    const y = 0.93; R.torus('trim', 'head', [0, y, 0], 0.152, 0.024, { seg: 34, rot: [PI / 2, 0, 0] });
    for (let i = 0; i < 7; i++) {
      const a = i / 7 * 2 * PI, d = V(Math.sin(a) * 0.5, 1, Math.cos(a) * 0.5).normalize(), q = new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), d);
      R.dat('trim', new THREE.ConeGeometry(0.05, 0.2, 8).applyQuaternion(q).translate(Math.sin(a) * 0.185, y + 0.085, Math.cos(a) * 0.185), 'head');
      R.ball('ngoc', 'head', [Math.sin(a) * 0.228, y + 0.178, Math.cos(a) * 0.228], 0.024, { seg: 10 });
    }
    R.khan(0.7, 0.1, 0.575, 0.235, 0.04);
  },
  r(R, color) {                                                  // tháp canh: hai vòng đai dày và răng thành bọc vàng, đọc ngay ra Xe từ trên cao
    R.torus('trim', 'chest', [0, 0.885, 0], 0.246, 0.024, { seg: 38, rot: [PI / 2, 0, 0] });
    for (let i = 0; i < 7; i++) { const a = PI / 2 + i / 7 * 2 * PI, w = PI / 7 * 0.62; R.dat('trim', khoiCung(0.2, 0.268, 0.045, a - w, a + w).translate(0, 1.062, 0), 'chest'); }
    if (color === 'b') R.lathe('slit', 'chest', [[0.205, 0.972], [0, 0.972]], [0, 0, 0], { seg: 28 });   // lòng tháp tối: thấy rõ là tháp rỗng
  },
  b(R) {                                                         // mũ giám mục: chóp ngọc và thập tự nổi trước mũ
    R.ball('trim', 'head', [0, 1.215, -0.05], 0.036, { seg: 12 });
    R.box('trim', 'head', [0, 0.985, 0.142], [0.034, 0.17, 0.03]); R.box('trim', 'head', [0, 1.0, 0.142], [0.115, 0.034, 0.03]);
  },
  p(R, color) {
    // khiên tròn trên tay trái, viền vàng, núm giữa
    const M = new THREE.Matrix4().compose(V(0.2, 0.36, 0.2), new THREE.Quaternion().setFromEuler(new THREE.Euler(-0.55, 0.55, 0)), V(1, 1, 1));
    R.dat('primary', new THREE.SphereGeometry(0.2, 22, 8, 0, 2 * PI, 0, 0.75).rotateX(PI / 2).translate(0, 0, -0.146).applyMatrix4(M), 'forearm.L');
    R.dat('trim', new THREE.TorusGeometry(0.136, 0.0165, 8, 26).applyMatrix4(M), 'forearm.L'); R.dat('trim', new THREE.SphereGeometry(0.034, 12, 8).translate(0, 0, 0.05).applyMatrix4(M), 'forearm.L');
    if (color === 'w') {                                         // Trắng: mào lông chạy dọc đỉnh mũ
      for (let i = 0; i < 9; i++) { const a = -0.75 + i / 8 * 2.35; R.ball('mane', 'head', [0, 0.665 + Math.cos(a) * 0.185, -Math.sin(a) * 0.185], 0.05, { scale: [0.62, 1.15, 1.15], seg: 9 }); }
    } else {                                                     // Đen: mũ có hai sừng cong và chóp nhọn
      for (const a of [-1, 1]) for (let i = 0; i < 7; i++) { const u = i / 6; R.ball('trim', 'head', [(0.135 + 0.115 * Math.sin(u * 1.5)) * a, 0.72 + 0.2 * u * u + 0.03 * u, 0], 0.04 * (1 - 0.72 * u), { seg: 9 }); }
      R.dat('trim', new THREE.ConeGeometry(0.036, 0.16, 9).translate(0, 0.875, 0), 'head');
    }
  },
};

// Cảnh đánh bản 2 (moi === 2): giáp vai hai lớp, găng tay loe, rãnh tấm giáp quanh váy, sống mũi, gờ mày và mắt xếch.
// Giám khảo QL02, QL03: "tay là ống trơn, mặt chỉ là khoảng đen với hai chấm sáng, thân ít chi tiết giáp".
function giapThem(R) {
  const { vai, khuyu, ban } = R.K.tay, xe = R.type === 'r';
  for (const [s, k] of [['L', 1], ['R', -1]]) {
    const S = V(vai[0] * k, vai[1], vai[2]), E = V(khuyu[0] * k, khuyu[1], khuyu[2]), H = V(ban[0] * k, ban[1] + (xe ? 0.03 * k : 0), ban[2] + (xe ? 0.03 * k : 0));
    [[0.098, 0.0], [0.082, 0.3]].forEach(([r, u], i) => {        // hai lớp chỏm, lớp dưới nhỏ hơn
      const M = new THREE.Matrix4().compose(S.clone().lerp(E, u).add(V(0.014 * k, -0.004, 0)), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, -0.55 * k)), V(1.06, 0.86, 1.08));
      R.dat('primary', new THREE.SphereGeometry(r, 18, 8, 0, 2 * PI, 0, PI * 0.5).applyMatrix4(M), `upperarm.${s}`);
      R.dat('trim', new THREE.TorusGeometry(r, 0.0115 - 0.002 * i, 7, 24).rotateX(PI / 2).applyMatrix4(M), `upperarm.${s}`);
    });
    const d = H.clone().sub(E).normalize(), q = new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), d), loe = new THREE.LatheGeometry([[0.05, 0], [0.079, -0.066], [0.083, -0.062], [0.057, 0.006]].map(([r, y]) => new THREE.Vector2(r, y)), 18);
    R.dat('primary', lat(loe).applyQuaternion(q).translate(...E.clone().lerp(H, 0.84).toArray()), `forearm.${s}`);
    R.dat('trim', new THREE.TorusGeometry(0.08, 0.008, 6, 22).rotateX(PI / 2).applyQuaternion(q).translate(...E.clone().lerp(H, 0.84).addScaledVector(d, -0.063).toArray()), `forearm.${s}`);
    R.ball('trim', `forearm.${s}`, E.clone().toArray(), 0.03, { seg: 9 });
    for (let i = 0; i < 4; i++) { const g = V((i - 1.5) * 0.024, 0, 0).applyQuaternion(q); R.ball('primary', `hand.${s}`, H.clone().addScaledVector(d, 0.045).add(g).add(V(0, 0.018, 0)).toArray(), 0.0185, { seg: 7 }); }   // đốt ngón tay
  }
  for (const y of [0.25]) if (y < R.yDai - 0.03) {   // một rãnh tối và một hàng đinh: ba hàng làm váy giáp rối ở cỡ thật (QA QL03)
    R.torus('slit', y < 0.23 ? 'root' : 'hips', [0, y, 0], R.bk(y) + 0.0005, 0.0055, { seg: 40, rot: [PI / 2, 0, 0] });
    for (let i = 0; i < 8; i++) { const a = i / 8 * 2 * PI, r = R.bk(y - 0.022) + 0.002; R.ball('trim', y < 0.23 ? 'root' : 'hips', [Math.sin(a) * r, y - 0.022, Math.cos(a) * r], 0.0095, { seg: 6 }); }
  }
  R.torus('primary', 'spine', [0, R.yDai + 0.035, 0], R.bk(R.yDai + 0.035) + 0.006, 0.02, { seg: 34, rot: [PI / 2, 0, 0] });   // vòng bụng dày che chỗ gập
  R.ball('trim', 'spine', [0, R.yDai, R.bk(R.yDai) + 0.012], 0.03, { seg: 12, scale: [1.15, 1, 0.5] });
  if (R.type === 'q') {                                          // mặt Hậu: má, môi và hai búi tóc bên thái dương, không còn là mảng tím dưới vương miện
    const [x, y, z] = R.matMui.tam, k = R.matMui.r;
    for (const a of [-1, 1]) R.ball('primary', 'head', [x + 0.052 * a, y - 0.032, z + k * 0.86], 0.034, { seg: 12 });
    R.ball('trim', 'head', [x, y - 0.062, z + k * 0.93], 0.022, { seg: 10, scale: [1.5, 0.62, 0.8] });
  }
  if (R.matMui) {
    const { tam: c, r, y0, y1, rong } = R.matMui, tren = (a, th, k) => V(c[0] + Math.sin(a) * Math.sin(th) * r * k, c[1] + Math.cos(th) * r * k, c[2] + Math.cos(a) * Math.sin(th) * r * k), th = PI * (y0 + y1) / 2;
    R.dat('trim', ong(Array.from({ length: 7 }, (_, i) => tren(0, PI * (y0 - 0.05 + (y1 - y0 + 0.14) * i / 6), 1.06)), 0.0135, 16), 'head');
    R.dat('primary', ong(Array.from({ length: 15 }, (_, i) => { const a = (i / 14 - 0.5) * 2 * rong; return tren(a, PI * (y0 + 0.022 * Math.max(0, 1 - Math.abs(a) * 2.2)), 1.055); }), 0.0175, 34), 'head');
    for (const a of [-0.38, 0.38]) R.ball('glow', 'head', tren(a, th + 0.02, 1.03).toArray(), r * 0.17, { seg: 12, scale: [1.25, 0.62, 0.5], rot: [0, a, 0.42 * Math.sign(a)] });
  }
}

// ---------------------------------------------------------------- vũ khí trong tay phải: gốc ở nắm tay, lưỡi hướng lên +y
function kiem(dai, rong, canCo, thep, vang) {
  const g = new THREE.Group(), L = new THREE.Shape(); L.moveTo(-rong, 0); L.lineTo(-rong * 0.8, dai * 0.84); L.lineTo(0, dai); L.lineTo(rong * 0.8, dai * 0.84); L.lineTo(rong, 0); L.closePath();
  const luoi3 = new THREE.Mesh(new THREE.ExtrudeGeometry(L, { depth: 0.006, bevelEnabled: true, bevelThickness: 0.008, bevelSize: 0.006, bevelSegments: 1 }).translate(0, 0.075, -0.003), thep);
  const can = new THREE.Mesh(new THREE.BoxGeometry(canCo, 0.026, 0.034).translate(0, 0.068, 0), vang), chuoi = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.014, 0.15, 8).translate(0, 0, 0), vang), nam = new THREE.Mesh(new THREE.SphereGeometry(0.026, 10, 8).translate(0, -0.085, 0), vang);
  g.add(luoi3, can, chuoi, nam); return g;
}
const VU_KHI = {
  r: (t, v) => {                                                 // đầu húc: thân gỗ bọc đồng, mũi thép nhọn chĩa tới trước
    const g = new THREE.Group(), th = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.3, 14).rotateX(PI / 2).translate(0, 0, 0.25), v), mui = new THREE.Mesh(new THREE.ConeGeometry(0.095, 0.17, 14).rotateX(PI / 2).translate(0, 0, 0.475), t);
    g.add(th, mui); for (const z of [0.2, 0.37]) g.add(new THREE.Mesh(new THREE.TorusGeometry(0.066, 0.014, 8, 20).translate(0, 0, z), t)); return g;
  },
  p: (t, v) => kiem(0.34, 0.026, 0.13, t, v), q: (t, v) => kiem(0.46, 0.02, 0.13, t, v), k: (t, v) => kiem(0.62, 0.038, 0.2, t, v),
  n: (t, v) => kiem(0.46, 0.028, 0.15, t, v),
  b: (t, v) => {                                                 // gậy phép đầu thép
    const g = new THREE.Group(), can = new THREE.Mesh(new THREE.CylinderGeometry(0.021, 0.021, 0.72, 9).translate(0, 0.17, 0), v), dau = new THREE.Mesh(new THREE.SphereGeometry(0.062, 14, 10).translate(0, 0.56, 0), t); g.add(can, dau);
    for (let i = 0; i < 6; i++) { const a = i / 6 * 2 * PI; g.add(new THREE.Mesh(new THREE.ConeGeometry(0.018, 0.05, 6).rotateX(PI / 2).translate(0, 0, 0.065).rotateY(a).translate(0, 0.56, 0), t)); }
    return g;
  },
};

// ---------------------------------------------------------------- động tác: tượng nặng, bước lắc cả đế; kiếm vung bằng tay phải
// phi = hướng lưỡi: 0 dựng đứng, 1.57 chĩa thẳng tới trước, âm là ngả ra sau
const tayP = (tren, duoi, phi, z = 0) => ({ 'upperarm.R': [tren, 0, z], 'forearm.R': [duoi, 0, 0], 'hand.R': [phi - tren - duoi, 0, 0] });
// thời điểm chạm (phần của cú đánh) khớp ATTACK_IMPACT trong cinematic_engine/broadcast.py: bàn 2D và tiếng động dùng số đó
const CHAM = { p: 0.5, r: 0.52, b: 0.5, q: 0.5, k: 0.52, n: 0.55 };
const danh = (type, moi) => { const c = donGoc(type, moi), I = CHAM[type]; return { ...c, impact: I, keys: c.keys.map(([t, ...k]) => [t <= 0.5 ? t * I / 0.5 : 1 - (1 - t) * (1 - I) / 0.5, ...k]) }; };
// moi: thế đánh của bàn đấu (người đổ tới, lưỡi kiếm nằm ngang chĩa vào nạn nhân); mở màn 10 giây giữ thế đã duyệt
const donGoc = (type, moi) => {
  if (type === 'r') return { name: 'huc', duration: 1, impact: 0.5, keys: [[0, {}], [0.3, { root: [-0.2, 0, 0] }, { root: [0, 0, -0.16] }], [0.5, { root: [0.2, 0, 0], chest: [0.06, 0, 0] }, { root: [0, 0, 0.3] }], [0.62, { root: [0.1, 0, 0] }, { root: [0, 0, 0.2] }], [1, {}, { root: [0, 0, 0] }]] };
  const manh = { p: 0.8, n: 1, b: 0.9, q: 0.8, k: 1.15 }[type];
  const NGANG = 1.5 - 0.26 - 0.42 * manh;                          // người đổ tới bao nhiêu thì bàn tay ngửa lại bấy nhiêu: lưỡi kiếm luôn nằm ngang, chĩa vào nạn nhân
  const len = moi ? [0.28, { ...tayP(-2.1, -0.1, -0.75, -0.25), spine: [-0.24 * manh, -0.45, 0], root: [-0.14, 0, 0], 'upperarm.L': [-0.5, 0, 0.3], 'cape.1': [0.12, 0, 0] }, { root: [0, 0, -0.06] }]
    : [0.28, { ...tayP(-2.1, -0.1, -0.75, -0.25), spine: [-0.14 * manh, -0.35, 0], root: [-0.06, 0, 0], 'upperarm.L': [-0.5, 0, 0.3], 'cape.1': [0.12, 0, 0] }, { root: [0, 0, -0.06] }];
  const bo = moi ? [0.5, { ...tayP(-1.8, 0.25, NGANG - 0.06, 0.1), spine: [0.42 * manh, 0.35, 0], root: [0.26, 0, 0], 'upperarm.L': [0.4, 0, 0.3], 'cape.1': [-0.3, 0, 0], head: [-0.1, 0, 0] }, { root: [0, 0, 0.24] }]
    : [0.5, { ...tayP(-1.05, 0.55, 1.5, 0.1), spine: [0.3 * manh, 0.3, 0], root: [0.1, 0, 0], 'upperarm.L': [0.4, 0, 0.3], 'cape.1': [-0.3, 0, 0], head: [-0.1, 0, 0] }, { root: [0, 0, 0.24] }];
  // bàn đấu: lưỡi kiếm quét hẳn qua phía bên kia rồi giữ lại, từ trên nhìn xuống thấy trọn thanh kiếm bên cạnh người, không khuất trong khối hai quân (QA WCL052 6,8)
  const giu = moi ? [0.6, { ...tayP(-1.75, 0.25, NGANG + 0.02, 0.1), spine: [0.4 * manh, 0.62, 0], root: [0.22, 0, 0], head: [-0.1, -0.3, 0], 'upperarm.L': [0.5, 0, 0.5], 'cape.1': [-0.35, 0, 0] }, { root: [0, 0, 0.2] }]
    : [0.66, { ...tayP(-0.85, 0.5, 1.75, 0.1), spine: [0.26 * manh, 0.25, 0], root: [0.07, 0, 0] }, { root: [0, 0, 0.2] }];
  // bàn đấu: mỗi loại một đòn (QA WCL053, 059: "mọi quân chém cùng một thế"). Tốt đâm thẳng, Tượng bổ chùy, Vua hai tay bổ kiếm;
  // Mã chém ngang, Hậu hai nhát, Xe húc như cũ.
  if (moi && type === 'p') {
    const dam = (tr, sp) => ({ ...tayP(-1.5, 0.02, NGANG, 0.02), spine: [sp * manh, 0.12, 0], root: [tr, 0, 0], 'upperarm.L': [0.7, 0, 0.75], 'cape.1': [-0.35, 0, 0], head: [-0.15, 0, 0] });
    return { name: 'dam', duration: 1, impact: 0.5, keys: [[0, {}], [0.28, { ...tayP(0.75, -1.5, 1.5, -0.1), spine: [-0.2 * manh, -0.5, 0], root: [-0.12, 0, 0], 'upperarm.L': [-0.9, 0, 0.2] }, { root: [0, 0, -0.1] }],
      [0.5, dam(0.24, 0.42), { root: [0, 0, 0.16] }], [0.62, dam(0.26, 0.46), { root: [0, 0, 0.18] }], [0.84, dam(0.24, 0.42), { root: [0, 0, 0.16] }], [1, {}, { root: [0, 0, 0] }]] };
  }
  if (moi && (type === 'b' || type === 'k')) {
    const trai = (x) => type === 'k' ? { 'upperarm.L': [x, 0, -0.55], 'forearm.L': [-0.25, 0, 0] } : { 'upperarm.L': [0.55, 0, 0.6] };
    const bo2 = (up, phi, sp) => ({ ...tayP(up, 0.1, phi, 0.12), spine: [sp * manh, 0.05, 0], root: [0.24, 0, 0], ...trai(up), 'cape.1': [-0.4, 0, 0], head: [-0.1, 0, 0] });
    return { name: 'bo_xuong', duration: 1, impact: 0.5, keys: [[0, {}], [0.28, { ...tayP(-2.95, -0.35, -0.7, 0), spine: [-0.34 * manh, 0, 0], root: [-0.16, 0, 0], ...trai(-2.8), 'cape.1': [0.15, 0, 0] }, { root: [0, 0.05, -0.1] }],
      [0.5, bo2(-1.6, NGANG - 0.02, 0.42), { root: [0, 0, 0.26] }], [0.62, bo2(-1.3, NGANG + 0.22, 0.5), { root: [0, 0, 0.28] }], [0.84, bo2(-1.3, NGANG + 0.22, 0.48), { root: [0, 0, 0.28] }], [1, {}, { root: [0, 0, 0] }]] };
  }
  if (type !== 'q') return { name: 'bo_kiem', duration: 1, impact: 0.5, keys: [[0, {}], len, bo, giu, ...(moi ? [[0.84, giu[1], giu[2]]] : []), [1, {}, { root: [0, 0, 0] }]] };
  // Hậu: hai nhát nhanh, nhát sau quật ngược lên
  return { name: 'hai_nhat', duration: 1, impact: 0.5, keys: [[0, {}], len, bo, [0.6, { ...tayP(-0.6, 0.4, 2.0, 0.5), spine: [0.1, 0.5, 0] }, { root: [0, 0, 0.16] }], [0.72, { ...tayP(-1.5, 0.3, 1.1, -0.5), spine: [0.16, -0.45, 0] }, { root: [0, 0, 0.26] }], [1, {}, { root: [0, 0, 0] }]] };
};
const buoc = (type, k) => type === 'r'
  ? { name: 'lan', duration: 1, loop: true, keys: [0, 0.25, 0.5, 0.75, 1].map((t, i) => [t, { root: [0.012 * (i % 2 ? 1 : -1), 0, 0] }, { root: [0, i % 2 ? 0.008 : 0, 0] }]) }
  : { name: 'buoc_tuong', duration: 1, loop: true, keys: [[0, {}, {}], [0.25, { root: [0.05 * k, 0, 0.085 * k], chest: [0, 0, -0.05 * k], 'upperarm.L': [-0.25, 0, 0], 'upperarm.R': [0.2, 0, 0], 'cape.1': [0.1 * k, 0, 0] }, { root: [0, 0.045 * k, 0] }], [0.5, {}, {}], [0.75, { root: [0.05 * k, 0, -0.085 * k], chest: [0, 0, 0.05 * k], 'upperarm.L': [0.2, 0, 0], 'upperarm.R': [-0.25, 0, 0], 'cape.1': [0.1 * k, 0, 0] }, { root: [0, 0.045 * k, 0] }], [1, {}, {}]] };
const dongTac = (type, moi) => ({
  idle: { name: 'dung', duration: 4, loop: true, keys: [[0, {}], [1.3, { chest: [0.018, 0, 0], head: [0, 0.06, 0], 'cape.1': [0.03, 0, 0] }], [2.7, { chest: [-0.006, 0, 0], head: [0.02, -0.06, 0] }], [4, {}]] },
  walk: buoc(type, 1), run: buoc(type, 1.25), attack: danh(type, moi),
  leap: { name: 'chom', duration: 1, keys: [[0, {}], [0.22, { root: [-0.42, 0, 0], head: [-0.12, 0, 0], 'upperarm.R': [-0.8, 0, 0], 'upperarm.L': [-0.8, 0, 0] }], [0.5, { root: [-0.05, 0, 0], head: [0.1, 0, 0] }], [0.8, { root: [0.26, 0, 0], head: [0.12, 0, 0] }], [1, {}]] },
  react: { name: 'trung_don', duration: 0.6, keys: [[0, {}], [0.15, { chest: [-0.35, 0, 0], head: [-0.3, 0, 0], 'upperarm.L': [-1.3, 0, 0.7], 'upperarm.R': [-1.3, 0, -0.7] }], [0.6, { chest: [-0.25, 0, 0], 'upperarm.L': [-1.0, 0, 0.6], 'upperarm.R': [-1.0, 0, -0.6] }]] },
  defeat: { name: 'nga', duration: 1, keys: [[0, { chest: [-0.25, 0, 0], 'upperarm.L': [-1.0, 0, 0.6], 'upperarm.R': [-1.0, 0, -0.6] }], [1, { chest: [-0.1, 0, 0], head: [-0.2, 0, 0] }]] },
  alert: { name: 'canh_giac', duration: 1, keys: [[0, {}], [0.4, { chest: [-0.08, 0, 0], 'upperarm.L': [-0.5, 0, 0.15], 'upperarm.R': [-0.5, 0, -0.15] }], [1, { chest: [-0.06, 0, 0], 'upperarm.L': [-0.45, 0, 0.1], 'upperarm.R': [-0.45, 0, -0.1] }]] },
  // ba thế cho mở màn 10 giây: xông trận chĩa vũ khí tới, giơ vũ khí lên cao, hai lưỡi thép khoá vào nhau
  xong: { ...buoc(type, 1.5), name: 'xong', keys: buoc(type, 1.5).keys.map(([t, r, o]) => [t, type === 'r' ? r : { ...r, ...tayP(-1.0, 0.1, 0.95, 0.05), spine: [0.16, 0, 0] }, o]) },
  gio: { name: 'gio', duration: 1, keys: [0, 1].map((t) => [t, type === 'r' ? {} : { ...tayP(-2.2, -0.15, -0.25 - 0.08 * t, -0.8), chest: [-0.06, 0, 0] }]) },
  giao: { name: 'giao', duration: 1, keys: [0, 1].map((t) => [t, type === 'r' ? {} : { ...tayP(-1.35, 0.2, 0.62 + 0.06 * t, 0.12), spine: [0.2, 0.2, 0] }, { root: [0, 0, 0.12 + 0.04 * t] }]) },
  yield: { name: 'thua', duration: 1, keys: [[0, {}], [1, { head: [0.35, 0, 0], chest: [0.12, 0, 0] }]] },
  victory: { name: 'thang', duration: 1.2, keys: [[0, {}], [0.6, type === 'r' ? { chest: [-0.08, 0, 0] } : tayP(-2.5, -0.1, 0.1, -0.2)], [1.2, type === 'r' ? { chest: [-0.05, 0, 0] } : tayP(-2.4, -0.1, 0.05, -0.2)]] },
});

// ---------------------------------------------------------------- màu và vật liệu
const MAU = {
  w: { primary: 0xe2d6bf, cape: 0xcdbd9e, mane: 0xd2bf98, trim: 0xf2bd52, slit: 0x080504, glow: 0xffe2a0, blade: 0xe6ecf4 },
  b: { primary: 0x6c5648, cape: 0x5c463a, mane: 0x544034, trim: 0xe0a24a, slit: 0x030202, glow: 0xffc060, blade: 0xd4dce8 },
};
// bàn đấu: Trắng là thép sáng lạnh, Đen là gang xanh đen; khăn vai của Vua đỏ thẫm, của Hậu tím, để nhận ra ngay trên bàn gỗ ấm
const MAU2 = {
  w: { primary: 0xe4e8ee, cape: 0xc3c9d3, mane: 0xb9c4d6, trim: 0xf5bb3c, blade: 0xf2f7ff, ngoc: 0xffffff },
  b: { primary: 0x474c59, cape: 0x343945, mane: 0x2f3440, trim: 0xe58f3a, blade: 0xe4ecf8, ngoc: 0xffd27a },
}, KHAN = { k: 0xb3152c, q: 0x7a35c4 };
const SLOTS2 = ['primary', 'cape', 'mane', 'trim', 'slit', 'glow', 'ngoc'];
const SLOTS = ['primary', 'cape', 'mane', 'trim', 'slit', 'glow'];
// thép rèn: vết búa nhỏ trên mặt giáp, tính từ toạ độ gốc của quân nên không trôi khi quân cử động
function ren(m) {
  m.userData.nong = { value: new THREE.Vector4(0, 0.5, 0.2, 0) };   // chỗ trúng đòn nóng đỏ: x, y, z gốc và độ nóng (0 = nguội)
  m.userData.vai = { value: 0 };   // 1 = vải nhung có nếp gấp (áo Vua, Hậu ở cảnh đánh bản 2)
  m.onBeforeCompile = (s) => {
    s.uniforms.uNong = m.userData.nong; s.uniforms.uVai = m.userData.vai; s.uniforms.uVien = (m.userData.vien ||= { value: new THREE.Color(0, 0, 0) });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vGoc;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvGoc = position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vGoc; uniform vec4 uNong; uniform vec3 uVien; uniform float uVai;')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n{ float nep = 0.5 + 0.5 * sin(atan(vGoc.x, vGoc.z) * 19.0 + 1.6 * sin(vGoc.y * 6.0)); float to = uVai * (0.62 * nep * nep - 0.12); diffuseColor.rgb *= 1.0 - to; totalEmissiveRadiance *= 1.0 - max(0.0, to); }\n{ vec3 d = vGoc - uNong.xyz; float h = uNong.w * min(1.0, 1.35 * exp(-dot(d, d) * 48.0)); diffuseColor.rgb *= 1.0 - 0.92 * min(1.0, h); totalEmissiveRadiance += vec3(1.25, 0.24, 0.02) * h + vec3(0.6, 0.55, 0.2) * h * h * h * h; float w = 1.0 - abs(dot(normalize(normal), normalize(vViewPosition))); totalEmissiveRadiance += uVien * w * w * w; }')
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n{ vec3 q = vGoc * 74.0; q += 1.3 * sin(q.yzx * 0.43); normal = normalize(normal + 0.034 * vec3(sin(q.x + 1.7 * cos(q.y)), sin(q.y + 1.9 * cos(q.z)), sin(q.z + 1.5 * cos(q.x)))); }');
  };
  m.customProgramCacheKey = () => 'thep-ren';
}
function vatLieu(color) {
  const m = {};
  for (const s of [...SLOTS, 'blade']) {
    const kim = s === 'trim' || s === 'blade', toi = s === 'slit' || s === 'glow';
    m[s] = new THREE.MeshStandardMaterial({ color: MAU[color][s], metalness: toi ? 0 : kim ? 0.75 : color === 'w' ? 0.5 : 0.8, roughness: toi ? 0.9 : kim ? 0.26 : color === 'w' ? 0.27 : 0.32,
      envMapIntensity: toi ? 0 : kim ? 1.8 : color === 'w' ? 1.7 : 3.6, side: s === 'cape' || s === 'trim' ? THREE.DoubleSide : THREE.FrontSide });
    if (s === 'blade') { m[s].emissive.set(MAU[color].blade); m[s].emissiveIntensity = 0.7; }
    if (s === 'trim') { m[s].emissive.set(MAU[color].trim); m[s].emissiveIntensity = 0.16; }   // mặt phẳng của thập tự không tối đen khi phản chiếu nền
    m[s].userData.baseEmissive = m[s].emissive.clone();
    if (!toi && !kim) ren(m[s]);
  }
  m.glow.emissive.set(MAU[color].glow); m.glow.emissiveIntensity = 1.6; m.glow.userData.baseEmissive = m.glow.emissive.clone();
  m.cloth = m.primary;
  return m;
}

function vatLieu2(type, color) {
  const m = vatLieu(color), M = MAU2[color];
  m.ngoc = m.trim.clone(); m.ngoc.userData = { baseEmissive: new THREE.Color(M.ngoc) }; m.ngoc.emissive.set(M.ngoc); m.ngoc.emissiveIntensity = 0.35;
  for (const s of ['primary', 'cape', 'mane', 'trim', 'blade', 'ngoc']) m[s].color.set(M[s]);
  for (const s of ['primary', 'mane', 'cape']) m[s].userData.vien = { value: color === 'w' ? new THREE.Color(0.1, 0.12, 0.16) : new THREE.Color(0.62, 0.78, 1.1) };   // viền sáng lạnh tách quân đen khỏi ô gỗ tối
  for (const s of ['primary', 'mane']) Object.assign(m[s], color === 'w' ? { metalness: 0.9, roughness: 0.2, envMapIntensity: 2.3 } : { metalness: 0.9, roughness: 0.24, envMapIntensity: 3.4 });
  if (KHAN[type]) { m.cape.color.set(KHAN[type]); Object.assign(m.cape, { metalness: 0.1, roughness: 0.55, envMapIntensity: 0.8 }); m.cape.emissive.set(KHAN[type]); m.cape.emissiveIntensity = 0.22; m.cape.userData.baseEmissive = m.cape.emissive.clone(); }
  m.trim.emissive.set(M.trim); m.trim.userData.baseEmissive = m.trim.emissive.clone();
  m.cloth = m.primary; return m;
}

export const CAO = { k: 1.26, q: 1.12, b: 1.21, n: 1.15, r: 1.06, p: 0.86 };
// ngả người ra sau một chút: nhìn từ máy đặt cao vẫn thấy khe mắt dưới vành mũ
const NGA = { k: { chest: [-0.1, 0, 0], head: [-0.2, 0, 0] }, q: { chest: [-0.08, 0, 0], head: [-0.22, 0, 0] }, b: { chest: [-0.08, 0, 0], head: [-0.2, 0, 0] }, n: { chest: [-0.05, 0, 0] }, r: { chest: [-0.16, 0, 0] }, p: { chest: [-0.08, 0, 0], head: [-0.2, 0, 0] } };
// bản 2: máy đặt cao 66-71 độ, ngẩng đầu nhiều hơn để thấy mặt chứ không chỉ thấy đỉnh mũ (QA QL03: nhân vật 6,96)
const NGA2 = { k: { chest: [-0.12, 0, 0], head: [-0.42, 0, 0] }, q: { chest: [-0.12, 0, 0], head: [-0.5, 0, 0] }, b: { chest: [-0.12, 0, 0], head: [-0.44, 0, 0] }, n: { chest: [-0.1, 0, 0], head: [-0.12, 0, 0] }, r: { chest: [-0.24, 0, 0] }, p: { chest: [-0.12, 0, 0], head: [-0.4, 0, 0] } };
// nhìn từ trên cao vẫn nhận ra vai: Tốt nhỏ hơn hẳn, đầu và mũ của các quân lớn to hơn thân
const CO_LOAI = { p: 0.86, n: 1.02, b: 1.02, r: 1.03, q: 1.05, k: 1.09 }, DAU = { p: 1.05, n: 1.2, b: 1.2, r: 1, q: 1.3, k: 1.24 };
const CO = 1.1;                                                  // cỡ quân trên ô cờ: đế rộng khoảng 0,81 ô
const KHO = {};
// moi: bộ dấu nhận quân và màu thép của bàn đấu; mở màn 10 giây vẫn dùng bản đã duyệt
export function buildSteel(type, color, moi = false) {
  const kho = (KHO[moi ? type + color + (moi === 2 ? '2' : '') : type] ||= (() => { const R = new Tuong(type); DUNG[type](R); if (moi) THEM[type]?.(R, color); if (moi === 2) { giapThem(R); dangNguoi(R); } return R; })());
  const materials = moi ? vatLieu2(type, color) : vatLieu(color), skeleton = kho.buildSkeleton(), mesh = kho.buildMesh(skeleton, materials, moi ? SLOTS2 : SLOTS), meshes = [mesh];
  const object = new THREE.Group(), holder = new THREE.Group(); object.name = color + type; object.add(holder);
  const khung = new THREE.Group(); khung.scale.setScalar(CO * CO_LOAI[type]); khung.add(skeleton.bones[0], mesh); holder.add(khung);
  const bones = Object.fromEntries(skeleton.bones.map((b) => [b.name, b])), rest = Object.fromEntries(skeleton.bones.map((b) => [b.name, b.position.clone()]));
  bones.head.scale.setScalar(DAU[type]);
  let vuKhi = null;
  if (VU_KHI[type]) { vuKhi = VU_KHI[type](materials.blade, materials.trim); vuKhi.visible = false; vuKhi.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.frustumCulled = false; meshes.push(o); } }); (type === 'r' ? bones.chest : bones['hand.R']).add(vuKhi); }
  return { object, holder, skeleton, bones, rest, meshes, materials, net: null, scale: CO, type, color, thep: true, height: CAO[type] * CO * CO_LOAI[type], stance: (moi === 2 ? NGA2 : NGA)[type], clips: dongTac(type, moi), offK: 1, stride: 1, vuKhi, sangTan: 0.22,   // tan đi mà vẫn giữ màu thép
   
    stats: [{ triangles: Math.round(kho.tris), vertices: mesh.geometry.attributes.position.count }] };
}

// k: 0 = cất, 1 = rút hẳn ra khỏi tay áo
// co: độ lớn riêng của bàn đấu (quân đã to lên lúc đánh); mở màn 10 giây giữ cỡ đã duyệt
export const CO_VU_KHI = { r: 1.4, b: 1.45, p: 2.5, n: 1.9, q: 1.9, k: 1.9 };
export function rutVuKhi(ch, k, co = { r: 1.7, b: 2 }[ch.type] ?? 2.5) { if (!ch.vuKhi) return; ch.vuKhi.visible = k > 0.02; ch.vuKhi.scale.setScalar(Math.max(0.02, co * k)); }   // đầu húc của Xe giữ nhỏ để không che nạn nhân

// Một quân đứng yên gộp thành một khối tô màu theo đỉnh, để nhân bản thành cả đạo quân ở xa (InstancedMesh). gian: gộp đỉnh theo ô lưới cho nhẹ.
export function khoiThep(type, color, gian = 0.03) {
  const R = new Tuong(type), ds = []; DUNG[type](R);
  for (const [slot, gs] of Object.entries(R.parts)) for (const g of gs) {
    const p = g.attributes.position, i0 = g.index.array, o = new Map(), pos = [], idx = [], doi = new Int32Array(p.count), c = new THREE.Color(MAU[color][slot]);
    for (let i = 0; i < p.count; i++) { const k = [p.getX(i), p.getY(i), p.getZ(i)].map((x) => Math.round(x / gian)).join(); if (!o.has(k)) { o.set(k, pos.length / 3); pos.push(p.getX(i), p.getY(i), p.getZ(i)); } doi[i] = o.get(k); }
    for (let k = 0; k < i0.length; k += 3) { const t = [doi[i0[k]], doi[i0[k + 1]], doi[i0[k + 2]]]; if (t[0] !== t[1] && t[1] !== t[2] && t[0] !== t[2]) idx.push(...t); }
    if (!idx.length) continue;
    const h = new THREE.BufferGeometry(); h.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); h.setAttribute('color', new THREE.Float32BufferAttribute(Array.from({ length: pos.length / 3 }, () => c.toArray()).flat(), 3)); h.setIndex(idx); h.computeVertexNormals(); ds.push(h);
  }
  return mergeGeometries(ds).scale(CO * CO_LOAI[type], CO * CO_LOAI[type], CO * CO_LOAI[type]);
}
