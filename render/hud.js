// HUD viral común (sección A4/A5/A9/A10 de reference/virales/FORMATOS_VIRALES.md). Lo inyecta el grabador.
// La página solo cuenta lo suyo:  window.__hudN = <número del contador>   (cada cuadro)
//                                 window.__ev('evento', {que})            (cada multiplicación / ruptura / eliminación)
//                                 window.__hudFin = true                  (cuando llega el final)
//  y opcional window.__hudLados = [{titulo, n, meta, x}] para pantallas partidas (versus).
// Config (window.__HUDCFG, la arma render/record.py desde la ficha):
//   {l1, l2, contador:"Balls: {n} / {meta}", meta (o window.__hudMeta), final:"FULL! {n} / {meta}", final_color, parte, proxima,
//    y1:.09, y2:.135, yc:.74, fin_cartel_s}
// Palabras de color en el gancho: *amarillo*  ^cian^  !rojo!  ~gris~
(() => {
  const C = window.__HUDCFG; if (!C) return;
  const COL = { '*': '#FFE169', '^': '#63D2FF', '!': '#FF3B30', '~': '#9A9AA0' };
  const fmt = n => Math.round(n).toLocaleString('en-US');
  const META = () => window.__hudMeta || C.meta || 0;   // la página puede fijar la meta (ej. según el tamaño elegido)
  const tpl = (s, n) => String(s || '').replace('{n}', fmt(n)).replace(/\{meta\}/g, fmt(META()))
    .replace('{parte}', C.parte || 1).replace('{pieza}', C.pieza || '').replace('{proxima}', C.proxima || '')
    .replace(/\{(\w+)\}/g, (m, k) => { const v = (window.__hudVars || {})[k] ?? (window.__GENOME || {})[k]; return v === undefined ? m : v; });
  let hudOK = false, finT = null;
  function partes(texto) {        // "Every *BOUNCE* makes a ^NEW^ ball" -> [[texto, color]]
    const out = []; const re = /([*^!~])([^*^!~]+)\1|([^*^!~]+)/g; let m;
    while ((m = re.exec(texto))) out.push(m[3] !== undefined ? [m[3], '#FFFFFF'] : [m[2], COL[m[1]]]);
    return out;
  }
  function linea(cx, texto, x, y, px, peso = 900, color = null) {
    const ps = color ? [[texto, color]] : partes(texto); cx.font = `${peso} ${px}px Inter, "Arial Rounded MT Bold", sans-serif`;
    const w = ps.reduce((a, [t]) => a + cx.measureText(t).width, 0);
    let ancho = w, k = 1; const max = cx.canvas.clientWidth * .9 || 980;
    if (ancho > max) { k = max / ancho; cx.font = `${peso} ${px * k}px Inter, sans-serif`; ancho = max; }
    let xx = x - ancho / 2; cx.textAlign = 'left'; cx.textBaseline = 'middle';
    for (const [t, col] of ps) {
      cx.lineWidth = px * k * .14; cx.strokeStyle = 'rgba(0,0,0,.85)'; cx.strokeText(t, xx, y);
      cx.fillStyle = col; cx.fillText(t, xx, y); xx += cx.measureText(t).width;
    }
  }
  window.__hudDraw = () => {
    const cv = document.querySelector('canvas'); if (!cv) return;
    const cx = cv.getContext('2d'); const W = cv.clientWidth || innerWidth, H = cv.clientHeight || innerHeight;
    const t = window.__atime || 0, n = window.__hudN || 0, U = Math.min(W, H * 9 / 16);
    if (!hudOK) { hudOK = true; window.__ev && window.__ev('hud', { l1: tpl(C.l1, n), l2: tpl(C.l2, n), contador: tpl(C.contador, n), meta: META() }); }
    if (window.__hudFin === false && finT !== null) finT = null;          // formatos en loop: vuelve el contador
    if (window.__hudFin && finT === null) { finT = t; window.__ev && window.__ev('final', { texto: tpl(C.final, n) }); }
    cx.save();
    linea(cx, tpl(C.l1, n), W / 2, H * (C.y1 || .09), U * .085);
    linea(cx, tpl(C.l2, n), W / 2, H * (C.y2 || .135), U * .058, 800);
    const lados = window.__hudLados;
    if (lados) {
      for (const L of lados) {
        linea(cx, L.titulo, L.x * W, H * (C.yl || .19), U * .07);
        linea(cx, fmt(L.n) + (L.meta ? ' / ' + fmt(L.meta) : ''), L.x * W, H * ((C.yl || .19) + .04), U * .05, 800);
        if (L.cartel) linea(cx, L.cartel, L.x * W, H * ((C.yl || .19) + .085), U * (/WINNER/.test(L.cartel) ? .085 : .06), 900, L.cartel_color || null);
      }
    }
    if (C.contador && !lados) {
      const fin = finT !== null, p = fin ? 1 + .08 * Math.max(0, 1 - (t - finT) * 3) : 1;
      const txt = fin ? tpl(C.final, n) : tpl(C.contador, n);
      cx.font = `900 ${U * .075 * p}px Inter, sans-serif`; cx.textAlign = 'center'; cx.textBaseline = 'middle';
      const ajuste = Math.min(1, W * .9 / Math.max(1, cx.measureText(txt).width));   // nunca cortado
      if (ajuste < 1) cx.font = `900 ${U * .075 * p * ajuste}px Inter, sans-serif`;
      cx.lineWidth = U * .012; cx.strokeStyle = 'rgba(0,0,0,.85)'; cx.strokeText(txt, W / 2, H * (C.yc || .74));
      cx.fillStyle = fin ? (C.final_color || '#4ADE80') : '#FFFFFF'; cx.fillText(txt, W / 2, H * (C.yc || .74));
      if (C.barra && !fin) {                         // barra de progreso bajo el contador
        const bw = W * .6, bx = W * .2, by = H * ((C.yc || .74) + .035), k = Math.min(1, n / (META() || 1));
        cx.fillStyle = 'rgba(255,255,255,.18)'; cx.fillRect(bx, by, bw, U * .012);
        cx.fillStyle = '#FFE169'; cx.fillRect(bx, by, bw * k, U * .012);
      }
    }
    if (C.proxima && finT !== null && t - finT > (C.fin_cartel_s || 1.2)) {   // D5: anuncio de la próxima parte
      const k = Math.min(1, (t - finT - (C.fin_cartel_s || 1.2)) * 3);
      cx.globalAlpha = k; cx.fillStyle = 'rgba(0,0,0,.72)'; cx.fillRect(0, H * .80, W, H * .13);
      linea(cx, `*PART ${(C.parte || 1) + 1}:* ${C.proxima}?`, W / 2, H * .835, U * .07);
      linea(cx, "Subscribe so you don't miss it", W / 2, H * .885, U * .045, 700);
      cx.globalAlpha = 1;
    }
    cx.restore();
  };
})();
