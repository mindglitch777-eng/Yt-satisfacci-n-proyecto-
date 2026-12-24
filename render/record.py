"""Grabador: convierte un formato aprobado (página HTML) en un MP4 1080x1920 a 60 fps con audio a -14 LUFS.

    python -m render.record capas_x2                       -> out/capas_x2_s1.mp4 + 6 cuadros + informe
    python -m render.record capas_x2 --seed 7 --tono 90 --hook "Can 1 ball break *2048* layers?"
    python -m render.record --genoma genoma.json -o out/x.mp4

Graba con reloj virtual (cuadro a cuadro): sale exacto aunque el runner sea lento.
No cambia física, tiempos ni diseño: la página se carga tal cual (ver render/recorder.mjs).
Lo que sí varía (genes): semilla, tono de color (si el formato lo permite), texto de gancho, perillas del panel
(música sí/no) y window.__GENOME para las páginas que lean genes propios.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile, time
import numpy as np
from sistema.comun import ROOT, catalogo, config, sh
from sistema import qc as QC
from sistema.hook import dibujar

SR = 48000


def master_audio(raw, dur, out_wav, lufs=-14.0):
    """f32 crudo de la página -> recorte exacto a `dur`, -14 LUFS, pico verdadero < -1 dBTP."""
    x = np.fromfile(raw, dtype=np.float32).reshape(-1, 2)[: int(round(dur * SR))]
    if len(x) < int(round(dur * SR)):                       # página sin audio o más corta: completa con silencio
        x = np.vstack([x, np.zeros((int(round(dur * SR)) - len(x), 2), np.float32)])
    pico = float(np.abs(x).max()) if len(x) else 0.0
    tmp = out_wav + ".pre.wav"
    sh(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", tmp], input=x.tobytes())
    if pico < 1e-4:                                         # silencio: no se normaliza (el QC lo marca)
        os.replace(tmp, out_wav)
        return pico
    # ganancia hasta -14 LUFS + limitador; se mide sobre el AAC final (el AAC agrega picos en transitorios secos)
    # y se repite: si el limitador comió volumen se sube la ganancia, si el AAC pasa de -1 dBTP se baja el techo.
    from sistema.qc import ebur
    gan, techo = 0.0, -2.0
    for _ in range(12):
        sh(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af",
            f"volume={gan:.2f}dB,aresample=192000,alimiter=limit={10 ** (techo / 20):.4f}:attack=0.5:release=50:level=false,"
            f"aresample={SR}", "-ar", str(SR), "-c:a", "pcm_s16le", out_wav])
        sh(["ffmpeg", "-v", "error", "-y", "-i", out_wav, "-c:a", "aac", "-b:a", "192k", out_wav + ".m4a"])
        med = ebur(out_wav + ".m4a")
        os.remove(out_wav + ".m4a")
        if med["lufs"] is None:
            break
        ok_l, ok_p = abs(med["lufs"] - lufs) <= 0.4, med["true_peak_dbfs"] <= -1.0
        if ok_l and ok_p:
            break
        if not ok_p:
            techo -= med["true_peak_dbfs"] + 1.2
        # el limitador come parte de cada subida: con picos aislados hay que pasarse un poco para converger
        gan += (lufs - med["lufs"]) * (1.4 if med["lufs"] < lufs else 1.0)
    os.remove(tmp)
    return pico


def hud_cfg(fmt, genoma):
    """Config del HUD viral común (render/hud.js) desde la ficha del formato + los genes de este video."""
    v = fmt.get("viral")
    if not v or not v.get("hud", True):
        return None
    pag = genoma.get("pagina", {})
    g = v["ganchos"][genoma["hook"]] if genoma.get("hook") is not None and genoma["hook"] < len(v["ganchos"]) else v["ganchos"][0]
    meta = pag.get("meta") or v.get("meta")
    return {"l1": pag.get("l1", g[0]), "l2": pag.get("l2", g[1]), "contador": v["contador"], "meta": meta,
            "final": v["final"], "final_color": v.get("final_color", "#4ADE80"), "barra": v.get("barra", False),
            "parte": pag.get("parte"), "pieza": pag.get("pieza"), "proxima": pag.get("proxima"),
            **{k: v[k] for k in ("y1", "y2", "yc", "yl", "fin_cartel_s") if k in v}}


def grabar(genoma, salida, workers=0, fps=60, dur=None):
    """Graba un genoma. Devuelve el informe (con QC). No lanza excepción por QC: mirar informe['ok']."""
    fmt = catalogo()[genoma["formato"]]
    dur = dur or fmt["duracion"]
    salida = os.path.abspath(salida)
    os.makedirs(os.path.dirname(salida), exist_ok=True)
    t0 = time.time()
    with tempfile.TemporaryDirectory() as td:
        overlay = None
        if genoma.get("hook_texto") and fmt.get("hook_zona"):
            overlay = os.path.join(td, "hook.png")
            dibujar(genoma["hook_texto"], fmt["hook_zona"], overlay, genoma.get("acento", 0))
        trabajo = {"html": os.path.join(ROOT, fmt["html"]), "dur": dur, "fps": fps, "seed": genoma.get("seed", 1),
                   "inicio": fmt.get("inicio", "#go"), "controles": genoma.get("controles", {}),
                   "genoma": genoma.get("pagina", {}), "video": os.path.join(td, "v.mp4"), "audio": os.path.join(td, "a.f32"),
                   "eventos": os.path.join(td, "ev.json"), "workers": workers or os.cpu_count(),
                   "filtro": f"hue=h={genoma['tono']}" if genoma.get("tono") and fmt.get("tono_ok") else None,
                   "overlay": overlay, "velocidad": fmt.get("velocidad", 1), "hud": hud_cfg(fmt, genoma)}
        jf = os.path.join(td, "trabajo.json")
        json.dump(trabajo, open(jf, "w"))
        if fmt["html"].endswith(".py"):     # formatos virales en Python (formats/virales): mismo contrato que el grabador JS
            r = subprocess.run([sys.executable, os.path.join(ROOT, "formats", "virales", "correr.py"), jf], stderr=subprocess.PIPE, text=True)
        else:
            r = subprocess.run(["node", os.path.join(ROOT, "render", "recorder.mjs"), jf], stderr=subprocess.PIPE, text=True)
        sys.stderr.write(r.stderr)
        errores_pagina = r.returncode == 3
        if r.returncode not in (0, 3):
            return {"ok": False, "error": "el grabador falló", "detalle": r.stderr[-800:], "genoma": genoma}
        t_rec = time.time() - t0
        wav = os.path.join(td, "a.wav")
        pico = master_audio(trabajo["audio"], dur, wav, config()["qc"]["lufs"])
        sh(["ffmpeg", "-v", "error", "-y", "-i", trabajo["video"], "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-t", f"{dur}", "-movflags", "+faststart", salida])
        eventos = json.load(open(trabajo["eventos"])) if os.path.exists(trabajo["eventos"]) else []
        # cámara (gen `camara`): zoom por eventos / deriva / respiración, común a todos los formatos
        from render.camara import filtro as filtro_camara
        fc = filtro_camara(genoma.get("camara") or "fija", eventos, dur)
        if fc:
            tmp = os.path.join(td, "cam.mp4")
            sh(["ffmpeg", "-v", "error", "-y", "-i", salida, "-vf", fc, "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
                "-pix_fmt", "yuv420p", "-r", str(fps), "-c:a", "copy", "-movflags", "+faststart", tmp])
            shutil.move(tmp, salida)          # td puede estar en otro disco
    inf = QC.revisar(salida, dur, fps)
    modo = config()["qc"].get("virales", {}).get("modo", "estricto")
    if (modo == "estricto" or fmt.get("viral")) and dur > 5:  # reglas virales (sección D, ver sistema/ficha.py);
                                                             # los clips de prueba de 3 s solo prueban la tubería
        from sistema import ficha
        qv, extra, notas = ficha.revisar(salida, dur, genoma["formato"], fmt, eventos)
        inf["qc"].update(qv)
        inf.update(extra)
        inf["notas_virales"] = notas
        inf["ok"] = all(inf["qc"].values())
    inf.update({"genoma": genoma, "mp4": salida, "seg_grabando": round(t_rec, 1), "seg_total": round(time.time() - t0, 1),
                "pico_crudo": round(pico, 3), "eventos": eventos[:500]})
    if errores_pagina:
        inf["qc"]["pagina_sin_errores"] = False
        inf["ok"] = False
    json.dump(inf, open(salida[:-4] + ".json", "w"), indent=1, ensure_ascii=False)
    return inf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fmt", nargs="?")
    ap.add_argument("--genoma", help="archivo JSON con el genoma completo")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--tono", type=int, default=0)
    ap.add_argument("--hook")
    ap.add_argument("--sin-musica", action="store_true")
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--dur", type=float, help="por defecto la del formato (catalogo.json)")
    ap.add_argument("--workers", type=int, default=0, help="0 = un worker por núcleo")
    ap.add_argument("-o", "--out")
    a = ap.parse_args()
    if a.genoma:
        g = json.load(open(a.genoma))
    else:
        g = {"formato": a.fmt, "seed": a.seed, "tono": a.tono, "hook_texto": a.hook,
             "controles": {"mus": False} if a.sin_musica else {}}
    out = a.out or os.path.join(ROOT, "out", f"{g['formato']}_s{g['seed']}.mp4")
    inf = grabar(g, out, a.workers, a.fps, a.dur)
    print(json.dumps({k: v for k, v in inf.items() if k != "eventos"}, indent=1, ensure_ascii=False))
    sys.exit(0 if inf.get("ok") else 1)


if __name__ == "__main__":
    main()
