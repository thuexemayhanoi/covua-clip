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
        pos = P ? V(drift * 0.6, 15.5, 9.8 * s) : V(drift, 10.6, 10.4 * s);
        tgt = V(0, -0.4, P ? 0.6 * s : 0.5 * s);
        break;
      }
      case 'top_down': {
        pos = V(0.001, P ? 19.5 : 15.5, 0.35 * side); tgt = V(0, 0, 0);
        fov = P ? 62 : 36;
        break;
      }
      case 'side_a': case 'side_h': {
        const s = name === 'side_a' ? -1 : 1;
        const drift = Math.sin(tAbs * 0.1) * 0.6;
        pos = P ? V(10 * s, 15, drift) : V(11.2 * s, 9.2, drift + 0.4 * side);
        tgt = V(0.4 * s, -0.5, 0);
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
        const r = P ? 13 : 12.5, h = P ? 13.5 : 9.0;
        pos = V(Math.sin(a) * r, h, Math.cos(a) * r);
        tgt = V(0, -0.4, 0);
        break;
      }
      case 'dolly_in': {
        const k = smooth(u);
        const start = P ? V(0, 15.5, 9.8 * side) : V(0, 10.6, 10.4 * side);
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
    // projected area of the board (NDC units, full frame = 4)
    const c = [[-4, -4], [4, -4], [4, 4], [-4, 4]].map(([x, z]) => new THREE.Vector3(x, 0, z).project(this.cam));
    let area = 0;
    for (let i = 0; i < 4; i++) { const a = c[i], b = c[(i + 1) % 4]; area += a.x * b.y - b.x * a.y; }
    return { inside: inside / n, area: Math.abs(area) / 2 / 4 };
  }
}
