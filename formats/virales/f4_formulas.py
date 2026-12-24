"""Formato: carrera de fórmulas n², n³, 2ⁿ, n!, nⁿ. Cada rebote suma 1 a n; primero hasta 1.000, después hasta 1.000.000.
Recreación propia por código. Genes (anti-repetición): fórmulas (sets), metas, paleta de tubos, escala musical, ritmo."""
import sys, os, json, math, numpy as np
from PIL import Image, ImageDraw
from lib import *

GEN = dict(seed=1, paleta='clasica', meta1=1000, formulas='clasico')
GEN.update(json.loads(os.environ.get('VIRAL_GEN') or '{}'))
COLS = {'clasica': ['#2F7BFF', '#22D35C', '#F5D21C', '#FF8A1F', '#FF2A2A'], 'neon': ['#00E5FF', '#39FF14', '#FFF01F', '#FF5E00', '#FF2BD6'],
        'pastel': ['#7FB2FF', '#7FE0A0', '#FFE680', '#FFB37F', '#FF8F8F'], 'fuego': ['#FF3B30', '#FF6A00', '#FF9F0A', '#FFD60A', '#FF375F']}[GEN['paleta']]
_F = {'clasico': [('n²', lambda n: n * n), ('n³', lambda n: n ** 3), ('2ⁿ', lambda n: 2 ** n), ('n!', lambda n: math.factorial(n)), ('nⁿ', lambda n: n ** n)],
      'alt': [('n²', lambda n: n * n), ('n³', lambda n: n ** 3), ('2ⁿ', lambda n: 2 ** n), ('3ⁿ', lambda n: 3 ** n), ('n!', lambda n: math.factorial(n))]}[GEN['formulas']]
FORM = [(nom, COLS[i], f) for i, (nom, f) in enumerate(_F)]
M1 = int(GEN['meta1'])
METAS = [(0.0, M1), (6.2, 1_000_000)]           # la meta cambia al seg 6,2
NKP = [(0.0, 0.0), (0.23, 1), (5.5, 10), (7.5, 14), (10.5, 21.3), (11.5, 24), (12.5, 40), (13.5, 66), (14.5, 96), (15.5, 197),
       (16.5, 360), (17.5, 540), (18.5, 718), (19.6, 946), (20.1, 1000)]
T_ZIN, T_ZOUT, T_RESET, DUR = 17.8, 21.6, 23.0, 24.3
XS = [155, 348, 540, 731, 925]; TW = 165; YT, YB, YG = 759, 1420, 813    # tubo: arriba, abajo, línea de meta

def nval(t):
    if t >= T_RESET: return 0.0
    for (a, x), (b, y) in zip(NKP, NKP[1:]):
        if t <= b: return x + (y - x) * (t - a) / (b - a)
    return 1000.0
def meta(t): return METAS[1][1] if METAS[1][0] <= t < T_RESET else METAS[0][1]
def primero(f, goal):
    n = 1
    while f(n) < goal: n += 1
    return n
MILLON = [primero(f, 1_000_000) for _, _, f in FORM]
def estado(t):
    """Por fórmula: valor mostrado, n mostrado, llegó?, puesto, n con que llegó."""
    n = int(nval(t)); goal = meta(t); out = []
    reach = [primero(f, goal) for _, _, f in FORM]
    orden = sorted(set(reach))
    for i, (nom, col, f) in enumerate(FORM):
        llego = n >= reach[i] and n > 0
        nn = min(n, MILLON[i])                            # el valor se congela al pasar el millón
        out.append(dict(v=f(nn) if nn > 0 else 0, n=nn, llego=llego, puesto=orden.index(reach[i]) + 1, nr=reach[i]))
    return n, goal, out

SUP = str.maketrans('0123456789', '⁰¹²³⁴⁵⁶⁷⁸⁹')
def sub(i, n, frozen):
    if n <= 0: return ''
    nom = FORM[i][0]
    if nom == '3ⁿ': return '×'.join(['3'] * n) if n <= 5 else '3' + str(n).translate(SUP)
    if nom == 'n!' and GEN['formulas'] == 'alt': i = 3
    if nom == 'n!' or i == 3: return '×'.join(str(k) for k in range(1, n + 1)) if n <= 5 else f'1×2×…×{n}'
    if i == 0: return f'{n:,}²' if frozen and n >= 100 else f'{n}×{n}'
    if i == 1: return f'{n}³' if frozen or n >= 100 else f'{n}×{n}×{n}'
    if i == 2: return '×'.join(['2'] * n) if n <= 5 else '2' + str(n).translate(SUP)
    if i == 3: return '×'.join(str(k) for k in range(1, n + 1)) if n <= 5 else f'1×2×…×{n}'
    return '×'.join([str(n)] * n) if n <= 5 else str(n) + str(n).translate(SUP)
ORD = {1: '1st', 2: '2nd', 3: '3rd', 4: '4th', 5: '5th'}

def _llegadas():
    out = [[] for _ in FORM]; prev = [False] * 5
    for k in range(int(T_RESET * 30)):
        st = estado(k / 30)[2]
        for i in range(5):
            if st[i]['llego'] and not prev[i]: out[i].append(k / 30)
            prev[i] = st[i]['llego']
    return out
LLEGA = _llegadas()
def fondo():
    a = np.zeros((H, W, 3), np.float32); yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - 540) / 800) ** 2 + ((yy - 800) / 1100) ** 2)
    a[:] = np.array([8, 10, 24]) + (np.clip(1 - r, 0, 1) ** 1.4)[..., None] * np.array([14, 18, 40])
    return Image.fromarray(a.astype(np.uint8)).convert('RGBA')
BG = fondo()

def bola(d, g, x, y, r, col, estela=0.0):
    c = hexc(col)
    if estela > 0:      # bola muy rápida: píldora borrosa
        d.rounded_rectangle([x - r * 1.15, y - estela - r * 1.15, x + r * 1.15, y + r * 1.15], r * 1.15, fill=mix(c, (10, 12, 26, 255), .15)[:3] + (230,))
        d.rounded_rectangle([x - r * .55, y - estela - r * .6, x + r * .35, y + r * .4], r * .5, fill=mix(c, (255, 255, 255, 255), .3)[:3] + (160,))
        g.rounded_rectangle([x - r * 1.4, y - estela - r * 1.4, x + r * 1.4, y + r * 1.4], r * 1.4, fill=c[:3] + (140,))
        if estela > r * 3: return
    g.ellipse([x - r * 1.6, y - r * 1.6, x + r * 1.6, y + r * 1.6], fill=c[:3] + (150,))
    for k in range(10):                                   # brillo radial (bola de vidrio)
        u = k / 10; rr = r * (1 - u * .85)
        d.ellipse([x - rr - u * r * .25, y - rr - u * r * .35, x + rr - u * r * .25, y + rr - u * r * .35], fill=mix(c, (255, 255, 255, 255), u * .75))

def frame(t):
    n, goal, est = estado(t); nf = nval(t)
    # cámara
    u = sm(T_ZIN, T_ZIN + .8, t) - sm(T_ZOUT, T_ZOUT + .5, t); z = 1 + .28 * u
    ccx, ccy = 540 + (420 - 540) * u, 960 + (1083 - 960) * u
    P = lambda x, y: ((x - ccx) * z + 540, (y - ccy) * z + 960)
    img = BG.copy(); gl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(gl); d = ImageDraw.Draw(img)
    # período del rebote actual (para la altura y la estela)
    per = max(1e-3, (1.0 / max(1e-3, (nval(t + .05) - nval(t - .05)) / .1)))
    ph = nf % 1 if n > 0 else 0.0
    reset_dim = sm(T_RESET - .1, T_RESET + .4, t) * (1 - sm(T_RESET + .5, T_RESET + .9, t))
    for i, (nom, col, f) in enumerate(FORM):
        e = est[i]; c = hexc(col); x = XS[i]
        x0, y0 = P(x - TW / 2, YT); x1, y1 = P(x + TW / 2, YB); yg = P(0, YG)[1]
        if x1 < -20 or x0 > W + 20: continue
        frac = 1.0 if e['llego'] else min(1, e['v'] / goal)
        if t >= T_RESET: frac = frac * (1 - sm(T_RESET, T_RESET + .5, t))
        # tubo: interior oscuro teñido, líquido, borde
        d.rectangle([x0, y0, x1, y1], fill=mix((10, 12, 26, 255), c, .12))
        if frac > 0:
            yl = y1 - (y1 - yg) * frac
            d.rectangle([x0, yl, x1, y1], fill=mix((10, 12, 26, 255), c, .74 if e['llego'] else .5))
            d.line([(x0, yl), (x1, yl)], fill=mix(c, (255, 255, 255, 255), .5), width=int(4 * z))
            if e['llego']: g.rectangle([x0, y0, x1, y1], fill=c[:3] + (70,))
        d.rectangle([x0, y0, x1, y1], outline=c[:3] + (200,), width=max(2, int(3 * z)))
        d.rectangle([x0, y0, x1, y0 + 6 * z], fill=c); d.rectangle([x0, y1 - 7 * z, x1, y1], fill=c); g.rectangle([x0, y1 - 9 * z, x1, y1], fill=c)
        # meta y línea punteada
        text(d, ((x0 + x1) / 2, yg - 18 * z), f'{goal:,}', font(26 * z, 'Bold'), (235, 235, 245, 255))
        for xx in np.arange(x0 + 6, x1 - 6, 14 * z): d.line([(xx, yg), (xx + 7 * z, yg)], fill=(220, 220, 235, 200), width=max(1, int(2 * z)))
        if e['llego'] and t < T_RESET:
            text(d, ((x0 + x1) / 2, yg + 32 * z), ORD[e['puesto']], font(34 * z, 'Black'), mix(c, (255, 240, 200, 255), .55))
            text(d, ((x0 + x1) / 2, yg + 72 * z), f'n = {e["nr"]:,}', font(32 * z, 'Black'), mix(c, (255, 240, 200, 255), .55))
        # etiquetas de arriba
        lx, ly = P(x, 681)
        text(d, (lx, ly), nom, font(54 * z, 'Black'), c); g.text((lx, ly), nom, font=font(54 * z, 'Black'), fill=c, anchor='mm')
        text(d, (lx, ly + 46 * z), sub(i, e['n'], goal > 1000 and e['llego']), font(25 * z, 'Bold'), (235, 235, 245, 255))
        # valor abajo
        v = f'{e["v"]:,}'; big = len(v) <= 5
        vc = (255, 214, 74, 255) if (e['llego'] and big) else (250, 250, 255, 255)
        bx, by = P(x, 1462)
        text(d, (bx, by), v, font((56 if big else 27) * z, 'Black'), vc)
        # bola: rebota contra el piso del tubo (cada rebote = +1 a n)
        r = 38 * z; ybot = y1 - 10 * z - r; alto = min(430, 12000 * min(per, .53) ** 2 / 8) * z
        if t >= T_RESET + .9 or n == 0 and t < .23: yb = ybot - alto * .98 if t < .23 else P(0, 954)[1]
        else: yb = ybot - alto * (1 - (2 * ph - 1) ** 2)
        if t >= T_RESET: yb = P(0, 954)[1]
        rap = per < .12 and t < T_RESET
        if rap: alto = 430 * z
        bola(d, g, (x0 + x1) / 2, ybot if rap else yb, r, col, estela=(alto if rap else (min(80, 30 / per) * z if per < .3 else 0)))
        # salpicadura al llegar a la meta
        ta = max([x for x in LLEGA[i] if x <= t], default=None)
        if ta is not None and t - ta < .7:
            rng = np.random.default_rng(i * 7 + int(ta * 10)); k = (t - ta) / .7
            for j in range(34):
                a = rng.uniform(-math.pi * .95, -math.pi * .05); sp = rng.uniform(150, 420) * z
                px = (x0 + x1) / 2 + math.cos(a) * sp * k; py = y0 + math.sin(a) * sp * k + 500 * k * k * z
                rr = rng.uniform(7, 19) * z * (1 - k * .6)
                d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=c[:3] + (int(255 * (1 - k)),)); g.ellipse([px - rr * 2, py - rr * 2, px + rr * 2, py + rr * 2], fill=c[:3] + (120,))
    img = glow(img, gl, 22, 1.3); d = ImageDraw.Draw(img)
    # títulos
    if t < 6.0 or t > T_RESET + .5:
        a = 1 if t < 6.0 else sm(T_RESET + .5, T_RESET + .9, t)
        text(d, (540, 336), f'FIRST TO {M1:,}', font(84, 'Black'), (255, 255, 255, int(255 * a)))
    elif t < 8.6:
        text(d, (540, 336), 'Then the goal is 1,000,000.', font(62, 'Black'), (255, 255, 255, 255))
    elif 11.0 < t < 13.2:
        text(d, (540, 336), '1,000 bounces.', font(66, 'Black'), (255, 255, 255, 255))
    hy = 552 - 258 * u; hs = 130 + 40 * u
    gl2 = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(gl2).text((540, hy), f'n = {n:,}', font=font(hs, 'Black'), fill=(140, 160, 255, 255), anchor='mm')
    img = glow(img, gl2, 30, .9); d = ImageDraw.Draw(img)
    text(d, (540, hy), f'n = {n:,}', font(hs, 'Black'), (255, 255, 255, 255))
    return img

ESCALA = [55, 57, 60, 62, 64, 67, 69, 72, 74, 76]          # pentatónica que sube con cada rebote (n=1..10)
def audio():
    b = buf(DUR); prev = 0; ult = -1; prevst = None
    for k in range(int(DUR * 200)):
        t = k / 200; n = int(nval(t))
        if n > prev and t - ult > .12:                       # rebote (máx ~13 sonidos por segundo)
            m = ESCALA[n - 1] if n <= 10 else (76 if n < 40 else 79 if n < 400 else 81)
            add(b, t, ping(NOTE(m), .45, .1 if n < 40 else .05), .5 if n < 40 else .3); add(b, t, knock(140, .03), .25); ult = t
        prev = max(prev, n) if t < T_RESET else 0
    for i in range(5):
        for ta in LLEGA[i]:
            for j, mm in enumerate((72, 76, 79)): add(b, ta + j * .04, bell(NOTE(mm + [0, 2, 4, 7, 9][i]), 1.2, .4), .3)
    add(b, 6.2, bell(NOTE(60), 1.5, .5), .35); add(b, 6.25, bell(NOTE(67), 1.5, .5), .3)
    tf = NKP[-1][0]; add(b, tf, thump(70, 1.2, .4, .7), 1.0)
    for j, mm in enumerate((60, 64, 67, 72, 76, 79)): add(b, tf + .05 + j * .06, bell(NOTE(mm), 2, .7), .3)
    for j, mm in enumerate((79, 76, 72, 67)): add(b, T_RESET + j * .12, ping(NOTE(mm), .6, .15), .35)
    return finish(b)

def eventos():
    ev = [dict(t=0.0, tipo='hud', l1=f'FIRST TO {M1:,}', l2='Then 1,000,000.', contador='n = {n}', meta=f'{M1:,}'),
          dict(t=NKP[1][0], tipo='evento', que='primer rebote')]
    for i in range(5): ev += [dict(t=round(x, 3), tipo='evento', que=f'llega {FORM[i][0]}') for x in LLEGA[i]]
    ev.append(dict(t=NKP[-1][0], tipo='final', texto='n = 1,000'))
    return sorted(ev, key=lambda e: e['t'])

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'out/f4.mp4'
    render(frame, DUR, out, audio())
