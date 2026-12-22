// Quân tượng cho góc bàn cờ của ô 3D bên trái: khối to, đơn giản, nhận ra ngay ở cỡ 60 px. Hình dáng cờ vua cổ điển
// (thế kỷ 19, không của riêng ai), tự dựng bằng mã. Đơn vị = cạnh ô cờ, gốc ở tâm đáy, mặt trước hướng +z.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

const CHAN = [[0, 0], [0.4, 0], [0.41, 0.03], [0.41, 0.07], [0.385, 0.105], [0.335, 0.12], [0.335, 0.155], [0.3, 0.19]];
const xoay = (diem, n = 40) => new THREE.LatheGeometry(diem.map(([r, y]) => new THREE.Vector2(r, y)), n).toNonIndexed();
const cau = (r, x, y, z) => new THREE.SphereGeometry(r, 18, 14).translate(x, y, z).toNonIndexed();
const hop = (w, h, d, x, y, z) => new THREE.BoxGeometry(w, h, d).translate(x, y, z).toNonIndexed();
const vong = (r, k, y) => new THREE.TorusGeometry(r, k, 8, 40).rotateX(Math.PI / 2).translate(0, y, 0).toNonIndexed();
// một răng thành của quân Xe: cung vành khăn
const rang = (r0, r1, a, b, h, y) => {
  const s = new THREE.Shape(); s.absarc(0, 0, r1, a, b, false); s.absarc(0, 0, r0, b, a, true); s.closePath();
  return new THREE.ExtrudeGeometry(s, { depth: h, bevelEnabled: false, curveSegments: 6 }).rotateX(-Math.PI / 2).translate(0, y, 0);
};
const quanh = (n, r, f) => Array.from({ length: n }, (_, i) => f(Math.cos((i / n) * 2 * Math.PI) * r, Math.sin((i / n) * 2 * Math.PI) * r, -(i / n) * 2 * Math.PI));

function dauNgua() {
  const s = new THREE.Shape(); s.moveTo(-0.27, 0.16);
  s.bezierCurveTo(-0.36, 0.5, -0.3, 0.86, -0.04, 1.05); s.lineTo(0.0, 1.24); s.lineTo(0.11, 1.07);
  s.bezierCurveTo(0.24, 1.02, 0.31, 0.92, 0.45, 0.74); s.bezierCurveTo(0.51, 0.66, 0.45, 0.55, 0.36, 0.56);
  s.bezierCurveTo(0.28, 0.62, 0.2, 0.64, 0.1, 0.63); s.bezierCurveTo(0.16, 0.5, 0.27, 0.42, 0.28, 0.16); s.closePath();
  return new THREE.ExtrudeGeometry(s, { depth: 0.17, bevelEnabled: true, bevelThickness: 0.055, bevelSize: 0.045, bevelSegments: 4, curveSegments: 14 })
    .translate(-0.03, 0, -0.085).rotateY(-Math.PI / 2);
}

// mỗi loại: [thân, phần điểm màu]
const DUNG = {
  p: () => [[xoay([...CHAN, [0.2, 0.3], [0.145, 0.44], [0.14, 0.53], [0.225, 0.57], [0.225, 0.605], [0.12, 0.64], [0, 0.65]]), cau(0.215, 0, 0.8, 0)], [vong(0.345, 0.022, 0.135)]],
  r: () => [[xoay([...CHAN, [0.25, 0.28], [0.225, 0.45], [0.225, 0.64], [0.31, 0.73], [0.33, 0.75], [0.33, 0.9], [0, 0.9]]),
    ...[0, 1, 2, 3, 4].map((i) => rang(0.2, 0.33, i * 1.2566, i * 1.2566 + 0.82, 0.17, 0.89))], [vong(0.345, 0.022, 0.135), vong(0.33, 0.02, 0.76), new THREE.CircleGeometry(0.2, 28).rotateX(-Math.PI / 2).translate(0, 0.905, 0)]],
  n: () => [[xoay([...CHAN, [0.25, 0.27], [0.18, 0.4], [0.1, 0.5], [0, 0.52]]), dauNgua()], [vong(0.345, 0.022, 0.135), cau(0.045, 0.125, 0.86, 0.17), cau(0.045, -0.125, 0.86, 0.17)]],
  b: () => [[xoay([...CHAN, [0.21, 0.32], [0.145, 0.5], [0.13, 0.68], [0.235, 0.73], [0.235, 0.765], [0.14, 0.8], [0.185, 0.88], [0.21, 0.97], [0.185, 1.08], [0.11, 1.19], [0.03, 1.25], [0, 1.255]]), cau(0.065, 0, 1.29, 0)],
    [vong(0.345, 0.022, 0.135), vong(0.235, 0.02, 0.748), ...[0, Math.PI].map((a) => new THREE.BoxGeometry(0.2, 0.05, 0.12).rotateZ(0.8).translate(0.03, 1.06, 0.14).rotateY(a))]],
  q: () => [[xoay([...CHAN, [0.23, 0.32], [0.16, 0.52], [0.145, 0.82], [0.25, 0.88], [0.25, 0.915], [0.155, 0.95], [0.18, 1.06], [0.285, 1.25], [0.235, 1.25], [0.12, 1.2], [0, 1.2]])],
    [vong(0.345, 0.022, 0.135), vong(0.25, 0.02, 0.898), ...quanh(8, 0.262, (x, z) => cau(0.062, x, 1.29, z)), cau(0.1, 0, 1.29, 0)]],
  k: () => [[xoay([...CHAN, [0.24, 0.32], [0.17, 0.52], [0.155, 0.86], [0.26, 0.92], [0.26, 0.955], [0.165, 0.99], [0.19, 1.1], [0.27, 1.27], [0.25, 1.31], [0.12, 1.37], [0, 1.39]])],
    [vong(0.345, 0.022, 0.135), vong(0.26, 0.02, 0.938), hop(0.1, 0.38, 0.1, 0, 1.55, 0), hop(0.32, 0.1, 0.1, 0, 1.59, 0)]],
};

const KHO = {};
function khoi(type) {
  return (KHO[type] ||= (() => {
    const gop = (ds) => { const g = mergeGeometries(ds.map((x) => { x = x.index ? x.toNonIndexed() : x; x.deleteAttribute('uv'); return x; })); return g; };
    const [than, diem] = DUNG[type](); return [gop(than), gop(diem)];
  })());
}

export function buildStatue(type, mau, env = null) {
  const g = new THREE.Group(), [than, diem] = khoi(type);
  const mt = new THREE.MeshPhysicalMaterial({ color: mau.than, roughness: 0.42, metalness: 0, clearcoat: 0.35, clearcoatRoughness: 0.35, envMap: env, envMapIntensity: 0.12, emissive: mau.than, emissiveIntensity: mau.sang });
  const md = new THREE.MeshStandardMaterial({ color: mau.diem, roughness: 0.45, metalness: 0, emissive: mau.diem, emissiveIntensity: 0.25, envMap: env, envMapIntensity: 0.12 });
  const a = new THREE.Mesh(than, mt), b = new THREE.Mesh(diem, md);
  a.castShadow = b.castShadow = a.receiveShadow = true; g.add(a, b);
  // nét bao ngoài (khối lộn mặt, nở theo pháp tuyến): quân đứng trước quân cùng màu vẫn tách nhau ra
  const mn = new THREE.MeshBasicMaterial({ color: mau.net, side: THREE.BackSide, toneMapped: false });
  mn.onBeforeCompile = (sh) => { sh.vertexShader = sh.vertexShader.replace('#include <begin_vertex>', 'vec3 transformed = position + normal * 0.022;'); };
  g.add(new THREE.Mesh(than, mn));
  return { object: g, materials: [mt, md, mn] };
}
