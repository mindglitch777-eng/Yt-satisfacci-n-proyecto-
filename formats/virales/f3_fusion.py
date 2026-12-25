"""Formato: ¿llega la bola a su forma final? Fichas iguales que se tocan se fusionan en la siguiente (8 niveles),
dentro de un círculo con borde arcoíris; entran por un tubo de arriba. Recreación propia: emblemas dibujados por código
(sin marcas reales). Genes (anti-repetición): tema de fichas (emblemas/gemas/planetas), paleta del borde, ritmo de caída,
gravedad, melodía de dominio público que suena una nota por fusión. El final se programa: se busca por simulación la
semilla y el ritmo que forman la ficha final entre los seg 54 y 56."""
import sys, os, math, json, numpy as np
from PIL import Image, ImageDraw
from lib import *

GEN = dict(seed=3, tema='emblemas', melodia='oda', borde=0.0)
if len(sys.argv) > 2: GEN['tema'] = sys.argv[2]
GEN.update(json.loads(os.environ.get('VIRAL_GEN') or '{}'))
import nichos
GANCHOS = {'emblemas': ('Will the Ball Merge', 'Into Final Form?'), 'futbol': ('Will the Ball Become', 'a WORLD CHAMPION?'),
           'paises': ('Will Uruguay Merge', 'Into THE WORLD?'), 'famosos': ('Can a Nobody', 'Become an ICON?')}
def dibujar(img, d, g, x, y, k, r):
    if GEN['tema'] == 'emblemas': return ficha(d, g, x, y, k, r)
    sp = nichos.sprite(GEN['tema'], int(k), max(8, int(round(r))))
    img.alpha_composite(sp, (int(round(x - sp.size[0] / 2)), int(round(y - sp.size[1] / 2))))
C = np.array([540.0, 963.0]); RIN = 486.0; CH = (448, 632); YTOP = 482.0
RAD = [40, 58, 68, 80, 108, 118, 150, 270]
NT = len(RAD); DUR = 32.0; FIN_VENTANA = (27.0, 30.8); SUB = 8; FPS = 30; DT = 1 / (FPS * SUB)

def simular(intervalo, seed, guardar=True, vel_tubo=None, g=1350, e_par=.97, e_pared=1.0, atr=1.5, pre=1.0):
    vel_tubo = vel_tubo or 145 / intervalo[0]
    rng = np.random.default_rng(seed)
    P = np.zeros((0, 2)); V = np.zeros((0, 2)); T = np.zeros(0, int); BORN = np.zeros(0); ID = np.zeros(0, int); nid = 0
    frames, eventos, t, prox, fin = [], [], -pre, -pre, None
    for f in range(-int(pre * FPS), int(DUR * FPS)):
        for s in range(SUB):
            t += DT
            if t >= prox and fin is None:                     # entra una ficha nivel 1 por el tubo
                P = np.vstack([P, [540 + rng.uniform(-6, 6), YTOP - 40]]); V = np.vstack([V, [rng.uniform(-30, 30), vel_tubo]])
                T = np.r_[T, 0]; BORN = np.r_[BORN, -9]; ID = np.r_[ID, nid]; nid += 1
                prox += intervalo[0] + (intervalo[1] - intervalo[0]) * min(1, max(0, t / 26))
                eventos.append((t, 'entra', 0))
            if len(P) == 0: continue
            V[:, 1] += g * DT; V *= (1 - .05 * DT)
            if len(P) > 1:                                  # atracción suave entre fichas iguales (las fusiones no quedan libradas al azar)
                dd_ = P[None, :, :] - P[:, None, :]; di = np.sqrt((dd_ ** 2).sum(-1)) + 1e-9
                mism = (T[:, None] == T[None, :]) & ~np.eye(len(P), dtype=bool)
                w = np.where(mism, 1 / di, 0); V += (dd_ * (w / di)[..., None]).sum(1) * atr * DT * 300
            P += V * DT
            r = np.array([RAD[k] for k in T]) * np.clip(.6 + (t - BORN) / .15 * .4, .6, 1)
            # choques entre fichas
            d = P[:, None, :] - P[None, :, :]; dist = np.sqrt((d ** 2).sum(-1)) + 1e-9
            ov = r[:, None] + r[None, :] - dist; np.fill_diagonal(ov, -1)
            ii, jj = np.where(np.triu(ov > 0))
            hecho = set()
            for i, j in zip(ii, jj):
                if i in hecho or j in hecho: continue
                if T[i] == T[j] and T[i] < NT - 1:            # fusión
                    hecho.update((i, j))
                    continue
                n = d[i, j] / dist[i, j]; o = ov[i, j]
                mi, mj = r[i] ** 2, r[j] ** 2; wi, wj = mj / (mi + mj), mi / (mi + mj)
                P[i] += n * o * wi; P[j] -= n * o * wj
                vr = (V[i] - V[j]) @ n
                if vr < 0:
                    imp = -(1 + e_par) * vr; V[i] += n * imp * wi; V[j] -= n * imp * wj
            if hecho:
                pares = []
                for i, j in zip(ii, jj):
                    if i in hecho and j in hecho and T[i] == T[j] and (i, j) not in pares and all(i not in p and j not in p for p in pares): pares.append((i, j))
                borrar = []
                for i, j in pares:
                    m = (P[i] * RAD[T[i]] ** 2 + P[j] * RAD[T[j]] ** 2) / (2 * RAD[T[i]] ** 2)
                    k = T[i] + 1
                    P = np.vstack([P, m]); V = np.vstack([V, (V[i] + V[j]) / 2 + [0, -120]]); T = np.r_[T, k]; BORN = np.r_[BORN, t]; ID = np.r_[ID, nid]; nid += 1
                    borrar += [i, j]; eventos.append((t, 'fusion', k))
                    if k == NT - 1 and fin is None: fin = t
                keep = np.ones(len(P), bool); keep[borrar] = False
                P, V, T, BORN, ID = P[keep], V[keep], T[keep], BORN[keep], ID[keep]
                r = np.array([RAD[k] for k in T]) * np.clip(.6 + (t - BORN) / .15 * .4, .6, 1)
            # pared del círculo (abierta arriba, en el tubo)
            dc = P - C; dd = np.sqrt((dc ** 2).sum(1)) + 1e-9; nn = dc / dd[:, None]
            en_tubo = (np.abs(P[:, 0] - 540) < (CH[1] - CH[0]) / 2) & (P[:, 1] < C[1] - RIN * .8)
            out = (dd + r > RIN) & ~en_tubo
            if out.any():
                P[out] = C + nn[out] * (RIN - r[out])[:, None]
                vn = (V[out] * nn[out]).sum(1); m_ = vn > 0
                V[out] -= nn[out] * (vn * (1 + e_pared) * m_)[:, None]
            tub = en_tubo & (P[:, 1] < YTOP)                # dentro del tubo: entre paredes, y no vuelven a subir
            if tub.any():
                P[tub, 0] = np.clip(P[tub, 0], CH[0] + r[tub], CH[1] - r[tub])
                up = tub & (V[:, 1] < 0) & (P[:, 1] < YTOP - 30)
                V[up, 1] = np.abs(V[up, 1]) * .8
        if guardar and f >= 0:
            frames.append([(float(P[i, 0]), float(P[i, 1]), int(T[i]), float(BORN[i]), int(ID[i])) for i in range(len(P))])
    return fin, frames, eventos

def buscar():
    """Pacer: semilla e intervalo que forman la ficha final entre los seg 54 y 56 (simulación previa, determinista)."""
    s0 = int(GEN['seed']) * 7 + 1
    for interv in ((.26, .16), (.24, .15), (.28, .17), (.22, .14), (.30, .18)):
        for seed in range(s0, s0 + 8):
            fin, _, _ = simular(interv, seed, False)
            print('  intervalo', interv, 'semilla', seed, 'final en', fin, file=sys.stderr)
            if fin and FIN_VENTANA[0] <= fin <= FIN_VENTANA[1]: return interv, seed, fin
    return (.24, .15), s0, None

# ---------------- dibujo de fichas (emblemas propios) ----------------
def ficha(d, g, x, y, k, r, a=255):
    W_ = (255, 255, 255, a)
    if k == 0:   # gema blanca facetada
        pts = [(x, y - r), (x + r * .6, y), (x, y + r), (x - r * .6, y)]
        d.polygon(pts, fill=(235, 238, 245, a)); d.polygon([(x, y - r * .55), (x + r * .3, y), (x, y + r * .55), (x - r * .3, y)], fill=(150, 160, 175, a))
        d.line([(x - r * .6, y), (x + r * .6, y)], fill=(255, 255, 255, a), width=2)
    elif k == 1:  # óvalo azul con onda
        d.ellipse([x - r, y - r * .55, x + r, y + r * .55], fill=(22, 54, 140, a), outline=(220, 225, 240, a), width=3)
        pts = [(x - r * .7 + i * r * 1.4 / 20, y + math.sin(i / 20 * 2 * math.pi) * r * .18) for i in range(21)]
        d.line(pts, fill=W_, width=max(3, int(r * .12)))
    elif k == 2:  # anillo plateado con triángulo
        d.ellipse([x - r, y - r, x + r, y + r], outline=(225, 228, 235, a), width=max(3, int(r * .1)))
        d.polygon([(x, y - r * .7), (x + r * .62, y + r * .4), (x - r * .62, y + r * .4)], outline=(225, 228, 235, a), width=max(3, int(r * .09)))
    elif k == 3:  # hexágono turquesa con chevron
        pts = [(x + math.cos(i * math.pi / 3) * r, y + math.sin(i * math.pi / 3) * r) for i in range(6)]
        d.polygon(pts, fill=(18, 120, 140, a), outline=(230, 240, 245, a), width=max(3, int(r * .08)))
        d.line([(x - r * .45, y - r * .1), (x, y + r * .3), (x + r * .45, y - r * .1)], fill=W_, width=max(4, int(r * .16)), joint='curve')
    elif k == 4:  # escudo dorado con corona
        pts = [(x - r * .8, y - r * .85), (x + r * .8, y - r * .85), (x + r * .8, y + r * .1), (x, y + r), (x - r * .8, y + r * .1)]
        d.polygon(pts, fill=(25, 22, 18, a), outline=(220, 180, 60, a), width=max(4, int(r * .09)))
        d.polygon([(x - r * .45, y + r * .2), (x - r * .45, y - r * .3), (x - r * .22, y - r * .05), (x, y - r * .45), (x + r * .22, y - r * .05), (x + r * .45, y - r * .3), (x + r * .45, y + r * .2)], fill=(226, 186, 70, a))
    elif k == 5:  # placa amarilla con rayo
        d.rounded_rectangle([x - r * .62, y - r * .9, x + r * .62, y + r * .9], int(r * .12), fill=(250, 210, 30, a), outline=(40, 30, 10, a), width=3)
        d.polygon([(x + r * .1, y - r * .65), (x - r * .3, y + r * .1), (x, y + r * .1), (x - r * .15, y + r * .65), (x + r * .3, y - r * .1), (x, y - r * .1)], fill=(30, 25, 20, a))
    elif k == 6:  # óvalo rojo con letras
        d.ellipse([x - r, y - r * .62, x + r, y + r * .62], fill=(200, 20, 50, a), outline=(255, 255, 255, a), width=max(4, int(r * .06)))
        d.ellipse([x - r * .9, y - r * .52, x + r * .9, y + r * .52], outline=(255, 255, 255, a), width=2)
        text(d, (x, y + 2), 'MEGA', font(r * .42, 'Black'), W_)
    else:         # forma final: óvalo cromado
        for kk in range(12):
            u = kk / 12; rr = r * (1 - u * .1)
            d.ellipse([x - rr, y - rr * .52, x + rr, y + rr * .52], fill=mix((120, 125, 135, a), (235, 238, 245, a), u))
        d.ellipse([x - r, y - r * .52, x + r, y + r * .52], outline=(250, 250, 255, a), width=max(4, int(r * .03)))
        text(d, (x, y - r * .04), 'FINAL', font(r * .3, 'Black'), (40, 44, 55, a))
        text(d, (x, y + r * .25), 'F O R M', font(r * .1, 'Bold'), (60, 64, 75, a))

FR = EV = None; FIN = None; VT = 400
def preparar():
    global FR, EV, FIN, VT
    iv, seed, _ = buscar(); FIN, FR, EV = simular(iv, seed); VT = 145 / iv[0]
    print('elegido: intervalo', iv, 'semilla', seed, 'final en', FIN, file=sys.stderr)

def frame(t):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 255)); gl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img); g = ImageDraw.Draw(gl)
    # borde arcoíris que gira (con hueco arriba para el tubo)
    a0 = math.degrees(math.asin((CH[1] - CH[0]) / 2 / (RIN + 10)))
    for i in range(120):
        a1 = -90 + a0 + i * (360 - 2 * a0) / 120; a2 = a1 + (360 - 2 * a0) / 120 + .4
        c = hsv(i / 120 * .9 + t * .05 + float(GEN['borde']), .75, 1)
        bb = [C[0] - RIN - 12, C[1] - RIN - 12, C[0] + RIN + 12, C[1] + RIN + 12]
        d.arc(bb, a1, a2, fill=c, width=8); g.arc(bb, a1, a2, fill=c, width=16)
    for x in CH:                                              # paredes del tubo
        d.rectangle([x - 5, 85, x + 5, YTOP + 8], fill=(240, 240, 245, 255)); g.rectangle([x - 8, 85, x + 8, YTOP], fill=(255, 255, 255, 120))
    fi = min(len(FR) - 1, int(t * FPS)); items = FR[fi]
    # cola en el tubo (las que todavía no entraron)
    entradas = [e[0] for e in EV if e[1] == 'entra']
    for te in entradas:
        if te > t and (te - t) * VT < 420:
            y = YTOP - 40 - (te - t) * VT; dibujar(img, d, g, 540, y, 0, RAD[0])
    for (x, y, k, born, _) in sorted(items, key=lambda q: q[2]):
        r = RAD[k] * min(1, .6 + (t - born) / .15 * .4) if born > 0 else RAD[k]
        age = t - born
        if born > 0 and age < 3.5 and k < NT - 1:                              # aura dorada de la fusión
            al = int(150 * (1 - age / 3.5)); ra = r * 1.35
            g.ellipse([x - ra, y - ra, x + ra, y + ra], fill=(170, 110, 40, al // 4))
            d.ellipse([x - ra, y - ra, x + ra, y + ra], fill=(60, 36, 14, al), outline=(230, 190, 150, al), width=3)
        if k == NT - 1 and age < 4:                             # anillos de la forma final
            for j in range(3):
                rr = r * (1.05 + ((age * .6 + j / 3) % 1) * .6)
                d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=(255, 215, 120, int(200 * (1 - age / 4))), width=5)
            g.ellipse([x - r * 1.15, y - r * 1.15, x + r * 1.15, y + r * 1.15], outline=(255, 200, 90, int(160 * (1 - age / 4))), width=12)
        dibujar(img, d, g, x, y, k, r)
    img = glow(img, gl, 20, 1.3); d = ImageDraw.Draw(img)
    text(d, (540, 1523), ' '.join(GANCHOS[GEN['tema']]), font(46, 'Bold'), (255, 255, 255, 255))
    return img

MEL = {'frere': [60, 62, 64, 60, 60, 62, 64, 60, 64, 65, 67, 64, 65, 67, 67, 69, 67, 65, 64, 60, 67, 69, 67, 65, 64, 60, 60, 55, 60, 60, 55, 60],   # Frère Jacques (dominio público)
       'twinkle': [60, 60, 67, 67, 69, 69, 67, 65, 65, 64, 64, 62, 62, 60, 67, 67, 65, 65, 64, 64, 62, 67, 67, 65, 65, 64, 64, 62],      # Twinkle Twinkle (dominio público)
       'oda': [64, 64, 65, 67, 67, 65, 64, 62, 60, 60, 62, 64, 64, 62, 62, 64, 64, 65, 67, 67, 65, 64, 62, 60, 60, 62, 64, 62, 60, 60]}  # Beethoven (dominio público)
def audio():
    b = buf(DUR); mel = MEL[GEN['melodia']]; k = 0
    for (t, que, tier) in EV:
        if que == 'entra': pass
        else:
            m = mel[k % len(mel)] + (12 if tier >= 4 else 0); k += 1
            add(b, t, bell(NOTE(m), 1.3, .35 + tier * .05), .3 + tier * .04); add(b, t, pop(300 + tier * 60), .3)
            if tier == NT - 1:
                add(b, t, thump(65, 1.5, .5, .8), 1.0)
                for j, mm in enumerate((60, 64, 67, 72, 76, 79)): add(b, t + .06 * j, bell(NOTE(mm), 2.5, .9), .3)
    return finish(b)

def eventos():
    l1, l2 = GANCHOS[GEN['tema']]
    ev = [dict(t=0.0, tipo='hud', l1=l1, l2=l2, contador='Level {n} / 8', meta='8')]
    ev += [dict(t=round(t, 3), tipo='evento', que=f'fusión {k + 1}') for (t, q, k) in EV if q == 'fusion' and t >= 0]
    if FIN: ev.append(dict(t=round(FIN, 3), tipo='final', texto='FINAL FORM!'))
    return sorted(ev, key=lambda e: e['t'])

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'out/f3.mp4'
    preparar(); render(frame, DUR, out, audio())
