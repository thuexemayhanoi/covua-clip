// Battle choreography: turns the engine-verified move list (episode.plies) into per-piece
// actions and evaluates every piece's transform + pose as a pure function of t.
// The board result is never altered: pieces only ever end on the squares the game record says.
import * as THREE from 'three';
import { sqToVec, sqToXZ, clamp, smooth, seg, lerp, lerpAngle, hashStr, easeOut } from './util.js';
import { clipOf, samplePose, blendPose, applyPose } from './clips.js';

const FORWARD = { w: Math.PI, b: 0 };
// strike distance: pedestals are 0.31-0.41 m in radius, so these keep a ~0.25 m gap between the two bases
// (QA vision flagged bodies overlapping at the old 0.62-0.85); the bishop's blast is ranged and stands further off
const REACH = { p: 0.92, n: 1.45, b: 1.3, r: 0.96, q: 1.1, k: 0.96 };   // the horse body is long: its head reached the victim at 1.15
// 36 attack pairings (attacker x victim): strike distance adds the victim's body radius; knockback and
// reaction strength = attacker weapon weight x victim mass. Every pair resolves to its own parameter set.
const BODY = { p: 0.0, n: 0.2, b: 0.03, r: 0.06, q: 0.03, k: 0.05 };
const WEIGHT = { p: 0.7, n: 1.25, b: 0.85, r: 1.2, q: 0.95, k: 1.05 };   // thrust, charge, blast, smash, lunge, cleave
const MASS = { p: 1.0, n: 0.55, b: 0.95, r: 0.75, q: 0.9, k: 0.8 };
export function pairParams(att, vic) {
  return { reach: REACH[att] + BODY[vic], knock: 0.22 * WEIGHT[att] * MASS[vic], react: clamp(0.45 + 0.45 * WEIGHT[att] * MASS[vic], 0.4, 1) };
}
const LAO = 0.46;    // ô: sau cú đánh quân tấn công dừng cách tâm ô đích chừng này
const STRIDE = 1.4; // model meters per walk cycle

const yawTo = (dx, dz) => Math.atan2(dx, dz);

// Capture choreography: 8 steps as fractions of the action window (see docs/ANIMATION_LIBRARY.md)
export const CAPTURE_STEPS = [
  ['anticipation', 0.0, 0.1], ['approach', 0.1, 0.35], ['windup', 0.35, 0.47], ['strike', 0.47, 0.55],
  ['impact', 0.55, 0.6], ['reaction', 0.6, 0.68], ['defeat', 0.66, 0.86], ['occupy', 0.86, 1.0],
];
const ATTACK_WIN = [0.35, 0.66];
const OCCUPY = 0.86;        // attacker starts walking onto the victim's square
const VICTIM_GONE = 0.85;   // victim opacity reaches 0 (fraction of the capture window)

// Hit-stop: both warriors freeze for HS seconds at the moment of impact, then catch up over CU seconds, so the
// blow reads as a heavy contact while every later key (dissolve, occupy, square change) keeps its original time.
const CU = 0.18;
export function hitStop(t, ti, HS = 0.09) {
  if (t < ti) return t;
  if (t < ti + HS) return ti;
  if (t < ti + HS + CU) return ti + (t - ti - HS) * (HS + CU) / CU;
  return t;
}

// Steel set (camera high and still): on the straight line attacker and victim cover each other on screen. The attacker
// swings out to the side instead, where neither it nor the falling victim meets another piece, and where the two stand
// side by side for the camera. Pure function of the position, so every render of a move is the same.
const GOC_DANH = [0, 12, -12, 24, -24, 36, -36, 48, -48, 60, -60, 72, -72].map((g) => g * Math.PI / 180);
export function theDanh(A, V, reach, khac, nhay = false, canh = 0.9) {
  const d = V.clone().sub(A).setY(0).normalize(), P0 = V.clone().addScaledVector(d, -Math.min(reach, V.distanceTo(A)));
  const cham = (x, z, r) => khac.reduce((s, q) => s + Math.max(0, r - Math.hypot(x - q.x, z - q.z)), 0);
  let tot = null;
  for (const g of GOC_DANH) {
    const h = d.clone().applyAxisAngle(new THREE.Vector3(0, 1, 0), g), P = V.clone().addScaledVector(h, -reach);
    let c = 14 * cham(P.x, P.z, 0.84) + 0.45 * Math.abs(g) - canh * Math.abs(h.x) - 0.25 * h.z;   // and rather with its face to the camera
    for (const s of [0.5, 0.9, 1.3]) c += 1.1 * cham(V.x + h.x * s, V.z + h.z * s, 0.8);           // where the victim falls
    for (const [q, m] of [[P, 3.75], [V.clone().addScaledVector(h, 0.8), 3.95]]) c += 9 * Math.max(0, Math.abs(q.x) - m, Math.abs(q.z) - m);                              // cả hai quân ở trong khung hình
    if (!nhay) for (const s of [0.6, 0.75, 0.9]) { const q = duongDanh(A, P0, P, s); c += 2 * cham(q.x, q.z, 0.8); }
    if (!tot || c < tot.c - 1e-9) tot = { c, P, P0, dir: h };
  }
  return tot;
}
// along the move's own line first, then out to the side
const duongDanh = (A, P0, P, s) => A.clone().lerp(P0, s).addScaledVector(P.clone().sub(P0), smooth(seg(s, 0.4, 1)));

// Quân bị ăn ngã theo loại quân (QA WCL060: "nạn nhân ngã giống nhau"): Tốt văng xa, Mã đổ nghiêng, Xe nặng nên chỉ lật tại chỗ,
// Hậu và Tượng xoay người rồi ngã. Hướng ngã chọn về phía trống để không đè lên quân bên cạnh. [góc ưa thích, văng xa tối đa (ô), độ xoay, giây ngã]
export const KIEU_NGA = { p: [0, 1.1, 0.5, 0.26], n: [50, 0.95, 0.35, 0.3], b: [20, 0.95, 1.1, 0.3], r: [0, 0.8, 0, 0.36], q: [32, 0.9, 2.1, 0.32], k: [0, 0.8, 0, 0.36] };
export function huongNga(V, dir, khac, type) {
  let tot = null;
  for (const g of [0, 18, -18, 35, -35, 52, -52, 70, -70, 90, -90, 110, -110, 125, -125]) {
    const h = dir.clone().applyAxisAngle(new THREE.Vector3(0, 1, 0), g * Math.PI / 180);
    let c = 0.003 * Math.abs(Math.abs(g) - KIEU_NGA[type][0]) + 0.55 * Math.max(0, 0.25 - h.z);   // ngã về phía sau quân tấn công thì bị che: tránh
    for (const s of [0.6, 1.0, 1.4]) c += khac.reduce((x, q) => x + Math.max(0, 0.78 - Math.hypot(V.x + h.x * s - q.x, V.z + h.z * s - q.z)), 0);
    for (const m of [V.x + h.x * 1.8, V.z + h.z * 1.8]) c += 9 * Math.max(0, Math.abs(m) - 3.75);   // cả đầu lẫn vũ khí nằm trong bàn: QA WCL052, nạn nhân đè lên nhãn tọa độ
    if (!tot || c < tot.c - 1e-9) tot = { c, h, goc: g * Math.PI / 180 };
  }
  // văng xa tới đâu còn trống: thân nằm dài khoảng 0,75 ô tính từ chân
  tot.xa = 0.56;
  for (let x = KIEU_NGA[type][1]; x > 0.56; x -= 0.06) {
    const D = [x, x + 0.7].map((s) => V.clone().addScaledVector(tot.h, s));
    if (D.every((q) => Math.max(Math.abs(q.x), Math.abs(q.z)) < 3.95 && khac.every((k) => Math.hypot(q.x - k.x, q.z - k.z) > 0.62))) { tot.xa = x; break; }
  }
  return tot;
}

const TO_LEN = { p: 0.55, n: 0.45, b: 0.42, r: 0.42, q: 0.42, k: 0.4 };   // quân càng mạnh lúc đánh càng lớn
export class Choreographer {
  constructor(episode, chars, fx, palettes) {
    this.ep = episode;
    this.chars = chars;           // id -> character
    this.fx = fx;
    this.palettes = palettes;
    this.actions = {};            // id -> [action]
    this.squares = {};            // id -> [[t, square]]
    this.lifetimes = {};          // id -> {born, gone}
    this.chien2 = episode.boardView?.chien === 2;   // cảnh đánh bản 2 (QA QL01), bật theo kế hoạch dựng; không bật thì hình y như cũ
    for (const p of episode.pieces) {
      this.actions[p.id] = [];
      this.squares[p.id] = [[-1e9, p.square]];
      this.lifetimes[p.id] = { born: p.square ? -1e9 : Infinity, gone: Infinity };
    }
    this._build();
  }

  // bộ quân thép: hai quân đang giao đấu to lên gần một nửa (máy quay đứng yên nên quân phải lớn lên thay cho cận cảnh), để nhìn trên điện thoại vẫn rõ ai đánh ai
  phong(id, t) {
    let k = 0;
    for (const a of this.actions[id]) if (a.the) { const D = a.t1 - a.t0; k = Math.max(k, (a.kind === 'victim' ? 0.85 : 1) * smooth(seg(t, a.t0 + 0.1 * D, a.t0 + 0.33 * D)) * (1 - smooth(seg(t, a.t0 + 0.78 * D, a.t0 + 0.96 * D)))); }
    return 1 + TO_LEN[this.chars[id].type] * (this.chien2 ? 0.62 : 1) * k;   // bản 2: đã có ô cận cảnh, quân lớn vừa phải để không trùm lên ô bên cạnh
  }

  // bộ quân thép: quân đứng sát hai bên giao đấu thu nhỏ lại một chút trong lúc đánh để không che đòn; vẫn ở nguyên ô
  nhuong(id, t) {
    let k = 0;
    for (const g of this.giaoDau) {
      if (t <= g.t0 || t >= g.t1 || g.a === id || g.v === id) continue;
      const D = g.t1 - g.t0, X = sqToVec(this.squareAt(id, g.t0));
      const gan = 1 - smooth(seg(Math.min(X.distanceTo(g.V), X.distanceTo(g.P), X.distanceTo(g.N)), 1.0, 1.7));
      k = Math.max(k, gan * smooth(seg(t, g.t0 + 0.08 * D, g.t0 + 0.3 * D)) * (1 - smooth(seg(t, g.t0 + 0.8 * D, g.t1))));
    }
    return 1 - (this.chien2 ? 0.22 : 0.32) * k;
  }

  // bản 2: quân ngoài cuộc đứng sát thì lùi khỏi chỗ đánh chừng một phần tư ô rồi về lại (QA QL03: "hai quân chồng thành một khối với quân bên cạnh")
  ne(id, t, pos) {
    for (const g of this.giaoDau) {
      if (t <= g.t0 || t >= g.t1 || g.a === id || g.v === id) continue;
      const D = g.t1 - g.t0, X = sqToVec(this.squareAt(id, g.t0)), gan = [g.V, g.P, g.N].reduce((a, b) => (X.distanceTo(b) < X.distanceTo(a) ? b : a)), xa = X.distanceTo(gan);
      const k = (1 - smooth(seg(xa, 0.95, 1.6))) * smooth(seg(t, g.t0 + 0.08 * D, g.t0 + 0.3 * D)) * (1 - smooth(seg(t, g.t0 + 0.8 * D, g.t1))), h = X.clone().sub(gan).setY(0);
      if (k <= 0 || h.lengthSq() < 1e-4) continue;
      h.normalize().multiplyScalar(0.26 * k); pos.x = clamp(pos.x + h.x, -3.62, 3.62); pos.z = clamp(pos.z + h.z, -3.62, 3.62);
    }
  }

  _push(id, a) { (this.actions[id] ||= []).push(a); }

  _build() {
    const ep = this.ep;
    const plies = ep.plies;
    this.giaoDau = [];
    for (let i = 0; i < plies.length; i++) {
      const P = plies[i];
      const D = P.t1 - P.t0;
      const next = plies[i + 1];
      const holdEnd = next ? next.t0 : ep.duration + 10;
      const promo = P.promotion;
      const capWindow = promo && P.capture ? 0.72 : 1.0;   // capture-promotion: capture first, transform after
      for (const mv of P.moves) {
        const type = this.chars[mv.id].type;
        if (P.capture && mv.id === P.moves[0].id) {
          const victim = this.chars[P.capture.id];
          const a = { kind: 'attack', t0: P.t0, t1: P.t0 + D * capWindow, from: mv.from, to: mv.to, victimSq: P.capture.square, type, decisive: !!P.decisive, pair: pairParams(type, victim.type) };
          this._push(mv.id, a);
          if (this.chars[mv.id].thep) {
            const khac = ep.pieces.filter((p) => p.id !== mv.id && p.id !== P.capture.id && this.lifetimes[p.id].gone > P.t0 && this.lifetimes[p.id].born <= P.t0).map((p) => sqToVec(this.squareAt(p.id, P.t0)));
            a.pair = { ...a.pair, reach: a.pair.reach * (this.chien2 ? { p: 1.95, b: 1.78, n: 1.62, r: 1.42 }[type] ?? 1.9 : 1.4) };   // hai quân to lên lúc giao đấu nên đứng xa nhau hơn một chút
            a.the = theDanh(sqToVec(mv.from), sqToVec(P.capture.square), a.pair.reach, khac, type === 'n', this.chien2 ? 1.8 : 0.9);
            const ng = huongNga(sqToVec(P.capture.square), a.the.dir, khac, victim.type); a.the.nga = ng.h; a.the.gocNga = ng.goc; a.the.xa = this.chien2 ? Math.min(ng.xa, 0.66) : ng.xa;
            this.giaoDau.push({ a: mv.id, v: P.capture.id, t0: a.t0, t1: a.t1, V: sqToVec(P.capture.square), P: new THREE.Vector3(a.the.P.x, 0, a.the.P.z), N: sqToVec(P.capture.square).addScaledVector(ng.h, ng.xa + 0.35) });
          }
          const tImpact = a.t0 + (a.t1 - a.t0) * (ATTACK_WIN[0] + (ATTACK_WIN[1] - ATTACK_WIN[0]) * clipOf(this.chars[mv.id], 'attack').impact);
          a.tImpact = tImpact;
          this._push(P.capture.id, { kind: 'victim', t0: P.t0, t1: a.t1, tImpact, attackerFrom: mv.from, sq: P.capture.square, decisive: !!P.decisive, pair: a.pair, the: a.the, att: type });
          this.lifetimes[P.capture.id].gone = a.t0 + (a.t1 - a.t0) * 0.9;
          const col = this.palettes[victim.color].glow;
          const vpos = sqToVec(P.capture.square);
          // contact point: between the two warriors, at chest height of the victim
          const toA = sqToVec(mv.from).sub(vpos).setY(0); if (toA.lengthSq() > 1e-6) toA.normalize(); if (a.the) toA.copy(a.the.dir).negate();
          const hit = vpos.clone().addScaledVector(toA, 0.22).setY(0.62 * (victim.height ?? 1));
          if (a.the) hit.copy(vpos).addScaledVector(a.the.nga, 0.34).setY(0.5 * victim.height);   // quân tấn công lao vào ô: tia lửa ở phía nạn nhân văng đi
          if (!a.the) this.fx.add('sparks', tImpact, hit, 0xfff6d0, hashStr(P.capture.id + i));
          if (!a.the) this.fx.add('ring', tImpact, hit, 0xffe8b0, hashStr(P.capture.id) + 3 * i);
          if (!a.the) this.fx.add('dust', tImpact + (a.t1 - a.t0) * 0.08, vpos, col, hashStr(P.capture.id) + i);
          if (type === 'b') {
            this.fx.add('blast', tImpact, vpos.clone().setY(0.5), this.palettes[this.chars[mv.id].color].glow, hashStr(mv.id) + i);
            // staff orb (right hand, raised in the strike) to the victim's chest: the augur's blow is a beam of light
            const A0 = a.the ? a.the.P.clone() : sqToVec(mv.from), dirB = vpos.clone().sub(A0).setY(0); const dB = dirB.length(); dirB.normalize();
            const Ab = dB > a.pair.reach ? vpos.clone().addScaledVector(dirB, -a.pair.reach) : A0;
            const bv = this.chars[mv.id], orb = Ab.clone().addScaledVector(dirB, bv.clips ? 0.62 : 0.15).setY((bv.clips ? 0.55 : 1.0) * bv.height);
            if (bv.clips) orb.add(new THREE.Vector3(-dirB.z, 0, dirB.x).multiplyScalar(0.24));   // medieval bishop: the crook is out in front, on his right
            this.fx.add('beam', tImpact - 0.12, orb, 0xfff0b0, hashStr(mv.id) + 5 * i, hit);
          }
          if (!a.the) this.fx.add('flash', tImpact, hit, 0xfff4d6, hashStr(mv.id) + 31 * i);
          if (!a.the) this.fx.add('shock', tImpact, vpos.clone().setY(0.06), 0xd8c7a4, hashStr(P.capture.id) + 7 * i);
        } else {
          const castleRook = P.kind === 'castle' && type === 'r';
          this._push(mv.id, { kind: castleRook ? 'castle_rook' : (type === 'n' ? 'leap' : 'walk'), t0: P.t0, t1: P.t0 + D * (promo ? 0.6 : 1.0), from: mv.from, to: mv.to, type });
        }
        this.squares[mv.id].push([P.t1, mv.to]);
      }
      if (promo) {
        const tP = P.t0 + D * (P.capture ? capWindow : 0.6);
        this._push(promo.fromId, { kind: 'promo_out', t0: tP, t1: P.t1, sq: promo.square });
        this._push(promo.toId, { kind: 'promo_in', t0: tP, t1: P.t1, sq: promo.square });
        this.lifetimes[promo.fromId].gone = P.t1;
        this.lifetimes[promo.toId].born = tP;
        this.squares[promo.toId] = [[tP, promo.square]];
        this.fx.add('burst', tP + (P.t1 - tP) * 0.25, sqToVec(promo.square), this.palettes[this.chars[promo.toId].color].glow, hashStr(promo.toId));
      }
      if (P.check && P.kingId) {
        if (P.mate) {
          this._push(P.kingId, { kind: 'hold', clip: 'yield', t0: P.t1, t1: ep.duration + 100 });
          this._push(P.moves[0].id, { kind: 'hold', clip: 'victory', t0: P.t1 + 0.4, t1: ep.duration + 100, faceKing: P.kingSq });
        } else {
          this._push(P.kingId, { kind: 'hold', clip: 'alert', t0: P.t1, t1: holdEnd });
        }
      }
    }
    for (const id of Object.keys(this.actions)) this.actions[id].sort((a, b) => a.t0 - b.t0);
  }

  squareAt(id, t) {
    const s = this.squares[id];
    let sq = s[0][1];
    for (const [tt, q] of s) { if (tt <= t) sq = q; else break; }
    return sq;
  }

  // returns {visible, pos, yaw, pose, opacity, scale, glow}
  stateAt(id, t) {
    const ch = this.chars[id];
    const life = this.lifetimes[id];
    const st = { visible: true, pos: null, yaw: FORWARD[ch.color], pose: null, opacity: 1, scale: 1, glow: 0, lean: 0 };
    if (t < life.born || t > life.gone) { st.visible = false; return st; }
    const sq = this.squareAt(id, t);
    if (!sq) { st.visible = false; return st; }
    st.pos = sqToVec(sq);
    const phase = (hashStr(id) % 1000) / 1000 * 2.4;
    let pose = samplePose(clipOf(ch, 'idle'), t + phase);
    let act = null;
    for (const a of this.actions[id]) if (t >= a.t0 && t <= a.t1) act = a;
    // lingering hold actions (alert / yield / victory) are active across their window
    // hit-stop holds the attacker on its blow; the victim is not frozen: its recoil starts on the impact frame
    if (act) pose = this._evalAction(ch, act, act.tImpact !== undefined && act.kind !== 'victim' ? hitStop(t, act.tImpact, this.chien2 ? 0.2 : 0.09) : t, st, pose, t);
    st.pose = pose;
    return st;
  }

  _walkTo(ch, st, from, to, u, t0dur, baseYaw, opts = {}) {
    // u in [0,1] over the whole window: turn 0-0.15, travel 0.15-0.85, turn back 0.85-1
    const A = sqToVec(from), B = to instanceof THREE.Vector3 ? to : sqToVec(to);
    const dx = B.x - A.x, dz = B.z - A.z, dist = Math.hypot(dx, dz);
    const yMove = dist > 1e-4 ? yawTo(dx, dz) : baseYaw;
    const tu = opts.turn ?? 0.15;
    const k = smooth(seg(u, tu, 1 - tu));
    st.pos = A.clone().lerp(B, k);
    if (u < tu) st.yaw = lerpAngle(baseYaw, yMove, smooth(u / tu));
    else if (u > 1 - tu) st.yaw = lerpAngle(yMove, opts.endYaw ?? baseYaw, smooth((u - (1 - tu)) / tu));
    else st.yaw = yMove;
    const speed = dist / Math.max(0.05, t0dur * (1 - 2 * tu));
    const clipName = speed > 2.4 ? 'run' : 'walk';
    const clip = clipOf(ch, clipName);
    const travelled = dist * k;
    const cycles = travelled / ((ch.stride ?? STRIDE) * ch.scale * (clipName === 'run' ? 1.6 : 1));
    const moving = clamp(Math.min(seg(u, tu * 0.5, tu * 1.3), 1 - seg(u, 1 - tu * 1.3, 1 - tu * 0.5)));
    return { clip, ct: cycles * clip.duration, w: moving };
  }

  _evalAction(ch, a, t, st, idlePose, tThat = t) {
    const D = a.t1 - a.t0;
    const u = clamp((t - a.t0) / D);
    const base = FORWARD[ch.color];
    if (a.kind === 'walk' || a.kind === 'castle_rook') {
      let to = a.to;
      if (a.kind === 'castle_rook') {
        // detour one lane behind the king's path so the two never intersect
        const back = ch.color === 'w' ? 0.55 : -0.55;
        const A = sqToVec(a.from), B = sqToVec(a.to);
        const pts = [A, A.clone().setZ(A.z + back), B.clone().setZ(B.z + back), B];
        const L = [0, pts[0].distanceTo(pts[1]), pts[1].distanceTo(pts[2]), pts[2].distanceTo(pts[3])];
        const total = L[1] + L[2] + L[3];
        const k = smooth(seg(u, 0.1, 0.9)) * total;
        let acc = 0, p = pts[3].clone(), dir = new THREE.Vector3(0, 0, 1);
        for (let i = 1; i < 4; i++) {
          if (k <= acc + L[i] || i === 3) { const f = clamp((k - acc) / Math.max(1e-6, L[i])); p = pts[i - 1].clone().lerp(pts[i], f); dir = pts[i].clone().sub(pts[i - 1]); break; }
          acc += L[i];
        }
        st.pos = p;
        const yMove = yawTo(dir.x, dir.z);
        st.yaw = u < 0.1 ? lerpAngle(base, yMove, smooth(u / 0.1)) : u > 0.9 ? lerpAngle(yMove, base, smooth((u - 0.9) / 0.1)) : yMove;
        const clip = clipOf(ch, 'walk');
        const moving = clamp(Math.min(seg(u, 0.05, 0.14), 1 - seg(u, 0.86, 0.95)));
        return blendPose(idlePose, samplePose(clip, k / ((ch.stride ?? STRIDE) * ch.scale) * clip.duration), moving);
      }
      const w = this._walkTo(ch, st, a.from, to, u, D, base);
      return blendPose(idlePose, samplePose(w.clip, w.ct), w.w);
    }
    if (a.kind === 'leap') {
      // knight: L-shaped jump arc over other pieces
      const A = sqToVec(a.from), B = sqToVec(a.to);
      const k = smooth(seg(u, 0.12, 0.88));
      st.pos = A.clone().lerp(B, k);
      st.pos.y = Math.sin(Math.PI * seg(u, 0.18, 0.82)) * 1.05;
      const yMove = yawTo(B.x - A.x, B.z - A.z);
      st.yaw = u < 0.12 ? lerpAngle(base, yMove, smooth(u / 0.12)) : u > 0.88 ? lerpAngle(yMove, base, smooth((u - 0.88) / 0.12)) : yMove;
      const leap = clipOf(ch, 'leap');
      const w = clamp(Math.min(seg(u, 0.05, 0.15), 1 - seg(u, 0.9, 1)));
      return blendPose(idlePose, samplePose(leap, seg(u, 0.12, 0.92) * leap.duration), w);
    }
    if (a.kind === 'attack') {
      const A = sqToVec(a.from), V = sqToVec(a.victimSq), Tt = sqToVec(a.to);
      const dir = V.clone().sub(A); const dist = dir.length(); dir.normalize();
      const reach = a.pair.reach;
      // bộ quân thép: trúng đòn là lao luôn vào ô của nạn nhân (QA WCL060: "đứng ô bên cạnh mà vung", hai quân dính nhau)
      const vao = this.chien2 ? 0 : ch.type === 'p' ? 0.05 : 0.4;   // Tốt đâm từ xa: mũi kiếm tới, người đứng lại, không đè lên nạn nhân
      const P = a.the ? a.the.P.clone().lerp(V.clone().addScaledVector(a.the.dir, -LAO), vao * easeOut(seg(tThat, a.tImpact, a.tImpact + 0.16)) + (1 - vao) * smooth(seg(tThat, a.tImpact + 0.3, a.tImpact + 0.6))) : dist > reach ? V.clone().addScaledVector(dir, -reach) : A.clone();
      const face0 = yawTo(V.x - A.x, V.z - A.z), faceV = a.the ? yawTo(a.the.dir.x, a.the.dir.z) + (this.chien2 ? 0 : 0.75) * a.the.gocNga * smooth(seg(tThat, a.tImpact, a.tImpact + 0.16)) : face0;   // vừa chém vừa xoay theo nạn nhân
      const atk = clipOf(ch, 'attack');
      if (u < 0.1) {             // 1 anticipation: face the target
        st.pos = A; st.yaw = lerpAngle(base, face0, smooth(u / 0.1));
        return idlePose;
      }
      if (u < ATTACK_WIN[0]) {   // 2 approach
        const v = seg(u, 0.1, ATTACK_WIN[0]);
        if (ch.type === 'n') {
          st.pos = A.clone().lerp(P, smooth(v)); st.pos.y = Math.sin(Math.PI * v) * 0.9; st.yaw = yawTo(P.x - A.x, P.z - A.z) || faceV; if (a.the) st.yaw = lerpAngle(face0, faceV, smooth(seg(v, 0.3, 1)));
          const leap = clipOf(ch, 'leap');
          return samplePose(leap, v * leap.duration);
        }
        st.pos = a.the ? duongDanh(A, a.the.P0, P, smooth(v)) : A.clone().lerp(P, smooth(v)); st.yaw = a.the ? lerpAngle(face0, faceV, smooth(seg(v, 0.35, 0.95))) : faceV;
        const d = A.distanceTo(P);
        const clip = clipOf(ch, d > 2.2 ? 'run' : 'walk');
        const cyc = d * smooth(v) / ((ch.stride ?? STRIDE) * ch.scale * (d > 2.2 ? 1.6 : 1));
        return blendPose(idlePose, samplePose(clip, cyc * clip.duration), clamp(Math.min(v * 5, (1 - v) * 5)));
      }
      if (u < ATTACK_WIN[1]) {   // 3-5 windup, strike, impact
        st.pos = P; st.yaw = faceV;
        const v = seg(u, ATTACK_WIN[0], ATTACK_WIN[1]);
        return samplePose(atk, v * atk.duration);
      }
      if (u < OCCUPY) { st.pos = P; st.yaw = faceV; return blendPose(samplePose(atk, atk.duration), idlePose, seg(u, ATTACK_WIN[1], 0.8)); }
      // 8 occupy the square (the victim has fully faded by now, so the two bodies never overlap)
      const v = seg(u, OCCUPY, 1);
      st.pos = P.clone().lerp(Tt, smooth(seg(v, 0, 0.75)));
      const yMove = P.distanceTo(Tt) > 1e-3 ? yawTo(Tt.x - P.x, Tt.z - P.z) : faceV;
      st.yaw = v < 0.75 ? yMove : lerpAngle(yMove, base, smooth((v - 0.75) / 0.25));
      const walk = clipOf(ch, 'walk');
      return blendPose(idlePose, samplePose(walk, P.distanceTo(Tt) * smooth(seg(v, 0, 0.75)) / ((ch.stride ?? STRIDE) * ch.scale) * walk.duration), clamp(Math.min(v * 6, (0.8 - v) * 6)));
    }
    if (a.kind === 'victim') {
      const A = sqToVec(a.attackerFrom), V = sqToVec(a.sq);
      st.pos = V;
      const faceA = a.the ? yawTo(-a.the.dir.x, -a.the.dir.z) : yawTo(A.x - V.x, A.z - V.z);
      st.yaw = lerpAngle(base, faceA, smooth(u / 0.12));
      const tI = a.tImpact;
      if (t < tI) return blendPose(idlePose, samplePose(clipOf(ch, 'alert'), (t - a.t0)), smooth(u / 0.15));
      const react = clipOf(ch, 'react'), defeat = clipOf(ch, 'defeat');
      const rEnd = tI + D * 0.1;
      const away = V.clone().sub(A).setY(0); if (away.lengthSq() > 1e-6) away.normalize(); if (a.the) away.copy(a.the.nga);
      // the hit reads on screen within a few frames: snapped back from the blow (lean in 0.06 s), thrown back and
      // lifted off its feet a little, arms flung (react clip at full weight), then the defeat (QA V3 lần 7: "không
      // thấy nạn nhân phản ứng" at impact + 0.15 s)
      const kb = this.chien2 && a.the ? a.the.xa * ((a.att === 'r' ? 0.45 : a.att === 'n' ? 0.4 : 0.26) * easeOut(seg(t, tI, tI + 0.1)) + (a.att === 'r' ? 0.55 : a.att === 'n' ? 0.6 : 0.74) * smooth(seg(t, tI + 0.26, tI + 0.62)))   // bản 2: trúng đòn còn đứng tại ô, gập người rồi mới ngã
        : a.the ? a.the.xa * easeOut(seg(t, tI, tI + 0.19)) : 2.6 * a.pair.knock * easeOut(seg(t, tI, tI + 0.32));
      const leanMax = (a.the ? 0.12 : 0.58) * a.pair.react;
      st.lean = leanMax * easeOut(seg(t, tI, tI + (a.the ? 0.12 : 0.06)));
      if (t < rEnd) {
        st.pos = V.clone().addScaledVector(away, kb); st.pos.y = (this.chien2 ? 0 : a.the ? 0.24 : 0.09) * Math.sin(Math.PI * seg(t, tI, tI + 0.3));
        return blendPose(idlePose, samplePose(react, (0.25 + 0.75 * seg(t, tI, rEnd)) * react.duration * 0.6), 1);
      }
      const tGone = a.t0 + D * VICTIM_GONE;   // fully faded before the attacker steps onto the square
      const dv = seg(t, rEnd, Math.max(tGone, rEnd + 1e-3));
      st.opacity = 1 - smooth(seg(dv, 0.3, 1));
      st.glow = Math.sin(Math.PI * clamp(dv * 1.2));
      st.pos = V.clone().addScaledVector(away, kb); st.pos.y = -0.12 * smooth(seg(dv, 0.5, 1));
      if (a.the) { st.glow = 0; st.opacity = 1 - smooth(seg(dv, 0.5, 0.85)); st.pos.y = 0; }   // steel lies there as steel, then is gone: no glowing ghost
      st.lean = leanMax * (1 - 0.5 * smooth(seg(dv, 0, 0.6)));
      return samplePose(defeat, dv * defeat.duration);
    }
    if (a.kind === 'promo_out') {
      st.pos = sqToVec(a.sq);
      st.scale = 1 - smooth(seg(u, 0.15, 0.5));
      st.glow = Math.sin(Math.PI * seg(u, 0, 0.6));
      return idlePose;
    }
    if (a.kind === 'promo_in') {
      st.pos = sqToVec(a.sq);
      st.scale = easeOut(seg(u, 0.35, 0.8)) * (1 + 0.15 * Math.sin(Math.PI * seg(u, 0.35, 0.9)));
      st.glow = Math.sin(Math.PI * seg(u, 0.3, 1));
      if (st.scale <= 0.001) st.visible = false;
      return blendPose(idlePose, samplePose(clipOf(ch, 'victory'), seg(u, 0.5, 1) * 1.2), seg(u, 0.5, 0.8));
    }
    if (a.kind === 'hold') {
      const clip = clipOf(ch, a.clip);
      if (a.faceKing) {
        const K = sqToVec(a.faceKing), me = st.pos;
        st.yaw = lerpAngle(base, yawTo(K.x - me.x, K.z - me.z), smooth(seg(t, a.t0, a.t0 + 0.6)));
      }
      return blendPose(idlePose, samplePose(clip, Math.min(t - a.t0, clip.duration)), smooth(seg(t, a.t0, a.t0 + 0.35)));
    }
    return idlePose;
  }

  // bản 2: thân phản ứng theo loại đòn (giám khảo QL02, QL05: "bốn pha giống hệt nhau"). Tốt đâm: ngả ngửa, hai tay ôm ngực; Tượng, Vua bổ từ
  // trên: gục đầu, xoắn thân; Mã, Hậu chém ngang: vặn người; Xe húc: bật ngửa, tay văng. Quân tấn công dồn người vào đòn, không đứng thẳng.
  batNguoi(id, ch, t) {
    for (const a of this.actions[id]) {
      if (a.tImpact === undefined || t > a.t1) continue;
      const s = t - a.tImpact, B = ch.bones, than = B.spine || B.chest;
      if (a.kind === 'attack') {
        const k = smooth(seg(s, -0.14, 0)) * (1 - smooth(seg(s, 0.3, 0.62))), g = { p: 0.16, n: 0.12, b: 0.24, r: 0.1, q: 0.28, k: 0.24 }[ch.type];
        if (k > 0) { B.root?.rotateX(0.55 * g * k); than?.rotateX(0.6 * g * k); B['hand.R']?.rotateX(-0.95 * g * k); }   // cổ tay bù lại để lưỡi vẫn chĩa vào nạn nhân
        continue;
      }
      if (a.kind !== 'victim' || s < 0) continue;
      const bat = smooth(seg(s, 0, 0.07)) * (1 - 0.75 * smooth(seg(s, 0.3, 0.75))), lac = Math.sin(15 * s) * Math.exp(-5.5 * s), ben = hashStr(id) % 2 ? 1 : -1;
      const [gap, van, dau, tay] = { p: [-0.22, 0.2, -0.35, -0.8], b: [-0.12, 0.75, 0.35, -0.5], k: [-0.12, 0.6, 0.35, -0.5], n: [-0.1, 0.95, -0.2, 0.6], q: [-0.15, 1.1, -0.25, 0.8], r: [-0.32, 0.15, -0.45, 1.1] }[a.att] || [-0.2, 0.45, -0.3, 0.7];
      than?.rotateX(0.45 * gap * bat); B.chest?.rotateX(0.55 * gap * bat); B.chest?.rotateY(ben * (van * bat + 0.2 * lac));
      B.head?.rotateX(dau * bat - 0.3 * lac); B.head?.rotateZ(ben * (0.3 * bat + 0.25 * lac));
      if (tay > 0) { B['upperarm.L']?.rotateZ(tay * bat + 0.4 * lac); B['upperarm.R']?.rotateZ(-tay * bat - 0.4 * lac); }
      else { B['upperarm.L']?.rotateX(-0.4 * tay * bat); B['upperarm.R']?.rotateX(-0.4 * tay * bat); B['forearm.L']?.rotateX(1.2 * tay * bat); B['forearm.R']?.rotateX(1.2 * tay * bat); }
    }
  }

  apply(t) {
    const info = [];
    for (const [id, ch] of Object.entries(this.chars)) {
      const st = this.stateAt(id, t);
      ch.object.visible = st.visible;
      if (!st.visible) continue;
      ch.object.position.copy(st.pos); if (this.chien2 && ch.thep) this.ne(id, t, ch.object.position);
      ch.object.rotation.y = st.yaw;
      ch.object.scale.setScalar(Math.max(0.0001, st.scale * (ch.thep ? this.phong(id, t) * this.nhuong(id, t) : 1)));
      applyPose(ch, st.pose);
      // a hit warrior leans away from the blow about its hips (the pedestal under it stays flat on the floor)
      if (st.lean) { const hb = ch.bones.hips || ch.bones['horse.body']; if (hb) hb.rotateX(-st.lean); }
      if (this.chien2) this.batNguoi(id, ch, t);
      const glowCol = ch.materials.glow.color;
      for (const m of Object.values(ch.materials)) {
        m.opacity = st.opacity;
        if (st.glow > 0) { m.emissive.copy(glowCol).multiplyScalar(st.glow * (ch.sangTan ?? 0.9)).add(m.userData.baseEmissive); }
        else m.emissive.copy(m.userData.baseEmissive);
      }
      ch.materials.glow.emissive.copy(glowCol);
      info.push(id);
    }
    return info;
  }
}

