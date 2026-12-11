"""Control de calidad de un MP4 terminado. Si algo falla, el video no se sube.
Revisa: cantidad de cuadros, 6 cuadros no negros, que haya movimiento (nada congelado),
loudness en -14 LUFS, sin clipping, que haya sonido. Deja la hoja de 6 cuadros al lado del MP4."""
import re
import subprocess
import numpy as np
from sistema.comun import config, sh


def ebur(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    s = r.stderr[r.stderr.rfind("Summary:"):]
    def val(k):
        i = s.find(k)
        try:
            return float(s[i + len(k):].split()[0]) if i >= 0 else None
        except ValueError:
            return None
    return {"lufs": val("I:"), "true_peak_dbfs": val("Peak:")}


def cuadro(mp4, t, w=108, h=192):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", mp4, "-frames:v", "1", "-vf", f"scale={w}:{h},format=gray",
                          "-f", "rawvideo", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8)
    return a.astype(float) if a.size == w * h else np.zeros(w * h)


def seis_cuadros(mp4, dur, png):
    tiempos = [0.05, dur * .2, dur * .4, dur * .6, dur * .86, dur - 0.1]
    ins = sum((["-ss", f"{t:.2f}", "-i", mp4] for t in tiempos), [])
    f = "".join(f"[{i}:v]scale=360:-1,trim=end_frame=1[v{i}];" for i in range(6))
    f += "".join(f"[v{i}]" for i in range(6)) + "hstack=inputs=6"
    sh(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", f, "-frames:v", "1", png])
    return [round(t, 2) for t in tiempos]


def revisar(mp4, dur, fps=60):
    c = config()["qc"]
    png = mp4[:-4] + "_6cuadros.png"
    tiempos = seis_cuadros(mp4, dur, png)
    brillo, mov = [], []
    for t in tiempos:
        a, b = cuadro(mp4, max(0, t - 0.1)), cuadro(mp4, t)
        brillo.append(round(float(b.mean()), 1))
        mov.append(round(float(np.abs(a - b).mean()), 2))
    loud = ebur(mp4)
    n = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries",
                        "stream=nb_read_packets", "-of", "default=nw=1:nk=1", mp4], capture_output=True, text=True).stdout
    n = int((re.findall(r"\d+", n) or [0])[0])  # tolera "180", "180," o líneas extra según la versión de ffprobe
    qc = {
        "cuadros_completos": n == round(dur * fps),
        "no_negro": all(x > c["brillo_min"] for x in brillo),
        "en_movimiento": sum(m >= c["movimiento_min"] for m in mov) >= 4,
        "con_sonido": loud["lufs"] is not None and loud["lufs"] > -40,
        "sin_clipping": loud["true_peak_dbfs"] is not None and loud["true_peak_dbfs"] <= c["pico_max_dbtp"],
        "lufs_ok": loud["lufs"] is not None and abs(loud["lufs"] - c["lufs"]) <= c["tolerancia_lufs"],
    }
    vara = None
    if dur >= 10:                                   # los clips de prueba de 3 s no tienen curva que medir (mínimo viral: 14 s)
        from sistema.vara import puntuar
        vara = puntuar(mp4)
        qc["satisfactorio"] = vara["puntaje"] >= c.get("vara_piso", 0.75)
    return {"seg": dur, "fps": fps, "frames": n, **loud, "cuadros_control": png, "tiempos": tiempos,
            "brillo": brillo, "movimiento": mov, "vara": vara, "qc": qc, "ok": all(qc.values())}
