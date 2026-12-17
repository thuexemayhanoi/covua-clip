// Sculpted procedural parts for the V3 character upgrade (all geometry original, generated here).
// Faces with brow, eye sockets, nose, cheekbones, mouth and chin; muscled limbs; a muscle cuirass with
// pectorals and abdominal plates; a horse with a modelled head, arched neck, barrel and jointed legs.
// Every function returns plain BufferGeometry in character space (metres, +z forward, +x = left side),
// so RigBuilder can bind it to a bone like any primitive.
import * as THREE from 'three';

const g2 = (x, s) => Math.exp(-(x / s) * (x / s));

// Radial displacement of a sphere: fn(X, Y, Z) on the unit sphere returns a radius multiplier.
function displacedSphere(r, wSeg, hSeg, fn, scale = [1, 1, 1]) {
  const g = new THREE.SphereGeometry(r, wSeg, hSeg);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const X = p.getX(i) / r, Y = p.getY(i) / r, Z = p.getZ(i) / r;
    const k = fn(X, Y, Z);
    p.setXYZ(i, X * r * k * scale[0], Y * r * k * scale[1], Z * r * k * scale[2]);
  }
  g.computeVertexNormals();
  return g;
}

// Stylised heroic face (front = +z). expr: 'stern' | 'fierce' | 'calm'. Returns the skull+face geometry
// (skin) and at(X, Y): the surface point for a direction (X, Y) on the front, so separate features
// (eyes, nose, mouth, brows) sit exactly on the sculpted surface.
export function faceGeometry(r, detail = 1, { expr = 'stern', jaw = 1.0, nose = 1.0 } = {}) {
  const ws = Math.max(10, Math.round(32 * detail)), hs = Math.max(8, Math.round(26 * detail));
  const S = [0.86, 1.1, 0.94];
  const fn = (X, Y, Z) => {
    const f = Math.max(0, Z);                 // weight of the facial features (front hemisphere only)
    const f3 = f * f * f;
    let k = 1;
    // skull: a little narrower at the temples, jaw tapering to the chin, flatter face plane
    if (Y < 0) k *= 1 - 0.18 * (-Y) * (1 - 0.5 * f) * jaw;
    if (Y > 0.35) k *= 1 - 0.05 * (Y - 0.35);
    k -= 0.06 * Math.pow(f, 8);
    k += 0.22 * nose * g2(X, 0.12) * Math.exp(-Math.pow((Y + 0.12) / 0.22, 2)) * Math.pow(f, 4);   // nose
    k += 0.11 * g2(Y - 0.22, 0.07) * Math.exp(-Math.pow(X / 0.55, 4)) * f3;                         // brow ridge
    for (const sx of [-1, 1]) {
      k -= 0.12 * g2(X - sx * 0.32, 0.14) * g2(Y - 0.06, 0.1) * f3;                                 // eye sockets
      k += 0.06 * g2(X - sx * 0.5, 0.13) * g2(Y + 0.14, 0.12) * f3;                                 // cheekbones
    }
    k -= 0.035 * g2(Y + 0.49, 0.035) * Math.exp(-Math.pow(X / 0.24, 4)) * f3;                       // mouth line
    k += 0.04 * g2(Y + 0.41, 0.05) * Math.exp(-Math.pow(X / 0.2, 4)) * f3;                          // upper lip
    k += 0.08 * g2(Y + 0.72, 0.13) * g2(X, 0.26) * f3 * jaw;                                        // chin
    return k;
  };
  const geom = displacedSphere(r, ws, hs, fn, S);
  const at = (X, Y) => {
    const Z = Math.sqrt(Math.max(0, 1 - X * X - Y * Y));
    const k = fn(X, Y, Z);
    return [X * r * k * S[0], Y * r * k * S[1], Z * r * k * S[2]];
  };
  const browTilt = expr === 'fierce' ? 0.42 : expr === 'calm' ? -0.06 : 0.24;
  return { geom, at, browTilt };
}

// Limb with a muscle belly: lathe profile between a and b (absolute points), radius r0 at a, r1 at b,
// a bulge of `belly` (fraction of the radius) centred at `at` along the limb, and flattened by `flat`.
export function muscleLimb(a, b, r0, r1, { belly = 0.18, at = 0.32, seg = 12, rings = 7, flat = 1.0 } = {}) {
  const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b);
  const len = A.distanceTo(B);
  const pts = [];
  for (let i = 0; i <= rings; i++) {
    const t = i / rings;
    const base = r0 + (r1 - r0) * t;
    const r = base * (1 + belly * Math.exp(-Math.pow((t - at) / 0.26, 2)));
    pts.push(new THREE.Vector2(Math.max(0.001, r), len * (0.5 - t)));   // top of the lathe = a
  }
  pts.unshift(new THREE.Vector2(0.001, len * 0.5 + r0 * 0.35));
  pts.push(new THREE.Vector2(0.001, -len * 0.5 - r1 * 0.35));
  const g = new THREE.LatheGeometry(pts, seg);
  g.scale(1, 1, flat);
  const dir = A.clone().sub(B).normalize();
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir);
  const m = new THREE.Matrix4().compose(A.clone().add(B).multiplyScalar(0.5), q, new THREE.Vector3(1, 1, 1));
  g.applyMatrix4(m);
  g.computeVertexNormals();
  return g;
}

// Muscle cuirass (front = +z): chest and waist as one lathe, with pectorals, a sternum groove and
// six abdominal plates pushed out of the front. y0 = waist height, w = width scale.
export function cuirassGeometry(y0, w = 1, detail = 1, { pecs = 1 } = {}) {
  const prof = [[0.0, -0.36], [0.16, -0.36], [0.175, -0.24], [0.19, -0.08], [0.215, 0.06], [0.225, 0.16], [0.21, 0.24], [0.15, 0.3], [0.07, 0.33], [0.0, 0.335]]
    .map(([r, y]) => new THREE.Vector2(r * w, y));
  const g = new THREE.LatheGeometry(prof, Math.max(12, Math.round(28 * detail)));
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    let x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const rr = Math.hypot(x, z) || 1;
    const front = Math.max(0, z / rr);
    const X = x / w;
    let push = 0;
    for (const sx of [-1, 1]) push += 0.03 * pecs * g2(X - sx * 0.085, 0.075) * g2(y - 0.13, 0.07);       // pectorals
    push -= 0.012 * g2(X, 0.018) * (y > -0.2 && y < 0.2 ? 1 : 0);                                     // sternum line
    for (const sx of [-1, 1]) for (const ay of [-0.02, -0.11, -0.2]) push += 0.012 * g2(X - sx * 0.05, 0.03) * g2(y - ay, 0.03);   // abs
    const k = 1 + push * Math.pow(front, 3) / Math.max(0.05, rr);
    p.setXYZ(i, x * k, y, z * k * 0.74);
  }
  g.translate(0, y0 + 0.36, 0);
  g.computeVertexNormals();
  return g;
}

// Cape with hanging folds (plane bent round the back); returns geometry centred at origin.
export function capeGeometry(width, len, detail = 1, folds = 5) {
  const g = new THREE.PlaneGeometry(width, len, Math.max(6, Math.round(16 * detail)), Math.max(6, Math.round(12 * detail)));
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i);
    const t = 0.5 - y / len;                                   // 0 at the shoulders, 1 at the hem
    const fold = Math.sin((x / width) * Math.PI * folds) * 0.035 * (0.25 + t);
    p.setX(i, x * (1 + 0.25 * t));                             // flares towards the hem
    p.setZ(i, -Math.pow(x / width, 2) * 0.3 - t * 0.06 + fold);
  }
  g.computeVertexNormals();
  return g;
}

// ---------- horse ----------
// Barrel + chest + hindquarters as one displaced ellipsoid (front = +z), centred at origin.
export function horseBodyGeometry(detail = 1) {
  return displacedSphere(0.34, Math.max(12, Math.round(30 * detail)), Math.max(10, Math.round(22 * detail)), (X, Y, Z) => {
    let k = 1;
    k += 0.14 * g2(Z - 0.62, 0.22) * Math.max(0, Y + 0.2);             // chest / withers forward and up
    k += 0.12 * g2(Z + 0.6, 0.25) * Math.max(0, Y + 0.3);              // hindquarters (croup)
    k -= 0.08 * g2(Y + 0.75, 0.22) * g2(Z, 0.45);                       // belly tuck
    k -= 0.05 * g2(Y - 0.95, 0.2) * g2(Z + 0.15, 0.35);                 // back dip behind the withers
    return k;
  }, [0.78, 0.82, 2.15]);
}

// Head: skull + long face + muzzle (front = +z at the muzzle). Centred on the poll-to-muzzle midpoint.
export function horseHeadGeometry(detail = 1) {
  return displacedSphere(0.1, Math.max(10, Math.round(22 * detail)), Math.max(8, Math.round(16 * detail)), (X, Y, Z) => {
    let k = 1;
    k += 0.25 * Math.max(0, -Z) * (Y > -0.2 ? 1 : 0.4);                // broad jowl / cheek at the back
    k -= 0.18 * g2(Z - 0.5, 0.35) * Math.max(0, Y);                     // face narrows towards the nose
    k += 0.12 * g2(Z - 0.95, 0.12);                                     // muzzle
    for (const sx of [-1, 1]) k -= 0.06 * g2(X - sx * 0.6, 0.15) * g2(Z - 0.98, 0.12) * g2(Y - 0.1, 0.25);  // nostrils
    return k;
  }, [1.1, 0.95, 2.5]);
}

// Draped barding skirt: an open tube with vertical folds that deepen and flare towards the hem.
export function skirtGeometry(rTop, rBot, h, detail = 1, folds = 22) {
  const g = new THREE.CylinderGeometry(rTop, rBot, h, Math.max(16, Math.round(56 * detail)), 4, true);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const t = 0.5 - y / h;                                 // 0 top, 1 hem
    const a = Math.atan2(x, z);
    const k = 1 + (0.03 + 0.05 * t) * Math.sin(a * folds) + 0.06 * t * t;
    p.setXYZ(i, x * k, y, z * k);
  }
  g.computeVertexNormals();
  return g;
}
