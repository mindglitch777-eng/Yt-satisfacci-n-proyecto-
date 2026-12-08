"""VARA DE SATISFACCIÓN: ¿este video se comporta como los virales del nicho? Sin IA: solo números.

Mide en el MP4 lo que hace "satisfying" a un Short de física y lo compara con los rangos medidos en
los virales de referencia (reference/videos/raw) y en los videos del canal que ya funcionan (videos/):

  mov_inicio     movimiento en el primer segundo (hook: algo ya se mueve en el frame 1)
  eventos_seg    golpes/sonidos por segundo (ritmo: ni vacío ni ruido)
  escalada       correlación tiempo↔energía (la tensión sube hacia el final)
  climax_rel     dónde cae el pico de energía (0 = inicio, 1 = final)
  hueco_max_s    tramo más largo sin movimiento NI sonido (aburrimiento)
  relleno        brillo del último tercio − primer tercio (acumulación visual: se llena, crece)
  variedad_ritmo coeficiente de variación de los intervalos entre golpes (ritmo vivo, no metrónomo muerto)

    python -m sistema.vara --calibrar        # mide referencias y escribe sistema/vara_ref.json
    python -m sistema.vara VIDEO.mp4         # puntaje + qué métrica falla
"""
import argparse, glob, json, os, subprocess, sys
import numpy as np
from sistema.comun import P, guardar, leer

REF = P("sistema", "vara_ref.json")
FPS, W, H, SR, HOP = 10, 54, 96, 11025, 256
PESOS = {"mov_inicio": 1.5, "eventos_seg": 1.0, "escalada": 1.2, "climax_rel": 1.0,
         "hueco_max_s": 1.5, "relleno": 0.6, "variedad_ritmo": 0.6}


def _video(mp4):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-vf", f"fps={FPS},scale={W}:{H},format=gray",
                          "-f", "rawvideo", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)


def _audio(mp4):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-vn", "-ac", "1", "-ar", str(SR),
                          "-f", "s16le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def _onsets(a):
    """Picos de flujo espectral → tiempos (s) de golpes. Robusto a miles de choques (agrupa a 40 ms)."""
    n = 1024
    if len(a) < n * 2:
        return np.array([]), np.zeros(1)
    fr = np.lib.stride_tricks.sliding_window_view(a, n)[::HOP] * np.hanning(n)
    mag = np.log1p(np.abs(np.fft.rfft(fr, axis=1)) * 10)
    flux = np.maximum(np.diff(mag, axis=0), 0).sum(1)
    med = np.median(flux); mad = np.median(np.abs(flux - med)) + 1e-9
    thr = med + 4 * mad
    pk = np.where((flux[1:-1] > thr) & (flux[1:-1] >= flux[:-2]) & (flux[1:-1] >= flux[2:]))[0] + 1
    t, out, last = pk * HOP / SR, [], -1
    for x in t:
        if x - last >= 0.04:
            out.append(x); last = x
    rms = np.sqrt((fr ** 2).mean(1))
    return np.array(out), rms


def _suave(x, k):
    k = max(1, int(k))
    return np.convolve(x, np.ones(k) / k, mode="same") if len(x) > k else x


def medir(mp4):
    v, a = _video(mp4), _audio(mp4)
    if len(v) < FPS * 3:
        raise ValueError(f"video demasiado corto o ilegible: {mp4}")
    dur = len(v) / FPS
    mov = np.r_[0, np.abs(np.diff(v, axis=0)).mean((1, 2))]
    on, rms = _onsets(a)
    # energía por segundo = golpes/s normalizado + movimiento normalizado + volumen normalizado
    seg = int(dur)
    golpes = np.histogram(on, bins=seg, range=(0, seg))[0].astype(float)
    mov_s = np.array([mov[i * FPS:(i + 1) * FPS].mean() for i in range(seg)])
    rms_t = np.arange(len(rms)) * HOP / SR
    vol_s = np.array([rms[(rms_t >= i) & (rms_t < i + 1)].mean() if ((rms_t >= i) & (rms_t < i + 1)).any() else 0
                      for i in range(seg)])
    norm = lambda x: x / (x.max() + 1e-9)
    energia = _suave(norm(golpes) + norm(mov_s) + norm(vol_s), 3)
    util = energia[: max(3, int(seg * 0.9))]  # el final (explosión/CTA) no cuenta para la escalada
    escalada = float(np.corrcoef(np.arange(len(util)), util)[0, 1]) if util.std() > 0 else 0.0
    # huecos: cuadros sin movimiento y sin golpe cercano
    quieto = mov < max(0.15, np.percentile(mov, 20) * 0.5)
    t = np.arange(len(v)) / FPS
    if len(on):
        cerca = np.abs(t[:, None] - on[None, :]).min(1) < 0.35
        quieto &= ~cerca
    hueco, run = 0, 0
    for q in quieto:
        run = run + 1 if q else 0; hueco = max(hueco, run)
    brillo = v.mean((1, 2)); ter = len(brillo) // 3
    inter = np.diff(on) if len(on) > 2 else np.array([1.0])
    return {
        "dur": round(dur, 1),
        "mov_inicio": round(float(mov[1:FPS + 1].mean()), 2),
        "eventos_seg": round(len(on) / dur, 2),
        "escalada": round(escalada, 2),
        "climax_rel": round(float(np.argmax(energia) + 0.5) / seg, 2),
        "hueco_max_s": round(hueco / FPS, 1),
        "relleno": round(float(brillo[-ter:].mean() - brillo[:ter].mean()), 1),
        "variedad_ritmo": round(float(inter.std() / (inter.mean() + 1e-9)), 2),
    }


def calibrar(carpetas=("reference/videos/raw", "videos")):
    vids = sorted(f for c in carpetas for f in glob.glob(P(c, "**", "*.mp4"), recursive=True))
    medidas = {}
    for f in vids:
        try:
            medidas[os.path.relpath(f, P())] = medir(f)
            print(f"  {os.path.basename(f)}: {medidas[os.path.relpath(f, P())]}")
        except Exception as e:
            print(f"  ⚠️ {f}: {e}")
    rangos = {}
    for m in PESOS:
        x = np.array([d[m] for d in medidas.values()])
        lo, hi = np.percentile(x, 10), np.percentile(x, 90)
        pad = max((hi - lo) * 0.15, 1e-3)
        rangos[m] = [round(float(lo - pad), 2), round(float(hi + pad), 2)]
    # hueco y mov_inicio son de un solo lado: más movimiento al inicio y menos hueco nunca es malo
    rangos["mov_inicio"] = [round(float(np.percentile([d["mov_inicio"] for d in medidas.values()], 10)) * 0.7, 2), 1e9]
    rangos["hueco_max_s"][0] = 0
    ref = {"_doc": "Rangos p10–p90 (+15%) medidos por sistema/vara.py --calibrar. No editar a mano.",
           "rangos": rangos, "medidas": medidas}
    return recalcular(ref)


def recalcular(ref):
    """Puntajes y umbral desde las medidas guardadas (sin volver a medir los videos)."""
    ref["puntajes_ref"] = {k: puntuar_medidas(d, ref)["puntaje"] for k, d in ref["medidas"].items()}
    ps = sorted(ref["puntajes_ref"].values())
    # umbral: lo que supera el 90% de los videos que YA funcionan (nunca más exigente que la referencia misma)
    ref["umbral"] = round(float(np.percentile(ps, 10)) - 0.02, 2)
    guardar(REF, ref)
    return ref


def puntuar_medidas(m, ref=None):
    ref = ref or leer(REF)
    if not ref:
        return {"puntaje": 1.0, "fallas": [], "sin_calibrar": True}
    tot = pts = 0.0
    fallas = []
    for k, w in PESOS.items():
        lo, hi = ref["rangos"][k]
        x = m[k]
        if lo <= x <= hi:
            s = 1.0
        else:
            ancho = max(hi - lo, 1e-3) if hi < 1e8 else max(abs(lo), 1)
            s = max(0.0, 0.6 - (lo - x if x < lo else x - hi) / (ancho * 0.5))  # fuera de rango = como mucho 0.6
            fallas.append(f"{k}={x} (viral: {lo}–{hi if hi < 1e8 else '∞'})")
        tot += w; pts += w * s
    return {"puntaje": round(pts / tot, 2), "fallas": fallas}


def puntuar(mp4):
    m = medir(mp4)
    r = puntuar_medidas(m)
    r["medidas"] = m
    ref = leer(REF, {})
    r["umbral"] = ref.get("umbral", 0)
    r["ok"] = r["puntaje"] >= r["umbral"]
    return r


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mp4", nargs="*")
    ap.add_argument("--calibrar", action="store_true")
    a = ap.parse_args()
    if a.calibrar:
        r = calibrar()
        print(json.dumps({"rangos": r["rangos"], "umbral": r["umbral"]}, indent=1))
    for f in a.mp4:
        print(f, json.dumps(puntuar(f), ensure_ascii=False))
    if not a.calibrar and not a.mp4:
        ap.print_help(); sys.exit(1)
