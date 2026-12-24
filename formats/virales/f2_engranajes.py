"""Formato: 15 engranajes en cadena (÷5 por engranaje). ¿Cuántos años tarda el último en dar una vuelta?
Recreación propia por código. Genes (anti-repetición): relación (3/4/5/6), cantidad de engranajes, recorrido (serpiente/espiral),
paleta (arcoíris/neón/fuego/hielo), engranaje final (arcoíris/dorado), estilo de dientes."""
import sys, os, json, math, numpy as np
from PIL import Image, ImageDraw
from lib import *

GEN = dict(seed=1, rel=5, n=15, paleta='arcoiris', final='arcoiris')
GEN.update(json.loads(os.environ.get('VIRAL_GEN') or '{}'))
REL, NG = int(GEN['rel']), int(GEN['n'])
TOT = REL ** (NG - 1)                                   # vueltas del rojo para 1 vuelta del final
# medido en el original (relación 5): log10(vueltas) = K·t + C0 hasta el seg 20,5 y después el tramo final hacia TOT.
# Para otra relación se conserva la forma: mismas fracciones de TOT en los mismos segundos.
C0 = -0.68
KP = [(20.5, .12341), (21.45, .31653), (22.45, .57886), (23.45, .82231), (24.0, .92297), (24.45, .97735), (25.2, 1.0)]
KP = [(a, round(f * TOT)) for a, f in KP]
K = (math.log10(KP[0][1]) - C0) / KP[0][0]
T_ZIN, T_ZOUT, DUR = 20.1, 25.55, 28.0
_kx = np.array([a for a, _ in KP]); _ky = np.array([y for _, y in KP]); _h = np.diff(_kx); _dl = np.diff(_ky) / _h
_m = np.r_[_dl[0], [0 if a * b <= 0 else 2 / (1 / a + 1 / b) for a, b in zip(_dl, _dl[1:])], 0.0]
_m[0] = _ky[0] * K * math.log(10)                        # empalma con la exponencial (misma velocidad)
def vueltas(t):
    if t < KP[0][0]: return 10 ** (K * t + C0)
    if t >= KP[-1][0]: return TOT
    i = int(np.searchsorted(_kx, t, 'right') - 1); h = _h[i]; u = (t - _kx[i]) / h
    h00, h10, h01, h11 = 2*u**3 - 3*u**2 + 1, u**3 - 2*u**2 + u, -2*u**3 + 3*u**2, u**3 - u**2
    return min(TOT, h00 * _ky[i] + h10 * h * _m[i] + h01 * _ky[i + 1] + h11 * h * _m[i + 1])
COLS, ROWS = [141, 357, 573, 790], [526, 745, 959, 1175, 1391]
CAM = [(0, 0), (1, 0), (2, 0), (3, 0), (3, 1), (3, 2), (2, 2), (1, 2), (0, 2), (0, 3), (0, 4), (1, 4), (2, 4), (3, 4)]
POS = [(COLS[c], ROWS[r]) for c, r in CAM]
HUES = {'arcoiris': [.985, .035, .085, .15, .205, .27, .37, .45, .51, .585, .645, .72, .8, .9],
        'neon': [.92, .52, .17, .80, .45, .30, .95, .55, .14, .83, .48, .27, .90, .58],
        'fuego': list(np.linspace(-.02, .16, 14) % 1),
        'hielo': list(np.linspace(.47, .80, 14))}[GEN['paleta']]
DORADO = GEN['final'] == 'dorado'
def cfin(u, s=.85, v=1, a=255):
    return hsv(.1 + .05 * math.sin(u * 2 * math.pi * 3), .55 + .35 * abs(math.sin(u * math.pi * 4)), v, a) if DORADO else hsv(u, s, v, a)
RB = (905, 1180); RR = 128; GR = 100

def corto(n):
    n = int(n)
    for d, s in ((1e9, 'B'), (1e6, 'M'), (1e3, 'K')):
        if n >= d: return f'{int(n // d)}{s}'
    return str(n)
def tiempo(s):
    for lim, k, u in ((60, 1, 'SECONDS'), (3600, 60, 'MINUTES'), (86400, 3600, 'HOURS'), (31536000, 86400, 'DAYS')):
        if s < lim: v = s / k; return (f'{v:.1f}' if v < 100 else f'{v:.0f}') + ' ' + u
    return f'{s / 31536000:.1f} YEARS'

def dientes(cx, cy, r, n, ang, prof=.2, ancho=.5):
    pts = []
    for i in range(n):
        a0 = ang + i * 2 * math.pi / n; w = math.pi / n * ancho
        for a, rr in ((a0 - w * 1.25, r * (1 - prof)), (a0 - w * .8, r), (a0 + w * .8, r), (a0 + w * 1.25, r * (1 - prof))):
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    return pts

def engranaje(d, g, cx, cy, r, col, ang, vel, num, z):
    """d: capa nítida, g: capa del brillo. vel: vueltas/s (si gira rápido, los dientes se borran en un anillo)."""
    borr = sm(2.5, 8, abs(vel)); dark = (14, 14, 20, 255); claro = mix(col, (255, 255, 255, 255), .35)
    if borr < .98:
        a = int(255 * (1 - borr)); pts = dientes(cx, cy, r, 16, ang, .2, .62)
        d.polygon(pts, fill=col[:3] + (a,)); g.polygon(pts, fill=col[:3] + (int(a * .3),))
        d.ellipse([cx - r * .82, cy - r * .82, cx + r * .82, cy + r * .82], fill=mix(col, dark, .12)[:3] + (a,))
        d.ellipse([cx - r * .66, cy - r * .66, cx + r * .66, cy + r * .66], fill=mix(col, dark, .62)[:3] + (a,))
        for k in range(6):                                  # rayos
            aa = ang + k * math.pi / 3
            d.line([(cx + math.cos(aa) * r * .4, cy + math.sin(aa) * r * .4), (cx + math.cos(aa) * r * .66, cy + math.sin(aa) * r * .66)], fill=mix(col, dark, .2)[:3] + (a,), width=max(2, int(r * .1)))
        d.arc([cx - r * .8, cy - r * .8, cx + r * .8, cy + r * .8], 190, 280, fill=claro[:3] + (a,), width=max(2, int(r * .06)))
    if borr > .02:
        a = int(255 * borr)
        d.ellipse([cx - r * .95, cy - r * .95, cx + r * .95, cy + r * .95], fill=mix(col, dark, .25)[:3] + (a,))
        for dd in (d, g): dd.ellipse([cx - r * .9, cy - r * .9, cx + r * .9, cy + r * .9], outline=col[:3] + (a,), width=max(2, int(r * .2)))
    d.ellipse([cx - r * .42, cy - r * .42, cx + r * .42, cy + r * .42], fill=dark, outline=(255, 255, 255, 170), width=max(2, int(r * .045)))
    hx, hy = cx + math.cos(ang) * r * .95, cy + math.sin(ang) * r * .95
    d.line([(cx + math.cos(ang) * r * .5, cy + math.sin(ang) * r * .5), (hx, hy)], fill=(255, 255, 255, 235), width=max(2, int(r * .07)))
    g.ellipse([hx - r * .12, hy - r * .12, hx + r * .12, hy + r * .12], fill=(255, 255, 255, 220))
    s = corto(num); fs = r * (.4 if len(s) <= 2 else .32 if len(s) == 3 else .26)
    text(d, (cx, cy + 2), s, font(fs), (255, 255, 255, 255))

def arcoiris(d, g, cx, cy, r, ang, pct, num, z, t):
    n = 24
    for i in range(n):      # cada diente con su color (círculo cromático)
        a0 = ang + i * 2 * math.pi / n; pts = dientes(cx, cy, r, 1, a0, .18, .55 * n)[:4]
        pts = []
        w = math.pi / n * .55
        for a, rr in ((a0 - w * 1.3, r * .8), (a0 - w * .8, r), (a0 + w * .8, r), (a0 + w * 1.3, r * .8)):
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        c = cfin((a0 - ang) / (2 * math.pi), .85, 1)
        d.polygon(pts, fill=c); g.polygon(pts, fill=c)
    seg = 72
    for i in range(seg):    # anillo cromático
        a1 = ang + i / seg * 2 * math.pi; a2 = a1 + 2 * math.pi / seg + .01; c = cfin(i / seg, .8, 1)
        bb = [cx - r * .84, cy - r * .84, cx + r * .84, cy + r * .84]
        d.pieslice(bb, math.degrees(a1), math.degrees(a2), fill=c)
    for i in range(10):     # huecos entre rayos
        a = ang + i * math.pi / 5 + math.pi / 10; w = .2
        pts = [(cx + math.cos(a + s_ * w) * r * rr, cy + math.sin(a + s_ * w) * r * rr) for s_, rr in ((-1, .5), (-1, .72), (1, .72), (1, .5))]
        pts = [pts[0], (cx + math.cos(a - w * .8) * r * .74, cy + math.sin(a - w * .8) * r * .74), (cx + math.cos(a + w * .8) * r * .74, cy + math.sin(a + w * .8) * r * .74), pts[3]]
        d.polygon(pts, fill=(18, 14, 26, 235))
    d.ellipse([cx - r * .36, cy - r * .36, cx + r * .36, cy + r * .36], fill=(10, 10, 14, 255), outline=(255, 255, 255, 90), width=max(2, int(r * .025)))
    if pct is not None:     # progreso: arco exterior + aguja
        bb = [cx - r * 1.12, cy - r * 1.12, cx + r * 1.12, cy + r * 1.12]
        for i in range(60):
            a = -90 + i * 6
            d.line([(cx + math.cos(math.radians(a)) * r * 1.06, cy + math.sin(math.radians(a)) * r * 1.06),
                    (cx + math.cos(math.radians(a)) * r * 1.1, cy + math.sin(math.radians(a)) * r * 1.1)], fill=(255, 255, 255, 70), width=2)
        if pct > 0:
            for k in range(int(pct * 120)):
                a1 = -90 + k * 3; c = cfin(k / 120, .8, 1)
                for dd in (d, g): dd.arc(bb, a1, a1 + 3.3, fill=c, width=max(3, int(r * .05)))
        a = math.radians(-90 + pct * 360)
        for dd in (d, g): dd.line([(cx + math.cos(a) * r * .4, cy + math.sin(a) * r * .4), (cx + math.cos(a) * r * 1.12, cy + math.sin(a) * r * 1.12)], fill=(255, 255, 255, 255), width=max(3, int(r * .035)))
        hx, hy = cx + math.cos(a) * r * 1.12, cy + math.sin(a) * r * 1.12
        g.ellipse([hx - r * .06, hy - r * .06, hx + r * .06, hy + r * .06], fill=(255, 255, 255, 255))
        txt = f'{int(pct * 100)}%'; text(d, (cx, cy + 2), txt, font(r * .24), (255, 255, 255, 255))
    else:
        text(d, (cx, cy + 2), corto(num), font(r * .3), (255, 255, 255, 255))

BG = Image.new('RGBA', (W, H), (0, 0, 0, 255))
_a = np.zeros((H, W, 3), np.float32); yy, xx = np.mgrid[0:H, 0:W]
_r = np.sqrt(((xx - 540) / 900) ** 2 + ((yy - 900) / 1300) ** 2)
_a[:] = (np.clip(1 - _r, 0, 1) ** 1.5)[..., None] * np.array([22, 20, 30])
BG = Image.fromarray(_a.astype(np.uint8)).convert('RGBA')

def cam(t):
    u = sm(T_ZIN, T_ZIN + 1.3, t) - sm(T_ZOUT, T_ZOUT + 1.4, t)
    z = 1 + 2.2 * u                                    # el arcoíris viaja de su lugar al centro mientras crece
    return z, RB[0] + (540 - RB[0]) * u, RB[1] + (952 - RB[1]) * u

def frame(t):
    R = vueltas(t); Rv = (vueltas(t + .02) - vueltas(t - .02)) / .04
    fin = R >= TOT - 1
    z, ccx, ccy = cam(t)
    P = lambda x, y: ((x - RB[0]) * z + ccx, (y - RB[1]) * z + ccy)
    img = BG.copy(); gl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    otros = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(otros); g = ImageDraw.Draw(gl)
    fade = 1 - (sm(T_ZIN + .6, T_ZIN + 1.3, t) - sm(T_ZOUT, T_ZOUT + .6, t))
    # uniones entre engranajes
    pts = POS + [RB]
    for i in range(len(pts) - 1):
        a, b = P(*pts[i]), P(*pts[i + 1]); c = hsv(HUES[min(i, 13)], .9, .9, 160)
        g.line([a, b], fill=c, width=int(10 * z)); d.line([a, b], fill=c[:3] + (90,), width=int(6 * z))
    for i, (x, y) in enumerate(POS):
        n = R / REL ** i; v = Rv / REL ** i; ang = -math.pi / 2 + 2 * math.pi * n * (1 if i % 2 == 0 else -1)
        X, Y = P(x, y)
        if -GR * z < X < W + GR * z and -GR * z < Y < H + GR * z:
            engranaje(d, g, X, Y, GR * z, hsv(HUES[i], .88, 1), ang, v, n, z)
    zu = (z - 1) / 2.2
    if fade < .999 or zu > .01:                      # durante el zoom nada pasa por debajo del contador
        m = (np.clip((np.arange(H) - 340) / 110, 0, 1) * zu + (1 - zu))[:, None] * fade
        for L_ in (otros, gl):
            A_ = np.asarray(L_.getchannel('A')).astype(np.float32) * m
            L_.putalpha(Image.fromarray(A_.astype(np.uint8)))
    if fade > .001: img.alpha_composite(otros)
    d = ImageDraw.Draw(img); g = ImageDraw.Draw(gl)
    nrb = R / TOT; X, Y = P(*RB)
    arcoiris(d, g, X, Y, RR * z, -math.pi / 2 + 2 * math.pi * nrb * .999 + .02 * math.sin(t * 3), nrb if z > 1.8 else None, int(nrb + 1e-9), z, t)
    if fin and t < KP[-1][0] + .9:                         # destello del arcoíris al completar
        f = 1 - (t - KP[-1][0]) / .9
        for k in range(12):
            g.ellipse([X - RR * z * 1.3, Y - RR * z * 1.3, X + RR * z * 1.3, Y + RR * z * 1.3], outline=cfin(k / 12, .7, 1, int(160 * f)), width=int(RR * z * .25))
    img = glow(img, gl, 22, 1.25); d = ImageDraw.Draw(img)
    # textos del mundo (se mueven con la cámara)
    a = int(255 * (1 - sm(T_ZIN, T_ZIN + .6, t) + sm(T_ZOUT + .8, T_ZOUT + 1.4, t)))
    if a > 5:
        text(d, P(376, 745), '÷ 5  PER GEAR'.replace('5', str(REL)), font(44 * z, 'Bold'), (225, 225, 235, a))
        text(d, P(470, 1175), 'ONE TURN!  →' if fin else 'ONE TURN?  →', font(46 * z, 'Black'), (255, 214, 74, a))
    # HUD fijo
    yellow = (255, 214, 74, 255)
    text(d, (540, 146), 'RED TURNS' if fin else 'RED GEAR  •  1 TURN / SEC', font(58, 'Black'), (255, 84, 84, 255))
    cnt = f'{int(R):,}'; fc = 150
    while d.textlength(cnt, font=font(fc, 'Black')) + 12 * len(cnt) > 900: fc -= 4
    xx = 540 - (d.textlength(cnt, font=font(fc, 'Black')) + 12 * (len(cnt) - 1)) / 2
    for ch in cnt:                                    # letras separadas, como el original
        text(d, (xx, 284), ch, font(fc, 'Black'), yellow if fin else (255, 255, 255, 255), 'lm'); xx += d.textlength(ch, font=font(fc, 'Black')) + 12
    za = sm(T_ZIN + .8, T_ZIN + 1.4, t) - sm(T_ZOUT, T_ZOUT + .3, t)
    if za > .02: text(d, (540, 432), 'ONE FULL TURN' if fin else ('GOLDEN GEAR' if DORADO else 'RAINBOW GEAR'), font(46, 'Black'), (240, 240, 245, int(255 * za)))
    if t < 3.4:
        text(d, (540, 1612), 'How many years?', font(92, 'Black'), yellow)
    else:
        lab = ('ONE GOLDEN TURN' if DORADO else 'ONE RAINBOW TURN') if t > T_ZOUT + 1.2 else '»  TIME LAPSE'
        text(d, (540, 1530), lab, font(30, 'Black'), (220, 220, 230, 255))
        text(d, (540, 1612), tiempo(R), font(76, 'Black'), yellow)
    if fin and t < KP[-1][0] + .5:                         # destello al completar
        pass
    return img

NOTAS = [84, 81, 79, 76, 74, 72, 69, 67, 64, 62, 60, 57, 55, 52]   # pentatónica descendente, una por engranaje
PAT = [(0, 1), (.18, .6), (.44, .35), (.65, .55), (.74, .3), (.97, .4), (1.03, .35), (1.2, .45), (1.29, .3)]
def audio():
    b = buf(DUR)
    add(b, .05, bell(NOTE(84), 1.2, .4), .4)                  # arranque (como el original: notas desde el primer cuadro)
    for t0, m in ((.34, 69), (.58, 67), (.84, 72)): add(b, t0, ping(NOTE(m), .4, .08, (1, .3)), .35)
    for k in range(NG - 1):
        tk = (math.log10(REL ** k) - C0) / K                 # el engranaje k da su primera vuelta
        if tk > KP[0][0] - .2: break
        f = NOTE(NOTAS[k])
        add(b, tk, bell(f, 1.4, .45), .55)
        for off, gn in PAT[1:]:
            if tk + off < KP[0][0]: add(b, tk + off, ping(f, .3, .05, (1, .3)), gn * .45)
            add(b, tk + off, knock(1800, .012), gn * .12)        # trinquete
    # el arcoíris: tic-tac C5/G4 que se acelera, pulso grave, silencio y golpe final
    t = KP[0][0]; k = 0
    while t < KP[-1][0] - .35:
        add(b, t, ping(NOTE(72 if k % 2 == 0 else 67), .35, .06), .35);
        if k % 4 == 0: add(b, t, thump(82, .4, .1, .3), .5)
        k += 1; t += max(.11, .3 - (t - KP[0][0]) * .045)
    tf = KP[-1][0]
    add(b, tf, thump(70, 1.4, .45, .8), 1.2)
    for j, m in enumerate((60, 64, 67, 72, 76)): add(b, tf + .05 + j * .07, bell(NOTE(m), 2.4, .9), .32)
    for j, m in enumerate((72, 76, 79, 84)): add(b, tf + 1.9 + j * .12, bell(NOTE(m), 1.5, .5), .3)
    return finish(b)

def eventos():
    ev = [dict(t=0.0, tipo='hud', l1=f'{NG} gears.', l2='How many years?', contador='{n}', meta=f'{TOT:,}'),
          dict(t=round(-C0 / K, 3), tipo='evento', que='vuelta del rojo')]
    for k in range(1, NG - 1):
        tk = (math.log10(REL ** k) - C0) / K
        if tk < KP[0][0]: ev.append(dict(t=round(tk, 3), tipo='evento', que=f'engranaje {k + 1}'))
    ev += [dict(t=T_ZIN, tipo='evento', que='zoom'), dict(t=KP[-1][0], tipo='final', texto='ONE FULL TURN!')]
    return sorted(ev, key=lambda e: e['t'])

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'out/f2.mp4'
    render(frame, DUR, out, audio())
