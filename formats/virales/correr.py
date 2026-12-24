"""Grabador de los formatos virales en Python (los recreados de grabaciones del usuario, 23/12/2026).

    python formats/virales/correr.py trabajo.json

Lo llama render/record.py cuando el "html" del formato en el catálogo es un .py. Mismo contrato que render/recorder.mjs:
recibe {html, dur, fps, seed, genoma, video, audio, eventos, workers} y deja
  video   MP4 1080x1920 sin audio, a `fps`
  audio   f32 estéreo crudo a 48 kHz (el master a -14 LUFS lo hace record.py)
  eventos JSON con {t, tipo: hud|evento|final, ...} (lo usa el QC viral, ver sistema/ficha.py)
Los genes de página (window.__GENOME en las páginas HTML) llegan acá como VIRAL_GEN y cada formato los lee en GEN.
Determinista: misma semilla y genes = mismos cuadros. Se graba en paralelo por tramos (un proceso por núcleo)."""
import importlib, json, multiprocessing as mp, os, subprocess, sys, tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
M = None


def _parte(args):
    a, b, fps, out = args
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{M.W}x{M.H}', '-r', str(fps), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for i in range(a, b):
        p.stdin.write(M.frame(i / fps).convert('RGB').tobytes())
    p.stdin.close()
    return p.wait()


def main():
    global M
    J = json.load(open(sys.argv[1]))
    os.environ['VIRAL_GEN'] = json.dumps({**(J.get('genoma') or {}), 'seed': J.get('seed', 1)})
    sys.path.insert(0, AQUI)
    M = importlib.import_module(os.path.splitext(os.path.basename(J['html']))[0])
    if hasattr(M, 'preparar'):
        M.preparar()
    fps, dur = int(J.get('fps', 60)), float(J['dur'])
    n = int(round(dur * fps)); wk = max(1, min(int(J.get('workers') or os.cpu_count()), 8))
    cortes = [round(n * k / wk) for k in range(wk + 1)]
    with tempfile.TemporaryDirectory() as td:
        partes = [(cortes[k], cortes[k + 1], fps, os.path.join(td, f'p{k}.mp4')) for k in range(wk) if cortes[k + 1] > cortes[k]]
        with mp.get_context('fork').Pool(len(partes)) as pool:
            if any(pool.map(_parte, partes)):
                sys.exit('falló ffmpeg en un tramo')
        lista = os.path.join(td, 'lista.txt')
        open(lista, 'w').write(''.join(f"file '{p[3]}'\n" for p in partes))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lista, '-c', 'copy', J['video']], check=True)
    a = M.audio()[: int(round(dur * M.SR))]
    a.astype('float32').tofile(J['audio'])
    json.dump(M.eventos(), open(J['eventos'], 'w'))


if __name__ == '__main__':
    main()
