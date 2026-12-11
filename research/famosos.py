"""Fotos de famosos para la batalla (corre en GitHub Actions, que tiene internet).

Baja la foto principal del artículo de Wikipedia de cada famoso (API REST de Wikipedia: estable y sin claves),
la recorta en cuadrado centrado en la cara (tercio superior), la achica a 256 px y calcula un color para sus hilos.
Escribe:
  assets/famosos/<KEY>.jpg
  assets/famosos/indice.js     → window.__FAMOSOS con las fotos embebidas (file:// no deja usar fetch y ensucia el canvas)
  assets/famosos/creditos.json → de dónde salió cada foto (va a la descripción del video)

    python -m research.famosos              # baja solo las que faltan
    python -m research.famosos --todas      # vuelve a bajar todas
"""
import argparse, io, json, os, sys, time, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "assets", "famosos")
UA = "brainrot-physics-bot/1.0 (GitHub Actions; contact via repository issues)"

# grupo → [(KEY, nombre en pantalla, artículo de Wikipedia en inglés)]
LISTA = {
    "futbol": [("MESSI", "MESSI", "Lionel_Messi"), ("RONALDO", "RONALDO", "Cristiano_Ronaldo"),
               ("NEYMAR", "NEYMAR", "Neymar"), ("MBAPPE", "MBAPPÉ", "Kylian_Mbappé"),
               ("HAALAND", "HAALAND", "Erling_Haaland"), ("VINI", "VINI JR", "Vinícius_Júnior"),
               ("YAMAL", "YAMAL", "Lamine_Yamal"), ("BELLINGHAM", "BELLINGHAM", "Jude_Bellingham")],
    "musica": [("TAYLOR", "TAYLOR SWIFT", "Taylor_Swift"), ("BADBUNNY", "BAD BUNNY", "Bad_Bunny"),
               ("SHAKIRA", "SHAKIRA", "Shakira"), ("DRAKE", "DRAKE", "Drake_(musician)"),
               ("WEEKND", "THE WEEKND", "The_Weeknd"), ("BILLIE", "BILLIE EILISH", "Billie_Eilish"),
               ("SHEERAN", "ED SHEERAN", "Ed_Sheeran"), ("KAROLG", "KAROL G", "Karol_G")],
    "internet": [("MRBEAST", "MRBEAST", "MrBeast"), ("SPEED", "SPEED", "IShowSpeed"),
                 ("KAICENAT", "KAI CENAT", "Kai_Cenat"), ("IBAI", "IBAI", "Ibai_Llanos"),
                 ("PEWDS", "PEWDIEPIE", "PewDiePie"), ("KSI", "KSI", "KSI"),
                 ("ELON", "ELON MUSK", "Elon_Musk"), ("ROCK", "THE ROCK", "Dwayne_Johnson")],
    "nba": [("LEBRON", "LEBRON", "LeBron_James"), ("CURRY", "CURRY", "Stephen_Curry"),
            ("DURANT", "DURANT", "Kevin_Durant"), ("GIANNIS", "GIANNIS", "Giannis_Antetokounmpo"),
            ("JOKIC", "JOKIĆ", "Nikola_Jokić"), ("DONCIC", "DONČIĆ", "Luka_Dončić"),
            ("WEMBY", "WEMBANYAMA", "Victor_Wembanyama"), ("EDWARDS", "ANT EDWARDS", "Anthony_Edwards_(basketball)")],
    "actores": [("ZENDAYA", "ZENDAYA", "Zendaya"), ("HOLLAND", "TOM HOLLAND", "Tom_Holland"),
                ("RYANR", "RYAN REYNOLDS", "Ryan_Reynolds"), ("MARGOT", "MARGOT ROBBIE", "Margot_Robbie"),
                ("KEANU", "KEANU", "Keanu_Reeves"), ("TIMOTHEE", "TIMOTHÉE", "Timothée_Chalamet"),
                ("SYDNEY", "SYDNEY SWEENEY", "Sydney_Sweeney"), ("PEDRO", "PEDRO PASCAL", "Pedro_Pascal")],
}


def _get(url, timeout=30, intentos=4):
    """GET con reintentos: Wikipedia corta con 429 si se le pide rápido."""
    for i in range(intentos):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json,image/*"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code != 429 or i == intentos - 1:
                raise
            time.sleep(5 * (i + 1))


def url_foto(articulo):
    """URLs candidatas de la foto principal del artículo, de mejor a peor: miniatura estándar de 960 px
    (Wikimedia solo acepta tamaños de su lista: https://w.wiki/GHai), la miniatura del artículo y la original."""
    d = json.loads(_get("https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(articulo)))
    orig, thumb = (d.get("originalimage") or {}).get("source"), (d.get("thumbnail") or {}).get("source")
    if not (orig or thumb):
        raise RuntimeError(f"{articulo}: el artículo no tiene foto")
    cands = []
    if orig and "/commons/" in orig and "/thumb/" not in orig:
        nombre = orig.rsplit("/", 1)[-1]
        cands.append(orig.replace("/commons/", "/commons/thumb/") + f"/960px-{nombre}"
                     + (".jpg" if nombre.lower().endswith((".tif", ".tiff", ".svg")) else ""))
    cands += [u for u in (thumb, orig) if u]
    return cands, d.get("content_urls", {}).get("desktop", {}).get("page", "")


def bajar(cands):
    err = None
    for u in cands:
        try:
            return u, _get(u, 60)
        except Exception as e:
            err = e
    raise err


def cara(im):
    """La cara más grande de la foto (OpenCV); None si no hay OpenCV o no encuentra ninguna."""
    try:
        import cv2
        import numpy as np
    except ImportError:
        return None
    g = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2GRAY)
    cas = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    m = max(24, min(g.shape) // 25)
    caras = cas.detectMultiScale(g, scaleFactor=1.1, minNeighbors=6, minSize=(m, m))
    return max(caras, key=lambda r: r[2] * r[3]) if len(caras) else None


def recortar(datos, lado=256):
    """Cuadrado alrededor de la cara (2,6 veces su tamaño, un poco hacia abajo para que entren cuello y hombros).
    Sin cara detectada: centrado, en el tercio superior (las fotos de Wikipedia son retratos)."""
    from PIL import Image
    im = Image.open(io.BytesIO(datos)).convert("RGB")
    w, h = im.size
    c = cara(im)
    if c is not None:
        x, y, fw, fh = (int(v) for v in c)
        s = min(int(fw * 2.6), w, h)
        x0 = int(min(max(0, x + fw / 2 - s / 2), w - s))
        y0 = int(min(max(0, y + fh * .62 - s / 2), h - s))
    else:
        s = min(w, h)
        x0 = (w - s) // 2
        y0 = 0 if h <= w else int(min(h - s, max(0, h * 0.30 - s / 2)))
    return im.crop((x0, y0, x0 + s, y0 + s)).resize((lado, lado), Image.LANCZOS)


def color_de(im):
    """Color de los hilos: el tono más saturado y frecuente de la foto (aclarado para que se vea sobre negro)."""
    import colorsys
    pal = im.resize((48, 48)).quantize(colors=8).convert("RGB")
    cuenta = pal.getcolors(48 * 48) or []
    mejor, pmax = (255, 255, 255), -1
    for n, (r, g, b) in cuenta:
        hh, ll, ss = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
        p = n * (ss ** 1.5) * (1 if .15 < ll < .85 else .2)
        if p > pmax:
            pmax, mejor = p, (hh, ll, ss)
    if pmax <= 0:
        return "#FFFFFF"
    hh, ll, ss = mejor
    r, g, b = colorsys.hls_to_rgb(hh, max(.6, ll), max(.65, ss))
    return "#%02X%02X%02X" % (int(r * 255), int(g * 255), int(b * 255))


def indice(creditos):
    import base64
    img = lambda k: "data:image/jpeg;base64," + base64.b64encode(open(os.path.join(DIR, k + ".jpg"), "rb").read()).decode()
    # las fotos van embebidas: una imagen file:// "ensucia" el canvas y el grabador no puede leer los cuadros
    grupos = {g: [{"k": k, "n": n, "c": creditos[k]["color"], "img": img(k)} for k, n, _ in L
                  if k in creditos and os.path.exists(os.path.join(DIR, k + ".jpg"))] for g, L in LISTA.items()}
    js = "// generado por research/famosos.py\nwindow.__FAMOSOS=" + json.dumps({"grupos": grupos}, ensure_ascii=False) + ";\n"
    open(os.path.join(DIR, "indice.js"), "w").write(js)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--todas", action="store_true")
    a = ap.parse_args(argv)
    os.makedirs(DIR, exist_ok=True)
    cpath = os.path.join(DIR, "creditos.json")
    creditos = json.load(open(cpath)) if os.path.exists(cpath) else {}
    fallas = []
    for grupo, L in LISTA.items():
        for key, nombre, art in L:
            jpg = os.path.join(DIR, key + ".jpg")
            if os.path.exists(jpg) and key in creditos and not a.todas:
                continue
            try:
                cands, pagina = url_foto(art)
                src, datos = bajar(cands)
                im = recortar(datos)
                im.save(jpg, quality=90)
                creditos[key] = {"nombre": nombre, "grupo": grupo, "foto": src, "articulo": pagina, "color": color_de(im)}
                print(f"✓ {key}  {src}")
                time.sleep(1.0)
            except Exception as e:  # una foto que falla no frena las demás
                fallas.append(f"{key}: {e}")
                print(f"✗ {key}: {e}", file=sys.stderr)
    json.dump(creditos, open(cpath, "w"), ensure_ascii=False, indent=1)
    indice(creditos)
    print(f"{len(creditos)} fotos listas, {len(fallas)} fallas")
    return 0 if creditos else 1


if __name__ == "__main__":
    sys.exit(main())
