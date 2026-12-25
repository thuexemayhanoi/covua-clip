// Bộ quân thép (steel.js): nhịp đánh khớp bảng dùng cho bàn 2D và tiếng động, vũ khí chỉ hiện lúc đánh, quân đứng gọn trong ô.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import * as THREE from 'three';

const g2d = new Proxy({}, { get: (o, k) => (k in o ? o[k] : k === 'createLinearGradient' || k === 'createRadialGradient' ? () => ({ addColorStop() {} }) : () => {}), set: (o, k, v) => { o[k] = v; return true; } });
globalThis.document = { createElement: () => ({ getContext: () => g2d }) };
globalThis.Path2D = class {};
const { buildSteel } = await import('../arena/js/steel.js');
const { Choreographer } = await import('../arena/js/choreo.js');
const { BoardView } = await import('../arena/js/boardView.js');

const bang = (tep) => Object.fromEntries([...fs.readFileSync(new URL(tep, import.meta.url), 'utf8').match(/^ATTACK_IMPACT = \{(.*?)\}/m)[1].matchAll(/"(\w)": ([\d.]+)/g)].map((m) => [m[1], +m[2]]));
const quan = Object.fromEntries([...'prnbqk'].map((t) => [t, buildSteel(t, 'w')]));

test('blows land at the moment the 2D board and the sound track use', () => {
  const ui = bang('../../cinematic_engine/broadcast.py'), am = bang('../../audio/steel.py');
  for (const [t, ch] of Object.entries(quan)) { assert.equal(ch.clips.attack.impact, ui[t], t); assert.equal(am[t], ui[t], t); }
});

test('every statue stands inside its own square and is told apart by height', () => {
  for (const [t, ch] of Object.entries(quan)) {
    ch.object.updateMatrixWorld(true);
    const v = new THREE.Vector3(), p = ch.meshes[0].geometry.attributes.position; let r = 0;
    for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).multiplyScalar(ch.scale); r = Math.max(r, Math.abs(v.x), Math.abs(v.z)); }
    assert.ok(r < 0.5, `${t} reaches ${r.toFixed(2)}`);
  }
  assert.ok(quan.k.height > quan.b.height && quan.b.height > quan.q.height && quan.r.height > quan.p.height);
});

test('the weapon shows only during the blow', () => {
  const ep = { width: 970, height: 908, duration: 9, pieces: [{ id: 'wQ', type: 'q', color: 'w', square: 'd1' }, { id: 'bP', type: 'p', color: 'b', square: 'd5' }],
    plies: [{ ply: 1, t0: 2, t1: 4.5, kind: 'move', piece: 'q', moves: [{ id: 'wQ', from: 'd1', to: 'd5' }], capture: { id: 'bP', square: 'd5' } }] };
  const chars = {}; for (const p of ep.pieces) chars[p.id] = Object.assign(buildSteel(p.type, p.color), { id: p.id });
  const c = new Choreographer(ep, chars, { add() {} }, { w: { glow: 1 }, b: { glow: 1 } }), view = new BoardView(ep, chars, new THREE.Scene(), null, { set: 'steel' }), cam = new THREE.PerspectiveCamera(30, 1, 0.1, 900);
  const thay = (t) => { c.apply(t); view.frame(cam, t, c); return chars.wQ.vuKhi.visible; };
  assert.equal(thay(1), false); assert.equal(thay(3.2), true); assert.equal(thay(5), false);
});
