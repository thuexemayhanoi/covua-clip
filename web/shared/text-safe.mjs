// Original CPU-only canvas QA. Measurements describe paint, never alter it.
const MARGINS = Object.freeze({
  landscape: Object.freeze([0.035, 0.03, 0.035, 0.03]),
  portrait: Object.freeze([0.06, 0.1, 0.14, 0.2]),
});
const fits = (bounds, area) =>
  bounds[0] >= area[0] && bounds[1] >= area[1] &&
  bounds[2] <= area[2] && bounds[3] <= area[3];
const clean = (value) => value.trim().replace(/\s+/gu, ' ');
export function measureCaption(ctx, { lines, text, width, height, x, y, lineHeight, pad = 0 }) {
  if (![width, height, x, y, lineHeight, pad].every(Number.isFinite) ||
      width <= 0 || height <= 0 || lineHeight <= 0 || pad < 0) {
    throw new RangeError('Invalid caption geometry');
  }
  const format = height > width ? 'portrait' : 'landscape';
  const [left, top, right, bottom] = MARGINS[format];
  const safeBox = [width * left, height * top, width * (1 - right), height * (1 - bottom)];
  const complete = clean(lines.join(' ')) === clean(text);
  let bounds;
  for (const [i, line] of lines.entries()) {
    if (!line.trim()) continue;
    const m = ctx.measureText(line);
    const values = [m.actualBoundingBoxLeft, m.actualBoundingBoxAscent,
      m.actualBoundingBoxRight, m.actualBoundingBoxDescent];
    if (values.some((v) => !Number.isFinite(v))) {
      return { format, complete, clipped: null, safe: null, bounds: null, safeBox };
    }
    const baseline = y + i * lineHeight;
    const b = [x - values[0] - pad, baseline - values[1] - pad,
      x + values[2] + pad, baseline + values[3] + pad];
    bounds = bounds ? [Math.min(bounds[0], b[0]), Math.min(bounds[1], b[1]),
      Math.max(bounds[2], b[2]), Math.max(bounds[3], b[3])] : b;
  }
  if (!bounds) return { format, complete, clipped: null, safe: null, bounds: null, safeBox };
  return { format, complete, clipped: !fits(bounds, [0, 0, width, height]),
    safe: fits(bounds, safeBox), bounds, safeBox };
}
