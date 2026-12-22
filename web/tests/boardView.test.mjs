// Board view of the left 3D panel, without WebGL: the real choreographer and camera run on a short plan, and the test
// checks what a viewer needs. Run: node --test web/tests/*.test.mjs (after npm ci in web/)
import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';

const g2d = new Proxy({}, { get: (o, k) => (k in o ? o[k] : k === 'createLinearGradient' ? () => ({ addColorStop() {} }) : () => {}), set: (o, k, v) => { o[k] = v; return true; } });
globalThis.document = { createElement: () => ({ getContext: () => g2d }) };
globalThis.Path2D = class {};
const { BoardView } = await import('../arena/js/boardView.js');
const { Choreographer } = await import('../arena/js/choreo.js');
const { sqToVec } = await import('../arena/js/util.js');

const W = 528, H = 902, FPS = 30;
const quan = (id, square) => ({ id, type: id[1].toLowerCase(), color: id[0], square });
// a quiet move, a capture with check in the far corner, a castle, a capture on the h-file, a promotion
const ep = {
  width: W, height: H, duration: 20,
  pieces: [quan('wK', 'e1'), quan('wRa', 'a1'), quan('wRh', 'h1'), quan('bK', 'h8'), quan('bRa', 'a8'), quan('bNh', 'h3'), quan('wPb', 'b7'), { id: 'wQ2', type: 'q', color: 'w', square: null }],
  plies: [
    { ply: 1, t0: 2, t1: 3.2, kind: 'move', piece: 'k', moves: [{ id: 'bK', from: 'h8', to: 'g8' }] },
    { ply: 2, t0: 4, t1: 6, kind: 'move', piece: 'r', moves: [{ id: 'wRa', from: 'a1', to: 'a8' }], capture: { id: 'bRa', square: 'a8' }, check: true, kingId: 'bK', kingSq: 'g8' },
    { ply: 3, t0: 8, t1: 10, kind: 'castle', piece: 'k', moves: [{ id: 'wK', from: 'e1', to: 'g1' }, { id: 'wRh', from: 'h1', to: 'f1' }] },
    { ply: 4, t0: 11, t1: 12.6, kind: 'move', piece: 'n', moves: [{ id: 'bNh', from: 'h3', to: 'g1' }], capture: { id: 'wK', square: 'g1' } },
    { ply: 5, t0: 13, t1: 15, kind: 'move', piece: 'p', moves: [{ id: 'wPb', from: 'b7', to: 'b8' }], promotion: { fromId: 'wPb', toId: 'wQ2', type: 'q', square: 'b8' } },
  ],
};
const canh = new THREE.Scene(), fx = { events: [], add() {} };
const glow = { glow: 0xffffff }, chars = {};
for (const p of ep.pieces) {
  const materials = Object.fromEntries(['primary', 'secondary', 'cloth', 'cape', 'dark', 'glow', 'skin', 'hair', 'hide', 'eye'].map((k) => {
    const m = new THREE.MeshStandardMaterial(); m.userData.baseEmissive = m.emissive.clone(); return [k, m];
  }));
  chars[p.id] = { id: p.id, type: p.type, color: p.color, height: 1.2, scale: 1, object: new THREE.Group(), holder: new THREE.Group(), bones: {}, rest: {}, materials };
}
const choreo = new Choreographer(ep, chars, fx, { w: glow, b: glow });
const view = new BoardView(ep, chars, canh, fx), cam = new THREE.PerspectiveCamera(38, W / H, 0.1, 6000);
const ve = (t) => { choreo.apply(t); const k = view.frame(cam, t, choreo); return { k, pos: cam.position.clone(), trong: (sq, y = 0) => { const n = sqToVec(sq, y).project(cam); return Math.abs(n.x) < 1 && Math.abs(n.y) < 1; } }; };
const va = (i) => choreo.actions[ep.plies[i].moves[0].id].find((a) => a.kind === 'attack').tImpact;

test('the whole board and every standing piece are in the frame while nothing is being captured', () => {
  const s = ve(0);
  for (const sq of ['a1', 'h1', 'a8', 'h8']) assert.ok(s.trong(sq) && s.trong(sq, 1.6), sq);
  const goc = [[-4.42, 4.42], [4.42, 4.42]].map(([x, z]) => new THREE.Vector3(x, 0, z).project(cam));
  for (const n of goc) assert.ok(Math.abs(n.x) <= 1.001 && Math.abs(n.x) > 0.95, `the near edge fills the panel width (${n.x})`);
});

test('the camera stands still outside captures and never cuts', () => {
  const nen = ve(0).pos; let truoc = nen, dong = 0;
  for (let f = 0; f <= ep.duration * FPS; f++) {
    const t = f / FPS, s = ve(t);
    assert.ok(s.pos.distanceTo(truoc) < 0.02 * nen.length(), `jump at ${t}`); truoc = s.pos;
    if (s.k === 0) assert.ok(s.pos.distanceTo(nen) < 1e-6, `moved at ${t}`); else dong++;
    const P = ep.plies.find((p) => t >= p.t0 - 0.4 && t < p.t0);
    if (P) assert.equal(ve(P.t0).k, 0, 'back to the whole board before the next move');
  }
  assert.ok(dong > 30, 'captures get a push-in');
});

test('a push-in keeps the from square, the to square and the checked king in the frame', () => {
  const s = ve(va(1) + 0.2);
  assert.ok(s.k > 0.05);
  for (const sq of ['a1', 'a8', 'g8']) assert.ok(s.trong(sq), sq);
});

test('move marks follow the impact: path from the start square, yellow square on arrival, red square under check', () => {
  const den = va(1); ve(den - 0.05);
  assert.ok(view.vet[0].hop.visible && view.vet[0].goc.visible && !view.vet[0].dich.visible && !view.chieu.visible);
  ve(den + 0.01);
  assert.ok(view.vet[0].dich.visible && view.chieu.visible);
  assert.deepEqual(view.chieu.position.toArray().map((v) => +v.toFixed(3)), [2.5, 0.024, -3.5]);
  ve(8.5); assert.ok(!view.chieu.visible && view.vet[1].hop.visible, 'castling marks both pieces');
  ve(11.5); assert.ok(!view.vet[1].hop.visible);
  ve(1); assert.ok(!view.vet[0].hop.visible);
});

test('the statue strikes on the impact, the victim falls away from it, everything else stands upright', () => {
  const truc = (id) => new THREE.Vector3(0, 1, 0).applyQuaternion(chars[id].tuong.object.quaternion);
  const ti = va(1); ve(0);
  for (const p of ep.pieces) if (p.square) { assert.ok(!chars[p.id].holder.visible); assert.ok(truc(p.id).y > 0.9999, p.id); }
  ve(ti); assert.ok(truc('wRa').z > 0.4, 'the attacker leans into the blow'); assert.ok(truc('bRa').y > 0.999, 'the victim stands until it is hit');
  ve(ti + 0.45); assert.ok(truc('bRa').y < 0.3 && truc('bRa').z < 0, 'the victim is down, away from the attacker');
  ve(7.5); assert.ok(truc('wRa').y > 0.9999);
  ve(14.95); assert.ok(chars.wQ2.object.visible && chars.wQ2.tuong);
  // no statue sinks into the board while it tilts
  for (let t = ti - 0.6; t < ti + 0.6; t += 0.05) for (const id of ['wRa', 'bRa']) {
    ve(t); const g = chars[id].tuong.object; g.updateMatrix();
    for (let a = 0; a < 6.28; a += 0.2) assert.ok(new THREE.Vector3(0.4 * Math.cos(a), 0, 0.4 * Math.sin(a)).applyMatrix4(g.matrix).y > -0.02, `${id} ${t}`);
  }
});

test('a mated king falls towards free squares, not onto its neighbours', () => {
  const mate = { ...ep, pieces: [quan('bK', 'e8'), quan('wR1', 'd8'), quan('bB', 'f8'), quan('bP', 'f7')], plies: [{ ply: 1, t0: 1, t1: 2, kind: 'move', piece: 'r', moves: [{ id: 'wR1', from: 'd1', to: 'd8' }], check: true, mate: true, kingId: 'bK', kingSq: 'e8' }] };
  const v = Object.create(BoardView.prototype); v.ep = mate;
  const at = { bK: 'e8', wR1: 'd8', bB: 'f8', bP: 'f7' };
  const d = v.huongDo(mate.plies[0], { lifetimes: Object.fromEntries(mate.pieces.map((p) => [p.id, { born: -1e9, gone: Infinity }])), squareAt: (id) => at[id] });
  assert.deepEqual(d.toArray().map((x) => +x.toFixed(2)), [0, 0, 1]);   // e7 and e6 are empty
});
