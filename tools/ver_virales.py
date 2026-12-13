"""OJOS SOBRE LOS VIRALES: baja un Short y lo desarma para estudiarlo.

    python -m tools.ver_virales research/ver_virales.txt [--salida reference/virales/vistos]

Por cada video deja en <salida>/<id>/:
  video.mp4            el original (no se commitea: queda en el artifact del workflow)
  hoja_1s.png          1 cuadro por segundo con la marca de tiempo
  inicio_0-3s.png      los primeros 3 s a 8 cuadros por segundo (el gancho, cuadro a cuadro)
  final.png            los últimos 3 s a 8 cuadros por segundo (el pago y si hace loop)
  cuadros/             PNG sueltos cada 0,25 s (para medir posiciones, colores, tamaños)
  sonido.json          golpes por segundo, brillo y volumen (tools.refstudy)
  info.json            título, canal, vistas, duración, fps, resolución y cómo se bajó
Si YouTube bloquea la descarga (pasa en los servidores de GitHub: "confirmá que no sos un bot"):
  miniaturas.png       portada + los 3 cuadros automáticos de YouTube (25 %, 50 %, 75 %)
  gemini.json          Gemini mira el video entero desde YouTube (5 cuadros por segundo + sonido) y devuelve
                       una línea de tiempo medida: gancho, arena, contador, eventos con su segundo, sonido y final.
                       Necesita el secreto GEMINI_API_KEY en el repo.
"""
import argparse, json, os, re, subprocess, sys, urllib.request

CLIENTES = [None, "android", "ios", "tv", "web_safari", "mweb"]


def vid_id(s):
    m = re.search(r"(?:shorts/|v=|youtu\.be/)([\w-]{11})", s)
    return m.group(1) if m else s.strip()


def bajar(vid, carpeta):
    url = f"https://www.youtube.com/shorts/{vid}"
    errores = []
    for c in CLIENTES:
        cmd = ["yt-dlp", "-q", "--no-warnings", "-f", "bv*[height<=1920]+ba/b", "--merge-output-format", "mp4",
               "--write-info-json", "-o", os.path.join(carpeta, "video.%(ext)s"), url]
        if c:
            cmd[1:1] = ["--extractor-args", f"youtube:player_client={c}"]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        mp4 = os.path.join(carpeta, "video.mp4")
        if r.returncode == 0 and os.path.exists(mp4):
            return mp4, c or "default", errores
        errores.append(f"{c or 'default'}: {(r.stderr or r.stdout).strip()[-300:]}")
    return None, None, errores


def ff(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)


def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def hoja(mp4, out, desde, hasta, fps, cols=6, ancho=200):
    n = max(1, int((hasta - desde) * fps))
    filas = (n + cols - 1) // cols
    vf = (f"fps={fps},scale={ancho}:-1,drawtext=text='%{{pts\\:hms}}':x=4:y=4:fontsize=16:fontcolor=yellow:"
          f"box=1:boxcolor=black@0.6,tile={cols}x{filas}")
    ff("-ss", f"{desde:.2f}", "-t", f"{hasta - desde:.2f}", "-i", mp4, "-vf", vf, "-frames:v", "1", out)


def estudiar(vid, salida):
    carpeta = os.path.join(salida, vid)
    os.makedirs(carpeta, exist_ok=True)
    mp4, cliente, errores = bajar(vid, carpeta)
    info = {"id": vid, "url": f"https://www.youtube.com/shorts/{vid}", "bajado": bool(mp4), "cliente": cliente,
            "errores": errores}
    if mp4:
        meta_p = os.path.join(carpeta, "video.info.json")
        if os.path.exists(meta_p):
            m = json.load(open(meta_p))
            info.update({k: m.get(k) for k in ("title", "channel", "channel_follower_count", "view_count",
                                               "like_count", "comment_count", "upload_date", "fps", "width", "height")})
            os.remove(meta_p)
        d = dur(mp4)
        info["duracion"] = round(d, 2)
        hoja(mp4, os.path.join(carpeta, "hoja_1s.png"), 0, d, 1)
        hoja(mp4, os.path.join(carpeta, "inicio_0-3s.png"), 0, min(3, d), 8, cols=8, ancho=160)
        hoja(mp4, os.path.join(carpeta, "final.png"), max(0, d - 3), d, 8, cols=8, ancho=160)
        os.makedirs(os.path.join(carpeta, "cuadros"), exist_ok=True)
        ff("-i", mp4, "-vf", "fps=4,scale=540:-1", os.path.join(carpeta, "cuadros", "c%03d.png"))
        try:
            from tools.refstudy import sound
            json.dump(sound(mp4), open(os.path.join(carpeta, "sonido.json"), "w"), indent=1)
        except Exception as e:
            info["sonido_error"] = repr(e)[:200]
    else:
        info["miniaturas"] = miniaturas(vid, carpeta)
    if os.environ.get("GEMINI_API_KEY") and (not mp4 or os.environ.get("GEMINI_SIEMPRE")):
        try:
            g = gemini(vid)
            json.dump(g, open(os.path.join(carpeta, "gemini.json"), "w"), ensure_ascii=False, indent=1)
            info["gemini"] = True
        except Exception as e:
            info["gemini_error"] = repr(e)[:300]
    json.dump(info, open(os.path.join(carpeta, "info.json"), "w"), ensure_ascii=False, indent=1)
    return info


def miniaturas(vid, carpeta):
    """Portada + 3 cuadros automáticos (i.ytimg.com no pide verificación)."""
    hechos = []
    for n in ("oardefault", "hq1", "hq2", "hq3"):
        dst = os.path.join(carpeta, f"{n}.jpg")
        r = subprocess.run(["curl", "-sf", "-o", dst, f"https://i.ytimg.com/vi/{vid}/{n}.jpg"])
        if r.returncode == 0 and os.path.getsize(dst) > 2000:
            hechos.append(dst)
        elif os.path.exists(dst):
            os.remove(dst)
    if hechos:
        try:
            from PIL import Image
            ims = []
            for f in hechos:
                im = Image.open(f).convert("RGB")
                if im.width > im.height:                      # hqN viene 480x360 con barras: recorto el 9:16 del centro
                    w = int(im.height * 9 / 16); x = (im.width - w) // 2
                    im = im.crop((x, 0, x + w, im.height))
                ims.append(im.resize((360, 640)))
            hoja_ = Image.new("RGB", (370 * len(ims), 640), "black")
            for i, im in enumerate(ims):
                hoja_.paste(im, (i * 370, 0))
            hoja_.save(os.path.join(carpeta, "miniaturas.png"))
            for f in hechos:
                os.remove(f)
        except Exception:
            pass
    return len(hechos)


PROMPT = """Sos analista de Shorts virales de física "satisfying". Mirá el video entero (imagen y sonido) y devolvé SOLO JSON:
{"duracion_s": n, "fondo": "color hex", "arena": {"forma": "...", "ancho_pct": n, "borde": "..."},
 "gancho": {"linea1": "texto exacto", "linea2": "texto exacto", "palabras_resaltadas": [{"palabra": "...", "color": "hex"}], "posicion_pct_alto": n},
 "contador": {"texto_ejemplo": "...", "tiene_meta": bool, "posicion_pct_alto": n},
 "mecanica": "reglas exactas: qué choca con qué, qué se multiplica/rompe/elimina y cuánto",
 "linea_de_tiempo": [{"t": segundos, "que_pasa": "...", "cantidad_en_pantalla": n}],   // al menos 1 punto por segundo
 "primer_evento_s": n, "climax_s": n, "camara": "fija/zoom/paneo con tiempos",
 "sonido": {"que_suena": "...", "musica": bool, "como_cambia": "..."},
 "final": {"t": n, "texto": "...", "hace_loop": bool},
 "por_que_se_queda_la_gente": ["razón concreta 1", "razón 2", "razón 3"]}
Medí, no supongas: tiempos en segundos con 1 decimal, textos copiados tal cual."""


def gemini(vid):
    modelo = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
    cuerpo = {"contents": [{"parts": [
        {"fileData": {"fileUri": f"https://www.youtube.com/watch?v={vid}"}, "videoMetadata": {"fps": 5}},
        {"text": PROMPT}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2}}
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent",
        data=json.dumps(cuerpo).encode(), headers={"Content-Type": "application/json",
                                                     "x-goog-api-key": os.environ["GEMINI_API_KEY"]})
    r = json.load(urllib.request.urlopen(req, timeout=300))
    txt = r["candidates"][0]["content"]["parts"][0]["text"]
    try:
        return json.loads(txt)
    except ValueError:
        return {"texto": txt}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lista")
    ap.add_argument("--salida", default="reference/virales/vistos")
    a = ap.parse_args()
    ids = [vid_id(l) for l in open(a.lista) if l.strip() and not l.startswith("#")]
    res = [estudiar(v, a.salida) for v in ids]
    for r in res:
        print(("OK " if r["bajado"] else "NO ") + r["id"], r.get("cliente"), r.get("duracion"), r.get("title"),
              "" if r["bajado"] else f"miniaturas: {r.get('miniaturas')} · gemini: {r.get('gemini') or r.get('gemini_error', 'sin clave')}")
    sys.exit(0 if any(r["bajado"] or r.get("miniaturas") or r.get("gemini") for r in res) else 1)


if __name__ == "__main__":
    main()
