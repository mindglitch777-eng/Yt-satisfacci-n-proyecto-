"""Comparación continua: original vs recreación.
python3 cmp.py N rec.mp4 [t1 t2 ...]  -> out/cmpN_sheet.png (arriba original, abajo recreación) + métricas"""
import sys, subprocess, numpy as np
from PIL import Image, ImageDraw
import aud

REF = '/home/user/work/ref/r%s.mp4'
def frame(path, t):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', path, '-frames:v', '1', '-vf', 'scale=540:960', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return Image.frombytes('RGB', (540, 960), r) if len(r) == 540 * 960 * 3 else Image.new('RGB', (540, 960))

def main():
    n, rec = sys.argv[1], sys.argv[2]; ts = [float(x) for x in sys.argv[3:]]
    tw = 216; th = 384; sheet = Image.new('RGB', (tw * len(ts), th * 2 + 20), 'white'); d = ImageDraw.Draw(sheet)
    diffs = []
    for k, t in enumerate(ts):
        a, b = frame(REF % n, t), frame(rec, t)
        A = np.asarray(a.resize((108, 192))).astype(float)[:168, :94]; B = np.asarray(b.resize((108, 192))).astype(float)[:168, :94]
        diffs.append(np.abs(A - B).mean())
        sheet.paste(a.resize((tw, th)), (k * tw, 0)); sheet.paste(b.resize((tw, th)), (k * tw, th + 20))
        d.text((k * tw + 4, th + 4), f'{t:.1f}s  dif {diffs[-1]:.0f}', fill='black')
    sheet.save(f'/home/user/rec/out/cmp{n}_sheet.png')
    print('diferencia media por cuadro (0=igual):', ' '.join(f'{x:.0f}' for x in diffs), '| media', round(float(np.mean(diffs)), 1))
    ar, sr = aud.load(REF % n); br, _ = aud.load(rec)
    oa, ob = aud.onsets(ar, sr), aud.onsets(br, sr)
    print('golpes de sonido: original', len(oa), 'recreación', len(ob))
    def cen(x):
        F = np.abs(np.fft.rfft(x[:sr * 20])); f = np.fft.rfftfreq(len(x[:sr * 20]), 1 / sr); return (F * f).sum() / F.sum()
    print('brillo del sonido (centroide Hz): original', int(cen(ar)), 'recreación', int(cen(br)))
    # coincidencia de golpes (±0,12 s)
    hit = sum(1 for t in oa if any(abs(t - u) < .12 for u in ob)); print('golpes del original que coinciden:', hit, '/', len(oa))

if __name__ == '__main__': main()
