"""Cámara: dinamismo común a todos los formatos, aplicado sobre el video terminado (ffmpeg, cuadro a cuadro).

Estilos (gen `camara` del genoma):
  fija          sin movimiento
  pulso         golpe de zoom en cada evento de la página (más fuerte hacia el final: la tensión sube)
  deriva        acercamiento lento y continuo hasta el final, después queda quieta
  pulso_deriva  las dos cosas
  respira       zoom suave que va y viene (para formatos tranquilos)
El zoom máximo es de 1.07: el gancho, el contador y el texto final del HUD nunca se cortan.
"""
import math

ESTILOS = ["fija", "pulso", "deriva", "pulso_deriva", "respira"]
ZMAX = 1.07


def _pulsos(eventos, dur, maximo=16, gap=0.55):
    ts = sorted(e["t"] for e in eventos if e.get("tipo") == "evento" and isinstance(e.get("t"), (int, float)) and 0 < e["t"] < dur - 0.3)
    elegidos = []
    for t in ts:
        if not elegidos or t - elegidos[-1] >= gap:
            elegidos.append(t)
    if len(elegidos) > maximo:                      # repartidos parejo en todo el video
        paso = len(elegidos) / maximo
        elegidos = [elegidos[int(i * paso)] for i in range(maximo)]
    return elegidos


def _fin(eventos, dur):
    f = [e["t"] for e in eventos if e.get("tipo") == "final" and isinstance(e.get("t"), (int, float))]
    return min(f) if f else dur * 0.85


def zoom_expr(estilo, eventos, dur):
    """Expresión de ffmpeg para el zoom en función de t (1 = sin zoom). None si no hay movimiento."""
    if estilo not in ESTILOS or estilo == "fija":
        return None
    partes = []
    if estilo in ("deriva", "pulso_deriva"):
        tf = max(1.0, _fin(eventos, dur))
        partes.append(f"0.035*min(t/{tf:.3f}\\,1)")
    if estilo in ("pulso", "pulso_deriva"):
        for t in _pulsos(eventos, dur):
            a = 0.012 + 0.022 * min(1.0, t / dur)     # la tensión sube: golpes más fuertes al final
            partes.append(f"{a:.4f}*gte(t\\,{t:.3f})*exp(-7*(t-{t:.3f}))")
    if estilo == "respira":
        partes.append(f"0.018*(1-cos(2*PI*t/{max(4.0, dur / 3):.3f}))")
    if not partes:
        return None
    return f"min({ZMAX}\\,1+" + "+".join(partes) + ")"


def filtro(estilo, eventos, dur, w=1080, h=1920):
    z = zoom_expr(estilo, eventos, dur)
    if not z:
        return None
    return (f"scale=w='trunc({w}*{z}/2)*2':h='trunc({h}*{z}/2)*2':eval=frame:flags=bicubic,"
            f"crop={w}:{h},setsar=1")
