// Animation clip library (procedurally authored keyframes, sampled deterministically).
// A clip = { name, duration, loop, impact?, keys: [[t, {bone:[rx,ry,rz], ...}, {bone:[dx,dy,dz]}?], ...] }.
// Rotations are Euler (XYZ, radians) added on top of the per-type stance; the optional
// third element offsets bone positions (hips bob, lunges, squats).
// Conventions (character faces +z): arm forward = negative x on upperarm, elbow flex = negative x
// on forearm, spine lean forward = positive x, left arm outward = +z rot, right arm outward = -z rot.
import * as THREE from 'three';

const P = Math.PI;

// ---- per-type stances (added to every clip) ----
export const STANCE = {
  p: { 'upperarm.R': [-0.15, 0, -0.05], 'forearm.R': [-0.55, 0, 0], 'upperarm.L': [-0.25, 0, 0.12], 'forearm.L': [-0.75, 0, 0] },
  r: { 'upperarm.R': [-0.1, 0, -0.1], 'forearm.R': [-0.35, 0, 0], 'upperarm.L': [0, 0, 0.15], 'forearm.L': [-0.25, 0, 0], 'spine': [0.05, 0, 0] },
  b: { 'upperarm.R': [-0.2, 0, -0.05], 'forearm.R': [-0.35, 0, 0], 'hand.R': [0.55, 0, 0], 'upperarm.L': [-0.3, 0, 0.1], 'forearm.L': [-0.9, 0, 0] },
  q: { 'upperarm.R': [-0.2, 0, -0.08], 'forearm.R': [-0.35, 0, 0], 'hand.R': [0.55, 0, 0], 'upperarm.L': [-0.1, 0, 0.15], 'forearm.L': [-0.4, 0, 0] },
  k: { 'upperarm.R': [-0.1, 0, -0.05], 'forearm.R': [-0.45, 0, 0], 'upperarm.L': [-0.2, 0, 0.12], 'forearm.L': [-0.7, 0, 0] },
  n: { 'upperarm.R': [-0.3, 0, -0.05], 'forearm.R': [-0.4, 0, 0], 'upperarm.L': [-0.4, 0, 0.1], 'forearm.L': [-0.6, 0, 0] },
};

const H = (o) => o; // readability helper for pose objects

// ---------------- humanoid clips ----------------
const idle = {
  name: 'idle', duration: 2.4, loop: true, keys: [
    [0, H({ chest: [0, 0, 0], head: [0, 0.05, 0], 'cape.1': [0.05, 0, 0], 'cape.2': [0.04, 0, 0] }), { hips: [0, 0, 0] }],
    [0.6, H({ chest: [-0.03, 0.02, 0], head: [-0.02, 0.12, 0], 'cape.1': [0.09, 0, 0.02], 'cape.2': [0.1, 0, 0.03] }), { hips: [0, 0.006, 0] }],
    [1.2, H({ chest: [0, 0, 0], head: [0, 0.0, 0], 'cape.1': [0.05, 0, 0], 'cape.2': [0.05, 0, 0] }), { hips: [0, 0, 0] }],
    [1.8, H({ chest: [-0.03, -0.02, 0], head: [-0.02, -0.1, 0], 'cape.1': [0.09, 0, -0.02], 'cape.2': [0.1, 0, -0.03] }), { hips: [0, 0.006, 0] }],
    [2.4, H({ chest: [0, 0, 0], head: [0, 0.05, 0], 'cape.1': [0.05, 0, 0], 'cape.2': [0.04, 0, 0] }), { hips: [0, 0, 0] }],
  ],
};

function cycle(name, dur, amp, bob) {
  const k = (ph, s) => {
    const a = amp * s;
    return [ph * dur, H({
      'thigh.L': [-a, 0, 0], 'thigh.R': [a, 0, 0],
      'shin.L': [Math.max(0, a) * 1.3 + 0.15, 0, 0], 'shin.R': [Math.max(0, -a) * 1.3 + 0.15, 0, 0],
      'upperarm.L': [a * 0.5, 0, 0], 'upperarm.R': [-a * 0.35, 0, 0],
      spine: [0.06 * amp, 0.12 * s * amp, 0], head: [0, -0.08 * s * amp, 0],
      'cape.1': [0.25 * amp + 0.1, 0, 0.05 * s], 'cape.2': [0.3 * amp + 0.1, 0, 0.06 * s],
    }), { hips: [0, bob * Math.abs(s), 0] }];
  };
  return { name, duration: dur, loop: true, keys: [k(0, 1), k(0.25, 0), k(0.5, -1), k(0.75, 0), k(1, 1)] };
}
const walk = cycle('walk', 0.9, 0.42, 0.025);
const run = cycle('run', 0.56, 0.75, 0.05);

// attacks: impact is the normalized time of the hit (used to sync victim reactions).
const attackPawn = {
  name: 'attack_thrust', duration: 1.0, impact: 0.5, keys: [
    [0, {}],
    [0.32, { 'upperarm.R': [0.7, 0, -0.2], 'forearm.R': [-1.2, 0, 0], spine: [0, -0.35, 0], 'thigh.L': [-0.3, 0, 0], 'shin.L': [0.4, 0, 0], 'upperarm.L': [-0.6, 0, 0.1] }, { hips: [0, -0.04, -0.05] }],
    [0.5, { 'upperarm.R': [-1.45, 0, 0.05], 'forearm.R': [0.25, 0, 0], spine: [0.25, 0.3, 0], 'thigh.L': [-0.7, 0, 0], 'shin.L': [0.7, 0, 0], 'thigh.R': [0.4, 0, 0], 'upperarm.L': [-0.2, 0, 0.3] }, { hips: [0, -0.08, 0.22] }],
    [0.68, { 'upperarm.R': [-1.2, 0, 0.0], 'forearm.R': [0.1, 0, 0], spine: [0.15, 0.2, 0], 'thigh.L': [-0.5, 0, 0], 'shin.L': [0.6, 0, 0] }, { hips: [0, -0.06, 0.18] }],
    [1.0, {}, { hips: [0, 0, 0] }],
  ],
};
const attackRook = {
  name: 'attack_smash', duration: 1.0, impact: 0.52, keys: [
    [0, {}],
    [0.35, { 'upperarm.R': [-2.7, 0, 0.2], 'forearm.R': [-0.4, 0, 0], 'upperarm.L': [-2.5, 0, -0.2], 'forearm.L': [-0.5, 0, 0], spine: [-0.3, 0, 0], head: [-0.2, 0, 0] }, { hips: [0, 0.04, -0.05] }],
    [0.52, { 'upperarm.R': [-0.7, 0, 0.1], 'forearm.R': [-0.1, 0, 0], 'upperarm.L': [-0.6, 0, -0.1], 'forearm.L': [-0.2, 0, 0], spine: [0.55, 0, 0], 'thigh.L': [-0.6, 0, 0], 'thigh.R': [-0.6, 0, 0], 'shin.L': [1.0, 0, 0], 'shin.R': [1.0, 0, 0] }, { hips: [0, -0.14, 0.12] }],
    [0.7, { 'upperarm.R': [-0.8, 0, 0.1], 'upperarm.L': [-0.7, 0, -0.1], spine: [0.45, 0, 0], 'thigh.L': [-0.5, 0, 0], 'thigh.R': [-0.5, 0, 0], 'shin.L': [0.8, 0, 0], 'shin.R': [0.8, 0, 0] }, { hips: [0, -0.11, 0.1] }],
    [1.0, {}, { hips: [0, 0, 0] }],
  ],
};
const attackBishop = {
  name: 'attack_blast', duration: 1.0, impact: 0.5, keys: [
    [0, {}],
    [0.3, { 'upperarm.R': [-2.3, 0, 0.1], 'forearm.R': [-0.2, 0, 0], 'hand.R': [0.0, 0, 0], 'upperarm.L': [-1.6, 0, 0.5], spine: [-0.2, 0, 0], head: [-0.25, 0, 0] }, { hips: [0, 0.03, 0] }],
    [0.5, { 'upperarm.R': [-1.45, 0, 0.0], 'forearm.R': [0, 0, 0], 'hand.R': [1.2, 0, 0], 'upperarm.L': [-1.3, 0, 0.3], spine: [0.25, 0, 0] }, { hips: [0, -0.03, 0.12] }],
    [0.72, { 'upperarm.R': [-1.3, 0, 0.0], 'hand.R': [1.0, 0, 0], spine: [0.15, 0, 0] }, { hips: [0, -0.02, 0.08] }],
    [1.0, {}, { hips: [0, 0, 0] }],
  ],
};
const attackQueen = {
  name: 'attack_lunge', duration: 1.0, impact: 0.5, keys: [
    [0, {}],
    [0.3, { spine: [0, -0.9, 0], 'upperarm.R': [0.4, 0, -0.5], 'forearm.R': [-1.0, 0, 0], 'hand.R': [2.2, 0, 0], 'thigh.R': [-0.3, 0, 0] }, { hips: [0, -0.03, -0.06] }],
    [0.5, { spine: [0.3, 0.35, 0], 'upperarm.R': [-0.9, 0, 0.1], 'forearm.R': [-0.6, 0, 0], 'hand.R': [3.05, 0, 0], 'thigh.L': [-0.85, 0, 0], 'shin.L': [0.8, 0, 0], 'thigh.R': [0.55, 0, 0], 'upperarm.L': [0.3, 0, 0.6] }, { hips: [0, -0.12, 0.3] }],
    [0.7, { spine: [0.2, 0.2, 0], 'upperarm.R': [-0.8, 0, 0.05], 'forearm.R': [-0.6, 0, 0], 'hand.R': [2.9, 0, 0], 'thigh.L': [-0.6, 0, 0], 'shin.L': [0.7, 0, 0] }, { hips: [0, -0.08, 0.22] }],
    [1.0, {}, { hips: [0, 0, 0] }],
  ],
};
const attackKing = {
  name: 'attack_cleave', duration: 1.0, impact: 0.52, keys: [
    [0, {}],
    [0.35, { 'upperarm.R': [-2.85, 0, 0.15], 'forearm.R': [-0.4, 0, 0], spine: [-0.2, -0.25, 0], 'upperarm.L': [-0.8, 0, 0.3], 'forearm.L': [-1.0, 0, 0] }, { hips: [0, 0.02, -0.04] }],
    [0.52, { 'upperarm.R': [-0.35, 0, 0.0], 'forearm.R': [0, 0, 0], 'hand.R': [0.7, 0, 0], spine: [0.4, 0.25, 0], 'thigh.L': [-0.6, 0, 0], 'shin.L': [0.7, 0, 0], 'thigh.R': [0.35, 0, 0] }, { hips: [0, -0.1, 0.2] }],
    [0.72, { 'upperarm.R': [-0.4, 0, 0.0], 'hand.R': [0.6, 0, 0], spine: [0.3, 0.15, 0], 'thigh.L': [-0.45, 0, 0], 'shin.L': [0.6, 0, 0] }, { hips: [0, -0.07, 0.15] }],
    [1.0, {}, { hips: [0, 0, 0] }],
  ],
};

const react = {
  name: 'react', duration: 0.8, keys: [
    [0, {}],
    [0.2, { spine: [-0.4, 0.15, 0.1], head: [-0.35, 0.1, 0], 'upperarm.L': [-0.3, 0, 0.6], 'upperarm.R': [-0.3, 0, -0.6], 'thigh.R': [0.35, 0, 0], 'shin.R': [0.3, 0, 0] }, { hips: [0, -0.02, -0.12] }],
    [0.5, { spine: [-0.15, 0.05, 0.05], head: [-0.1, 0, 0], 'upperarm.L': [-0.2, 0, 0.3], 'upperarm.R': [-0.1, 0, -0.3] }, { hips: [0, -0.01, -0.08] }],
    [0.8, {}, { hips: [0, 0, 0] }],
  ],
};
const defeat = {
  name: 'defeat', duration: 1.2, keys: [
    [0, { spine: [-0.2, 0, 0] }],
    [0.35, { spine: [0.25, 0, 0.1], head: [0.3, 0, 0], 'thigh.L': [-1.2, 0, 0], 'shin.L': [1.7, 0, 0], 'thigh.R': [-0.5, 0, 0], 'shin.R': [1.9, 0, 0], 'upperarm.R': [0.1, 0, -0.3], 'upperarm.L': [0.1, 0, 0.3] }, { hips: [0, -0.32, 0] }],
    [1.2, { spine: [0.55, 0, 0.15], head: [0.6, 0, 0], 'thigh.L': [-1.4, 0, 0], 'shin.L': [2.2, 0, 0], 'thigh.R': [-0.6, 0, 0], 'shin.R': [2.3, 0, 0], 'upperarm.R': [0.2, 0, -0.1], 'upperarm.L': [0.2, 0, 0.1], 'forearm.R': [0, 0, 0], 'forearm.L': [0, 0, 0] }, { hips: [0, -0.42, 0] }],
  ],
};
const victory = {
  name: 'victory', duration: 1.2, keys: [
    [0, {}],
    [0.45, { 'upperarm.R': [-2.9, 0, 0.1], 'forearm.R': [-0.2, 0, 0], spine: [-0.15, 0, 0], head: [-0.25, 0, 0], 'upperarm.L': [-0.4, 0, 0.5] }, { hips: [0, 0.02, 0] }],
    [1.2, { 'upperarm.R': [-2.8, 0, 0.12], 'forearm.R': [-0.25, 0, 0], spine: [-0.1, 0, 0], head: [-0.2, 0, 0], 'upperarm.L': [-0.35, 0, 0.45] }, { hips: [0, 0.01, 0] }],
  ],
};
const alert = {
  name: 'alert', duration: 0.8, keys: [
    [0, {}],
    [0.35, { 'upperarm.L': [-1.25, 0, 0.1], 'forearm.L': [-1.05, 0, 0], head: [0.05, 0.25, 0], spine: [-0.08, 0, 0], 'thigh.L': [-0.25, 0, 0], 'shin.L': [0.35, 0, 0] }, { hips: [0, -0.05, -0.03] }],
    [0.8, { 'upperarm.L': [-1.2, 0, 0.1], 'forearm.L': [-1.0, 0, 0], head: [0.05, 0.15, 0], spine: [-0.06, 0, 0], 'thigh.L': [-0.25, 0, 0], 'shin.L': [0.35, 0, 0] }, { hips: [0, -0.05, -0.03] }],
  ],
};
const yieldK = {
  name: 'yield', duration: 1.6, keys: [
    [0, {}],
    [0.8, { 'thigh.L': [-1.4, 0, 0], 'shin.L': [1.6, 0, 0], 'thigh.R': [-0.2, 0, 0], 'shin.R': [2.0, 0, 0], spine: [0.35, 0, 0], head: [0.6, 0, 0], 'upperarm.R': [0.1, 0, -0.2], 'forearm.R': [0.2, 0, 0], 'hand.R': [-1.2, 0, 0] }, { hips: [0, -0.36, 0.05] }],
    [1.6, { 'thigh.L': [-1.45, 0, 0], 'shin.L': [1.65, 0, 0], 'thigh.R': [-0.2, 0, 0], 'shin.R': [2.05, 0, 0], spine: [0.4, 0, 0], head: [0.7, 0, 0], 'upperarm.R': [0.1, 0, -0.2], 'forearm.R': [0.2, 0, 0], 'hand.R': [-1.3, 0, 0] }, { hips: [0, -0.37, 0.05] }],
  ],
};

// ---------------- knight (horse + rider) clips ----------------
const horseIdle = {
  name: 'idle', duration: 2.4, loop: true, keys: [
    [0, { 'horse.neck': [0, 0, 0], 'horse.head': [0.1, 0, 0], 'horse.tail': [0.2, 0.15, 0], 'cape.1': [0.2, 0, 0] }],
    [1.2, { 'horse.neck': [0.08, 0.05, 0], 'horse.head': [0.2, 0.06, 0], 'horse.tail': [0.25, -0.15, 0], chest: [-0.03, 0, 0], 'cape.1': [0.25, 0, 0] }, { 'horse.body': [0, 0.008, 0] }],
    [2.4, { 'horse.neck': [0, 0, 0], 'horse.head': [0.1, 0, 0], 'horse.tail': [0.2, 0.15, 0], 'cape.1': [0.2, 0, 0] }],
  ],
};
function gallop(name, dur, amp) {
  const k = (ph, a, b, lift) => [ph * dur, {
    'leg.FL.u': [-a * amp, 0, 0], 'leg.FR.u': [-b * amp, 0, 0], 'leg.BL.u': [b * amp, 0, 0], 'leg.BR.u': [a * amp, 0, 0],
    'leg.FL.l': [Math.max(0, a) * amp * 1.4, 0, 0], 'leg.FR.l': [Math.max(0, b) * amp * 1.4, 0, 0],
    'leg.BL.l': [-Math.max(0, -b) * amp, 0, 0], 'leg.BR.l': [-Math.max(0, -a) * amp, 0, 0],
    'horse.body': [0.06 * a * amp, 0, 0], 'horse.neck': [0.15 * b * amp, 0, 0], 'horse.tail': [0.4, 0, 0],
    spine: [0.1 * amp, 0, 0], 'cape.1': [0.6 * amp, 0, 0], 'cape.2': [0.4 * amp, 0, 0],
  }, { 'horse.body': [0, lift * amp, 0] }];
  return { name, duration: dur, loop: true, keys: [k(0, 1, 0.6, 0), k(0.25, 0.3, -0.4, 0.06), k(0.5, -1, -0.6, 0), k(0.75, -0.3, 0.4, 0.06), k(1, 1, 0.6, 0)] };
}
const horseWalk = gallop('walk', 0.7, 0.55);
const horseRun = gallop('run', 0.5, 0.85);
const horseLeap = {
  name: 'leap', duration: 1.0, keys: [
    [0, {}],
    [0.2, { 'horse.body': [0.15, 0, 0], 'leg.BL.u': [0.5, 0, 0], 'leg.BR.u': [0.5, 0, 0], 'leg.BL.l': [-0.6, 0, 0], 'leg.BR.l': [-0.6, 0, 0] }, { 'horse.body': [0, -0.08, 0] }],
    [0.45, { 'horse.body': [-0.25, 0, 0], 'leg.FL.u': [-1.2, 0, 0], 'leg.FR.u': [-1.1, 0, 0], 'leg.FL.l': [1.6, 0, 0], 'leg.FR.l': [1.5, 0, 0], 'leg.BL.u': [0.9, 0, 0], 'leg.BR.u': [0.9, 0, 0], 'horse.tail': [0.9, 0, 0], spine: [0.25, 0, 0], 'cape.1': [0.9, 0, 0], 'cape.2': [0.6, 0, 0] }],
    [0.7, { 'horse.body': [0.15, 0, 0], 'leg.FL.u': [-0.4, 0, 0], 'leg.FR.u': [-0.5, 0, 0], 'leg.BL.u': [0.9, 0, 0], 'leg.BR.u': [0.8, 0, 0], 'horse.tail': [0.6, 0, 0], 'cape.1': [0.7, 0, 0] }],
    [0.85, { 'horse.body': [0.05, 0, 0], 'leg.FL.l': [0.4, 0, 0], 'leg.FR.l': [0.4, 0, 0] }, { 'horse.body': [0, -0.06, 0] }],
    [1.0, {}, { 'horse.body': [0, 0, 0] }],
  ],
};
const horseAttack = {
  name: 'attack_charge', duration: 1.0, impact: 0.55, keys: [
    [0, {}],
    [0.3, { 'horse.body': [-0.55, 0, 0], 'leg.FL.u': [-1.4, 0, 0], 'leg.FR.u': [-1.2, 0, 0], 'leg.FL.l': [1.7, 0, 0], 'leg.FR.l': [1.6, 0, 0], 'leg.BL.u': [0.5, 0, 0], 'leg.BR.u': [0.5, 0, 0], 'horse.neck': [-0.3, 0, 0], 'upperarm.R': [0.6, 0, 0], spine: [-0.2, 0, 0] }, { 'horse.body': [0, 0.12, -0.1] }],
    [0.55, { 'horse.body': [0.25, 0, 0], 'leg.FL.u': [-0.5, 0, 0], 'leg.FR.u': [-0.3, 0, 0], 'horse.neck': [0.2, 0, 0], 'upperarm.R': [-0.9, 0, 0.1], 'forearm.R': [0.2, 0, 0], spine: [0.35, 0, 0], 'cape.1': [0.8, 0, 0] }, { 'horse.body': [0, -0.03, 0.35] }],
    [0.75, { 'horse.body': [0.1, 0, 0], 'upperarm.R': [-0.7, 0, 0.1], spine: [0.2, 0, 0] }, { 'horse.body': [0, 0, 0.25] }],
    [1.0, {}, { 'horse.body': [0, 0, 0] }],
  ],
};
const horseReact = {
  name: 'react', duration: 0.8, keys: [
    [0, {}],
    [0.25, { 'horse.body': [-0.35, 0.2, 0], 'horse.neck': [-0.4, 0.3, 0], spine: [-0.4, 0, 0], 'leg.FL.u': [-0.9, 0, 0], 'leg.FR.u': [-0.6, 0, 0] }, { 'horse.body': [0, 0.05, -0.12] }],
    [0.8, {}, { 'horse.body': [0, 0, 0] }],
  ],
};
const horseDefeat = {
  name: 'defeat', duration: 1.2, keys: [
    [0, {}],
    [0.5, { 'horse.body': [0.2, 0, 0.25], 'leg.FL.u': [-0.8, 0, 0], 'leg.FL.l': [2.0, 0, 0], 'leg.FR.u': [-0.8, 0, 0], 'leg.FR.l': [2.0, 0, 0], 'horse.neck': [0.6, 0, 0], spine: [0.5, 0, 0], head: [0.5, 0, 0] }, { 'horse.body': [0, -0.35, 0] }],
    [1.2, { 'horse.body': [0.25, 0, 0.3], 'leg.FL.u': [-0.9, 0, 0], 'leg.FL.l': [2.2, 0, 0], 'leg.FR.u': [-0.9, 0, 0], 'leg.FR.l': [2.2, 0, 0], 'leg.BL.u': [-0.6, 0, 0], 'leg.BL.l': [1.4, 0, 0], 'leg.BR.u': [-0.6, 0, 0], 'leg.BR.l': [1.4, 0, 0], 'horse.neck': [0.9, 0, 0], spine: [0.6, 0, 0], head: [0.6, 0, 0] }, { 'horse.body': [0, -0.55, 0] }],
  ],
};
const horseVictory = {
  name: 'victory', duration: 1.2, keys: [
    [0, {}],
    [0.5, { 'horse.body': [-0.5, 0, 0], 'leg.FL.u': [-1.3, 0, 0], 'leg.FL.l': [1.6, 0, 0], 'leg.FR.u': [-1.1, 0, 0], 'leg.FR.l': [1.5, 0, 0], 'upperarm.R': [-2.6, 0, 0.1], 'horse.neck': [-0.3, 0, 0] }, { 'horse.body': [0, 0.12, -0.08] }],
    [1.2, { 'horse.body': [0, 0, 0], 'upperarm.R': [-2.4, 0, 0.1] }, { 'horse.body': [0, 0, 0] }],
  ],
};

export const CLIPS = {
  human: { idle, walk, run, react, defeat, victory, alert, yield: yieldK },
  attack: { p: attackPawn, r: attackRook, b: attackBishop, q: attackQueen, k: attackKing, n: horseAttack },
  horse: { idle: horseIdle, walk: horseWalk, run: horseRun, leap: horseLeap, react: horseReact, defeat: horseDefeat, victory: horseVictory, alert: horseIdle, yield: horseDefeat },
};

export function clipFor(type, name) {
  if (name.startsWith('attack')) return CLIPS.attack[type];
  if (type === 'n') return CLIPS.horse[name] || CLIPS.horse.idle;
  return CLIPS.human[name] || CLIPS.human.idle;
}

// a character may carry its own clips (medieval.js: long weapons); everything else comes from the shared library
export const clipOf = (ch, name) => ch.clips?.[name] || clipFor(ch.type, name);

// ---- sampling ----
function sampleKeys(clip, t) {
  const keys = clip.keys;
  let tt = clip.loop ? ((t % clip.duration) + clip.duration) % clip.duration : Math.min(Math.max(t, 0), clip.duration);
  let i = 0;
  while (i < keys.length - 2 && tt > keys[i + 1][0]) i++;
  const a = keys[i], b = keys[Math.min(i + 1, keys.length - 1)];
  const span = Math.max(1e-6, b[0] - a[0]);
  let u = Math.min(1, Math.max(0, (tt - a[0]) / span));
  u = u * u * (3 - 2 * u);
  return [a, b, u];
}
const ZERO = [0, 0, 0];
// Returns {rot: {bone:[x,y,z]}, off: {bone:[x,y,z]}}
export function samplePose(clip, t) {
  const [a, b, u] = sampleKeys(clip, t);
  const rot = {}, off = {};
  const bonesR = new Set([...Object.keys(a[1]), ...Object.keys(b[1])]);
  for (const bn of bonesR) {
    const x = a[1][bn] || ZERO, y = b[1][bn] || ZERO;
    rot[bn] = [x[0] + (y[0] - x[0]) * u, x[1] + (y[1] - x[1]) * u, x[2] + (y[2] - x[2]) * u];
  }
  const oa = a[2] || {}, ob = b[2] || {};
  for (const bn of new Set([...Object.keys(oa), ...Object.keys(ob)])) {
    const x = oa[bn] || ZERO, y = ob[bn] || ZERO;
    off[bn] = [x[0] + (y[0] - x[0]) * u, x[1] + (y[1] - x[1]) * u, x[2] + (y[2] - x[2]) * u];
  }
  return { rot, off };
}
export function blendPose(p, q, w) {
  if (w <= 0) return p; if (w >= 1) return q;
  const rot = {}, off = {};
  for (const bn of new Set([...Object.keys(p.rot), ...Object.keys(q.rot)])) {
    const x = p.rot[bn] || ZERO, y = q.rot[bn] || ZERO;
    rot[bn] = [x[0] + (y[0] - x[0]) * w, x[1] + (y[1] - x[1]) * w, x[2] + (y[2] - x[2]) * w];
  }
  for (const bn of new Set([...Object.keys(p.off), ...Object.keys(q.off)])) {
    const x = p.off[bn] || ZERO, y = q.off[bn] || ZERO;
    off[bn] = [x[0] + (y[0] - x[0]) * w, x[1] + (y[1] - x[1]) * w, x[2] + (y[2] - x[2]) * w];
  }
  return { rot, off };
}

const _eu = new THREE.Euler();
export function applyPose(ch, pose) {
  const stance = ch.stance || STANCE[ch.type] || {}, k = ch.offK ?? 1;   // offK: short legs bob and kneel less
  for (const [name, bone] of Object.entries(ch.bones)) {
    const s = stance[name] || ZERO, r = pose.rot[name] || ZERO;
    _eu.set(s[0] + r[0], s[1] + r[1], s[2] + r[2]);
    bone.quaternion.setFromEuler(_eu);
    const o = pose.off[name];
    const rest = ch.rest[name];
    if (o) bone.position.set(rest.x + o[0] * k, rest.y + o[1] * k, rest.z + o[2] * k);
    else bone.position.copy(rest);
  }
}

// Export clips as THREE.AnimationClip (for the library manifest / GLB export).
export function toAnimationClip(clip, type) {
  const stance = STANCE[type] || {};
  const tracks = [];
  const bones = new Set();
  clip.keys.forEach(k => Object.keys(k[1]).forEach(b => bones.add(b)));
  Object.keys(stance).forEach(b => bones.add(b));
  const steps = Math.max(2, Math.round(clip.duration * 30) + 1);
  for (const bn of bones) {
    const times = [], vals = [];
    for (let i = 0; i < steps; i++) {
      const t = clip.duration * i / (steps - 1);
      const p = samplePose(clip, t);
      const s = stance[bn] || ZERO, r = p.rot[bn] || ZERO;
      const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(s[0] + r[0], s[1] + r[1], s[2] + r[2]));
      times.push(t); vals.push(q.x, q.y, q.z, q.w);
    }
    tracks.push(new THREE.QuaternionKeyframeTrack(`${bn}.quaternion`, times, vals));
  }
  return new THREE.AnimationClip(clip.name, clip.duration, tracks);
}
