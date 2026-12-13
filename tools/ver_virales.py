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
Si YouTube bloquea la descarga, prueba otros clientes y deja el motivo en info.json.
"""
import argparse, json, os, re, subprocess, sys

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
    json.dump(info, open(os.path.join(carpeta, "info.json"), "w"), ensure_ascii=False, indent=1)
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lista")
    ap.add_argument("--salida", default="reference/virales/vistos")
    a = ap.parse_args()
    ids = [vid_id(l) for l in open(a.lista) if l.strip() and not l.startswith("#")]
    res = [estudiar(v, a.salida) for v in ids]
    for r in res:
        print(("OK " if r["bajado"] else "NO ") + r["id"], r.get("cliente"), r.get("duracion"), r.get("title"),
              "" if r["bajado"] else r["errores"][-1][:200])
    sys.exit(0 if any(r["bajado"] for r in res) else 1)


if __name__ == "__main__":
    main()
