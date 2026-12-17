// Camera director: 13 named shot types. Each shot is a pure function of local time.
// Shots marked board:true keep the whole 8x8 board (or the action area) readable; QA measures
// the real on-screen board coverage per frame from the projected board grid.
import * as THREE from 'three';
import { smooth, lerp, clamp, sqToVec, mulberry32 } from './util.js';

export const SHOT_TYPES = {
  establishing: { vi: 'Toàn cảnh đấu trường (cẩu máy hạ dần)', board: false },
  broadcast_white: { vi: 'Góc cao 3/4 phía Trắng', board: true },
  broadcast_black: { vi: 'Góc cao 3/4 phía Đen', board: true },
  top_down: { vi: 'Nhìn thẳng từ trên (chiến thuật)', board: true },
  side_a: { vi: 'Góc cao bên cánh Hậu (cột a)', board: true },
  side_h: { vi: 'Góc cao bên cánh Vua (cột h)', board: true },
  follow: { vi: 'Bám theo quân đang đi', board: true },
  capture_close: { vi: 'Cận trung cảnh ô ăn quân', board: true },
  low_hero: { vi: 'Góc thấp anh hùng', board: false },
  orbit: { vi: 'Quỹ đạo chậm quanh bàn cờ', board: true },
  dolly_in: { vi: 'Đẩy máy vào ô then chốt', board: true },
  king_close: { vi: 'Cận cảnh Vua (chiếu / chiếu hết)', board: false },
  crowd_sweep: { vi: 'Lia khán đài', board: false },
};

const V = (x, y, z) => new THREE.Vector3(x, y, z);

export class CameraDirector {
  constructor(camera, aspect) {
    this.cam = camera;
    this.aspect = aspect;
    this.portrait = aspect < 1;
    this.baseFov = this.portrait ? 64 : 36;
  }
  // distance factor so the board width fits horizontally in portrait
  fit(d) { return this.portrait ? d * 1.0 : d; }

  shot(name, u, dur, p, ctx) {
    const P = this.portrait;
    const f = p.focus ? sqToVec(p.focus) : V(0, 0, 0);
    const side = p.side === 'b' ? -1 : 1;           // which player's side we look from
    const tAbs = u * dur;
    let pos, tgt, fov = this.baseFov;
    switch (name) {
      case 'establishing': {
        const a = lerp(0.9, 0.55, smooth(u)) * side;
        const r = lerp(42, 17, smooth(u)), h = lerp(30, 8.5, smooth(u));
        pos = V(Math.sin(a) * r, h, Math.cos(a) * r * side);
        tgt = V(0, lerp(4, 0, smooth(u)), 0);
        fov = P ? 70 : 46;
        break;
      }
      case 'broadcast_white': case 'broadcast_black': {
        const s = name === 'broadcast_white' ? 1 : -1;
        const drift = Math.sin(tAbs * 0.12) * 0.9;
        // portrait: closer so the board fills ~90% of the frame width (measured with boardCoverage)
        // portrait framing solved numerically: board (with frame) spans y 200..1140 px of 1920, near edge ~97% width,
        // leaving the top for the black plate and the bottom for move banner, white plate and captions
        // portrait keeps x fixed: a sideways drift yaws the tightly framed board out of the 9:16 frame (QA vision)
        pos = P ? V(0, 13.0 + drift * 0.12, 5.5 * s) : V(drift, 10.6, 10.4 * s);
        tgt = V(0, -0.4, P ? 2.85 * s : 0.5 * s);
        break;
      }
      case 'top_down': {
        // high angle (~70 degrees), not straight down: pieces keep their silhouettes (QA vision feedback)
        pos = P ? V(0.001, 14.6, 6.4 * side) : V(0.001, 13.6, 6.4 * side); tgt = P ? V(0, 0, 2.2 * side) : V(0, 0, 0.5 * side);
        fov = P ? 62 : 38;
        break;
      }
      case 'side_a': case 'side_h': {
        const s = name === 'side_a' ? -1 : 1;
        const drift = Math.sin(tAbs * 0.1) * 0.6;
        pos = P ? V(5.5 * s, 13.0, drift) : V(11.2 * s, 9.2, drift + 0.4 * side);
        tgt = P ? V(2.85 * s, -0.4, 0) : V(0.4 * s, -0.5, 0);
        break;
      }
      case 'follow': {
        const fp = ctx.piecePos(p.piece) || f;
        const back = side;
        pos = V(fp.x * 0.55 + 1.2, P ? 9.5 : 6.4, fp.z * 0.55 + 6.2 * back);
        tgt = V(fp.x * 0.8, 0.2, fp.z * 0.8 - 0.4 * back);
        fov = P ? 60 : 40;
        break;
      }
      case 'capture_close': {
        const a = (p.angle ?? 0.6) + u * 0.25;
        const r = P ? 5.2 : 4.3;
        pos = V(f.x + Math.sin(a) * r * 0.8, 2.6 + (1 - u) * 0.5, f.z + Math.cos(a) * r * side);
        tgt = V(f.x, 0.38, f.z);
        fov = P ? 60 : 38;
        break;
      }
      case 'low_hero': {
        const fp = ctx.piecePos(p.piece) || f;
        const a = (p.angle ?? 0.4) - u * 0.2;
        pos = V(fp.x + Math.sin(a) * 2.1, 0.35, fp.z + Math.cos(a) * 2.1 * side);
        tgt = V(fp.x, 0.62, fp.z);
        fov = P ? 58 : 34;
        break;
      }
      case 'orbit': {
        const a0 = p.a0 ?? 0.2;
        const a = a0 + (p.speed ?? 0.08) * tAbs;
        const r = P ? 5.8 : 12.5, h = P ? 13.2 : 9.0;
        pos = V(Math.sin(a) * r, h, Math.cos(a) * r);
        tgt = P ? V(Math.sin(a) * 2.6, -0.4, Math.cos(a) * 2.6) : V(0, -0.4, 0);
        break;
      }
      case 'dolly_in': {
        const k = smooth(u) * (p.depth ?? 1);   // depth < 1: a gentler push that keeps most of the board in frame
        const start = P ? V(0, 13.0, 5.5 * side) : V(0, 10.6, 10.4 * side);
        const end = V(f.x * 0.7, P ? 6.4 : 4.4, f.z + (P ? 5.8 : 4.6) * side);
        pos = start.lerp(end, k);
        tgt = V(lerp(0, f.x, k), lerp(-0.4, 0.2, k), lerp(0.5 * side, f.z, k));
        break;
      }
      case 'king_close': {
        const fp = ctx.piecePos(p.piece) || f;
        const a = (p.angle ?? -0.5) + u * 0.3;
        pos = V(fp.x + Math.sin(a) * 2.6, 1.35, fp.z + Math.cos(a) * 2.6 * side);
        tgt = V(fp.x, 0.55, fp.z);
        fov = P ? 56 : 32;
        break;
      }
      case 'crowd_sweep': {
        const a = (p.a0 ?? 2.6) + u * 0.6;
        pos = V(Math.sin(a) * 6, 2.2, Math.cos(a) * 6);
        tgt = V(Math.sin(a + 0.9) * 30, 9, Math.cos(a + 0.9) * 30);
        fov = P ? 70 : 50;
        break;
      }
      default:
        pos = V(0, 10.6, 10.4); tgt = V(0, -0.4, 0.5);
    }
    // impact shake (deterministic)
    if (p.shake) {
      const s = p.shake;
      pos.x += Math.sin(tAbs * 61.0) * s * 0.03; pos.y += Math.sin(tAbs * 47.0 + 1.3) * s * 0.03;
    }
    return { pos, tgt, fov };
  }

  apply(name, u, dur, p, ctx) {
    const s = this.shot(name, u, dur, p, ctx);
    this.cam.position.copy(s.pos);
    this.cam.fov = s.fov;
    this.cam.lookAt(s.tgt);
    this.cam.updateProjectionMatrix();
    this.cam.updateMatrixWorld();
    return s;
  }

  // fraction of a 9x9 grid of board points that projects inside the frame
  boardCoverage() {
    let inside = 0, n = 0;
    const v = new THREE.Vector3();
    for (let i = 0; i <= 8; i++) for (let j = 0; j <= 8; j++) {
      v.set(i - 4, 0, j - 4).project(this.cam);
      n++;
      if (v.z < 1 && Math.abs(v.x) <= 1 && Math.abs(v.y) <= 1) inside++;
    }
    // fraction of the frame covered by the board: sum of projected 16x16 cells whose 4 corners are in front of
    // the camera and whose centre is on screen (robust for close-ups where board corners are behind the lens)
    const N = 16, pts = [];
    for (let i = 0; i <= N; i++) { pts.push([]); for (let j = 0; j <= N; j++) pts[i].push(new THREE.Vector3(-4 + 8 * i / N, 0, -4 + 8 * j / N).project(this.cam)); }
    let area = 0;
    for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) {
      const q = [pts[i][j], pts[i + 1][j], pts[i + 1][j + 1], pts[i][j + 1]];
      if (q.some(v => v.z >= 1 || v.z <= -1)) continue;
      const cx = (q[0].x + q[2].x) / 2, cy = (q[0].y + q[2].y) / 2;
      if (Math.abs(cx) > 1 || Math.abs(cy) > 1) continue;
      let a = 0;
      for (let k = 0; k < 4; k++) { const u = q[k], w = q[(k + 1) % 4]; a += u.x * w.y - w.x * u.y; }
      area += Math.abs(a) / 2;
    }
    return { inside: inside / n, area: Math.min(1, area / 4) };
  }
}
