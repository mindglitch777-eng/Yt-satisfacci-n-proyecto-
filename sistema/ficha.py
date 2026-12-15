"""Reglas virales (reference/virales/FORMATOS_VIRALES.md, sección D) medidas sobre el video terminado.

D1  ficha completa: referencia (captura en reference/virales/) + timeline + gancho de 2 líneas + contador con meta.
D2  QC: duración 14–33 s · un evento antes del segundo 3 · gancho y contador con meta presentes ·
    texto final en el último 15 % (aparece después del 55 % y queda ≥ 0,8 s en pantalla) · huella visual (pHash) distinta de lo publicado ·
    paleta a ≥ 60° de los últimos 5 del mismo formato.
D3  lado a lado: cuadros al 25/50/75 % junto a la captura de referencia (qc_<formato>.jpg) + composición medida
    (fondo oscuro, ancho y alto de la arena). Si no se parece, se rehace.

La página cuenta lo que muestra con window.__EVENTS (lo anota el grabador):
    {tipo:"hud", l1, l2, contador, meta}   una vez, al arrancar
    {tipo:"evento", que}                    cada multiplicación / ruptura / eliminación
    {tipo:"final", texto}                   cuando aparece FULL! / WINNER! / OVERLOAD…
Cada evento trae t (segundos de video) puesto por el grabador.
"""
import os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from sistema.comun import ROOT, config, historial

VIRALES = os.path.join(ROOT, "reference", "virales")
W, H = 108, 192                       # cuadros chicos: alcanza para composición, huella y paleta


# ---------- D1: ficha ----------
def faltantes_ficha(fmt):
    """Lo que le falta a un formato del catálogo para poder programarse (lista vacía = completo)."""
    v = fmt.get("viral") or {}
    falta = []
    if not v.get("ref"):
        falta.append("referencia (videoId)")
    elif not os.path.exists(os.path.join(VIRALES, f"{v['ref']}.jpg")):
        falta.append(f"captura reference/virales/{v['ref']}.jpg")
    if not v.get("timeline"):
        falta.append("timeline")
    ganchos = v.get("ganchos") or []
    if not ganchos or any(len(g) != 2 or not all(g) for g in ganchos):
        falta.append("gancho de 2 líneas")
    if not v.get("contador") or ("/" not in v["contador"] and not v.get("contador_libre")):
        falta.append("contador con meta (ej. 'Balls: {n} / 300')")
    if not v.get("final"):
        falta.append("texto final")
    return falta


# ---------- cuadros ----------
def _rgb(mp4, t, w=W, h=H):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(t, 0):.3f}", "-i", mp4, "-frames:v", "1",
                          "-vf", f"scale={w}:{h}", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8)
    return a.reshape(h, w, 3).astype(float) if a.size == w * h * 3 else np.zeros((h, w, 3))


def paneles_ref(ref):
    """Paneles 9:16 de la captura de referencia → {etiqueta: imagen RGB}. 4 paneles = portada/25/50/75; 3 = 25/50/75."""
    im = np.asarray(Image.open(os.path.join(VIRALES, f"{ref}.jpg")).convert("RGB")).astype(float)
    # un panel cuenta aunque su fondo sea crema o blanco (formatos de fondo claro): basta un 5 % de píxeles no blancos
    col = (im[80:-20].mean(axis=(0, 2)) < 235) | ((im[80:-20].min(axis=2) < 246).mean(axis=0) > .05)
    corr, ini = [], None
    for x, v in enumerate(list(col) + [False]):
        if v and ini is None:
            ini = x
        elif not v and ini is not None:
            if x - ini > 50:
                corr.append((ini, x))
            ini = None
    fila = im[:, corr[0][0]:corr[0][1]].mean(axis=(1, 2)) < 235
    y0 = int(np.argmax(fila[30:])) + 30 if fila[30:].any() else 40
    etiquetas = ["portada", "25", "50", "75"][-len(corr):] if len(corr) <= 4 else [str(i) for i in range(len(corr))]
    return {e: im[y0:, a:b] for e, (a, b) in zip(etiquetas, corr)}


def _chico(img):
    return np.asarray(Image.fromarray(img.astype(np.uint8)).resize((W, H))).astype(float)


# ---------- D3: composición ----------
def rasgos(img, bandas=()):
    """Rasgos de composición de un cuadro: fondo, extensión de la arena, tinta arriba (gancho) y abajo (contador).
    `bandas` = filas (fracción de alto) donde el HUD escribe texto: no cuentan como arena (la regla D obliga a
    tener gancho y contador aunque la referencia no los tenga)."""
    g = _chico(img).mean(axis=2) if img.shape[:2] != (H, W) else img.mean(axis=2)
    tinta = g > 45
    arena = tinta.copy()
    for y in bandas:
        arena[max(0, int(H * (y - .03))):int(H * (y + .03))] = False
    medio = arena[int(H * .22):int(H * .70)]
    cols = np.where(medio.mean(axis=0) > 0.04)[0]
    filas = np.where(arena[:, int(W * .15):int(W * .85)].mean(axis=1) > 0.04)[0]
    return {"fondo": float(np.percentile(g, 30)),
            "ancho": float((cols[-1] - cols[0] + 1) / W) if len(cols) else 0.0,
            "alto": float((filas[-1] - filas[0] + 1) / H) if len(filas) else 0.0,
            "tinta_arriba": float(tinta[int(H * .04):int(H * .20)].mean()),
            "tinta_abajo": float(tinta[int(H * .66):int(H * .84)].mean())}


def composicion(mp4, dur, ref, tol=0.15, bandas=()):
    """Compara la composición del video con la captura al 25/50/75 %. Devuelve (ok, detalle)."""
    ref_p = paneles_ref(ref)
    det, ok = {}, True
    for e in ("25", "50", "75"):
        if e not in ref_p:
            continue
        a, b = rasgos(_rgb(mp4, dur * int(e) / 100), bandas), rasgos(_chico(ref_p[e]), bandas)
        malos = []
        if a["fondo"] > 40 and b["fondo"] <= 40:   # fondo claro solo es falla si el original es oscuro
            malos.append(f"fondo claro ({a['fondo']:.0f})")
        if b["fondo"] > 40:   # original de fondo claro: su "arena" es toda la pantalla, el tamaño no se puede comparar
            det[e] = malos
            ok &= not malos
            continue
        if abs(a["ancho"] - b["ancho"]) > tol:
            malos.append(f"ancho de arena {a['ancho']:.2f} vs {b['ancho']:.2f}")
        if abs(a["alto"] - b["alto"]) > tol + .05:
            malos.append(f"alto de arena {a['alto']:.2f} vs {b['alto']:.2f}")
        det[e] = malos
        ok &= not malos
    return ok, det


def _fuente(px):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, px)
    return ImageFont.load_default()


def lado_a_lado(mp4, dur, ref, salida, alto=720):
    """Arriba la referencia, abajo nuestro video en los mismos momentos (portada = 90 %)."""
    ref_p = paneles_ref(ref)
    mom = {"portada": .90, "25": .25, "50": .50, "75": .75}
    ancho = alto * 9 // 16
    filas = []
    for fuente in ("ref", "nuestro"):
        tiles = []
        for e, img in ref_p.items():
            src = img if fuente == "ref" else _rgb(mp4, dur * mom[e], 405, 720)
            t = Image.fromarray(src.astype(np.uint8)).resize((ancho, alto))
            d = ImageDraw.Draw(t)
            d.rectangle([0, 0, ancho, 34], fill=(0, 0, 0))
            d.text((8, 6), f"{'REFERENCIA ' + ref if fuente == 'ref' else 'NUESTRO'} · {e}{'' if e == 'portada' else '%'}",
                   fill=(255, 225, 105) if fuente == "ref" else (99, 210, 255), font=_fuente(20))
            tiles.append(t)
        filas.append(tiles)
    lienzo = Image.new("RGB", (len(ref_p) * (ancho + 8), 2 * (alto + 8)), (40, 40, 40))
    for j, tiles in enumerate(filas):
        for i, t in enumerate(tiles):
            lienzo.paste(t, (i * (ancho + 8), j * (alto + 8)))
    os.makedirs(os.path.dirname(os.path.abspath(salida)), exist_ok=True)
    lienzo.save(salida, quality=88)
    return salida


# ---------- D2: huella y paleta ----------
_DCT = np.cos(np.pi / 32 * (np.arange(32)[:, None] + .5) * np.arange(32)[None, :]).T


def phash(img):
    g = np.asarray(Image.fromarray(img.astype(np.uint8)).convert("L").resize((32, 32), Image.BILINEAR)).astype(float)
    d = (_DCT @ g @ _DCT.T)[:8, :8].flatten()[1:]
    return "%016x" % int("".join("1" if x > np.median(d) else "0" for x in d), 2)


def hamming(a, b):
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def huella(mp4, dur):
    return [phash(_rgb(mp4, dur * p, 64, 114)) for p in (.25, .5, .75)]


def matiz(mp4, dur):
    """Tono dominante (grados) y qué tan dominante es (0 = arcoíris parejo, 1 = un solo color)."""
    hs, ws = [], []
    for p in (.25, .5, .75):
        x = _rgb(mp4, dur * p) / 255
        mx, mn = x.max(axis=2), x.min(axis=2)
        s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
        m = (s > .35) & (mx > .25)
        if not m.any():
            continue
        r, g, b = x[..., 0][m], x[..., 1][m], x[..., 2][m]
        h = np.degrees(np.arctan2(np.sqrt(3) * (g - b), 2 * r - g - b)) % 360
        hs.append(h); ws.append(s[m])
    if not hs:
        return None, 0.0
    h, w = np.concatenate(hs), np.concatenate(ws)
    c, s_ = (w * np.cos(np.radians(h))).sum() / w.sum(), (w * np.sin(np.radians(h))).sum() / w.sum()
    return round(float(np.degrees(np.arctan2(s_, c)) % 360), 1), round(float(np.hypot(c, s_)), 3)


def dif_angulo(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)


# ---------- D2: QC completo ----------
def revisar(mp4, dur, formato, fmt, eventos, hist=None):
    """Chequeos virales. Devuelve (qc parcial {nombre: bool}, extra {huella, matiz, ...}, notas)."""
    r = config()["qc"].get("virales", {})
    hist = historial() if hist is None else hist
    qc, notas = {}, []
    falta = faltantes_ficha(fmt)
    qc["ficha_completa"] = not falta
    if falta:
        notas.append(f"ficha incompleta: {', '.join(falta)}")
    lo, hi = r.get("duracion", [14, 33])
    qc["duracion_14_33"] = lo <= dur <= hi
    evs = [e for e in eventos or [] if isinstance(e, dict)]
    t_ev = [e["t"] for e in evs if e.get("tipo") == "evento" and "t" in e]
    qc["evento_antes_3s"] = bool(t_ev) and min(t_ev) <= r.get("primer_evento_s", 3.0)
    hud = next((e for e in evs if e.get("tipo") == "hud"), {})
    qc["gancho_y_contador"] = bool(hud.get("l1") and hud.get("l2") and hud.get("contador") and hud.get("meta"))
    fin = [e for e in evs if e.get("tipo") == "final" and e.get("texto")]
    # el texto final tiene que estar en pantalla durante todo el último 15 % (FULL! puede llegar antes: rwWCg6b863Q lo
    # muestra al 70 %), pero no antes de la mitad: el clímax no se regala
    qc["final_en_ultimo_15"] = bool(fin) and dur * r.get("final_desde", .55) <= fin[0]["t"] <= dur - r.get("final_visible_s", .8)
    extra = {"huella": huella(mp4, dur)}
    extra["matiz"], extra["matiz_fuerza"] = matiz(mp4, dur)
    pub = [h for h in hist if h.get("estado") in ("subido", "sin_subir") and (h.get("qc") or {}).get("huella")]
    dup = [h for h in pub if all(hamming(a, b) <= r.get("huella_bits", 6) for a, b in zip(extra["huella"], h["qc"]["huella"]))]
    qc["huella_unica"] = not dup
    if dup:
        notas.append(f"se ve igual a «{dup[-1].get('titulo')}»")
    previos = [h for h in hist if h.get("formato") == formato and (h.get("qc") or {}).get("matiz") is not None][-5:]
    fuerte = r.get("matiz_fuerza_min", .35)
    cerca = [h for h in previos if extra["matiz_fuerza"] >= fuerte and h["qc"].get("matiz_fuerza", 0) >= fuerte
             and dif_angulo(extra["matiz"], h["qc"]["matiz"]) < r.get("paleta_grados", 60)]
    qc["paleta_distinta"] = not cerca
    if cerca:
        notas.append(f"paleta a {dif_angulo(extra['matiz'], cerca[-1]['qc']['matiz']):.0f}° de un video reciente de {formato}")
    ref = (fmt.get("viral") or {}).get("ref")
    if ref and os.path.exists(os.path.join(VIRALES, f"{ref}.jpg")):
        v = fmt.get("viral") or {}
        bandas = [v.get("y1", .09), v.get("y2", .135)] + ([v.get("yc", .74)] if v.get("contador") else [])
        ok, det = composicion(mp4, dur, ref, bandas=bandas)
        qc["composicion_como_ref"] = ok
        extra["composicion"] = det
        if not ok:
            notas.append("composición distinta de la referencia: " + "; ".join(f"{k}%: {', '.join(v)}" for k, v in det.items() if v))
        extra["lado_a_lado"] = lado_a_lado(mp4, dur, ref, os.path.join(os.path.dirname(mp4), f"qc_{formato}.jpg"))
    return qc, extra, notas
