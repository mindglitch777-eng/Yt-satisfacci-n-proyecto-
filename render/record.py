"""Grabador: convierte un formato aprobado (página HTML) en un MP4 1080x1920 a 60 fps con audio a -14 LUFS.

    python -m render.record capas_x2                  -> out/capas_x2_s1.mp4 (+ 6 cuadros de control)
    python -m render.record capas_x2 --seed 7 --fps 60 -o out/x.mp4

Graba con reloj virtual (cuadro a cuadro), así sale exacto aunque el runner sea lento.
No cambia física, tiempos ni diseño: la página se carga tal cual (ver render/recorder.mjs).
Control de calidad: 6 cuadros (no negros), audio sin clipping y loudness en -14 LUFS. Si falla, sale con código 1.
"""
import argparse, json, os, subprocess, sys, time
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def ebur(path_or_args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *path_or_args, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    s = r.stderr[r.stderr.rfind("Summary:"):]
    def val(k):
        i = s.find(k)
        return float(s[i + len(k):].split()[0]) if i >= 0 else None
    return {"lufs": val("I:"), "true_peak_dbfs": val("Peak:")}


def master_audio(raw, dur, out_wav):
    """f32 crudo de la página -> recorte exacto a `dur`, -14 LUFS, pico verdadero <= -1 dBTP."""
    x = np.fromfile(raw, dtype=np.float32).reshape(-1, 2)[: int(round(dur * SR))]
    pre_peak = float(np.abs(x).max()) if len(x) else 0.0
    tmp = out_wav + ".pre.wav"
    run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", tmp], input=x.tobytes())
    # 2 pasadas de loudnorm (lineal) para clavar -14 LUFS sin bombear
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", tmp, "-af", "loudnorm=I=-14:TP=-1:LRA=20:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = json.loads(r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1])
    af = (f"loudnorm=I=-14:TP=-2:LRA=20:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
          f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']},"
          f"alimiter=limit=0.75:level=false,aresample={SR}")
    run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", af, "-ar", str(SR), "-c:a", "pcm_s16le", out_wav])
    os.remove(tmp)
    return pre_peak


def six_frames(mp4, dur, out_png):
    times = [0.05, dur * .2, dur * .4, dur * .6, dur * .86, dur - 0.1]
    ins = sum((["-ss", f"{t:.2f}", "-i", mp4] for t in times), [])
    f = "".join(f"[{i}:v]scale=360:-1,trim=end_frame=1[v{i}];" for i in range(6))
    f += "".join(f"[v{i}]" for i in range(6)) + "hstack=inputs=6"
    run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", f, "-frames:v", "1", out_png])
    # brillo medio de cada cuadro (control "no negro")
    lum = []
    for t in times:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", mp4, "-frames:v", "1", "-vf", "scale=108:192,format=gray",
                              "-f", "rawvideo", "-"], capture_output=True).stdout
        lum.append(round(float(np.frombuffer(raw, np.uint8).mean()), 1))
    return [round(t, 2) for t in times], lum


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fmt")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--dur", type=float, help="por defecto la del formato (formats.json)")
    ap.add_argument("--workers", type=int, default=0, help="0 = un worker por núcleo")
    ap.add_argument("-o", "--out")
    a = ap.parse_args()
    cfg = json.load(open(os.path.join(ROOT, "render", "formats.json")))[a.fmt]
    dur = a.dur or cfg["duration"]
    out = os.path.abspath(a.out or os.path.join(ROOT, "out", f"{a.fmt}_s{a.seed}.mp4"))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    vtmp, araw, wav = out + ".v.mp4", out + ".a.f32", out + ".a.wav"

    t0 = time.time()
    run(["node", os.path.join(ROOT, "render", "recorder.mjs"), os.path.join(ROOT, cfg["html"]), str(dur), str(a.fps),
         str(a.seed), cfg.get("start", "#go"), vtmp, araw, str(a.workers or os.cpu_count())])
    t_rec = time.time() - t0
    pre_peak = master_audio(araw, dur, wav)
    run(["ffmpeg", "-v", "error", "-y", "-i", vtmp, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "192k", "-t", f"{dur}", "-movflags", "+faststart", out])
    for f in (vtmp, araw, wav):
        os.remove(f)

    png = out[:-4] + "_6cuadros.png"
    times, lum = six_frames(out, dur, png)
    loud = ebur(["-i", out])
    nframes = int(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries",
                                  "stream=nb_read_packets", "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip())
    qc = {
        "cuadros": nframes == round(dur * a.fps),
        "no_negro": all(l > 3 for l in lum),
        "sin_clipping": loud["true_peak_dbfs"] is not None and loud["true_peak_dbfs"] <= -0.5,
        "lufs_-14": loud["lufs"] is not None and abs(loud["lufs"] + 14) <= 1.0,
    }
    rep = {"formato": a.fmt, "seed": a.seed, "mp4": out, "seg": dur, "fps": a.fps, "frames": nframes,
           "seg_grabando": round(t_rec, 1), "seg_total": round(time.time() - t0, 1), "pico_crudo": round(pre_peak, 3),
           **loud, "cuadros_control": png, "tiempos": times, "brillo": lum, "qc": qc, "ok": all(qc.values())}
    json.dump(rep, open(out[:-4] + ".json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(rep, indent=1, ensure_ascii=False))
    sys.exit(0 if rep["ok"] else 1)


if __name__ == "__main__":
    main()
