"""Formato: 5 líquidos, uno se rompe, y esperamos 8 años (pitch drop). Recreación propia, todo dibujado en código.
Genes (anti-repetición): paleta de líquidos, set de líquidos (viscosidades reales), fondo, velocidad del reloj."""
import sys, os, json, math, numpy as np
from PIL import Image, ImageDraw
from lib import *

GEN = dict(seed=1, set='clasico', paleta='clasica', fondo='papel', orden='normal', martillo='acero')
GEN.update(json.loads(os.environ.get('VIRAL_GEN') or '{}'))
SETS = {  # nombre, multiplicador, color chip, color líquido, segundos hasta vaciarse
 'clasico': [('Water', '×1', '#3E82EA', '#A9D3F3', .30), ('Oil', '×80', '#3FBF5C', '#F0CD4B', .41),
             ('Honey', '×10,000', '#F3C24F', '#D3801E', 8.98), ('Putty', '×100 million', '#F79B42', '#F4AFC9', 123552),
             ('Pitch', '×230 billion', '#E9484E', '#121212', 2.578e8)],
}
ROMPE = 4                         # el que se rompe al martillazo
T_HIT = [0.3, 0.65, 1.0, 1.3, 2.5]
V0 = 5.85                         # arranca el reloj. Puntos medidos en el original (segundo de video -> tiempo simulado)
KP = [(6.0, .12), (6.3, .75), (7.3, 4.27), (9.5, 690), (12.0, 222900), (13.9, 1.67e7), (14.8, 1.39e8), (15.07, 2.578e8)]
def sim(v):
    if v < V0: return 0.0
    if v < KP[0][0]: return KP[0][1] * (v - V0) / (KP[0][0] - V0)
    for (a, x), (b, y) in zip(KP, KP[1:]):
        if v <= b: return 10 ** (math.log10(x) + (math.log10(y) - math.log10(x)) * (v - a) / (b - a))
    return KP[-1][1] * 10 ** (v - KP[-1][0])
def v_de(s):                      # inversa
    if s <= KP[0][1]: return V0 + s / KP[0][1] * (KP[0][0] - V0)
    for (a, x), (b, y) in zip(KP, KP[1:]):
        if s <= y: return a + (b - a) * (math.log10(s) - math.log10(x)) / (math.log10(y) - math.log10(x))
    return KP[-1][0]
def _tono(c, k):
    if GEN['paleta'] == 'pastel': return '#%02x%02x%02x' % mix(hexc(c), (255, 255, 255, 255), .38 if k else .25)[:3]
    if GEN['paleta'] == 'neon':
        import colorsys
        r, g, b = [v / 255 for v in hexc(c)[:3]]; h, s_, v = colorsys.rgb_to_hsv(r, g, b)
        return '#%02x%02x%02x' % hsv(h, min(1, s_ * 1.35 + .1), min(1, v * 1.08))[:3]
    return c
L = [(n, m, _tono(cc, 1), _tono(cl, 0) if i < 4 else cl, tf) for i, (n, m, cc, cl, tf) in enumerate(SETS[GEN['set']])]
T_FIN = [v_de(x[4]) for x in L]   # cuándo termina cada uno
T_CAE = T_FIN[-1]                 # la gota de brea cae
T_ZIN, T_ZOUT, T_RESET, T_LLENO, DUR = 12.9, 15.6, 17.2, 18.0, 18.8
XS0 = [121, 327, 533, 739, 945]; ESPEJO = GEN['orden'] == 'espejo'
XS = XS0[::-1] if ESPEJO else XS0; YR, YA, YS = 849, 1058, 1199   # borde, punta del embudo, fin del caño
RW = 82

def fmt(s):
    if s < 60: return f'{s:.2f}', 's'
    for u, k in (('min', 60), ('h', 3600), ('days', 86400), ('months', 2629800), ('years', 31557600)):
        pass
    for u, k, lim in (('min', 60, 3600), ('h', 3600, 86400), ('days', 86400, 86400 * 61), ('months', 2629800, 31557600)):
        if s < lim: v = s / k; return (f'{v:.2f}' if v < 10 else f'{v:.1f}' if v < 100 else f'{v:.0f}'), u
    v = s / 31557600; return (f'{v:.2f}' if v < 10 else f'{v:.1f}'), 'years'
def fin_txt(s):
    if s < 60: return f'{s:.2f} s'
    if s < 86400 * 2: return f'{s / 86400:.2f} days' if s > 86400 else f'{s / 3600:.1f} h'
    if s < 86400 * 61: return f'{s / 86400:.2f} days'
    y = int(s // 31557600); m = int(round((s - y * 31557600) / 2629800)); return f'{y} years {m} months'

FONDOS = {'papel': ('#F3EEE8', '#E8E2DA', '#D9D4CE'), 'menta': ('#E8F5EF', '#D8EBE2', '#CFE0D8'),
          'lavanda': ('#F0ECF8', '#E3DCF1', '#D8D2E6'), 'cielo': ('#E9F1FA', '#D9E5F3', '#CED9E6')}
BG1, BG2, BG3 = FONDOS[GEN['fondo']]
FONDO = Image.new('RGBA', (W, H), hexc(BG1))
_d = ImageDraw.Draw(FONDO)
for x in range(0, W, 43): _d.line([(x, 0), (x, 1436)], fill=hexc(BG2), width=2)
for y in range(0, 1436, 43): _d.line([(0, y), (W, y)], fill=hexc(BG2), width=2)
for y in range(0, 140):  _d.line([(0, y), (W, y)], fill=mix(hexc(BG3), hexc(BG1), y / 140))
for y in range(1436, H): _d.line([(0, y), (W, y)], fill=mix(hexc('#BDAA8C'), hexc('#7F6E56'), (y - 1436) / (H - 1436)))

def embudo(d, x, nivel, col, roto, t):
    """Embudo de vidrio: cono + caño. nivel 0..1 (líquido en el cono)."""
    top = [(x - RW, YR), (x + RW, YR), (x + 7, YA), (x - 7, YA)]
    if nivel > 0.01:
        yl = YA - (YA - YR - 6) * nivel ** (1 / 2)            # cono: volumen ∝ altura²
        w = 7 + (RW - 7) * (YA - yl) / (YA - YR)
        d.polygon([(x - w, yl), (x + w, yl), (x + 7, YA), (x - 7, YA)], fill=col)
        d.ellipse([x - w, yl - 8, x + w, yl + 8], fill=mix(col, (255, 255, 255, 255), .25))
    d.polygon(top, outline=hexc('#B9C0C6'), width=4)
    d.ellipse([x - RW, YR - 12, x + RW, YR + 12], outline=hexc('#C9CED3'), width=4)
    d.line([(x - RW + 14, YR + 14), (x - 12, YA - 10)], fill=(255, 255, 255, 150), width=6)   # reflejo
    d.rectangle([x - 7, YA, x + 7, YS], outline=hexc('#B9C0C6'), width=3)
    if roto:
        for a, b in (((-40, 30), (-10, 90)), ((-10, 90), (-30, 150)), ((25, 25), (5, 100)), ((5, 100), (20, 170))):
            d.line([(x + a[0], YR + a[1]), (x + b[0], YR + b[1])], fill=(235, 235, 235, 255), width=3)

def martillo(img, x, y, ang, alpha=255):
    o = 80; lay = Image.new('RGBA', (420, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([118 + o, 40 + o, 132 + o, 200 + o], 6, fill=hexc('#C79A63'))
    d.rounded_rectangle([116 + o, 186 + o, 134 + o, 214 + o], 6, fill=hexc('#4A3426'))
    c1, c2 = {'acero': ('#7F8B96', '#A7B2BC'), 'dorado': ('#C2922C', '#E9C766'), 'cobre': ('#A4552F', '#D58459')}[GEN['martillo']]
    d.rounded_rectangle([88 + o, 20 + o, 162 + o, 70 + o], 10, fill=hexc(c1)); d.rounded_rectangle([92 + o, 24 + o, 158 + o, 44 + o], 8, fill=hexc(c2))
    lay = lay.rotate(ang, resample=Image.BICUBIC, center=(125 + o, 45 + o))
    if alpha < 255: lay.putalpha(lay.getchannel('A').point(lambda v: v * alpha // 255))
    img.alpha_composite(lay, (int(x - 205), int(y - 125)))

def frame(t):
    img = FONDO.copy(); d = ImageDraw.Draw(img)
    s = sim(t) if t < T_RESET - .4 else sim(T_CAE)
    reset = t >= T_LLENO
    # soporte de madera
    d.rectangle([13, 1069, 1063, 1086], fill=hexc('#C9A37B'), outline=hexc('#A9825A'), width=3)
    for x0 in (13, 1045): d.rectangle([x0, 1069, x0 + 18, 1436], fill=hexc('#C9A37B'), outline=hexc('#A9825A'), width=3)
    for i, (nom, mul, cchip, cliq, tf) in enumerate(L):
        x = XS[i]; col = hexc(cliq); u = min(1, s / tf) if s > 0 else 0
        if reset: u = 0
        lento = tf > 5
        nivel = 1 - (u ** 3 if lento else u)
        if i == len(L) - 1: nivel = 1                        # la brea casi no baja
        embudo(d, x, nivel, col, i == ROMPE and t > T_HIT[ROMPE] and not reset, t)
        # caño lleno mientras haya líquido; tapón hasta que arranca el reloj
        if nivel > 0.01: d.rectangle([x - 4, YA, x + 4, YS - 2], fill=col)
        if t < V0 - .1 or reset: d.rounded_rectangle([x - 11, YS - 8, x + 11, YS + 20], 6, fill=hexc('#8B3A2A'))
        # chorro (rápidos) o gotas (lentos)
        y_plato = 1408
        if 0 < u < 1 and not lento: d.rectangle([x - 3, YS, x + 3, y_plato], fill=col)
        if lento and 0 < u < 1 and i < len(L) - 1:
            per = .9 if i == 2 else .7
            ph = ((t - V0) / per) % 1
            yy = YS + 14 + (ph ** 2) * (y_plato - YS) if ph > .4 else YS + 6 + ph * 20
            r = 9 if ph > .4 else 4 + ph * 12
            d.ellipse([x - r, yy - r, x + r, yy + r], fill=col)
        if i == len(L) - 1 and V0 < t:                        # gota de brea creciendo y cayendo
            if t < T_CAE:
                g = sm(V0, T_CAE, t); r = 4 + 12 * g; yy = YS + 4 + 16 * g
                d.ellipse([x - r, yy - r * .8, x + r, yy + r * 1.1], fill=col)
            elif t < T_CAE + .25:
                yy = YS + 20 + ((t - T_CAE) / .25) ** 2 * (y_plato - YS - 20); d.ellipse([x - 14, yy - 16, x + 14, yy + 14], fill=col)
        # plato y charco
        d.ellipse([x - 75, 1400, x + 75, 1430], fill=(255, 255, 255, 255), outline=hexc('#C8CDD2'), width=4)
        charco = u if i < len(L) - 1 else (1 if t >= T_CAE + .25 else 0)
        if reset: charco = 0
        if charco > 0:
            w = 30 + 34 * min(1, charco * (1 if i < len(L) - 1 else .45)); d.ellipse([x - w, 1406, x + w, 1424], fill=col)
        # etiqueta de tiempo al terminar
        if (u >= 1 and i < len(L) - 1) and not reset:
            al = 255 if t < T_RESET else 110
            tx = fin_txt(tf); f = font(30, 'Bold'); wtx = d.textlength(tx, font=f) + 26
            rrect(d, [x - wtx / 2, 902, x + wtx / 2, 946], 12, fill=(255, 255, 255, al), outline=hexc(cchip, al), width=4)
            text(d, (x, 924), tx, f, hexc('#1E1E1E', al))
        if i == len(L) - 1 and T_CAE + .25 <= t and not reset:     # cartel en el plato de la brea
            f = font(30, 'Black'); y0 = 1300
            rrect(d, [x - 78, y0 - 42, x + 78, y0 + 42], 14, fill=(255, 255, 255, 255), outline=hexc('#E5353B'), width=4)
            yy, mm = fin_txt(tf).split(' ', 1)[0], fin_txt(tf).split(' ', 2)
            text(d, (x, y0 - 16), f'{mm[0]} years', f, hexc('#1E1E1E')); text(d, (x, y0 + 17), ' '.join(mm[2].split()[:1]) + ' months', f, hexc('#1E1E1E'))
    # salpicadura del agua al primer golpe
    if T_HIT[0] < t < T_HIT[0] + .5:
        rng = np.random.default_rng(3); k = (t - T_HIT[0]) / .5
        for j in range(14):
            a = rng.uniform(-2.6, -1.0); v = rng.uniform(150, 320)
            px = XS[0] + math.cos(a) * v * k * 1.2; py = YR - 10 + math.sin(a) * v * k * 1.4 + 300 * k * k
            r = rng.uniform(5, 10) * (1 - k * .4); d.ellipse([px - r, py - r, px + r, py + r], fill=hexc('#4C9BEA'))
    # chispas al romperse
    if T_HIT[ROMPE] < t < T_HIT[ROMPE] + .35:
        k = (t - T_HIT[ROMPE]) / .35
        for j in range(16):
            a = j / 16 * 2 * math.pi; r1, r2 = 30 + 90 * k, 50 + 130 * k
            d.line([(XS[ROMPE] + 40 + math.cos(a) * r1, YR - 30 + math.sin(a) * r1), (XS[ROMPE] + 40 + math.cos(a) * r2, YR - 30 + math.sin(a) * r2)], fill=(255, 255, 255, int(255 * (1 - k))), width=5)
    # trozos de vidrio negro que saltan al romperse
    if T_HIT[ROMPE] < t < T_HIT[ROMPE] + 1.3:
        rng = np.random.default_rng(7); k = t - T_HIT[ROMPE]
        for j in range(12):
            vx, vy = rng.uniform(60, 330), rng.uniform(-420, -120); r = rng.uniform(6, 13)
            px = XS[ROMPE] + (20 + vx * k) * (-1 if ESPEJO else 1); py = YR + 40 + vy * k + 900 * k * k
            if py < 1430: d.polygon([(px - r, py), (px, py - r * .7), (px + r * .8, py + r * .5)], fill=hexc('#151515'))
    # martillos: arriba a la derecha, golpean el borde y se quedan (el de la brea rebota), se van al empezar a esperar
    for i in range(5):
        th = T_HIT[i]; vuelo = sm(3.55, 4.15, t); reap = sm(T_LLENO + .05, T_LLENO + .4, t)
        if t < th - .18: k = 0
        elif t < th: k = sm(th - .18, th, t)
        elif i == ROMPE: k = 1 - sm(th + .05, th + .3, t)
        else: k = 1
        if t > T_LLENO: k = 0
        ang = (40 + 42 * k) * (-1 if ESPEJO else 1)
        hx = XS[i] + (-45 + 50 * k if ESPEJO else 45 - 50 * k) + vuelo * 260 * (1 - reap) * (-1 if ESPEJO else 1); hy = YR - 105 + 85 * k - vuelo * 700 * (1 - reap)
        a = 255 if (vuelo < .01 or reap > .99) else int(255 * max(reap, 1 - vuelo))
        if a > 4: martillo(img, hx, hy, ang, a)
    # cámara: zoom sobre los 4 de la derecha mientras cae la brea
    z = 1 + .25 * (sm(T_ZIN, T_ZIN + .8, t) - sm(T_ZOUT, T_ZOUT + .6, t))
    d = ImageDraw.Draw(img)
    def chips():
        for i, (nom, mul, cchip, cliq, tf) in enumerate(L):
            cx, cy, w, h = XS[i], 575, 190, 103; z = 1
            rrect(d, [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], 17 * z, fill=hexc(cchip), outline=mix(hexc(cchip), (0, 0, 0, 255), .25), width=4)
            text(d, (cx, cy - 18 * z), nom, font(42 * z), hexc('#1B1B1F'))
            text(d, (cx, cy + 25 * z), mul, font(22 * z, 'Bold'), hexc('#1B1B1F'))
    chips()
    if t < 3.55 or t > T_LLENO + .2:
        a = 1 - .55 * sm(2.6, 3.1, t) if t < 3.55 else sm(T_LLENO + .2, T_LLENO + .4, t)
        text(d, (540, 324), '5 liquids. One shatters.', font(76), mix(hexc(BG1), hexc('#2A2622'), a))
    elif t < 5.9:
        a = 1 - .6 * sm(5.0, 5.4, t) - .4 * sm(5.6, 5.9, t)
        text(d, (540, 324), 'Then we wait 8 years.', font(70), mix(hexc(BG1), hexc('#2A2622'), a))
    if 3.75 < t < T_LLENO:
        fin = t >= T_CAE + .25 and t < T_RESET
        ty = 456
        if t >= T_RESET: n, u = '0.00', 's'; bg = hexc('#4A505C')
        elif fin: n, u = fin_txt(L[-1][4]), ''; bg = hexc('#E5353B')
        else: n, u = fmt(s); bg = hexc('#1E2533')
        fn = font(60 if fin else 76); fu = font(52, 'Bold')
        wn = d.textlength(n, font=fn) + (d.textlength(' ' + u, font=fu) if u else 0) + (80 if (V0 < t and not fin and t < T_RESET) else 0)
        x0 = 540 - wn / 2 - 34; x1 = 540 + wn / 2 + 34
        if fin: rrect(d, [x0 - 8, ty - 56, x1 + 8, ty + 56], 22, fill=hexc('#FF8A8A', 120))
        rrect(d, [x0, ty - 48, x1, ty + 48], 18, fill=bg, outline=mix(bg, (255, 255, 255, 255), .2), width=3)
        xx = x0 + 34
        if V0 < t and not fin and t < T_RESET:
            for k in (0, 26): d.polygon([(xx + k, ty - 20), (xx + k + 26, ty), (xx + k, ty + 20)], fill=hexc('#F5C518'))
            xx += 80
        text(d, (xx, ty + 2), n, fn, (255, 255, 255, 255), 'lm')
        if u: text(d, (xx + d.textlength(n + ' ', font=fn) - 6, ty + 8), u, fu, hexc('#C9CED6'), 'lm')
    zz = 1 + .25 * (sm(T_ZIN, T_ZIN + .8, t) - sm(T_ZOUT, T_ZOUT + .6, t))
    return camera(img, zz, (W - 647) if ESPEJO else 647, 246 + 768) if zz > 1.001 else img

def audio():
    b = buf(DUR); rng = np.random.default_rng(GEN['seed'])
    for i, th in enumerate(T_HIT):
        add(b, th, knock(200 - i * 10, .05), .9)
        add(b, th, ping(NOTE(76 + [0, 2, 4, 7, 9][i]), .5, .12), .35)
    add(b, T_HIT[ROMPE] + .02, glass(rng), .8)
    add(b, 4.0, ping(NOTE(72), .8, .25), .3)                  # "then we wait"
    add(b, V0 - .3, pop(700), .5)                               # sacan los tapones
    for i in range(4): add(b, v_de(L[i][4]), bell(NOTE(79 + [0, 2, 4, 7][i]), 1, .3), .5)
    # gotas (miel y masilla) y tic del reloj
    for i, per in ((2, .9), (3, .7)):
        t = V0 + per * .99
        while t < T_FIN[i]: add(b, t, ping(NOTE(81), .35, .06, (1, .2)), .55); t += per
    t = 3.8                                                  # tic suave del reloj (nunca hay silencio largo)
    while t < T_CAE:
        add(b, t, knock(1500, .015), .1 if t > V0 else .06); t += .5
    for j, m in enumerate((84, 79, 76)): add(b, 3.65 + j * .09, ping(NOTE(m), .4, .08), .2)   # se van los martillos
    add(b, T_LLENO + .25, bell(NOTE(84), 1.2, .5), .25)
    add(b, T_CAE + .25, thump(92, .9, .3, .6), 1.1)            # cae la gota de brea
    add(b, T_CAE + .25, bell(NOTE(57), 2, .9), .4)
    for j, m in enumerate((72, 76, 79, 81)): add(b, T_LLENO - .9 + j * .2, bell(NOTE(m), 1.2, .4), .5)
    return finish(b)

def eventos():
    ev = [dict(t=0.0, tipo='hud', l1='5 liquids.', l2='One shatters.', contador='{tiempo}', meta='8 years 2 months')]
    ev += [dict(t=th, tipo='evento', que='martillazo') for th in T_HIT]
    ev += [dict(t=round(x, 3), tipo='evento', que='se vacía') for x in T_FIN[:-1]]
    ev += [dict(t=round(T_CAE + .25, 3), tipo='final', texto=fin_txt(L[-1][4]))]
    return sorted(ev, key=lambda e: e['t'])

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'out/f1.mp4'
    render(frame, DUR, out, audio())
