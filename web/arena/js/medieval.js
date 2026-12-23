// Đạo quân trung cổ: sáu loại quân cờ vua thành sáu chiến binh lùn chắc, đọc được cả khi chỉ cao 60 px lẫn khi quay cận.
// Tốt = bộ binh mũ vành + khiên + giáo · Xe = tháp thành có lính gác cầm búa · Mã = kỵ sĩ cưỡi ngựa phủ giáp, cầm thương
// Tượng = giám mục mũ nhọn + gậy móc · Hậu = nữ hoàng váy rộng, vương miện, gươm · Vua = râu dài, mũ miện chữ thập, đại kiếm
// Màu giữ như quân tượng chủ repo đã chọn: Trắng ngà + vàng, Đen than + bạc. Hình học tự viết, không dùng lưới ngoài.
//
// Mọi khối được dựng ở "tư thế đứng" (STANCE) nên vũ khí nằm đúng chỗ khi quân đứng yên; Nan tự đổi về tư thế gốc của xương.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { RigBuilder } from './rig.js';
import { muscleLimb as bapThit, capeGeometry } from './sculpt.js';
import { CLIPS } from './clips.js';

const PI = Math.PI;
const V3 = (p) => new THREE.Vector3(...p);
// muscleLimb cho mặt quay vào trong; đảo lại để không lộ nét viền ở giữa khối
const muscleLimb = (...a) => { const g = bapThit(...a), i = g.index.array, n = g.attributes.normal.array; for (let k = 0; k < i.length; k += 3) [i[k], i[k + 1]] = [i[k + 1], i[k]]; for (let k = 0; k < n.length; k++) n[k] = -n[k]; return g; };

// ---------------------------------------------------------------- xương: cùng tên với rig.js nên dùng chung mọi động tác
// k = cỡ thân trên so với quân thường (lính gác trên mặt tháp nhỏ hơn để lộ rõ tháp)
const than = (hong, k = 1) => [
  ['root', null, [0, 0, 0]], ['hips', 'root', [0, hong, 0]], ['spine', 'hips', [0, 0.08, 0]], ['chest', 'spine', [0, 0.16, 0]],
  ['neck', 'chest', [0, 0.2, 0]], ['head', 'neck', [0, 0.06, 0]],
  ['shoulder.L', 'chest', [0.12, 0.12, 0]], ['upperarm.L', 'shoulder.L', [0.13, 0, 0]], ['forearm.L', 'upperarm.L', [0.03, -0.18, 0]], ['hand.L', 'forearm.L', [0, -0.17, 0]],
  ['shoulder.R', 'chest', [-0.12, 0.12, 0]], ['upperarm.R', 'shoulder.R', [-0.13, 0, 0]], ['forearm.R', 'upperarm.R', [-0.03, -0.18, 0]], ['hand.R', 'forearm.R', [0, -0.17, 0]],
  ['thigh.L', 'hips', [0.11, -0.02, 0]], ['shin.L', 'thigh.L', [0, -0.2, 0]], ['foot.L', 'shin.L', [0, -0.2, 0]],
  ['thigh.R', 'hips', [-0.11, -0.02, 0]], ['shin.R', 'thigh.R', [0, -0.2, 0]], ['foot.R', 'shin.R', [0, -0.2, 0]],
  ['cape.1', 'chest', [0, 0.14, -0.15]], ['cape.2', 'cape.1', [0, -0.36, -0.03]],
].map(([n, p, o]) => [n, p, n === 'hips' ? o : o.map((x) => x * k)]);
const KY_SI = [
  ['root', null, [0, 0, 0]], ['horse.body', 'root', [0, 0.56, 0]], ['horse.neck', 'horse.body', [0, 0.1, 0.2]], ['horse.head', 'horse.neck', [0, 0.5, 0.17]], ['horse.tail', 'horse.body', [0, 0.1, -0.34]],
  ['leg.FL.u', 'horse.body', [0.13, -0.08, 0.2]], ['leg.FL.l', 'leg.FL.u', [0, -0.23, 0]], ['leg.FR.u', 'horse.body', [-0.13, -0.08, 0.2]], ['leg.FR.l', 'leg.FR.u', [0, -0.23, 0]],
  ['leg.BL.u', 'horse.body', [0.13, -0.08, -0.24]], ['leg.BL.l', 'leg.BL.u', [0, -0.23, 0]], ['leg.BR.u', 'horse.body', [-0.13, -0.08, -0.24]], ['leg.BR.l', 'leg.BR.u', [0, -0.23, 0]],
  ['saddle', 'horse.body', [0, 0.19, -0.13]], ['hips', 'saddle', [0, 0.03, 0]], ['spine', 'hips', [0, 0.06, 0]], ['chest', 'spine', [0, 0.12, 0]], ['neck', 'chest', [0, 0.15, 0]], ['head', 'neck', [0, 0.04, 0]],
  ['shoulder.L', 'chest', [0.09, 0.09, 0]], ['upperarm.L', 'shoulder.L', [0.1, 0, 0]], ['forearm.L', 'upperarm.L', [0.02, -0.14, 0]], ['hand.L', 'forearm.L', [0, -0.13, 0]],
  ['shoulder.R', 'chest', [-0.09, 0.09, 0]], ['upperarm.R', 'shoulder.R', [-0.1, 0, 0]], ['forearm.R', 'upperarm.R', [-0.02, -0.14, 0]], ['hand.R', 'forearm.R', [0, -0.13, 0]],
  ['thigh.L', 'hips', [0.1, 0, 0]], ['shin.L', 'thigh.L', [0.12, -0.08, 0.12]], ['thigh.R', 'hips', [-0.1, 0, 0]], ['shin.R', 'thigh.R', [-0.12, -0.08, 0.12]],
  ['cape.1', 'chest', [0, 0.1, -0.12]], ['cape.2', 'cape.1', [0, -0.28, -0.05]],
];
const XUONG = { p: than(0.46), r: than(0.88, 0.76), b: than(0.46), q: than(0.46), k: than(0.48), n: KY_SI };

export const STANCE = {
  p: { 'upperarm.R': [-0.3, 0, -0.3], 'forearm.R': [-0.95, 0, 0], 'upperarm.L': [-0.45, 0, 0.25], 'forearm.L': [-1.1, 0, 0], 'thigh.L': [0, 0, 0.08], 'thigh.R': [0, 0, -0.08] },
  r: { 'upperarm.R': [-0.4, 0, -0.55], 'forearm.R': [-1.2, 0, 0], 'upperarm.L': [-0.5, 0, 0.6], 'forearm.L': [-0.9, 0, 0] },
  b: { 'upperarm.R': [-0.35, 0, -0.45], 'forearm.R': [-1.0, 0, 0], 'upperarm.L': [-0.7, 0, 0.25], 'forearm.L': [-1.3, 0, 0] },
  q: { 'upperarm.R': [-0.3, 0, -0.5], 'forearm.R': [-1.0, 0, 0], 'upperarm.L': [-0.1, 0, 0.55], 'forearm.L': [-0.5, 0, 0] },
  k: { 'upperarm.R': [-0.35, 0, -0.5], 'forearm.R': [-1.05, 0, 0], 'upperarm.L': [-0.5, 0, 0.45], 'forearm.L': [-1.2, 0, 0], 'thigh.L': [0, 0, 0.08], 'thigh.R': [0, 0, -0.08] },
  n: { 'upperarm.R': [-0.3, 0, -0.45], 'forearm.R': [-1.0, 0, 0], 'upperarm.L': [-0.45, 0, 0.3], 'forearm.L': [-0.9, 0, 0] },
};

// ---------------------------------------------------------------- động tác riêng của vũ khí dài
// `phi` = góc vũ khí so với lúc đứng yên: 0 giữ nguyên hướng, 1.57 chĩa thẳng tới trước, âm là ngả ra sau lưng.
const tong = (type) => ['upperarm.R', 'forearm.R'].reduce((s, b) => s + STANCE[type][b][0], 0);
const tay = (type, tren, duoi, phi, z = 0.1) => ({
  'upperarm.R': [tren - STANCE[type]['upperarm.R'][0], 0, z], 'forearm.R': [duoi - STANCE[type]['forearm.R'][0], 0, 0], 'hand.R': [tong(type) + phi - tren - duoi, 0, 0],
});
const buoc = (k) => ({ 'thigh.L': [-0.7 * k, 0, 0], 'shin.L': [0.65 * k, 0, 0], 'thigh.R': [0.5 * k, 0, 0] });
const don = (name, impact, type, lay, danh, theo) => ({ name, duration: 1.0, impact, keys: [
  [0, {}],
  [impact - 0.18, { ...tay(type, ...lay.tay), spine: lay.lung, head: [-0.1, 0, 0], ...(lay.them || {}) }, { hips: lay.hong || [0, 0.02, -0.08] }],
  [impact, { ...tay(type, ...danh.tay), spine: danh.lung, ...buoc(1), ...(danh.them || {}) }, { hips: danh.hong || [0, -0.1, 0.3] }],
  [impact + 0.2, { ...tay(type, ...(theo || danh.tay)), spine: danh.lung.map((x) => x * 0.8), ...buoc(0.8), ...(danh.them || {}) }, { hips: (danh.hong || [0, -0.1, 0.3]).map((x) => x * 0.8) }],
  [1.0, {}, { hips: [0, 0, 0] }],
] });
const ngua = CLIPS.attack.n;
const TAN_CONG = {
  p: don('dam_giao', 0.5, 'p', { tay: [0.55, -1.7, 1.4], lung: [0, -0.4, 0] }, { tay: [-1.35, -0.1, 1.35], lung: [0.25, 0.35, 0] }),
  r: don('bo_bua', 0.52, 'r', { tay: [-2.8, -0.5, -0.7, 0.3], lung: [-0.25, 0, 0], hong: [0, 0.05, -0.08] }, { tay: [-1.0, -0.1, 1.95, 0.25], lung: [0.5, 0.1, 0], hong: [0, -0.02, 0.22] }),
  b: don('phep_gay', 0.5, 'b', { tay: [-2.5, -0.3, -0.1, 0.3], lung: [-0.2, 0, 0], them: { 'upperarm.L': [-1.2, 0, 0.4] } }, { tay: [-1.5, -0.1, 0.85, 0.25], lung: [0.25, 0, 0], hong: [0, 0, 0.14], them: { 'upperarm.L': [-0.9, 0, 0.5] } }),
  q: don('kiem_hau', 0.5, 'q', { tay: [-1.7, -0.9, -0.3, 0.1], lung: [0, -0.8, 0] }, { tay: [-1.45, -0.1, 1.15, 0.35], lung: [0.25, 0.5, 0], hong: [0, 0, 0.3], them: { 'upperarm.L': [0.4, 0, 0.5] } }),
  k: don('dai_kiem', 0.52, 'k', { tay: [-2.8, -0.6, -0.8, 0.35], lung: [-0.2, -0.3, 0], hong: [0, 0.04, -0.08] }, { tay: [-1.1, -0.1, 1.8, 0.35], lung: [0.4, 0.3, 0] }),
  // ngựa chồm rồi lao tới, thương hạ ngang ngực
  n: { ...ngua, name: 'xong_thuong', keys: ngua.keys.map(([t, r, o], i) => [t, i === 0 || i === ngua.keys.length - 1 ? r : { ...r, ...tay('n', ...[null, [0.1, -1.2, 1.75], [-0.75, -0.9, 0.95], [-0.65, -0.9, 1.1]][Math.min(i, 3)]) }, o]) },
};
// tay phải giữ vũ khí dựng đứng khi giơ cao, chĩa tới khi xông trận, chúc xuống khi quỳ
const boSung = (type) => {
  const nguoi = type === 'n' ? CLIPS.horse : CLIPS.human, them = (clip, f) => ({ ...clip, keys: clip.keys.map(([t, r, o], i) => [t, { ...r, ...f(i, clip.keys.length) }, o]) });
  const gio = them(nguoi.victory, (i) => (i ? tay(type, type === 'n' ? -2.3 : -2.6, -0.25, 0, 0.3) : {}));
  const quy = them(nguoi.yield, (i) => (i && type !== 'n' ? tay(type, -0.5, -0.4, 2.5) : {}));
  const xong = type === 'r' ? nguoi.run : them(nguoi.run, () => tay(type, ...({ p: [-0.7, -0.75, 1.25], n: [-0.45, -0.95, 1.3], b: [-0.9, -0.6, 0.7], q: [-1.0, -0.7, 0.9], k: [-1.7, -0.6, 0.35] })[type], 0.15));
  return { victory: gio, yield: quy, xong: { ...xong, name: 'xong_tran' }, gio: { name: 'gio_vu_khi', duration: 1, keys: [[0, tay(type, -2.2, -0.35, 0.55, 0.1)], [1, tay(type, -2.25, -0.35, 0.5, 0.1)]] },
    giao: { name: 'giao_kiem', duration: 1, keys: [0, 1].map((t) => [t, { ...tay(type, -1.5, -0.15, 0.62 - 0.06 * t, 0.12), spine: [0.22, 0.25, 0], ...buoc(0.7) }, { hips: [0, -0.05, 0.16 + 0.04 * t] }]) }, attack: TAN_CONG[type] };
};
const BO_CLIP = {}; for (const type of Object.keys(STANCE)) BO_CLIP[type] = boSung(type);

// ---------------------------------------------------------------- màu
export const MAU = {
  w: { primary: 0xe9a01c, secondary: 0xf3eee4, cloth: 0xfffaf0, cape: 0xf6ead0, dark: 0x6a4526, wood: 0x9c6b36, skin: 0xf2bf97, hair: 0xc78d42, hide: 0xfaf4e9, mane: 0xe3ae52, blade: 0xeaf1f8, stone: 0xf2e8d3, mach: 0xc4ae82, fur: 0xffffff, eye: 0x24170d, slit: 0x2a1c10, glow: 0xffc860, net: 0x3a2814 },
  b: { primary: 0xc3cad6, secondary: 0x2b2e39, cloth: 0x1b1c24, cape: 0x272a37, dark: 0x101117, wood: 0x4c4550, skin: 0xe0aa82, hair: 0x15151b, hide: 0x20222b, mane: 0x98a1b3, blade: 0xe4ebf5, stone: 0x2c2f3a, mach: 0x565c6e, fur: 0xb8c0ce, eye: 0x0c0c10, slit: 0x050508, glow: 0x9fc4ee, net: 0xd5dbe6 },
};
const SLOTS = ['primary', 'secondary', 'cloth', 'cape', 'dark', 'wood', 'skin', 'hair', 'hide', 'mane', 'blade', 'stone', 'mach', 'fur', 'eye', 'slit', 'glow'];
const KIM = { primary: 1, secondary: 1, blade: 1 };
function vatLieu(color, gan) {
  const m = {};
  for (const s of SLOTS) {
    const k = KIM[s];
    m[s] = new THREE.MeshStandardMaterial({ color: MAU[color][s], roughness: gan ? (k ? 0.3 : 0.82) : (k ? 0.42 : 0.6), metalness: k ? (gan ? 0.35 : 0.12) : 0, side: s === 'cape' ? THREE.DoubleSide : THREE.FrontSide,
      envMapIntensity: gan ? (k ? 1.5 : 0.5) : 0.35 });
    if (gan && s === 'secondary') m[s].metalness = color === 'w' ? 0.18 : 0.6;
    if (gan && s === 'blade') m[s].metalness = 0.6;
    // bàn nhỏ: bù sáng nhẹ để quân Trắng không xám trong bối cảnh tối
    if (!gan && color === 'w' && !['eye', 'slit', 'dark', 'wood', 'mach'].includes(s)) { m[s].emissive.set(MAU.w[s]); m[s].emissiveIntensity = s === 'primary' ? 0.22 : 0.26; }
    if (!gan && color === 'b' && ['primary', 'blade', 'mane'].includes(s)) { m[s].emissive.set(MAU.b[s]); m[s].emissiveIntensity = 0.24; }   // bạc giữ màu bạc dưới đèn vàng
    m[s].userData.baseEmissive = m[s].emissive.clone();
  }
  m.glow.emissive.set(MAU[color].glow); m.glow.emissiveIntensity = 0.7; m.glow.userData.baseEmissive = m.glow.emissive.clone();
  return m;
}

// ---------------------------------------------------------------- dựng khối ở tư thế đứng, đổi về tư thế gốc của xương
class Nan extends RigBuilder {
  constructor(type, detail, gan, tinh = false) {        // tinh: khối tĩnh, giữ luôn tư thế đứng
    super(XUONG[type], detail); this.gan = gan;
    this.doi = {}; this.j = {}; this.net = []; this.nho = false;
    const W = {}, e = new THREE.Euler();
    for (const [n, p, o] of XUONG[type]) {
      const L = new THREE.Matrix4().compose(V3(o), new THREE.Quaternion().setFromEuler(e.set(...(STANCE[type][n] || [0, 0, 0]))), new THREE.Vector3(1, 1, 1));
      W[n] = p ? W[p].clone().multiply(L) : L;
      this.doi[n] = tinh ? new THREE.Matrix4() : new THREE.Matrix4().makeTranslation(this.world[n]).multiply(W[n].clone().invert());
      const v = new THREE.Vector3().setFromMatrixPosition(W[n]); this.j[n] = [v.x, v.y, v.z];
    }
  }
  _push(slot, g, w) { super._push(slot, g, w); if (!this.nho) this.net.push(g); }
  add(slot, g, bone, { pos = [0, 0, 0], rot = [0, 0, 0], scale = [1, 1, 1] } = {}) {
    if (!(bone in this.index)) throw new Error('unknown bone ' + bone);
    g.applyMatrix4(new THREE.Matrix4().compose(V3(pos), new THREE.Quaternion().setFromEuler(new THREE.Euler(...rot)), V3(scale))); g.applyMatrix4(this.doi[bone]);
    const b = this.index[bone]; this._push(slot, g, () => [[b, 1]]); return g;
  }
  limb(slot, bone, a, b, r0, r1, seg = 10) {
    const A = V3(a), B = V3(b), g = new THREE.CylinderGeometry(r1, r0, A.distanceTo(B), this.seg(seg), 1);
    const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), B.clone().sub(A).normalize());
    g.applyMatrix4(new THREE.Matrix4().compose(A.add(B).multiplyScalar(0.5), q, new THREE.Vector3(1, 1, 1))); return this.add(slot, g, bone);
  }
  // chi tiết nhỏ: không kẻ nét viền, để nhìn xa không rối
  chi(f) { const c = this.nho; this.nho = true; f(); this.nho = c; }
  // khối tiện: tự đảo chiều đường biên để mặt ngoài luôn quay ra ngoài, dù biên viết từ trên xuống hay dưới lên
  tien(slot, bone, diem, c = [0, 0, 0], seg = 28, scale = [1, 1, 1]) {
    const dt = diem.reduce((t, [r, y], i) => { const [r1, y1] = diem[(i + 1) % diem.length]; return t + r * y1 - r1 * y; }, 0);
    return this.lathe(slot, bone, dt < 0 ? [...diem].reverse() : diem, c, { seg, scale });
  }
}
const tam = (shape, day, vat = 0) => { const g = new THREE.ExtrudeGeometry(shape, { depth: day, bevelEnabled: vat > 0, bevelSize: vat, bevelThickness: vat, bevelSegments: 2, curveSegments: 10 }); g.translate(0, 0, -day / 2); return g; };
const vongTron = (n, f) => { for (let i = 0; i < n; i++) f((i / n) * PI * 2, i); };

// ---------------------------------------------------------------- mảnh dùng chung
function chan(R, giap = false) {
  for (const s of ['L', 'R']) {
    const a = R.j['thigh.' + s], b = R.j['shin.' + s], c = R.j['foot.' + s];
    R.limb('cloth', 'thigh.' + s, a, b, 0.105, 0.09, 12);
    R.limb(giap ? 'secondary' : 'dark', 'shin.' + s, [b[0], b[1] + 0.03, b[2]], c, 0.088, 0.078, 12);
    if (giap) R.ball('primary', 'shin.' + s, [b[0], b[1], b[2] + 0.05], 0.066, { seg: 12 });
    R.ball(giap ? 'secondary' : 'dark', 'foot.' + s, [c[0], 0.05, c[2] + 0.05], 0.09, { seg: 14, scale: [0.95, 0.62, 1.5] });
  }
}
function canhTay(R, { r = 0.075, slot = 'cloth', gang = 'dark', vai = null, k = 1 } = {}) {
  for (const s of ['L', 'R']) {
    const a = R.j['upperarm.' + s], b = R.j['forearm.' + s], c = R.j['hand.' + s];
    R.ball(slot, 'upperarm.' + s, a, r * 1.15, { seg: 14 }); R.limb(slot, 'upperarm.' + s, a, b, r * 1.08, r, 12);
    R.ball(slot, 'forearm.' + s, b, r, { seg: 12 }); R.limb(gang === 'secondary' ? 'secondary' : slot, 'forearm.' + s, b, c, r, r * 0.9, 12);
    R.ball(gang === 'secondary' ? 'primary' : gang, 'hand.' + s, c, r * 1.12, { seg: 14 });
    if (vai) { R.ball(vai, 'upperarm.' + s, [a[0] + (s === 'L' ? 0.02 : -0.02), a[1] + 0.03, a[2]], 0.135 * k, { seg: 18, scale: [1.05, 0.8, 1.08] }); R.chi(() => R.torus('primary', 'upperarm.' + s, [a[0] + (s === 'L' ? 0.03 : -0.03), a[1] - 0.02, a[2]], 0.132 * k, 0.018, { seg: 20, rot: [PI / 2, 0, 0] })); }
  }
}
// đầu to, mắt đậm, mày xếch: vẻ mặt đọc được cả khi quay cận
function dau(R, { c = [0, 1.18, 0], r = 0.23, rau = 0, toc = 0, nu = false, mo = false } = {}) {
  const [x, y, z] = c, H = 'head';
  R.limb('skin', 'neck', [0, y - r * 1.25, 0], [0, y - r * 0.5, 0], r * 0.42, r * 0.42, 12);
  R.ball('skin', H, c, r, { seg: 24, scale: [1, 1.02, 0.98] });
  R.chi(() => {
    for (const s of [-1, 1]) {
      R.ball('eye', H, [x + s * r * 0.36, y + r * 0.06, z + r * 0.87], r * 0.135, { seg: 12, scale: [0.85, 1.25, 0.6] });
      R.ball('fur', H, [x + s * r * 0.36 + r * 0.04, y + r * 0.12, z + r * 0.955], r * 0.04, { seg: 8 });
      R.box(nu ? 'eye' : 'hair', H, [x + s * r * 0.37, y + r * (nu ? 0.28 : 0.3), z + r * 0.86], [r * 0.38, r * (nu ? 0.06 : 0.12), r * 0.14], [-0.25, s * 0.35, s * (nu ? 0.08 : 0.32)]);
      R.ball('skin', H, [x + s * r * 0.98, y - r * 0.02, z], r * 0.2, { seg: 10, scale: [0.5, 1, 0.8] });
    }
    R.ball('skin', H, [x, y - r * 0.14, z + r * 0.98], r * (nu ? 0.09 : 0.15), { seg: 10, scale: [0.9, 1, 1] });
    if (nu) R.box('primary', H, [x, y - r * 0.44, z + r * 0.87], [r * 0.24, r * 0.07, r * 0.06], [0.3, 0, 0]);
    else if (!rau) R.box('eye', H, [x, y - r * 0.46, z + r * 0.86], [r * 0.34, r * 0.06, r * 0.05], [0.35, 0, 0]);
  });
  if (rau) {
    R.ball('hair', H, [x, y - r * 0.66, z + r * 0.5], r * 0.66, { seg: 18, scale: [1.12, 0.75 + 0.35 * rau, 0.72] });
    if (rau > 1) R.cone('hair', H, [x, y - r * (1.1 + 0.25 * rau), z + r * 0.62], r * 0.52, r * 1.0, { seg: 16, rot: [PI - 0.12, 0, 0] });
    R.chi(() => { for (const s of [-1, 1]) R.ball('hair', H, [x + s * r * 0.22, y - r * 0.34, z + r * 0.94], r * 0.2, { seg: 12, scale: [1.35, 0.6, 0.7], rot: [0, 0, s * -0.35] }); });
  }
  if (toc) R.ball('hair', H, [x, y + r * 0.1, z - r * 0.16], r * 1.1, { seg: 20 });
  if (mo) R.ball('secondary', H, [x, y + r * 0.02, z - r * 0.18], r * 1.12, { seg: 20 });
  return { x, y, z, r };
}
// khiên nhọn đáy của hiệp sĩ: vành kim loại, chữ thập nổi
function khien(R, bone, c, k, rot, nen = 'cloth') {
  const s = (w) => { const h = new THREE.Shape(); h.moveTo(-0.2 * w, 0.2 * w); h.quadraticCurveTo(0, 0.24 * w, 0.2 * w, 0.2 * w); h.bezierCurveTo(0.21 * w, -0.06 * w, 0.13 * w, -0.2 * w, 0, -0.3 * w); h.bezierCurveTo(-0.13 * w, -0.2 * w, -0.21 * w, -0.06 * w, -0.2 * w, 0.2 * w); return h; };
  const q = new THREE.Euler(...rot), o = (x, y, z) => { const v = new THREE.Vector3(x, y, z).applyEuler(q); return [c[0] + v.x, c[1] + v.y, c[2] + v.z]; };
  R.add('primary', tam(s(1.14 * k), 0.035, 0.012), bone, { pos: c, rot });
  R.chi(() => {
    R.add(nen, tam(s(0.94 * k), 0.05, 0.012), bone, { pos: o(0, 0, 0.012), rot });
    R.add('primary', new THREE.BoxGeometry(0.075 * k, 0.4 * k, 0.03), bone, { pos: o(0, -0.02 * k, 0.045), rot });
    R.add('primary', new THREE.BoxGeometry(0.28 * k, 0.075 * k, 0.03), bone, { pos: o(0, 0.06 * k, 0.045), rot });
  });
}
function luoi(R, bone, c, dai, rong, day = 0.32) {   // lưỡi kiếm/giáo: thon, có sống giữa
  const g = new THREE.LatheGeometry([[0.001, 0], [rong * 0.5, 0.01], [rong * 0.5, dai * 0.72], [0.001, dai]].map(([a, b]) => new THREE.Vector2(a, b)), 4); g.rotateY(PI / 4); g.scale(1, 1, day); g.computeVertexNormals();
  R.add('blade', g, bone, { pos: c });
}
function kiem(R, dai, rong, chan_ = 0.16) {
  const [x, y, z] = R.j['hand.R'], b = 'hand.R';
  R.limb('dark', b, [x, y - 0.12, z], [x, y + 0.1, z], 0.03, 0.03, 10); R.ball('primary', b, [x, y - 0.14, z], 0.05, { seg: 12 });
  R.add('primary', new THREE.CapsuleGeometry(0.03, chan_ * 2, 4, 10).rotateZ(PI / 2), b, { pos: [x, y + 0.12, z] });
  luoi(R, b, [x, y + 0.13, z], dai, rong);
}
function aoChoang(R, rong, dai, dinh) {
  R.addWeighted('cape', capeGeometry(rong, dai, R.detail), (x, y) => {
    const t = Math.min(1, Math.max(0, (dinh - y) / dai));
    return t < 0.4 ? [['chest', 1 - t / 0.4], ['cape.1', t / 0.4]] : [['cape.1', 1 - (t - 0.4) / 0.6], ['cape.2', (t - 0.4) / 0.6]];
  }, { pos: [0, dinh - dai / 2, -0.17] });
}

// ---------------------------------------------------------------- sáu loại quân
function tot(R) {
  chan(R);
  R.tien('cloth', 'hips', [[0.001, 0.52], [0.2, 0.52], [0.25, 0.42], [0.3, 0.27], [0.27, 0.27], [0.2, 0.4]], [0, 0, 0], 26, [1, 1, 0.86]);
  R.tien('cloth', 'chest', [[0.001, 0.5], [0.215, 0.5], [0.23, 0.66], [0.22, 0.82], [0.13, 0.91], [0.001, 0.92]], [0, 0, 0], 26, [1, 1, 0.82]);
  R.chi(() => { R.torus('dark', 'hips', [0, 0.52, 0], 0.222, 0.03, { seg: 26, rot: [PI / 2, 0, 0], scale: [1, 0.86, 1] }); R.box('primary', 'hips', [0, 0.52, 0.2], [0.09, 0.075, 0.03]); R.box('primary', 'chest', [0, 0.72, 0.19], [0.05, 0.22, 0.02]); R.box('primary', 'chest', [0, 0.75, 0.192], [0.17, 0.05, 0.02]); });
  canhTay(R);
  const h = dau(R, { mo: true });
  // mũ vành rộng: dấu nhận ra Tốt khi nhìn từ trên xuống
  R.tien('secondary', 'head', [[0.001, 0.29], [0.1, 0.275], [0.19, 0.2], [0.225, 0.11], [0.235, 0.075], [0.37, 0.0], [0.375, -0.025], [0.24, 0.03], [0.001, 0.05]], [0, h.y + 0.1, -0.02], 34);
  R.chi(() => { R.torus('primary', 'head', [0, h.y + 0.09, -0.02], 0.372, 0.018, { seg: 36, rot: [PI / 2, 0, 0] }); R.torus('primary', 'head', [0, h.y + 0.2, -0.02], 0.226, 0.018, { seg: 30, rot: [PI / 2, 0, 0] }); });
  R.ball('primary', 'head', [0, h.y + 0.395, -0.02], 0.035, { seg: 12 });
  khien(R, 'forearm.L', [0.24, 0.6, 0.33], 1.12, [-0.12, 0.35, 0]);
  const [x, y, z] = R.j['hand.R'];
  R.limb('wood', 'hand.R', [x, 0.03, z], [x, y + 0.92, z], 0.026, 0.024, 10); luoi(R, 'hand.R', [x, y + 0.9, z], 0.34, 0.15); R.ball('primary', 'hand.R', [x, y + 0.9, z], 0.045, { seg: 12 });
}

function xe(R) {
  // thân là tháp thành có cổng, lỗ châu mai và răng thành to; lính gác đội mũ trụ, cầm búa, đứng trên mặt tháp
  R.tien('stone', 'hips', [[0.001, 0.0], [0.41, 0], [0.41, 0.07], [0.365, 0.12], [0.325, 0.5], [0.325, 0.74], [0.41, 0.85], [0.41, 0.96], [0.32, 0.96], [0.32, 0.87], [0.001, 0.87]], [0, 0, 0], 34);
  vongTron(8, (a) => { const b = a + PI / 8, o = [Math.sin(b) * 0.36, 0, Math.cos(b) * 0.36]; R.box('stone', 'hips', [o[0], 1.03, o[2]], [0.19, 0.15, 0.11], [0, b, 0]); R.box('primary', 'hips', [o[0], 1.12, o[2]], [0.2, 0.04, 0.125], [0, b, 0]); });
  R.chi(() => {
    R.torus('primary', 'hips', [0, 0.1, 0], 0.385, 0.024, { seg: 36, rot: [PI / 2, 0, 0] }); R.torus('primary', 'hips', [0, 0.845, 0], 0.41, 0.024, { seg: 36, rot: [PI / 2, 0, 0] });
    const cua = new THREE.Shape(); cua.moveTo(-0.11, 0); cua.lineTo(0.11, 0); cua.lineTo(0.11, 0.2); cua.absarc(0, 0.2, 0.11, 0, PI, false); cua.lineTo(-0.11, 0);
    const vien = new THREE.Shape(); vien.moveTo(-0.15, 0); vien.lineTo(0.15, 0); vien.lineTo(0.15, 0.2); vien.absarc(0, 0.2, 0.15, 0, PI, false); vien.lineTo(-0.15, 0);
    R.add('primary', tam(vien, 0.05), 'hips', { pos: [0, 0.12, 0.338], rot: [-0.11, 0, 0] }); R.add('slit', tam(cua, 0.07), 'hips', { pos: [0, 0.12, 0.34], rot: [-0.11, 0, 0] });
    for (const a of [-1.15, 1.15, 2.5, -2.5, 0]) R.box('slit', 'hips', [Math.sin(a) * 0.325, a === 0 ? 0.64 : 0.55, Math.cos(a) * 0.325], [0.05, a === 0 ? 0.13 : 0.19, 0.03], [0, a, 0]);
    // mạch vữa: các hàng đá xếp so le
    const vo = (y) => (y < 0.5 ? 0.365 - (y - 0.12) * 0.1053 : 0.325);
    [0.2, 0.3, 0.4, 0.5, 0.6, 0.7].forEach((y, i) => { R.torus('mach', 'hips', [0, y, 0], vo(y), 0.0055, { seg: 40, rot: [PI / 2, 0, 0] }); vongTron(11, (a) => { const b = a + (i % 2) * 0.285 + 0.14; R.box('mach', 'hips', [Math.sin(b) * vo(y - 0.05), y - 0.05, Math.cos(b) * vo(y - 0.05)], [0.012, 0.1, 0.012], [0, b, 0]); }); });
  });
  const k = 0.76, y0 = R.j.hips[1], Y = (v) => y0 + v * k;
  R.tien('secondary', 'chest', [[0.001, 0.02], [0.19, 0.02], [0.215, 0.18], [0.21, 0.34], [0.12, 0.42], [0.001, 0.43]].map(([a, b]) => [a * k, Y(b)]), [0, 0, 0], 26, [1, 1, 0.84]);
  R.chi(() => { R.box('primary', 'chest', [0, Y(0.27), 0.185 * k], [0.05 * k, 0.2 * k, 0.02]); R.box('primary', 'chest', [0, Y(0.3), 0.187 * k], [0.16 * k, 0.05 * k, 0.02]); });
  canhTay(R, { r: 0.08 * k, slot: 'secondary', gang: 'secondary', vai: 'secondary', k: 1.05 * k });
  // mũ trụ kín mặt, khe mắt hình chữ thập
  const y = Y(0.65), m = 0.84; R.limb('dark', 'neck', [0, Y(0.4), 0], [0, Y(0.52), 0], 0.08, 0.08, 12);
  R.tien('secondary', 'head', [[0.001, -0.18], [0.185, -0.18], [0.205, -0.02], [0.2, 0.13], [0.165, 0.19], [0.001, 0.205]].map(([a, b]) => [a * m, b * m]), [0, y, 0], 30, [1, 1, 1.05]);
  R.chi(() => {
    for (const s of [-1, 1]) R.box('slit', 'head', [s * 0.085 * m, y + 0.035 * m, 0.196 * m], [0.125 * m, 0.036 * m, 0.05], [0, s * 0.42, 0]);
    R.box('primary', 'head', [0, y - 0.01, 0.214 * m], [0.042 * m, 0.33 * m, 0.025]); for (const [h, r] of [[-0.17, 0.187], [0.14, 0.198]]) R.torus('primary', 'head', [0, y + h * m, 0], r * m, 0.018, { seg: 30, rot: [PI / 2, 0, 0] });
    for (const s of [-1, 1]) for (const n of [0, 1, 2]) R.ball('slit', 'head', [s * (0.06 + n * 0.03) * m, y - (0.07 + (n % 2) * 0.035) * m, (0.2 - n * 0.014) * m], 0.01, { seg: 6 });
  });
  const [x, yy, z] = R.j['hand.R'];
  R.limb('wood', 'hand.R', [x, yy - 0.12, z], [x, yy + 0.4, z], 0.026, 0.024, 10);
  R.add('secondary', new THREE.BoxGeometry(0.15, 0.15, 0.28), 'hand.R', { pos: [x, yy + 0.43, z] });
  R.chi(() => { for (const s of [-1, 1]) R.box('primary', 'hand.R', [x, yy + 0.43, z + s * 0.13], [0.175, 0.175, 0.045]); R.ball('primary', 'hand.R', [x, yy + 0.52, z], 0.036, { seg: 10 }); });
}

function tuong(R) {
  // áo lễ dài chùm chân, áo choàng lễ xòe, dải vai chữ thập
  R.tien('cloth', 'hips', [[0.001, 0.02], [0.33, 0.02], [0.335, 0.07], [0.27, 0.36], [0.215, 0.6], [0.001, 0.62]], [0, 0, 0], 30, [1, 1, 0.9]);
  R.chi(() => R.torus('primary', 'hips', [0, 0.06, 0], 0.332, 0.026, { seg: 36, rot: [PI / 2, 0, 0], scale: [1, 0.9, 1] }));
  R.tien('cape', 'chest', [[0.001, 0.96], [0.12, 0.94], [0.23, 0.84], [0.3, 0.62], [0.345, 0.38], [0.32, 0.37], [0.2, 0.6]], [0, 0, 0], 32, [1, 1, 0.86]);
  R.chi(() => {
    R.torus('primary', 'chest', [0, 0.375, 0], 0.338, 0.024, { seg: 36, rot: [PI / 2, 0, 0], scale: [1, 0.86, 1] });
    R.box('primary', 'chest', [0, 0.62, 0.262], [0.085, 0.5, 0.025], [-0.24, 0, 0]);
    R.box('cape', 'chest', [0, 0.7, 0.258], [0.035, 0.15, 0.025], [-0.24, 0, 0]); R.box('cape', 'chest', [0, 0.73, 0.252], [0.075, 0.032, 0.026], [-0.24, 0, 0]);
  });
  canhTay(R, { r: 0.085, slot: 'cloth', gang: 'skin' });
  const h = dau(R, { rau: 1.5, toc: 1 });
  // mũ giám mục hai lá nhọn: dấu nhận ra Tượng trong cờ vua
  const la = (k) => { const s = new THREE.Shape(); s.moveTo(-0.185 * k, 0); s.bezierCurveTo(-0.24 * k, 0.2, -0.17 * k, 0.4 * k, 0, 0.58 * k); s.bezierCurveTo(0.17 * k, 0.4 * k, 0.24 * k, 0.2, 0.185 * k, 0); s.closePath(); return s; };
  for (const s of [1, -1]) R.add('cloth', tam(la(1), 0.1, 0.03), 'head', { pos: [0, h.y + 0.1, s * 0.065], rot: [s * 0.06, 0, 0] });
  R.tien('primary', 'head', [[0.19, 0.06], [0.238, 0.06], [0.245, 0.15], [0.19, 0.15]], [0, h.y + 0.03, 0], 32, [1, 1, 0.97]);
  R.chi(() => { for (const s of [1, -1]) { R.box('primary', 'head', [0, h.y + 0.36, s * 0.158], [0.055, 0.42, 0.025], [s * 0.06, 0, 0]); R.box('primary', 'head', [0, h.y + 0.38, s * 0.161], [0.2, 0.055, 0.025], [s * 0.06, 0, 0]); } });
  // gậy mục tử đầu móc xoắn
  const [x, y, z] = R.j['hand.R'];
  R.limb('wood', 'hand.R', [x, 0.03, z], [x, y + 0.62, z], 0.026, 0.026, 10); R.ball('primary', 'hand.R', [x, y + 0.62, z], 0.05, { seg: 12 });
  const xoan = []; for (let i = 0; i <= 26; i++) { const a = -PI / 2 + (i / 26) * PI * 2.9, r = 0.165 - 0.115 * (i / 26); xoan.push(new THREE.Vector3(x + 0.02 - Math.sin(a + PI / 2) * -r * 0.0 + Math.cos(a) * r, y + 0.82 + Math.sin(a) * r, z)); }
  R.add('primary', new THREE.TubeGeometry(new THREE.CatmullRomCurve3(xoan), R.seg(46), 0.032, 8, false), 'hand.R');
}

function hau(R) {
  R.tien('cloth', 'hips', [[0.001, 0.02], [0.43, 0.02], [0.435, 0.08], [0.36, 0.24], [0.25, 0.42], [0.17, 0.56], [0.001, 0.57]], [0, 0, 0], 36, [1, 1, 0.96]);
  R.chi(() => {
    R.torus('primary', 'hips', [0, 0.065, 0], 0.432, 0.028, { seg: 44, rot: [PI / 2, 0, 0], scale: [1, 0.96, 1] }); R.torus('primary', 'hips', [0, 0.55, 0], 0.172, 0.026, { seg: 26, rot: [PI / 2, 0, 0] });
    for (const a of [-0.42, 0.42]) R.add('primary', new THREE.BoxGeometry(0.045, 0.5, 0.02), 'hips', { pos: [Math.sin(a) * 0.315, 0.3, Math.cos(a) * 0.3], rot: [-0.49, a, 0] });
    vongTron(12, (a) => R.ball('primary', 'hips', [Math.sin(a + 0.26) * 0.395, 0.17, Math.cos(a + 0.26) * 0.38], 0.026, { seg: 8 }));
  });
  R.tien('secondary', 'chest', [[0.001, 0.54], [0.165, 0.54], [0.2, 0.7], [0.185, 0.82], [0.1, 0.9], [0.001, 0.91]], [0, 0, 0], 26, [1, 1, 0.85]);
  R.chi(() => { R.ball('glow', 'chest', [0, 0.76, 0.17], 0.035, { seg: 12 }); R.torus('primary', 'chest', [0, 0.86, 0], 0.13, 0.02, { seg: 24, rot: [PI / 2, 0, 0] }); });
  canhTay(R, { r: 0.062, slot: 'cloth', gang: 'skin', vai: 'cloth', k: 0.86 });
  const h = dau(R, { nu: true, toc: 1, r: 0.225 });
  // tóc dài xõa sau lưng
  R.add('hair', muscleLimb([0, h.y + 0.02, -0.12], [0, h.y - 0.62, -0.26], 0.21, 0.12, { belly: 0.12, at: 0.4, seg: R.seg(18), flat: 0.55 }), 'head');
  for (const s of [-1, 1]) R.add('hair', muscleLimb([s * 0.17, h.y + 0.02, 0.02], [s * 0.2, h.y - 0.36, 0.05], 0.07, 0.04, { belly: 0.1, seg: R.seg(10) }), 'head');
  // vương miện xòe tám cánh có ngọc
  R.tien('primary', 'head', [[0.19, 0], [0.215, 0], [0.29, 0.17], [0.265, 0.17], [0.19, 0.03]], [0, h.y + 0.16, -0.01], 34);
  vongTron(8, (a) => { const x = Math.sin(a) * 0.275, z = Math.cos(a) * 0.275 - 0.01; R.cone('primary', 'head', [x * 1.03, h.y + 0.375, z * 1.03], 0.062, 0.16, { seg: 8 }); R.ball(a % PI < 0.1 ? 'primary' : 'primary', 'head', [x * 1.08, h.y + 0.475, z * 1.08], 0.05, { seg: 12 }); });
  R.chi(() => R.ball('glow', 'head', [0, h.y + 0.24, 0.245], 0.042, { seg: 12 }));
  R.ball('cape', 'head', [0, h.y + 0.27, -0.01], 0.17, { seg: 18, scale: [1, 0.9, 1] });
  aoChoang(R, 0.52, 0.78, 0.86);
  kiem(R, 0.72, 0.1, 0.11);
}

function vua(R) {
  chan(R, true);
  R.tien('cloth', 'hips', [[0.001, 0.56], [0.22, 0.56], [0.28, 0.4], [0.35, 0.17], [0.32, 0.17], [0.2, 0.42]], [0, 0, 0], 30, [1, 1, 0.9]);
  R.chi(() => { R.torus('primary', 'hips', [0, 0.18, 0], 0.34, 0.026, { seg: 38, rot: [PI / 2, 0, 0], scale: [1, 0.9, 1] }); R.torus('primary', 'hips', [0, 0.55, 0], 0.232, 0.034, { seg: 28, rot: [PI / 2, 0, 0], scale: [1, 0.88, 1] }); R.box('primary', 'hips', [0, 0.36, 0.275], [0.07, 0.36, 0.02], [-0.32, 0, 0]); });
  R.tien('secondary', 'chest', [[0.001, 0.53], [0.225, 0.53], [0.265, 0.7], [0.25, 0.86], [0.14, 0.95], [0.001, 0.96]], [0, 0, 0], 28, [1, 1, 0.84]);
  R.chi(() => { R.box('primary', 'chest', [0, 0.7, 0.215], [0.06, 0.26, 0.025]); R.box('primary', 'chest', [0, 0.74, 0.218], [0.2, 0.06, 0.025]); });
  canhTay(R, { r: 0.085, slot: 'secondary', gang: 'secondary', vai: 'secondary', k: 1.15 });
  R.torus('fur', 'chest', [0, 0.92, -0.01], 0.185, 0.075, { seg: 28, rot: [PI / 2, 0, 0], scale: [1.12, 0.95, 1] });   // cổ áo lông
  R.chi(() => vongTron(9, (a) => { if (Math.cos(a) > -0.5) R.cone('slit', 'chest', [Math.sin(a) * 0.255, 0.925, Math.cos(a) * 0.215], 0.014, 0.05, { seg: 6 }); }));
  const h = dau(R, { c: [0, 1.22, 0.01], r: 0.235, rau: 1.9, toc: 1 });
  // mũ miện kín: vòng vàng có hoa, hai vòm, quả cầu và chữ thập to
  R.tien('primary', 'head', [[0.19, 0], [0.245, 0], [0.265, 0.13], [0.2, 0.13]], [0, h.y + 0.11, 0], 34);
  vongTron(4, (a) => R.box('primary', 'head', [Math.sin(a) * 0.262, h.y + 0.29, Math.cos(a) * 0.262], [0.11, 0.13, 0.05], [0, a, 0]));
  R.ball('cape', 'head', [0, h.y + 0.24, 0], 0.205, { seg: 20, scale: [1, 1.02, 1] });
  for (const a of [0, PI / 2]) R.torus('primary', 'head', [0, h.y + 0.24, 0], 0.222, 0.034, { arc: PI, rot: [0, a, 0], seg: 22 });
  R.ball('primary', 'head', [0, h.y + 0.49, 0], 0.062, { seg: 14 });
  R.box('primary', 'head', [0, h.y + 0.65, 0], [0.075, 0.27, 0.075]); R.box('primary', 'head', [0, h.y + 0.67, 0], [0.23, 0.075, 0.075]);
  R.chi(() => { for (const a of [0, 0.8, -0.8, 1.6, -1.6]) R.ball('glow', 'head', [Math.sin(a) * 0.255, h.y + 0.175, Math.cos(a) * 0.255], 0.03, { seg: 10 }); });
  aoChoang(R, 0.72, 0.86, 0.92);
  kiem(R, 0.95, 0.15, 0.16);
  const [x, y, z] = R.j['hand.L']; R.ball('primary', 'hand.L', [x, y + 0.12, z], 0.085, { seg: 18 }); R.chi(() => { R.box('primary', 'hand.L', [x, y + 0.25, z], [0.03, 0.12, 0.03]); R.box('primary', 'hand.L', [x, y + 0.26, z], [0.09, 0.03, 0.03]); });
}

function ma(R) {
  const B = 'horse.body', N = 'horse.neck', H = 'horse.head', q = (x, y, z) => [x, 1.2 + y, 0.42 + z];
  R.ball('hide', B, [0, 0.58, -0.02], 0.235, { seg: 24, scale: [0.9, 0.92, 1.5] });
  R.add('hide', muscleLimb([0, 0.58, 0.2], [0, 1.16, 0.4], 0.2, 0.15, { belly: 0.06, seg: R.seg(18), flat: 0.95 }).scale(0.85, 1, 1), N);
  // đầu ngựa to, mõm chúc: dấu nhận ra Mã
  R.ball('hide', H, q(0, 0.02, 0), 0.18, { seg: 20, scale: [0.84, 1, 1.05] });
  R.add('hide', muscleLimb(q(0, 0.03, 0.03), q(0, -0.22, 0.34), 0.155, 0.11, { belly: 0.0, seg: R.seg(16) }).scale(0.84, 1, 1), H);
  R.ball('hide', H, q(0, -0.225, 0.345), 0.118, { seg: 16, scale: [0.93, 0.95, 1] });
  for (const s of [-1, 1]) R.cone('hide', H, q(s * 0.085, 0.24, -0.06), 0.055, 0.2, { seg: 10, rot: [-0.2, 0, s * -0.22] });
  R.chi(() => {
    for (const s of [-1, 1]) {
      R.ball('eye', H, q(s * 0.125, 0.02, 0.13), 0.037, { seg: 12, scale: [0.6, 1.1, 1] }); R.ball('fur', H, q(s * 0.144, 0.034, 0.14), 0.011, { seg: 6 });
      R.ball('slit', H, q(s * 0.055, -0.22, 0.452), 0.021, { seg: 8 }); R.limb('primary', H, q(s * 0.138, -0.05, 0.02), q(s * 0.116, -0.19, 0.29), 0.019, 0.019, 8);
    }
    R.torus('primary', H, q(0, -0.145, 0.245), 0.124, 0.022, { seg: 22, rot: [0.68, 0, 0], scale: [0.9, 1.0, 1] });
  });
  // tấm giáp trán ngựa
  R.add('secondary', new THREE.BoxGeometry(0.15, 0.04, 0.32), H, { pos: q(0, 0.045, 0.235), rot: [0.68, 0, 0] }); R.chi(() => R.ball('primary', H, q(0, 0.115, 0.185), 0.045, { seg: 10 }));
  for (let i = 0; i < 9; i++) { const t = i / 8; R.ball('mane', i > 6 ? H : N, [0, 0.78 + t * 0.62, 0.06 + t * 0.24], 0.092, { seg: 10, scale: [0.6, 1.1, 0.9] }); }
  R.ball('mane', H, q(0, 0.2, 0.06), 0.07, { seg: 10, scale: [0.7, 0.8, 1.2] });
  R.add('mane', muscleLimb([0, 0.7, -0.32], [0, 0.28, -0.45], 0.05, 0.075, { belly: 0.5, at: 0.5, seg: R.seg(12) }), 'horse.tail');
  for (const s of ['FL', 'FR', 'BL', 'BR']) {
    const a = R.j['leg.' + s + '.u'], b = R.j['leg.' + s + '.l'];
    R.limb('hide', 'leg.' + s + '.u', a, b, 0.088, 0.062, 12); R.ball('hide', 'leg.' + s + '.l', b, 0.062, { seg: 10 }); R.limb('hide', 'leg.' + s + '.l', b, [b[0], 0.08, b[2]], 0.059, 0.054, 10);
    R.cyl('dark', 'leg.' + s + '.l', [b[0], 0.045, b[2] + 0.01], 0.062, 0.076, 0.09, { seg: 14 });
  }
  // áo phủ ngựa dự giải đấu thương
  R.tien('cape', B, [[0.205, 0.72], [0.225, 0.6], [0.245, 0.4], [0.262, 0.27], [0.25, 0.27], [0.215, 0.55]], [0, 0, -0.03], 36, [1, 1, 1.46]);
  R.chi(() => { R.torus('primary', B, [0, 0.28, -0.03], 0.258, 0.022, { seg: 44, rot: [PI / 2, 0, 0], scale: [1, 1.46, 1] }); for (const s of [-1, 1]) { R.box('primary', B, [s * 0.238, 0.47, -0.04], [0.02, 0.22, 0.06], [0, 0, s * 0.1]); R.box('primary', B, [s * 0.24, 0.5, -0.04], [0.02, 0.06, 0.18], [0, 0, s * 0.1]); } });
  R.torus('primary', N, [0, 0.76, 0.26], 0.172, 0.032, { seg: 24, rot: [1.15, 0, 0], scale: [0.95, 1, 1] });
  R.box('dark', B, [0, 0.8, -0.13], [0.24, 0.07, 0.28]); R.box('primary', B, [0, 0.86, -0.27], [0.2, 0.13, 0.04]);
  // kỵ sĩ
  for (const s of ['L', 'R']) { const a = R.j['thigh.' + s], b = R.j['shin.' + s]; R.limb('secondary', 'thigh.' + s, a, b, 0.075, 0.06, 12); R.limb('secondary', 'shin.' + s, b, [b[0], b[1] - 0.2, b[2] - 0.03], 0.058, 0.048, 12); R.ball('secondary', 'shin.' + s, [b[0], b[1] - 0.22, b[2] + 0.01], 0.058, { seg: 12, scale: [0.9, 0.7, 1.5] }); }
  const [, y0, z0] = R.j.hips;
  R.tien('secondary', 'chest', [[0.001, y0 - 0.03], [0.14, y0 - 0.03], [0.165, y0 + 0.14], [0.155, y0 + 0.26], [0.08, y0 + 0.33], [0.001, y0 + 0.335]], [0, 0, z0], 24, [1, 1, 0.85]);
  R.chi(() => { R.box('primary', 'chest', [0, y0 + 0.17, z0 + 0.143], [0.035, 0.17, 0.02]); R.box('primary', 'chest', [0, y0 + 0.2, z0 + 0.145], [0.12, 0.035, 0.02]); });
  canhTay(R, { r: 0.055, slot: 'secondary', gang: 'secondary', vai: 'secondary', k: 0.72 });
  const c = [0, R.j.head[1] + 0.12, R.j.head[2]];
  R.tien('secondary', 'head', [[0.001, -0.14], [0.125, -0.14], [0.152, -0.02], [0.145, 0.08], [0.1, 0.15], [0.001, 0.175]], c, 26, [1, 1, 1.08]);
  R.chi(() => { for (const s of [-1, 1]) R.box('slit', 'head', [s * 0.062, c[1] + 0.02, c[2] + 0.15], [0.09, 0.028, 0.045], [0, s * 0.42, 0]); R.box('primary', 'head', [0, c[1], c[2] + 0.163], [0.03, 0.24, 0.02]); R.torus('primary', 'head', [c[0], c[1] - 0.13, c[2]], 0.128, 0.016, { seg: 26, rot: [PI / 2, 0, 0] }); });
  const [x, y, z] = R.j['hand.R'], g = 0.12, L = (d) => [x, y + Math.cos(g) * d, z + Math.sin(g) * d];
  R.ball('primary', 'head', [0, c[1] + 0.18, c[2] - 0.03], 0.055, { seg: 12 });
  if (R.gan) {                                                     // quay cận mới thêm chùm lông mũ và cờ đuôi nheo; bàn nhỏ thì rối
    R.add('primary', muscleLimb([0, c[1] + 0.14, c[2] - 0.02], [0, c[1] + 0.2, c[2] - 0.34], 0.055, 0.03, { belly: 0.9, at: 0.4, seg: R.seg(14) }), 'head');
    const f = new THREE.Shape(); f.moveTo(0, 0); f.lineTo(-0.34, -0.03); f.lineTo(-0.24, -0.1); f.lineTo(-0.34, -0.17); f.lineTo(0, -0.2); f.closePath(); R.add('primary', tam(f, 0.02).rotateY(-PI / 2), 'hand.R', { pos: L(0.8), rot: [g, 0, 0] });
  }
  R.limb('wood', 'hand.R', L(-0.36), L(0.86), 0.03, 0.022, 10); R.cone('primary', 'hand.R', L(0.1), 0.085, 0.13, { seg: 16, rot: [g, 0, 0] });
  { const m = new THREE.LatheGeometry([[0.001, 0], [0.045, 0.02], [0.038, 0.1], [0.001, 0.26]].map(([a, b]) => new THREE.Vector2(a, b)), 8); R.add('blade', m, 'hand.R', { pos: L(0.84), rot: [g, 0, 0] }); }
  khien(R, 'forearm.L', [0.3, R.j['hand.L'][1] - 0.02, R.j['hand.L'][2] - 0.02], 0.72, [0, PI / 2 - 0.35, 0]);
}
const DUNG = { p: tot, r: xe, n: ma, b: tuong, q: hau, k: vua };

// ---------------------------------------------------------------- lắp quân
// cao = chiều cao trên bàn (đơn vị ô cờ); goc = đỉnh của khối dựng; stride = quãng đi một nhịp chân
const CO = { p: [1.02, 1.6], r: [1.22, 1.55], n: [1.22, 1.55], b: [1.34, 1.89], q: [1.32, 1.7], k: [1.52, 2.02] };
export const DE_CAO = 0.1;
const DE = new THREE.LatheGeometry([[0, 0], [0.39, 0], [0.39, 0.045], [0.36, 0.065], [0.335, 0.07], [0.32, DE_CAO], [0, DE_CAO]].map(([r, y]) => new THREE.Vector2(r, y)), 44);
const VIEN = new THREE.TorusGeometry(0.368, 0.026, 8, 44).rotateX(PI / 2).translate(0, 0.058, 0);
const KHO = {};

// gan = true: bản quay cận cho mở màn (kim loại bóng, không nét viền, không đế).
export function buildMedieval(type, color, { gan = false, detail = gan ? 1.25 : 0.8 } = {}) {
  const key = `${type}${detail}${gan}`, kho = (KHO[key] ||= (() => { const R = new Nan(type, detail, gan); DUNG[type](R); return R; })());
  const materials = vatLieu(color, gan), skeleton = kho.buildSkeleton();
  const mesh = kho.buildMesh(skeleton, materials, SLOTS), meshes = [mesh]; let net = null;
  if (!gan) {                                                      // nét bao ngoài: quân đứng sát quân cùng màu vẫn tách nhau ra
    const mn = new THREE.MeshBasicMaterial({ color: MAU[color].net, side: THREE.BackSide, toneMapped: false });
    mn.onBeforeCompile = (sh) => { sh.vertexShader = sh.vertexShader.replace('#include <begin_vertex>', 'vec3 transformed = position + normalize(normal) * 0.026;'); };
    const slots = Object.keys(kho.parts), chi = Object.fromEntries(slots.map((s) => [s, kho.parts[s].filter((g) => kho.net.includes(g))]));
    const v = Object.create(kho); v.parts = { net: slots.flatMap((s) => chi[s]) };
    const vien = v.buildMesh(skeleton, { net: mn }, ['net']); vien.castShadow = vien.receiveShadow = false; meshes.push(vien); net = mn;
  }
  const [cao, goc] = CO[type], scale = cao / goc, object = new THREE.Group(), holder = new THREE.Group();
  object.name = color + type; object.add(holder);
  const khung = new THREE.Group(); khung.scale.set(scale * 1.1, scale, scale * 1.1); holder.add(khung); khung.add(skeleton.bones[0], ...meshes);
  if (!gan) {
    khung.position.y = DE_CAO;
    const de = new THREE.Mesh(DE, materials.cloth), vien = new THREE.Mesh(VIEN, materials.primary); de.castShadow = de.receiveShadow = vien.receiveShadow = true; holder.add(de, vien); meshes.push(de, vien);
  }
  const bones = Object.fromEntries(skeleton.bones.map((b) => [b.name, b])), rest = Object.fromEntries(skeleton.bones.map((b) => [b.name, b.position.clone()]));
  return { object, holder, skeleton, bones, rest, meshes, materials, net, scale, type, color, height: cao, stance: STANCE[type], clips: BO_CLIP[type], offK: 0.55, stride: 0.95,
    stats: [{ detail, triangles: Math.round(kho.tris), vertices: mesh.geometry.attributes.position.count }] };
}

// Một quân đứng yên gộp thành một khối tô màu theo đỉnh, để nhân bản thành cả đạo quân phía sau (InstancedMesh).
export function khoiTinh(type, color, detail = 0.3) {
  const R = new Nan(type, detail, false, true), ds = []; DUNG[type](R);
  for (const [slot, gs] of Object.entries(R.parts)) for (const g of gs) {
    const c = new THREE.Color(MAU[color][slot]), n = g.attributes.position.count, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) c.toArray(a, i * 3);
    const h = g.clone(); for (const k of ['uv', 'skinIndex', 'skinWeight']) h.deleteAttribute(k); h.setAttribute('color', new THREE.BufferAttribute(a, 3)); ds.push(h);
  }
  const [cao, goc] = CO[type]; return mergeGeometries(ds).scale(cao / goc * 1.1, cao / goc, cao / goc * 1.1);
}
