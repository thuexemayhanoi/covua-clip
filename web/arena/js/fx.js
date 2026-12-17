// Deterministic particle effects: every particle position is an analytic function of
// (event, t), so frames can be rendered in any order or on any worker.
import * as THREE from 'three';
import { mulberry32 } from './util.js';

function spriteTex() {
  const c = document.createElement('canvas'); c.width = c.height = 64;
  const g = c.getContext('2d');
  const gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.35, 'rgba(255,255,255,0.6)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
  return new THREE.CanvasTexture(c);
}

const KINDS = {
  // dissolve: soft motes rising from a defeated piece (no gore: light dust in team colour)
  dust: { n: 90, life: 1.6, size: 0.09, spread: 0.35, up: 0.55, grav: -0.05, speed: 0.25 },
  sparks: { n: 80, life: 0.5, size: 0.11, spread: 0.04, up: 0.7, grav: -3.0, speed: 2.8 },
  // shock ring: a thin circle of light expanding from the point of contact (reads as the force of the blow)
  ring: { n: 56, life: 0.32, size: 0.15, spread: 0.0, up: 0.0, grav: 0.0, speed: 2.6, ring: true },
  // beam: a line of light from the augur's staff to the victim, lasting the strike (magic attack reads at a glance)
  beam: { n: 70, life: 0.38, size: 0.13, spread: 0.03, up: 0.0, grav: 0.0, speed: 0.15, beam: true },
  burst: { n: 120, life: 1.2, size: 0.08, spread: 0.15, up: 1.0, grav: -0.6, speed: 1.2 },
  blast: { n: 60, life: 0.7, size: 0.1, spread: 0.08, up: 0.1, grav: 0.0, speed: 1.6 },
  // impact flash: a few large soft sprites for ~0.3 s at the point of contact
  flash: { n: 5, life: 0.18, size: 0.55, spread: 0.04, up: 0.1, grav: 0.0, speed: 0.25 },   // smaller since lần 7: QA "lóa che mất điểm chạm"
  // ground shock: dust thrown out low along the floor
  shock: { n: 70, life: 0.75, size: 0.11, spread: 0.12, up: 0.08, grav: -0.2, speed: 2.1 },
};

export class FX {
  constructor(scene, max = 1200) {
    this.max = max;
    this.events = [];
    const g = new THREE.BufferGeometry();
    this.pos = new Float32Array(max * 3);
    this.col = new Float32Array(max * 3);
    this.size = new Float32Array(max);
    g.setAttribute('position', new THREE.BufferAttribute(this.pos, 3));
    g.setAttribute('color', new THREE.BufferAttribute(this.col, 3));
    g.setAttribute('psize', new THREE.BufferAttribute(this.size, 1));
    const mat = new THREE.ShaderMaterial({
      uniforms: { map: { value: spriteTex() }, uScale: { value: 600 } },
      vertexShader: `attribute float psize; uniform float uScale; varying vec3 vC; void main(){ vC = color; vec4 mv = modelViewMatrix*vec4(position,1.0);
        gl_PointSize = psize * uScale / max(0.1, -mv.z); gl_Position = projectionMatrix*mv; }`,
      fragmentShader: `uniform sampler2D map; varying vec3 vC; void main(){ vec4 t = texture2D(map, gl_PointCoord); if (t.a < 0.02) discard; gl_FragColor = vec4(vC * t.a, t.a); }`,
      vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    });
    this.points = new THREE.Points(g, mat);
    this.points.frustumCulled = false;
    this.points.renderOrder = 5;
    scene.add(this.points);
    this.geom = g;
  }
  setScale(h, fovDeg = 40) { this.points.material.uniforms.uScale.value = h / (2 * Math.tan(fovDeg * Math.PI / 360)); }
  add(kind, t0, pos, color, seed = 1, end = null) { this.events.push({ kind, t0, pos: pos.clone(), color: new THREE.Color(color), seed, end: end ? end.clone() : null }); }
  update(t) {
    let k = 0;
    for (const e of this.events) {
      const K = KINDS[e.kind];
      const age = t - e.t0;
      if (age < 0 || age > K.life) continue;
      const rnd = mulberry32(e.seed * 7919 + 17);
      for (let i = 0; i < K.n && k < this.max; i++) {
        let a = rnd() * Math.PI * 2, r = rnd() * K.spread, h = rnd();
        let vx = Math.cos(a) * K.speed * (0.3 + rnd()), vz = Math.sin(a) * K.speed * (0.3 + rnd());
        let vy = K.up * (0.4 + rnd());
        let delay = rnd() * K.life * 0.35;
        if (K.beam && e.end) {   // along the segment pos -> end, flowing towards the end, thinning out as it fades
          const f0 = (i / K.n + age * 2.2) % 1;
          const tt = age, fade = Math.max(0, 1 - tt / K.life) * Math.min(1, tt * 12);
          this.pos[k * 3] = e.pos.x + (e.end.x - e.pos.x) * f0 + (rnd() - 0.5) * K.spread;
          this.pos[k * 3 + 1] = e.pos.y + (e.end.y - e.pos.y) * f0 + (rnd() - 0.5) * K.spread;
          this.pos[k * 3 + 2] = e.pos.z + (e.end.z - e.pos.z) * f0 + (rnd() - 0.5) * K.spread;
          this.col[k * 3] = e.color.r * fade; this.col[k * 3 + 1] = e.color.g * fade; this.col[k * 3 + 2] = e.color.b * fade;
          this.size[k] = K.size * (0.7 + rnd() * 0.6);
          k++; continue;
        }
        if (K.ring) {   // evenly spaced, same speed, no delay, tilted circle (vertical component) around the contact
          a = i / K.n * Math.PI * 2; h = 0; delay = 0;
          vx = Math.cos(a) * K.speed; vz = Math.sin(a) * K.speed * 0.35; vy = Math.sin(a) * K.speed * 0.9;
        }
        const tt = age - delay;
        if (tt < 0) { rnd(); continue; }
        const life = K.life - delay;
        const f = tt / life;
        this.pos[k * 3] = e.pos.x + Math.cos(a) * r + vx * tt;
        this.pos[k * 3 + 1] = e.pos.y + h * 0.5 + vy * tt + 0.5 * K.grav * tt * tt;
        this.pos[k * 3 + 2] = e.pos.z + Math.sin(a) * r + vz * tt;
        const fade = Math.max(0, 1 - f) * Math.min(1, tt * 8);
        this.col[k * 3] = e.color.r * fade; this.col[k * 3 + 1] = e.color.g * fade; this.col[k * 3 + 2] = e.color.b * fade;
        this.size[k] = K.size * (0.6 + rnd() * 0.8);
        k++;
      }
    }
    for (let i = k; i < this.max; i++) this.size[i] = 0;
    this.geom.setDrawRange(0, Math.max(1, k));
    this.geom.attributes.position.needsUpdate = true;
    this.geom.attributes.color.needsUpdate = true;
    this.geom.attributes.psize.needsUpdate = true;
    return k;
  }
}
