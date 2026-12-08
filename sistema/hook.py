"""Texto de gancho (hook) arriba del video: 1–2 líneas, palabras entre *asteriscos* resaltadas.
Se dibuja en un PNG transparente que el grabador superpone: la página no se toca."""
import subprocess
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
ACENTOS = ["#ffd23f", "#3fffd2", "#ff4fa3", "#7cff4f", "#4fb3ff", "#ff8a3d"]


def fuente(tam):
    for q in ("Inter:black", "Inter:bold", "DejaVu Sans:bold"):
        try:
            f = subprocess.run(["fc-match", "-f", "%{file}", q], capture_output=True, text=True).stdout.strip()
            if f:
                return ImageFont.truetype(f, tam)
        except Exception:
            pass
    return ImageFont.load_default(tam)


def _lineas(palabras, f, ancho_max, d):
    """Parte en 1 o 2 líneas equilibradas; None si no entra."""
    ancho = lambda ws: d.textlength(" ".join(w for w, _ in ws), font=f)
    if ancho(palabras) <= ancho_max:
        return [palabras]
    mejor = None
    for i in range(1, len(palabras)):
        a, b = palabras[:i], palabras[i:]
        m = max(ancho(a), ancho(b))
        if m <= ancho_max and (mejor is None or m < mejor[0]):
            mejor = (m, [a, b])
    return mejor[1] if mejor else None


def palabras_de(texto):
    """[(palabra sin asteriscos, resaltada)]. "*drill*?" → ("drill?", True)."""
    return [(w.replace("*", ""), w.count("*") >= 2 or w.startswith("*")) for w in texto.split()]


def dibujar(texto, zona, salida, acento=0):
    y0, y1 = zona[0] * H, zona[1] * H
    palabras = palabras_de(texto)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for tam in range(110, 30, -4):
        f = fuente(tam)
        ls = _lineas(palabras, f, W * 0.86, d)
        alto = tam * 1.15 * (len(ls) if ls else 9)
        if ls and alto <= (y1 - y0):
            break
    else:
        raise ValueError(f"el hook no entra en la zona: {texto!r}")
    col = ACENTOS[acento % len(ACENTOS)]
    y = (y0 + y1) / 2 - alto / 2
    for linea in ls:
        x = W / 2 - d.textlength(" ".join(w for w, _ in linea), font=f) / 2
        for w, res in linea:
            d.text((x, y), w, font=f, fill=col if res else "#ffffff", stroke_width=max(3, tam // 14), stroke_fill="#000000")
            x += d.textlength(w + " ", font=f)
        y += tam * 1.15
    img.save(salida)
    return {"tam": tam, "lineas": len(ls)}
