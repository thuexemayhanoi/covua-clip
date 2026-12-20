import assert from 'node:assert/strict';
import { measureCaption } from './text-safe.mjs';

const ctx = { measureText(line) {
  const half = Array.from(line).length * 8;
  return { actualBoundingBoxLeft: half, actualBoundingBoxRight: half,
    actualBoundingBoxAscent: 19, actualBoundingBoxDescent: 8 };
} };
const text = 'Tượng chiếu vua';
const W = { lines: ['Tượng', 'chiếu vua'], text, width: 1920, height: 1080,
  x: 960, y: 962, lineHeight: 52, pad: 4 };
const P = { ...W, width: 1080, height: 1920, x: 540, y: 1350 };
assert.deepEqual(measureCaption(ctx, W).bounds, [884, 939, 1036, 1026]);
for (const profile of [W,P]) {
  const ok = measureCaption(ctx, profile);
  assert.equal(ok.safe, true);
  assert.equal(ok.complete, true);
  assert.equal(ok.clipped, false);
  assert.deepEqual(measureCaption(ctx, profile), ok);
  const clipped = measureCaption(ctx, {...profile, y: profile.height - 20});
  assert.equal(clipped.clipped, true);
  const safeFail = measureCaption(ctx, {...profile, x: 80});
  assert.equal(safeFail.clipped, false);
  assert.equal(safeFail.safe, false);
  assert.equal(measureCaption(ctx, {...profile, lines:['Tượng']}).complete, false);
}
assert.equal(measureCaption({measureText:()=>({})}, W).safe, null);
assert.throws(() => measureCaption(ctx, {...W, width:0}), RangeError);
console.log('PASS: deterministic caption metric, 16:9 and 9:16 safe area, clipped glyphs, omitted words, missing metrics');
