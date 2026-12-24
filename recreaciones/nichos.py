"""Nichos para la fusión (gen `tema`): cada uno es una escalera de 8 fichas dibujadas por código, sin logos, caras ni fotos.
sprite(tema, k, r) -> imagen RGBA cuadrada centrada en la ficha (radio de choque r)."""
import math
from functools import lru_cache
from PIL import Image, ImageDraw
from lib import font, text, mix, hexc

BLANCO = (255, 255, 255, 255); NEGRO = (20, 20, 24, 255)

# ---------- fútbol: de la pelota al trofeo ----------
def pelota(d, c, r):
    d.ellipse([c - r, c - r, c + r, c + r], fill=(248, 248, 250, 255), outline=(40, 40, 46, 255), width=max(2, int(r * .06)))
    def pent(cx, cy, s, rot):
        return [(cx + math.cos(rot + i * 2 * math.pi / 5) * s, cy + math.sin(rot + i * 2 * math.pi / 5) * s) for i in range(5)]
    d.polygon(pent(c, c, r * .32, -math.pi / 2), fill=NEGRO)
    for i in range(5):
        a = -math.pi / 2 + i * 2 * math.pi / 5 + math.pi / 5
        px, py = c + math.cos(a) * r * .86, c + math.sin(a) * r * .86
        d.polygon(pent(px, py, r * .22, a + math.pi), fill=NEGRO)
        d.line([(c + math.cos(a) * r * .3, c + math.sin(a) * r * .3), (px, py)], fill=NEGRO, width=max(2, int(r * .05)))

def camiseta(d, c, r, col, col2, patron, texto, num=None):
    s = r * .95
    cuerpo = [(c - s * .55, c - s * .78), (c - s * .2, c - s * .9), (c, c - s * .74), (c + s * .2, c - s * .9), (c + s * .55, c - s * .78),
              (c + s * 1.0, c - s * .42), (c + s * .78, c - s * .12), (c + s * .52, c - s * .3), (c + s * .52, c + s * .92),
              (c - s * .52, c + s * .92), (c - s * .52, c - s * .3), (c - s * .78, c - s * .12), (c - s * 1.0, c - s * .42)]
    d.polygon(cuerpo, fill=col)
    if patron == 'rayas':
        for k in range(-2, 3):
            x = c + k * s * .22; d.rectangle([x - s * .06, c - s * .78, x + s * .06, c + s * .92], fill=col2)
    elif patron == 'banda':
        d.polygon([(c - s * .52, c - s * .1), (c - s * .52, c + s * .2), (c + s * .52, c + s * .75), (c + s * .52, c + s * .45)], fill=col2)
    elif patron == 'mitad':
        d.polygon([(c, c - s * .74), (c + s * .2, c - s * .9), (c + s * .55, c - s * .78), (c + s * 1.0, c - s * .42), (c + s * .78, c - s * .12),
                   (c + s * .52, c - s * .3), (c + s * .52, c + s * .92), (c, c + s * .92)], fill=col2)
    d.polygon(cuerpo, outline=(255, 255, 255, 230), width=max(2, int(r * .045)))
    d.arc([c - s * .2, c - s * .95, c + s * .2, c - s * .55], 20, 160, fill=(255, 255, 255, 230), width=max(2, int(r * .05)))
    if num: text(d, (c, c + s * .18), num, font(s * .62, 'Black'), BLANCO, stroke=max(1, int(r * .03)), sfill=NEGRO)
    cinta(d, c, r, texto, mix(col, NEGRO, .35))

def medalla(d, c, r):
    d.polygon([(c - r * .45, c - r), (c - r * .1, c - r), (c + r * .12, c - r * .2), (c - r * .2, c - r * .2)], fill=(40, 110, 220, 255))
    d.polygon([(c + r * .45, c - r), (c + r * .1, c - r), (c - r * .12, c - r * .2), (c + r * .2, c - r * .2)], fill=(230, 60, 60, 255))
    d.ellipse([c - r * .7, c - r * .45, c + r * .7, c + r * .95], fill=(236, 184, 50, 255), outline=(255, 236, 160, 255), width=max(3, int(r * .07)))
    estrella(d, c, c + r * .25, r * .38, (255, 246, 200, 255))
    cinta(d, c, r, 'CAMPEÓN', (150, 105, 20, 255))

def copa(d, c, r, col, col2, texto, grande=False):
    k = 1.0 if not grande else 1.05
    d.polygon([(c - r * .62 * k, c - r * .85), (c + r * .62 * k, c - r * .85), (c + r * .42, c - r * .05), (c, c + r * .15), (c - r * .42, c - r * .05)], fill=col)
    for sgn in (-1, 1):
        d.arc([c + sgn * r * .45 - r * .32, c - r * .78, c + sgn * r * .45 + r * .32, c - r * .2], 90 if sgn > 0 else -90, 270 if sgn > 0 else 90, fill=col, width=max(3, int(r * .09)))
    d.rectangle([c - r * .1, c + r * .1, c + r * .1, c + r * .45], fill=col2)
    d.rounded_rectangle([c - r * .45, c + r * .42, c + r * .45, c + r * .72], int(r * .06), fill=col2)
    d.polygon([(c - r * .45, c - r * .78), (c - r * .25, c - r * .78), (c - r * .2, c - r * .15), (c - r * .3, c - r * .2)], fill=(255, 255, 255, 120))
    if grande: estrella(d, c, c - r * .45, r * .2, (255, 255, 255, 230))
    cinta(d, c, r, texto, mix(col2, NEGRO, .3), y=.86)

# ---------- países: banderas redondas (dominio público) ----------
def bandera(img, c, r, spec, nombre):
    S = img.size[0]; lay = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    x0, y0, x1, y1 = c - r, c - r, c + r, c + r; h = 2 * r
    tipo = spec[0]
    if tipo == 'h':                                   # franjas horizontales
        cols = spec[1]; n = len(cols)
        for i, col in enumerate(cols): d.rectangle([x0, y0 + h * i / n, x1, y0 + h * (i + 1) / n], fill=hexc(col))
    elif tipo == 'v':
        cols = spec[1]; n = len(cols)
        for i, col in enumerate(cols): d.rectangle([x0 + h * i / n, y0, x0 + h * (i + 1) / n, y1], fill=hexc(col))
    if nombre == 'URUGUAY':
        for i in range(9): d.rectangle([x0, y0 + h * i / 9, x1, y0 + h * (i + 1) / 9], fill=hexc('#FFFFFF' if i % 2 == 0 else '#3A6FD8'))
        d.rectangle([x0, y0, c - r * .05, c - r * .05], fill=BLANCO); sol(d, c - r * .5, c - r * .5, r * .28)
    elif nombre == 'PARAGUAY':
        d.ellipse([c - r * .22, c - r * .22, c + r * .22, c + r * .22], outline=(40, 110, 60, 255), width=max(2, int(r * .05)))
        estrella(d, c, c, r * .1, (240, 200, 40, 255))
    elif nombre == 'CHILE':
        d.rectangle([x0, y0, x1, c], fill=BLANCO); d.rectangle([x0, c, x1, y1], fill=hexc('#D52B1E'))
        d.rectangle([x0, y0, c - r * .15, c], fill=hexc('#0039A6')); estrella(d, c - r * .55, c - r * .5, r * .22, BLANCO)
    elif nombre == 'ARGENTINA':
        sol(d, c, c, r * .2)
    elif nombre == 'MÉXICO':
        d.ellipse([c - r * .2, c - r * .2, c + r * .2, c + r * .2], fill=(140, 95, 50, 255)); d.arc([c - r * .26, c - r * .12, c + r * .26, c + r * .3], 20, 160, fill=(40, 120, 60, 255), width=max(2, int(r * .05)))
    elif nombre == 'BRASIL':
        d.rectangle([x0, y0, x1, y1], fill=hexc('#229E45'))
        d.polygon([(c, c - r * .72), (c + r * .88, c), (c, c + r * .72), (c - r * .88, c)], fill=hexc('#F8E509'))
        d.ellipse([c - r * .42, c - r * .42, c + r * .42, c + r * .42], fill=hexc('#2B49A3'))
        d.arc([c - r * .55, c - r * .2, c + r * .45, c + r * .9], 205, 300, fill=BLANCO, width=max(2, int(r * .07)))
    elif nombre == 'EE.UU.':
        for i in range(13): d.rectangle([x0, y0 + h * i / 13, x1, y0 + h * (i + 1) / 13], fill=hexc('#B22234' if i % 2 == 0 else '#FFFFFF'))
        d.rectangle([x0, y0, c, c - r * .08], fill=hexc('#3C3B6E'))
        for i in range(5):
            for j in range(4):
                px, py = x0 + r * (.22 + i * .19), y0 + r * (.2 + j * .2) + (r * .1 if i % 2 else 0)
                if px < c and py < c - r * .1: d.ellipse([px - r * .035, py - r * .035, px + r * .035, py + r * .035], fill=BLANCO)
    elif nombre == 'EL MUNDO':
        d.ellipse([x0, y0, x1, y1], fill=hexc('#1E6FD9'))
        for (ax, ay, s) in ((-.35, -.3, .42), (.3, -.05, .35), (-.1, .45, .3), (.45, .5, .18), (-.55, .2, .2)):
            pts = [(c + (ax + math.cos(t) * s * (1 + .25 * math.sin(3 * t + ax * 7))) * r, c + (ay + math.sin(t) * s * (.8 + .2 * math.cos(2 * t))) * r) for t in [i * math.pi / 9 for i in range(18)]]
            d.polygon(pts, fill=hexc('#3DBE5A'))
        d.ellipse([x0 + r * .25, y0 + r * .15, x0 + r * .7, y0 + r * .45], fill=(255, 255, 255, 60))
    m = Image.new('L', (S, S), 0); ImageDraw.Draw(m).ellipse([x0, y0, x1, y1], fill=255)
    lay.putalpha(Image.fromarray(__import__('numpy').minimum(__import__('numpy').asarray(lay.getchannel('A')), __import__('numpy').asarray(m))))
    img.alpha_composite(lay); d2 = ImageDraw.Draw(img)
    d2.ellipse([x0, y0, x1, y1], outline=(255, 255, 255, 235), width=max(2, int(r * .06)))
    d2.arc([x0 + r * .12, y0 + r * .12, x1 - r * .12, y1 - r * .12], 200, 260, fill=(255, 255, 255, 110), width=max(2, int(r * .06)))
    cinta(d2, c, r, nombre, (25, 28, 40, 235))

# ---------- famosos: escalera de fama (siluetas propias, sin caras ni nombres reales) ----------
def famoso(d, c, r, col, texto, extra):
    d.ellipse([c - r, c - r, c + r, c + r], fill=mix(col, NEGRO, .35), outline=col, width=max(3, int(r * .09)))
    d.ellipse([c - r * .3, c - r * .62, c + r * .3, c - r * .02], fill=(250, 246, 240, 255))           # cabeza
    d.chord([c - r * .62, c + r * .02, c + r * .62, c + r * 1.15], 180, 360, fill=(250, 246, 240, 255)) # hombros
    if extra == 'gafas':
        for sx in (-1, 1): d.rounded_rectangle([c + sx * r * .05 - (r * .24 if sx < 0 else 0), c - r * .38, c + sx * r * .05 + (r * .24 if sx > 0 else 0), c - r * .22], int(r * .05), fill=NEGRO)
    elif extra == 'auris':
        d.arc([c - r * .4, c - r * .78, c + r * .4, c - r * .05], 180, 360, fill=NEGRO, width=max(3, int(r * .08)))
        for sx in (-1, 1): d.rounded_rectangle([c + sx * r * .38 - r * .09, c - r * .45, c + sx * r * .38 + r * .09, c - r * .2], int(r * .04), fill=NEGRO)
    elif extra == 'telefono':
        d.rounded_rectangle([c + r * .35, c - r * .1, c + r * .62, c + r * .38], int(r * .05), fill=NEGRO, outline=BLANCO, width=2)
    elif extra == 'mic':
        d.line([(c + r * .45, c + r * .5), (c + r * .2, c - r * .05)], fill=NEGRO, width=max(3, int(r * .08)))
        d.ellipse([c + r * .08, c - r * .2, c + r * .32, c + r * .04], fill=(90, 90, 100, 255))
    elif extra == 'estrella':
        estrella(d, c + r * .5, c - r * .5, r * .22, (255, 215, 70, 255))
    elif extra == 'corona':
        d.polygon([(c - r * .3, c - r * .6), (c - r * .3, c - r * .88), (c - r * .15, c - r * .72), (c, c - r * .95), (c + r * .15, c - r * .72), (c + r * .3, c - r * .88), (c + r * .3, c - r * .6)], fill=(255, 205, 60, 255))
    cinta(d, c, r, texto, mix(col, NEGRO, .2))

def icono(d, c, r):
    for k in range(8):
        u = k / 8; estrella(d, c, c - r * .05, r * (1 - u * .5), mix((200, 140, 20, 255), (255, 240, 170, 255), u))
    d.ellipse([c - r * .2, c - r * .3, c + r * .2, c + r * .1], fill=(250, 246, 240, 255))
    d.chord([c - r * .38, c + r * .02, c + r * .38, c + r * .55], 180, 360, fill=(250, 246, 240, 255))
    cinta(d, c, r, 'ÍCONO', (150, 100, 15, 255), y=.78)

# ---------- comunes ----------
def estrella(d, cx, cy, s, col):
    d.polygon([(cx + math.cos(-math.pi / 2 + i * math.pi / 5) * s * (1 if i % 2 == 0 else .45), cy + math.sin(-math.pi / 2 + i * math.pi / 5) * s * (1 if i % 2 == 0 else .45)) for i in range(10)], fill=col)

def sol(d, cx, cy, s):
    for i in range(16):
        a = i * math.pi / 8; d.line([(cx + math.cos(a) * s * .6, cy + math.sin(a) * s * .6), (cx + math.cos(a) * s, cy + math.sin(a) * s)], fill=(246, 180, 14, 255), width=max(2, int(s * .14)))
    d.ellipse([cx - s * .55, cy - s * .55, cx + s * .55, cy + s * .55], fill=(246, 180, 14, 255))

def cinta(d, c, r, texto, col, y=.72):
    if not texto or r < 45: return
    f = font(max(11, r * .26), 'Black'); w = d.textlength(texto, font=f) + r * .3
    d.rounded_rectangle([c - w / 2, c + r * y - r * .19, c + w / 2, c + r * y + r * .19], int(r * .19), fill=col, outline=(255, 255, 255, 200), width=max(1, int(r * .03)))
    text(d, (c, c + r * y + 1), texto, f, BLANCO)

TEMAS = {
 'futbol': dict(gancho='Will the Ball Become a WORLD CHAMPION?', melodia='frere', borde=.30, semilla=11),
 'paises': dict(gancho='Will Uruguay Merge Into THE WORLD?', melodia='oda', borde=.55, semilla=21),
 'famosos': dict(gancho='Can a Nobody Become an ICON?', melodia='twinkle', borde=.12, semilla=31),
}
FUT = [lambda d, c, r: pelota(d, c, r),
       lambda d, c, r: camiseta(d, c, r, (245, 245, 248, 255), None, None, 'BARRIO'),
       lambda d, c, r: camiseta(d, c, r, (30, 150, 80, 255), (240, 240, 240, 255), 'rayas', 'CLUB'),
       lambda d, c, r: camiseta(d, c, r, (210, 40, 50, 255), (20, 20, 24, 255), 'banda', 'PRIMERA', '9'),
       lambda d, c, r: camiseta(d, c, r, (110, 190, 240, 255), (255, 255, 255, 255), 'rayas', 'SELECCIÓN', '10'),
       lambda d, c, r: medalla(d, c, r),
       lambda d, c, r: copa(d, c, r, (205, 210, 220, 255), (150, 155, 170, 255), 'COPA'),
       lambda d, c, r: copa(d, c, r, (242, 190, 48, 255), (40, 120, 70, 255), 'MUNDIAL', True)]
PAI = [('URUGUAY', None), ('PARAGUAY', ('h', ['#D52B1E', '#FFFFFF', '#0038A8'])), ('CHILE', None), ('ARGENTINA', ('h', ['#74ACDF', '#FFFFFF', '#74ACDF'])),
       ('MÉXICO', ('v', ['#006847', '#FFFFFF', '#CE1126'])), ('BRASIL', None), ('EE.UU.', None), ('EL MUNDO', None)]
FAM = [((150, 150, 160, 255), 'VECINO', None), ((60, 140, 240, 255), 'VIRAL', 'telefono'), ((240, 90, 170, 255), 'INFLUENCER', 'gafas'),
       ((140, 80, 230, 255), 'STREAMER', 'auris'), ((220, 50, 60, 255), 'ACTOR', 'estrella'), ((250, 140, 30, 255), 'CANTANTE', 'mic'),
       ((240, 190, 40, 255), 'LEYENDA', 'corona'), None]

@lru_cache(maxsize=256)
def sprite(tema, k, r):
    S = int(r * 2.5) + 4; c = S / 2; img = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    if tema == 'futbol': FUT[k](d, c, r)
    elif tema == 'paises': nombre, spec = PAI[k]; bandera(img, c, r, spec or ('h', ['#FFFFFF']), nombre)
    elif tema == 'famosos':
        if FAM[k] is None: icono(d, c, r)
        else: col, tx, ex = FAM[k]; famoso(d, c, r, col, tx, ex)
    return img
