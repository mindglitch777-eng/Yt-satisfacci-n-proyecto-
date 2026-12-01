// Graba una página aprobada cuadro a cuadro con reloj virtual (no depende de la velocidad del runner).
// No toca la página: solo reemplaza, ANTES de que cargue, el reloj (requestAnimationFrame/performance.now),
// Math.random (semilla) y AudioContext (por un OfflineAudioContext cuyo currentTime es el tiempo virtual).
// Uso: node render/recorder.mjs <html> <seg> <fps> <seed> <startSelector> <video_out.mp4> <audio_out.f32> [workers]
// En paralelo: cada worker repite la simulación desde 0 sin capturar (cuesta ~0,2 ms/cuadro) y graba solo su tramo;
// como el reloj y Math.random son deterministas, los cuadros son idénticos a una grabación en serie.
// El último worker recorre toda la línea de tiempo, así que su OfflineAudioContext tiene todo el audio.
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');

const [html, durS, fpsS, seedS, startSel, vOut, aOut, wS] = process.argv.slice(2);
const WK = Math.max(1, +(wS || os.cpus().length));
const DUR = +durS, FPS = +fpsS, SEED = +seedS, W = 1080, H = 1920, SR = 48000, BATCH = 20;
const N = Math.round(DUR * FPS);

const init = `(() => {
  let s = ${SEED} >>> 0;
  Math.random = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  let vnow = 0, nid = 0, cbs = [];
  window.requestAnimationFrame = cb => { cbs.push([++nid, cb]); return nid; };
  window.cancelAnimationFrame = id => { cbs = cbs.filter(c => c[0] !== id); };
  performance.now = () => vnow;
  window.__atime = 0;
  window.__tick = ms => { vnow = ms; const l = cbs; cbs = []; for (const [, cb] of l) cb(ms); };
  function VAC() {
    if (window.__ac) return window.__ac;
    const c = new OfflineAudioContext(2, Math.ceil(${SR} * (${DUR} + 3)), ${SR});
    Object.defineProperty(c, 'currentTime', { get: () => window.__atime });
    c.resume = () => Promise.resolve(); c.suspend = () => Promise.resolve();
    return (window.__ac = c);
  }
  window.AudioContext = window.webkitAudioContext = VAC;
})();`;


async function worker(k, f0, f1, segOut, wantAudio) {
  const browser = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
  const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  page.on('pageerror', e => { console.error('PAGE ERROR', e.message); process.exitCode = 2; });
  await page.addInitScript(init);
  await page.goto('file://' + path.resolve(html), { waitUntil: 'load' });
  await page.evaluate(async () => {
    for (const w of [500, 700, 800, 900]) await document.fonts.load(`${w} 40px Inter`).catch(() => {});
    await document.fonts.ready;
  });
  await page.click(startSel);
  await page.waitForTimeout(600); // la página arranca con setTimeout(250): pasa en tiempo real, el reloj virtual sigue quieto
  const step = (i0, n, cap) => page.evaluate(({ i0, n, fps, cap }) => {
    const cv = document.querySelector('canvas'), out = [];
    for (let i = i0; i < i0 + n; i++) {
      window.__atime = i / fps;            // el audio programado en este cuadro suena en t = i/fps
      window.__tick(1000 + i * 1000 / fps);
      if (cap) out.push(cv.toDataURL('image/jpeg', 0.95).slice(23));
    }
    return out;
  }, { i0, n, fps: FPS, cap });
  for (let i = 0; i < f0; i += 600) await step(i, Math.min(600, f0 - i), false);   // avance rápido sin capturar
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(FPS), '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-r', String(FPS), segOut],
    { stdio: ['pipe', 'inherit', 'inherit'] });
  const done = new Promise((res, rej) => ff.on('close', c => c ? rej(new Error('ffmpeg ' + c)) : res()));
  for (let i = f0; i < f1; i += BATCH) {
    const frames = await step(i, Math.min(BATCH, f1 - i), true);
    for (const b64 of frames) if (!ff.stdin.write(Buffer.from(b64, 'base64'))) await new Promise(r => ff.stdin.once('drain', r));
  }
  ff.stdin.end();
  await done;
  if (wantAudio) {
    const pcm = await page.evaluate(async () => {
      if (!window.__ac) return '';
      const b = await window.__ac.startRendering(), L = b.getChannelData(0), R = b.getChannelData(1);
      const f = new Float32Array(L.length * 2); for (let i = 0; i < L.length; i++) { f[2 * i] = L[i]; f[2 * i + 1] = R[i]; }
      const u = new Uint8Array(f.buffer); let s = '';
      for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
      return btoa(s);
    });
    fs.writeFileSync(aOut, Buffer.from(pcm, 'base64'));
  }
  await browser.close();
  console.error(`  worker ${k}: cuadros ${f0}-${f1} listos (${((Date.now() - t0) / 1000).toFixed(0)}s)`);
}

const t0 = Date.now(), segs = [];
const jobs = [];
for (let k = 0; k < WK; k++) {
  const f0 = Math.round(N * k / WK), f1 = Math.round(N * (k + 1) / WK), seg = `${vOut}.part${k}.mp4`;
  segs.push(seg);
  jobs.push(worker(k, f0, f1, seg, k === WK - 1));
}
await Promise.all(jobs);
const list = vOut + '.list.txt';
fs.writeFileSync(list, segs.map(s => `file '${path.resolve(s)}'`).join('\n'));
await new Promise((res, rej) => spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', vOut],
  { stdio: 'inherit' }).on('close', c => c ? rej(new Error('concat ' + c)) : res()));
for (const s of [...segs, list]) fs.unlinkSync(s);
console.error(`  grabado: ${N} cuadros con ${WK} workers en ${((Date.now() - t0) / 1000).toFixed(0)}s reales`);
