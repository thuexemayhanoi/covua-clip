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
const { buildMedieval } = await import('../arena/js/medieval.js');
const { CLIPS, clipOf } = await import('../arena/js/clips.js');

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
for (const p of ep.pieces) chars[p.id] = Object.assign(buildMedieval(p.type, p.color), { id: p.id });
const choreo = new Choreographer(ep, chars, fx, { w: glow, b: glow });
const view = new BoardView(ep, chars, canh, fx), cam = new THREE.PerspectiveCamera(38, W / H, 0.1, 6000);
const ve = (t) => { choreo.apply(t); view.frame(cam, t, choreo); return { pos: cam.position.clone(), trong: (sq, y = 0) => { const n = sqToVec(sq, y).project(cam); return Math.abs(n.x) < 1 && Math.abs(n.y) < 1; } }; };
const va = (i) => choreo.actions[ep.plies[i].moves[0].id].find((a) => a.kind === 'attack').tImpact;

test('the whole board and every standing piece are in the frame', () => {
  const s = ve(0);
  for (const sq of ['a1', 'h1', 'a8', 'h8']) assert.ok(s.trong(sq) && s.trong(sq, 1.6), sq);
  const goc = [[-4.42, 4.42], [4.42, 4.42]].map(([x, z]) => new THREE.Vector3(x, 0, z).project(cam));
  for (const n of goc) assert.ok(Math.abs(n.x) <= 1.001 && Math.abs(n.x) > 0.95, `the near edge fills the panel width (${n.x})`);
});

test('the camera never moves: no zoom, no cut, the whole board in every frame', () => {
  const nen = ve(0).pos;
  for (let f = 0; f <= ep.duration * FPS; f++) assert.ok(ve(f / FPS).pos.distanceTo(nen) < 1e-9, `moved at ${f / FPS}`);
});

test('move marks follow the impact: path from the start square, blue square on arrival, red square under check', () => {
  const den = va(1); ve(den - 0.05);
  assert.ok(view.vet[0].hop.visible && view.vet[0].goc.visible && !view.vet[0].dich.visible && !view.chieu.visible);
  ve(den + 0.01);
  assert.ok(view.vet[0].dich.visible && view.chieu.visible);
  assert.deepEqual(view.chieu.position.toArray().map((v) => +v.toFixed(3)), [2.5, 0.024, -3.5]);
  ve(8.5); assert.ok(!view.chieu.visible && view.vet[1].hop.visible, 'castling marks both pieces');
  ve(11.5); assert.ok(!view.vet[1].hop.visible);
  ve(1); assert.ok(!view.vet[0].hop.visible);
});

test('standing warriors face the viewer, a fighter faces its enemy, the victim falls away from the blow', () => {
  const huong = (id, v) => { const o = chars[id].object; o.updateMatrixWorld(true); return new THREE.Vector3(...v).transformDirection(chars[id].holder.matrixWorld); };
  const mat = (id) => huong(id, [0, 0, 1]), truc = (id) => huong(id, [0, 1, 0]), ti = va(1);
  ve(0); for (const p of ep.pieces) if (p.square) { assert.ok(truc(p.id).y > 0.9999, p.id); assert.ok(mat(p.id).z > (p.type === 'n' ? 0.1 : 0.9), `${p.id} shows its face`); }
  ve(ti); assert.ok(mat('wRa').z < -0.9, 'the white rook looks up the file at its enemy'); assert.ok(truc('wRa').y > 0.9999 && truc('bRa').y > 0.999);
  ve(ti + 0.45); assert.ok(truc('bRa').y < 0.3 && truc('bRa').z < 0, 'the victim is down, away from the attacker');
  ve(7.5); assert.ok(mat('wRa').z > 0.9, 'after the fight it turns back to the viewer');
  ve(14.95); assert.ok(chars.wQ2.object.visible);
  // the pedestal never sinks into the board while a warrior falls
  for (let t = ti; t < ti + 0.6; t += 0.05) { ve(t); const g = chars.bRa.holder; g.updateMatrix(); for (let a = 0; a < 6.28; a += 0.2) assert.ok(new THREE.Vector3(0.39 * Math.cos(a), 0, 0.39 * Math.sin(a)).applyMatrix4(g.matrix).y > -0.02, `${t}`); }
});

test('medieval blows keep the library timing, so sound and picture stay in sync, and the weapon reaches forward', () => {
  for (const type of 'prnbqk') {
    const ch = buildMedieval(type, 'w'), a = clipOf(ch, 'attack'), goc = CLIPS.attack[type];
    assert.equal(a.impact, goc.impact, type); assert.equal(a.duration, goc.duration, type);
    for (const k of a.keys) for (const b of Object.keys(k[1])) assert.ok(ch.bones[b], `${type}: ${b}`);
  }
});

test('a mated king falls towards free squares, not onto its neighbours', () => {
  const mate = { ...ep, pieces: [quan('bK', 'e8'), quan('wR1', 'd8'), quan('bB', 'f8'), quan('bP', 'f7')], plies: [{ ply: 1, t0: 1, t1: 2, kind: 'move', piece: 'r', moves: [{ id: 'wR1', from: 'd1', to: 'd8' }], check: true, mate: true, kingId: 'bK', kingSq: 'e8' }] };
  const v = Object.create(BoardView.prototype); v.ep = mate;
  const at = { bK: 'e8', wR1: 'd8', bB: 'f8', bP: 'f7' };
  const d = v.huongDo(mate.plies[0], { lifetimes: Object.fromEntries(mate.pieces.map((p) => [p.id, { born: -1e9, gone: Infinity }])), squareAt: (id) => at[id] });
  assert.deepEqual(d.toArray().map((x) => +x.toFixed(2)), [0, 0, 1]);   // e7 and e6 are empty
});
