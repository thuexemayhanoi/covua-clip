// Skeleton + rigid/blended skinning builder for the procedural character library.
// Every character is a real THREE.SkinnedMesh bound to a THREE.Skeleton: parts are
// modelled in bind pose (meters, character faces +z, its left side is +x) and each
// vertex carries skinIndex/skinWeight, so the same clips drive every LOD level.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

// [name, parent, offset-from-parent (bind pose, identity rotations)]
export const HUMANOID = [
  ['root', null, [0, 0, 0]],
  ['hips', 'root', [0, 1.0, 0]],
  ['spine', 'hips', [0, 0.12, 0]],
  ['chest', 'spine', [0, 0.2, 0]],
  ['neck', 'chest', [0, 0.22, 0]],
  ['head', 'neck', [0, 0.1, 0]],
  ['shoulder.L', 'chest', [0.12, 0.17, 0]],
  ['upperarm.L', 'shoulder.L', [0.1, 0, 0]],
  ['forearm.L', 'upperarm.L', [0.02, -0.29, 0]],
  ['hand.L', 'forearm.L', [0, -0.26, 0]],
  ['shoulder.R', 'chest', [-0.12, 0.17, 0]],
  ['upperarm.R', 'shoulder.R', [-0.1, 0, 0]],
  ['forearm.R', 'upperarm.R', [-0.02, -0.29, 0]],
  ['hand.R', 'forearm.R', [0, -0.26, 0]],
  ['thigh.L', 'hips', [0.1, -0.04, 0]],
  ['shin.L', 'thigh.L', [0, -0.43, 0]],
  ['foot.L', 'shin.L', [0, -0.44, 0]],
  ['thigh.R', 'hips', [-0.1, -0.04, 0]],
  ['shin.R', 'thigh.R', [0, -0.43, 0]],
  ['foot.R', 'shin.R', [0, -0.44, 0]],
  ['cape.1', 'chest', [0, 0.14, -0.15]],
  ['cape.2', 'cape.1', [0, -0.55, -0.03]],
];

// Horse + seated rider for the knight. The rider's hips hang off the saddle bone.
export const HORSE_RIDER = [
  ['root', null, [0, 0, 0]],
  ['horse.body', 'root', [0, 1.15, 0]],
  ['horse.neck', 'horse.body', [0, 0.18, 0.62]],
  ['horse.head', 'horse.neck', [0, 0.5, 0.22]],
  ['horse.tail', 'horse.body', [0, 0.1, -0.78]],
  ['leg.FL.u', 'horse.body', [0.2, -0.12, 0.55]],
  ['leg.FL.l', 'leg.FL.u', [0, -0.5, 0]],
  ['leg.FR.u', 'horse.body', [-0.2, -0.12, 0.55]],
  ['leg.FR.l', 'leg.FR.u', [0, -0.5, 0]],
  ['leg.BL.u', 'horse.body', [0.2, -0.08, -0.6]],
  ['leg.BL.l', 'leg.BL.u', [0, -0.52, 0]],
  ['leg.BR.u', 'horse.body', [-0.2, -0.08, -0.6]],
  ['leg.BR.l', 'leg.BR.u', [0, -0.52, 0]],
  ['saddle', 'horse.body', [0, 0.32, -0.05]],
  ['hips', 'saddle', [0, 0.06, 0]],
  ['spine', 'hips', [0, 0.12, 0]],
  ['chest', 'spine', [0, 0.2, 0]],
  ['neck', 'chest', [0, 0.22, 0]],
  ['head', 'neck', [0, 0.1, 0]],
  ['shoulder.L', 'chest', [0.12, 0.17, 0]],
  ['upperarm.L', 'shoulder.L', [0.1, 0, 0]],
  ['forearm.L', 'upperarm.L', [0.02, -0.29, 0]],
  ['hand.L', 'forearm.L', [0, -0.26, 0]],
  ['shoulder.R', 'chest', [-0.12, 0.17, 0]],
  ['upperarm.R', 'shoulder.R', [-0.1, 0, 0]],
  ['forearm.R', 'upperarm.R', [-0.02, -0.29, 0]],
  ['hand.R', 'forearm.R', [0, -0.26, 0]],
  ['thigh.L', 'hips', [0.12, -0.02, 0]],
  ['shin.L', 'thigh.L', [0.12, -0.12, 0.3]],
  ['thigh.R', 'hips', [-0.12, -0.02, 0]],
  ['shin.R', 'thigh.R', [-0.12, -0.12, 0.3]],
  ['cape.1', 'chest', [0, 0.14, -0.15]],
  ['cape.2', 'cape.1', [0, -0.5, -0.03]],
];

const _m = new THREE.Matrix4();
const _q = new THREE.Quaternion();
const _e = new THREE.Euler();
const _v = new THREE.Vector3();
const UP = new THREE.Vector3(0, 1, 0);

export class RigBuilder {
  constructor(defs, detail = 1) {
    this.defs = defs;
    this.detail = detail;
    this.names = defs.map(d => d[0]);
    this.index = Object.fromEntries(this.names.map((n, i) => [n, i]));
    this.world = {};
    for (const [n, p, o] of defs) {
      const base = p ? this.world[p] : new THREE.Vector3();
      this.world[n] = base.clone().add(new THREE.Vector3(...o));
    }
    this.parts = {};
    this.tris = 0;
  }
  seg(n) { return Math.max(3, Math.round(n * this.detail)); }
  at(bone, dx = 0, dy = 0, dz = 0) { return this.world[bone].clone().add(_v.set(dx, dy, dz)); }

  _push(slot, g, weightsFn) {
    for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'uv'].includes(k)) g.deleteAttribute(k);
    if (!g.attributes.uv) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2));
    if (!g.index) {
      const idx = []; for (let i = 0; i < g.attributes.position.count; i++) idx.push(i); g.setIndex(idx);
    }
    const n = g.attributes.position.count;
    const si = new Uint16Array(n * 4), sw = new Float32Array(n * 4);
    const p = g.attributes.position;
    for (let i = 0; i < n; i++) {
      const w = weightsFn(p.getX(i), p.getY(i), p.getZ(i));
      for (let k = 0; k < Math.min(4, w.length); k++) { si[i * 4 + k] = w[k][0]; sw[i * 4 + k] = w[k][1]; }
    }
    g.setAttribute('skinIndex', new THREE.BufferAttribute(si, 4));
    g.setAttribute('skinWeight', new THREE.BufferAttribute(sw, 4));
    (this.parts[slot] ||= []).push(g);
    this.tris += g.index.count / 3;
  }

  // Rigid part: geometry transformed by pos/rot/scale and fully weighted to one bone.
  add(slot, geom, bone, { pos = [0, 0, 0], rot = [0, 0, 0], scale = [1, 1, 1] } = {}) {
    const b = this.index[bone];
    if (b === undefined) throw new Error('unknown bone ' + bone);
    _m.compose(_v.set(...pos), _q.setFromEuler(_e.set(...rot)), new THREE.Vector3(...scale));
    geom.applyMatrix4(_m);
    this._push(slot, geom, () => [[b, 1]]);
    return geom;
  }

  // Part whose weights are computed per vertex (capes, robes): fn(x,y,z) -> [[bone, w], ...]
  addWeighted(slot, geom, fn, { pos = [0, 0, 0], rot = [0, 0, 0], scale = [1, 1, 1] } = {}) {
    _m.compose(_v.set(...pos), _q.setFromEuler(_e.set(...rot)), new THREE.Vector3(...scale));
    geom.applyMatrix4(_m);
    this._push(slot, geom, (x, y, z) => fn(x, y, z).map(([bn, w]) => [this.index[bn], w]));
  }

  // Tapered cylinder between two points (absolute character-space meters).
  limb(slot, bone, a, b, r0, r1, seg = 10) {
    const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b);
    const len = A.distanceTo(B);
    const g = new THREE.CylinderGeometry(r1, r0, len, this.seg(seg), 1, false);
    const dir = B.clone().sub(A).normalize();
    _q.setFromUnitVectors(UP, dir);
    const mid = A.clone().add(B).multiplyScalar(0.5);
    _m.compose(mid, _q, new THREE.Vector3(1, 1, 1));
    g.applyMatrix4(_m);
    const bi = this.index[bone];
    this._push(slot, g, () => [[bi, 1]]);
  }
  ball(slot, bone, c, r, { scale = [1, 1, 1], seg = 12, phiLen = Math.PI * 2, thetaLen = Math.PI, rot = [0, 0, 0] } = {}) {
    const g = new THREE.SphereGeometry(r, this.seg(seg), Math.max(3, this.seg(seg * 0.7)), 0, phiLen, 0, thetaLen);
    return this.add(slot, g, bone, { pos: c, scale, rot });
  }
  box(slot, bone, c, size, rot = [0, 0, 0]) {
    return this.add(slot, new THREE.BoxGeometry(...size), bone, { pos: c, rot });
  }
  cyl(slot, bone, c, rTop, rBot, h, { seg = 12, rot = [0, 0, 0], open = false, thetaStart = 0, thetaLen = Math.PI * 2, scale = [1, 1, 1] } = {}) {
    const g = new THREE.CylinderGeometry(rTop, rBot, h, this.seg(seg), 1, open, thetaStart, thetaLen);
    return this.add(slot, g, bone, { pos: c, rot, scale });
  }
  cone(slot, bone, c, r, h, { seg = 10, rot = [0, 0, 0] } = {}) {
    return this.add(slot, new THREE.ConeGeometry(r, h, this.seg(seg)), bone, { pos: c, rot });
  }
  torus(slot, bone, c, R, r, { seg = 16, rot = [0, 0, 0], arc = Math.PI * 2, scale = [1, 1, 1] } = {}) {
    const g = new THREE.TorusGeometry(R, r, Math.max(3, this.seg(6)), this.seg(seg), arc);
    return this.add(slot, g, bone, { pos: c, rot, scale });
  }
  lathe(slot, bone, profile, c, { seg = 16, scale = [1, 1, 1], rot = [0, 0, 0] } = {}) {
    const pts = profile.map(([r, y]) => new THREE.Vector2(r, y));
    return this.add(slot, new THREE.LatheGeometry(pts, this.seg(seg)), bone, { pos: c, scale, rot });
  }

  // Build bones + one SkinnedMesh (one draw group per material slot).
  buildSkeleton() {
    const bones = this.defs.map(([n]) => { const b = new THREE.Bone(); b.name = n; return b; });
    this.defs.forEach(([n, p, o], i) => {
      bones[i].position.set(...o);
      if (p) bones[this.index[p]].add(bones[i]);
    });
    bones[0].updateMatrixWorld(true);
    return new THREE.Skeleton(bones);
  }

  buildMesh(skeleton, materials, slotOrder) {
    const geoms = [], mats = [];
    for (const slot of slotOrder) {
      const list = this.parts[slot];
      if (!list || !list.length) continue;
      geoms.push(mergeGeometries(list, false));
      mats.push(materials[slot]);
    }
    const geom = mergeGeometries(geoms, true);
    geom.computeBoundingSphere();
    const mesh = new THREE.SkinnedMesh(geom, mats);
    mesh.frustumCulled = false;
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    mesh.bind(skeleton, new THREE.Matrix4());
    return mesh;
  }
}
