#!/usr/bin/env node
// Headless CPU capture of the deterministic arena page (Chromium + SwiftShader WebGL).
// Usage:
//   node renderer/capture.mjs frames  --episode ep.json --start 0 --end 299 --out seg.mp4 [--stats seg.jsonl] [--crf 16]
//   node renderer/capture.mjs still   --episode ep.json --t 12.5 --out still.jpg
//   node renderer/capture.mjs gallery --out dir/ [--env colosseum]
//   node renderer/capture.mjs library --out character_library/build/
// Frames are piped straight into ffmpeg (no frame files on disk).
import { createRequire } from 'node:module';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const WEB = path.join(ROOT, 'web');
const args = process.argv.slice(2);
const cmd = args[0];
const opt = {};
for (let i = 1; i < args.length; i++) if (args[i].startsWith('--')) { opt[args[i].slice(2)] = args[i + 1]; i++; }

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json' };
function serve() {
  return new Promise((resolve) => {
    const srv = http.createServer((q, s) => {
      let p = decodeURIComponent(q.url.split('?')[0]);
      if (p.endsWith('/')) p += 'index.html';
      const f = path.join(WEB, path.normalize(p));
      if (!f.startsWith(WEB)) { s.writeHead(403); return s.end(); }
      fs.readFile(f, (e, d) => {
        if (e) { s.writeHead(404); return s.end(); }
        s.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' }); s.end(d);
      });
    }).listen(0, '127.0.0.1', () => resolve(srv));
  });
}

async function openPage(width, height, pageName = 'arena') {
  const srv = await serve();
  const port = srv.address().port;
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM || undefined,   // máy không có Chromium của Playwright: trỏ tới Chrome có sẵn
    args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-gpu-vsync',
      '--enable-webgl', `--js-flags=--max-old-space-size=4096`],
  });
  const page = await browser.newPage({ viewport: { width: Math.min(width, 1920), height: Math.min(height, 1920) } });
  page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') console.error('[page]', m.type(), m.text().slice(0, 300)); });
  page.on('pageerror', (e) => console.error('[pageerror]', e.message));
  await page.goto(`http://127.0.0.1:${port}/${pageName}/index.html`);
  await page.waitForFunction('window.pageReady === true', null, { timeout: 120000 });
  return { srv, browser, page };
}

function b64jpeg(url) { return Buffer.from(url.slice(url.indexOf(',') + 1), 'base64'); }

async function main() {
  const t0 = Date.now();
  if (cmd === 'frames' || cmd === 'still') {
    const ep = JSON.parse(fs.readFileSync(opt.episode, 'utf8'));
    const { srv, browser, page } = await openPage(ep.width, ep.height, opt.page || 'arena');
    const info = await page.evaluate((e) => window.setup(e), ep);
    const tSetup = (Date.now() - t0) / 1000;
    if (cmd === 'still') {
      const ts = (opt.t || '0').split(',').map(Number);
      for (let i = 0; i < ts.length; i++) {
        // --png 1: lossless still (broadcast page only), for colour measurements
        const url = await page.evaluate(([t, q]) => window.renderAt(t, q), [ts[i], opt.png ? 'png' : 0.92]);
        const ext = opt.png ? 'png' : 'jpg';
        const out = ts.length > 1 ? opt.out.replace(/(\.(jpg|png))?$/, `_${String(i).padStart(3, '0')}.${ext}`) : opt.out;
        fs.writeFileSync(out, b64jpeg(url));
        const st = await page.evaluate(() => window.lastStats);
        console.log(JSON.stringify({ still: out, ...st }));
      }
      console.log(JSON.stringify({ setup_s: tSetup, ...info }));
    } else {
      const fps = ep.fps || 30;
      const start = parseInt(opt.start || '0', 10);
      const end = parseInt(opt.end || String(Math.round(ep.duration * fps) - 1), 10);
      const crf = opt.crf || '16';
      fs.mkdirSync(path.dirname(path.resolve(opt.out)), { recursive: true });
      const tmp = opt.out + '.part.mp4';
      const ff = spawn('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
        '-c:v', 'libx264', '-preset', opt.preset || 'veryfast', '-crf', crf, '-pix_fmt', 'yuv420p',
        '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-movflags', '+faststart', tmp], { stdio: ['pipe', 'inherit', 'inherit'] });
      const statsOut = opt.stats ? fs.createWriteStream(opt.stats) : null;
      let tRender = 0;
      // simplified 3D on quiet holds (plan.calm, plan.calmStride): render every stride-th frame, repeat it between
      const calm = ep.calm || [], stride = ep.calmStride || 1;
      const isCalm = (t) => stride > 1 && calm.some(([a, b]) => t >= a && t <= b);
      let lastUrl = null, lastSt = {}, reused = 0;
      for (let f = start; f <= end; f++) {
        const tf = Date.now();
        if (lastUrl && isCalm(f / fps) && f % stride !== 0) {
          reused++;
          if (statsOut) statsOut.write(JSON.stringify({ f, ms: 0, ...lastSt, reused: true }) + '\n');
          if (!ff.stdin.write(b64jpeg(lastUrl))) await new Promise((r) => ff.stdin.once('drain', r));
          continue;
        }
        const url = await page.evaluate((t) => window.renderAt(t, 0.93), f / fps);
        lastUrl = url;
        const st = await page.evaluate(() => window.lastStats);
        lastSt = st;
        const ms = Date.now() - tf; tRender += ms;
        if (!ff.stdin.write(b64jpeg(url))) await new Promise((r) => ff.stdin.once('drain', r));
        if (statsOut) statsOut.write(JSON.stringify({ f, ms, ...st }) + '\n');
        if ((f - start) % 30 === 0) process.stderr.write(`[capture] frame ${f}/${end} ${ms}ms\n`);
      }
      ff.stdin.end();
      const code = await new Promise((r) => ff.on('close', r));
      if (statsOut) statsOut.end();
      if (code !== 0) throw new Error('ffmpeg failed ' + code);
      fs.renameSync(tmp, opt.out);
      const n = end - start + 1;
      console.log(JSON.stringify({ out: opt.out, frames: n, setup_s: tSetup, render_s: tRender / 1000, s_per_frame: tRender / 1000 / Math.max(1, n - reused), reused_calm_frames: reused, ...info }));
    }
    await browser.close(); srv.close();
  } else if (cmd === 'probe') {
    // V3 sync probe: impact times used by the 3D choreographer for this plan
    const ep = JSON.parse(fs.readFileSync(opt.episode, 'utf8'));
    const { srv, browser, page } = await openPage(Math.min(ep.width, 640), Math.min(ep.height, 640), 'arena');
    await page.evaluate((e) => window.setup(Object.assign(e, { width: 64, height: 64, shadows: false })), ep);
    const res = await page.evaluate(() => window.impactProbe());
    fs.writeFileSync(opt.out, JSON.stringify(res, null, 1));
    console.log(JSON.stringify({ probe: opt.out, impacts: res.length }));
    await browser.close(); srv.close();
  } else if (cmd === 'gallery') {
    const W = parseInt(opt.width || '1920', 10), H = parseInt(opt.height || '1080', 10);
    const { srv, browser, page } = await openPage(W, H);
    await page.evaluate((o) => window.setupGallery(o), { width: W, height: H, env: opt.env || 'colosseum' });
    fs.mkdirSync(opt.out, { recursive: true });
    const views = [
      ['front', [0, 2.2, 8.2], [0, 0.6, 0.6], 34], ['back', [0, 2.2, -8.2], [0, 0.6, -0.6], 34],
      ['high', [0, 9.5, 8.5], [0, 0, 0], 36], ['top', [0.01, 13, 0.3], [0, 0, 0], 40],
      ['close_white', [-1.5, 1.3, 4.3], [-1.0, 0.55, 1.5], 30], ['close_black', [1.5, 1.3, -4.3], [1.0, 0.55, -1.5], 30],
    ];
    const clips = (opt.clips || 'idle').split(',');
    for (const c of clips) {
      for (const [name, pos, tgt, fov] of views) {
        await page.evaluate(([c]) => window.posePieces(c, c === 'idle' ? 0 : 0.5), [c]);
        const url = await page.evaluate(([p, t, f]) => window.renderCustom(p, t, f), [pos, tgt, fov]);
        const out = path.join(opt.out, `${c}_${name}.jpg`);
        fs.writeFileSync(out, b64jpeg(url)); console.log(out);
      }
    }
    await browser.close(); srv.close();
  } else if (cmd === 'portraits') {
    // look-development close-ups of single pieces (V3 battle panel size by default)
    const W = parseInt(opt.width || '528', 10), H = parseInt(opt.height || '902', 10);
    const { srv, browser, page } = await openPage(W, H);
    await page.evaluate((o) => window.setupGallery(o), { width: W, height: H, env: opt.env || 'colosseum', tune: JSON.parse(opt.tune || '{}') });
    fs.mkdirSync(opt.out, { recursive: true });
    const ids = (opt.ids || 'wp,bp,wn,bn,wb,bb,wr,br,wq,bq,wk,bk').split(',');
    const yaws = (opt.yaws || '0.5').split(',').map(Number);
    for (const id of ids) for (const yaw of yaws) {
      const o = { yaw, dist: parseFloat(opt.dist || '2.2'), camH: parseFloat(opt.camh || '0.75'), look: parseFloat(opt.look || '0.62'), fov: parseFloat(opt.fov || '36'), solo: opt.solo === '1' };
      const url = await page.evaluate(([i, o]) => window.renderPortrait(i, o), [id, o]);
      const out = path.join(opt.out, `${id}_${yaw}.jpg`);
      fs.writeFileSync(out, b64jpeg(url)); console.log(out);
    }
    await browser.close(); srv.close();
  } else if (cmd === 'library') {
    const { srv, browser, page } = await openPage(640, 360);
    const items = await page.evaluate(() => window.libraryManifest());
    fs.mkdirSync(opt.out, { recursive: true });
    const crypto = await import('node:crypto');
    const manifest = [];
    for (const it of items) {
      const buf = Buffer.from(it.glb_b64, 'base64');
      const name = `CHR_${it.color.toUpperCase()}_${it.type.toUpperCase()}.glb`;
      fs.writeFileSync(path.join(opt.out, name), buf);
      delete it.glb_b64;
      manifest.push({ asset_id: `CHR-${it.color === 'w' ? 'W' : 'B'}-${it.name_en.toUpperCase().replace(/\s+/g, '_')}-001`, file: name, bytes: buf.length,
        sha256: crypto.createHash('sha256').update(buf).digest('hex'), ...it });
    }
    fs.writeFileSync(path.join(opt.out, 'manifest.json'), JSON.stringify(manifest, null, 2));
    console.log(JSON.stringify(manifest.map(m => [m.asset_id, m.bytes, m.lods.map(l => l.triangles)])));
    await browser.close(); srv.close();
  } else {
    console.error('unknown command'); process.exit(2);
  }
}
main().catch((e) => { console.error(e); process.exit(1); });
