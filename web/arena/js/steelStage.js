// Sân khấu tối của bộ quân thép: nền nâu đen, đèn hắt vàng từ trên, các tấm sáng để thép và vàng có vệt phản chiếu.
// Trả về cùng dạng với buildEnvironment nên main.js dùng chung.
import * as THREE from 'three';

export function buildSteelStage(scene, renderer) {
  const pmrem = new THREE.PMREMGenerator(renderer), sc = new THREE.Scene(); sc.background = new THREE.Color(0x120a06);
  const tam = (w, h, mau, k, x, y, z) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(mau).multiplyScalar(k), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); sc.add(m); };
  tam(46, 26, 0xffe2b8, 5.5, -40, 48, 46); tam(30, 40, 0xbfd4ff, 1.8, 62, 26, 10); tam(90, 7, 0xffffff, 7, 0, 66, -28); tam(60, 14, 0xffb060, 2.4, 0, 22, -72); tam(200, 200, 0x3a2414, 0.6, 0, -40, 0);
  tam(9, 60, 0xffffff, 9, -34, 34, -6); tam(7, 60, 0xe8f0ff, 7, 30, 40, 20);   // hai dải sáng hẹp: vệt loang sắc trên thép, không còn giống nhựa
  scene.environment = pmrem.fromScene(sc, 0.02).texture; scene.environmentIntensity = 0.5;
  scene.background = new THREE.Color(0x0b0604);
  const key = new THREE.DirectionalLight(0xffecd2, 3.9); key.position.set(-11, 19, 9); key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
  Object.assign(key.shadow.camera, { left: -7, right: 7, top: 7, bottom: -7, near: 1, far: 60 }); key.shadow.bias = -0.0005; key.shadow.normalBias = 0.02; key.shadow.radius = 2;
  const vien = new THREE.DirectionalLight(0xffc890, 2.0); vien.position.set(8, 9, -14);
  const truoc = new THREE.DirectionalLight(0xfff2e0, 0.55); truoc.position.set(3, 5, 16);
  scene.add(key, key.target, vien, truoc, new THREE.HemisphereLight(0xffeedd, 0x2a170c, 0.14));
  const ban = new THREE.Mesh(new THREE.PlaneGeometry(60, 60).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x1a0e08, roughness: 0.75 })); ban.position.y = -0.17; ban.receiveShadow = true; scene.add(ban);
  return { def: { exposure: 1.0 }, crowd: null, update() {} };
}
