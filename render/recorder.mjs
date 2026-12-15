// Graba una página aprobada cuadro a cuadro con reloj virtual (no depende de la velocidad del runner).
// No toca la página: antes de que cargue reemplaza el reloj (requestAnimationFrame/performance.now),
// Math.random (semilla) y AudioContext (por un OfflineAudioContext cuyo currentTime es el tiempo virtual),
// y deja window.__GENOME (genes que la página puede leer si quiere) y window.__EVENTS / window.__ev(tipo, datos)
// (eventos con su segundo de video: los usa el QC viral, ver sistema/ficha.py).
// Uso: node render/recorder.mjs trabajo.json
//   {html, dur, fps, seed, inicio, controles:{id:valor}, genoma:{}, video, audio, eventos, workers, filtro, overlay,
//    velocidad (reloj de la página × N), hud (config de render/hud.js)}
// En paralelo: cada worker repite la simulación desde 0 sin capturar (~0,2 ms/cuadro) y graba solo su tramo.
// Como reloj y azar son deterministas, los cuadros son idénticos a una grabación en serie.
// El último worker recorre toda la línea de tiempo: su OfflineAudioContext tiene todo el audio.
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');

const J = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const DUR = J.dur, FPS = J.fps || 60, VEL = J.velocidad || 1, W = 1080, H = 1920, SR = 48000, BATCH = 20;
const N = Math.round(DUR * FPS), WK = Math.max(1, J.workers || os.cpus().length);

const init = `(() => {
  let s = ${J.seed >>> 0};
  Math.random = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  window.__GENOME = ${JSON.stringify(J.genoma || {})};
  window.__EVENTS = [];
  window.__RENDER = true;
  let vnow = 0, nid = 0, cbs = [];
  window.requestAnimationFrame = cb => { cbs.push([++nid, cb]); return nid; };
  window.cancelAnimationFrame = id => { cbs = cbs.filter(c => c[0] !== id); };
  performance.now = () => vnow;
  window.__atime = 0;
  // la página anota lo que muestra: __ev('hud', {l1, l2, contador, meta}) · __ev('evento', {que}) · __ev('final', {texto})
  window.__ev = (tipo, datos) => window.__EVENTS.push({ t: Math.round((window.__atime || 0) * 1000) / 1000, tipo, ...(datos || {}) });
  // Temporizadores virtuales: una vez arrancada la página (window.__vt = true), setTimeout/setInterval
  // corren con el reloj virtual. Sin esto, los sonidos programados con setTimeout (fanfarria del ganador,
  // lluvias de clicks) caían en cualquier cuadro o después de terminar la grabación: banderas quedaba
  // muda en los últimos 2,5 s. Cada timer suena en su instante exacto (__atime se ajusta mientras corre).
  const rST = window.setTimeout.bind(window), rCT = window.clearTimeout.bind(window);
  const rSI = window.setInterval.bind(window), rCI = window.clearInterval.bind(window);
  let vq = [], vid = 1e7, vord = 0;
  const vadd = (cb, ms, args, rep) => { const id = ++vid; vq.push({ id, t: vnow + Math.max(0, +ms || 0), cb, args, rep: rep ? Math.max(1, +ms || 0) : 0, o: ++vord }); return id; };
  window.setTimeout = (cb, ms, ...a) => window.__vt ? vadd(cb, ms, a, false) : rST(cb, ms, ...a);
  window.setInterval = (cb, ms, ...a) => window.__vt ? vadd(cb, ms, a, true) : rSI(cb, ms, ...a);
  window.clearTimeout = id => { if (id >= 1e7) vq = vq.filter(q => q.id !== id); else rCT(id); };
  window.clearInterval = id => { if (id >= 1e7) vq = vq.filter(q => q.id !== id); else rCI(id); };
  window.__tick = ms => {
    const t1 = ms, a1 = window.__atime, f = window.__vfac || 1000;   // ms de página por segundo de video
    for (let guard = 0; guard < 5000; guard++) {
      let k = -1; for (let i = 0; i < vq.length; i++) if (vq[i].t <= t1 && (k < 0 || vq[i].t < vq[k].t || (vq[i].t === vq[k].t && vq[i].o < vq[k].o))) k = i;
      if (k < 0) break;
      const q = vq[k]; vnow = q.t;
      window.__atime = Math.min(a1, Math.max(0, a1 - (t1 - q.t) / f));
      if (q.rep) { q.t += q.rep; q.o = ++vord; } else vq.splice(k, 1);
      if (typeof q.cb === 'function') q.cb(...(q.args || []));
    }
    window.__atime = a1; vnow = ms; const l = cbs; cbs = []; for (const [, cb] of l) cb(ms);
  };
  function VAC() {
    if (window.__ac) return window.__ac;
    const c = new OfflineAudioContext(2, Math.ceil(${SR} * (${DUR} + 3)), ${SR});
    Object.defineProperty(c, 'currentTime', { get: () => window.__atime });
    c.resume = () => Promise.resolve(); c.suspend = () => Promise.resolve();
    // Bus de sonido común (toda la fábrica): lo que la página manda a "destination" pasa antes por
    // un filtro suave (menos agudos y siseo), un compresor tranquilo y una sala corta. Así ningún formato
    // suena áspero o ruidoso aunque su página use ruido o dientes de sierra.
    const real = c.destination, B = (window.__BUS || {});
    const ent = c.createGain();
    const hs = c.createBiquadFilter(); hs.type = 'highshelf'; hs.frequency.value = 4500; hs.gain.value = B.agudos ?? -7;
    const lp = c.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = B.corte ?? 7500; lp.Q.value = .5;
    const lc = c.createBiquadFilter(); lc.type = 'highpass'; lc.frequency.value = 45;
    const co = c.createDynamicsCompressor(); co.threshold.value = -20; co.knee.value = 18; co.ratio.value = 3; co.attack.value = .006; co.release.value = .22;
    const sala = c.createConvolver(), len = Math.round(c.sampleRate * 1.1), ir = c.createBuffer(2, len, c.sampleRate);
    let z = 12345; const r = () => (z = (z * 16807) % 2147483647) / 2147483647 * 2 - 1;      // sala fija (no depende de la semilla)
    for (let ch = 0; ch < 2; ch++) { const d = ir.getChannelData(ch); let y = 0; for (let i = 0; i < len; i++) { y = y * .6 + r() * .4; d[i] = y * Math.pow(1 - i / len, 3.2); } }
    sala.buffer = ir;
    const seco = c.createGain(), mojado = c.createGain(); mojado.gain.value = B.sala ?? .14;
    ent.connect(lc); lc.connect(hs); hs.connect(lp); lp.connect(co); co.connect(seco); seco.connect(real); co.connect(sala); sala.connect(mojado); mojado.connect(real);
    Object.defineProperty(c, 'destination', { get: () => ent });
    // Tope de voces: más de VOCES sonidos que arrancan en la misma ventana de 25 ms se callan (miles de choques
    // suenan a lluvia, no a ruido saturado). Los que se callan arrancan y paran en el acto, sin error en la página.
    const VOCES = B.voces ?? 12, cupo = new Map();
    for (const P of [AudioScheduledSourceNode.prototype]) {
      const st = P.start, sp = P.stop;
      P.start = function (w = 0, ...a) {
        if (this.context === c) { const k = Math.round((w || c.currentTime) / .025), n = (cupo.get(k) || 0) + 1; cupo.set(k, n);
          if (n > VOCES) { this.__mudo = true; st.call(this, w, ...a); return sp.call(this, w); } }
        return st.call(this, w, ...a);
      };
      P.stop = function (...a) { if (this.__mudo) return; return sp.apply(this, a); };
    }
    return (window.__ac = c);
  }
  window.AudioContext = window.webkitAudioContext = VAC;
})();`;

let errores = [];
async function worker(k, f0, f1, segOut, ultimo) {
  const browser = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
  try {
    const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
    page.on('pageerror', e => errores.push(e.message));
    await page.addInitScript(init);
    if (J.hud) {                                   // HUD viral común (render/hud.js): gancho, contador, final, PART N
      await page.addInitScript(`window.__HUDCFG = ${JSON.stringify(J.hud)};`);
      await page.addInitScript({ path: path.join(path.dirname(new URL(import.meta.url).pathname), 'hud.js') });
    }
    await page.goto('file://' + path.resolve(J.html), { waitUntil: 'load' });
    await page.evaluate(async ctl => {
      for (const w of [500, 700, 800, 900]) await document.fonts.load(`${w} 40px Inter`).catch(() => {});
      await document.fonts.ready;
      for (const [id, v] of Object.entries(ctl || {})) {      // perillas del panel (ej. música sí/no)
        const el = document.getElementById(id); if (!el) continue;
        if (el.type === 'checkbox') el.checked = !!v; else el.value = v;
        el.dispatchEvent(new Event('input')); el.dispatchEvent(new Event('change'));
      }
    }, J.controles);
    await page.click(J.inicio || '#go');
    await page.waitForTimeout(600); // la página arranca con un setTimeout real; el reloj virtual sigue quieto
    await page.evaluate(v => { window.__vfac = 1000 * v; window.__vt = true; }, VEL);   // desde acá, timers virtuales
    const step = (i0, n, cap) => page.evaluate(({ i0, n, fps, cap, vel }) => {
      const cv = document.querySelector('canvas'), out = [];
      for (let i = i0; i < i0 + n; i++) {
        window.__atime = i / fps;            // el audio programado en este cuadro suena en t = i/fps
        window.__tick(1000 + i * 1000 / fps * vel);   // velocidad > 1: la página corre más rápido (acorta sin tocar su física)
        if (window.__hudDraw) window.__hudDraw();
        if (cap) out.push(cv.toDataURL('image/jpeg', 0.95).slice(23));
      }
      return out;
    }, { i0, n, fps: FPS, cap, vel: VEL });
    for (let i = 0; i < f0; i += 600) await step(i, Math.min(600, f0 - i), false);   // avance rápido sin capturar
    const args = ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(FPS), '-i', '-'];
    if (J.overlay) args.push('-i', J.overlay);
    const vf = [];
    if (J.filtro) vf.push(`[0:v]${J.filtro}[b]`); else vf.push('[0:v]null[b]');
    vf.push(J.overlay ? '[b][1:v]overlay=0:0:format=auto[o]' : '[b]null[o]');
    args.push('-filter_complex', vf.join(';'), '-map', '[o]',
      '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-r', String(FPS), segOut);
    const ff = spawn('ffmpeg', args, { stdio: ['pipe', 'inherit', 'inherit'] });
    const done = new Promise((res, rej) => ff.on('close', c => c ? rej(new Error('ffmpeg ' + c)) : res()));
    for (let i = f0; i < f1; i += BATCH) {
      const frames = await step(i, Math.min(BATCH, f1 - i), true);
      for (const b64 of frames) if (!ff.stdin.write(Buffer.from(b64, 'base64'))) await new Promise(r => ff.stdin.once('drain', r));
    }
    ff.stdin.end();
    await done;
    if (ultimo) {
      const r = await page.evaluate(async () => {
        const ev = window.__EVENTS || [];
        if (!window.__ac) return { pcm: '', ev };
        const b = await window.__ac.startRendering(), L = b.getChannelData(0), R = b.getChannelData(1);
        const f = new Float32Array(L.length * 2); for (let i = 0; i < L.length; i++) { f[2 * i] = L[i]; f[2 * i + 1] = R[i]; }
        const u = new Uint8Array(f.buffer); let s = '';
        for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
        return { pcm: btoa(s), ev };
      });
      fs.writeFileSync(J.audio, Buffer.from(r.pcm, 'base64'));
      if (J.eventos) fs.writeFileSync(J.eventos, JSON.stringify(r.ev));
    }
    console.error(`  worker ${k}: cuadros ${f0}-${f1} listos (${((Date.now() - t0) / 1000).toFixed(0)}s)`);
  } finally { await browser.close(); }
}

const t0 = Date.now(), segs = [], jobs = [];
for (let k = 0; k < WK; k++) {
  const f0 = Math.round(N * k / WK), f1 = Math.round(N * (k + 1) / WK), seg = `${J.video}.part${k}.mp4`;
  segs.push(seg);
  jobs.push(worker(k, f0, f1, seg, k === WK - 1));
}
await Promise.all(jobs);
const list = J.video + '.list.txt';
fs.writeFileSync(list, segs.map(s => `file '${path.resolve(s)}'`).join('\n'));
await new Promise((res, rej) => spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', J.video],
  { stdio: 'inherit' }).on('close', c => c ? rej(new Error('concat ' + c)) : res()));
for (const s of [...segs, list]) fs.unlinkSync(s);
if (errores.length) { console.error('ERRORES DE LA PÁGINA:', [...new Set(errores)].join(' | ')); process.exitCode = 3; }
console.error(`  grabado: ${N} cuadros con ${WK} workers en ${((Date.now() - t0) / 1000).toFixed(0)}s reales`);
