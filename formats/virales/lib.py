"""Base común de las recreaciones: lienzo 1080x1920 (se reduce a 540x960 para comparar = antialias),
textos Inter, brillo (glow), cámara (zoom por recorte) y sintetizador suave (senos, campanitas, golpes graves).
Todo determinista: la semilla y los genes salen del genoma."""
import math, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H = 1080, 1920
import glob, os
_fc = {}
def _ruta(nombre):
    for d in ('/usr/share/fonts/opentype/inter/', '/usr/share/fonts/truetype/inter/', '/usr/share/fonts/inter/'):
        if os.path.exists(d + nombre): return d + nombre
    hits = glob.glob('/usr/share/fonts/**/' + nombre, recursive=True) or glob.glob('/usr/share/fonts/**/Inter*' + nombre.split('-')[-1].replace('.otf', '') + '*', recursive=True)
    if hits: return hits[0]
    return subprocess.run(['fc-match', '-f', '%{file}', 'Inter:' + nombre.split('-')[-1].replace('.otf', '').lower()], capture_output=True, text=True).stdout
def font(px, w='Black'):
    k = (int(px), w)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(_ruta(('InterDisplay-' if w.startswith('D') else 'Inter-') + w.lstrip('D') + '.otf'), max(1, int(px)))
    return _fc[k]

def hexc(h, a=255):
    h = h.lstrip('#'); return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)

def mix(c1, c2, u):
    return tuple(int(round(a + (b - a) * u)) for a, b in zip(c1, c2))

def hsv(h, s=1, v=1, a=255):
    import colorsys
    r, g, b = colorsys.hsv_to_rgb(h % 1, s, v); return (int(r * 255), int(g * 255), int(b * 255), a)

def sm(a, b, x):
    u = min(1, max(0, (x - a) / (b - a))) if b != a else float(x >= a); return u * u * (3 - 2 * u)

def text(d, xy, s, f, fill, anchor='mm', stroke=0, sfill=None):
    d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)

def rrect(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle([round(v) for v in box], radius=round(r), fill=fill, outline=outline, width=round(width))

def glow(img, layer, radius=18, gain=1.6):
    """Suma un brillo: desenfoca `layer` (RGBA) a 1/4 de resolución y lo suma en modo screen."""
    sw, sh = layer.size
    small = layer.resize((sw // 4, sh // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(radius / 4))
    g = small.resize((sw, sh), Image.BILINEAR)
    a = np.asarray(g).astype(np.float32)
    rgb = a[..., :3] * (a[..., 3:4] / 255.0) * gain
    base = np.asarray(img.convert('RGB')).astype(np.float32)
    out = 255 - (255 - base) * (255 - np.clip(rgb, 0, 255)) / 255
    return Image.fromarray(out.astype(np.uint8)).convert('RGBA')

def camera(img, z, cx, cy):
    """Zoom z>=1 alrededor de (cx, cy) en coordenadas del lienzo."""
    if abs(z - 1) < 1e-3: return img
    w, h = W / z, H / z
    x0 = min(max(cx - w / 2, 0), W - w); y0 = min(max(cy - h / 2, 0), H - h)
    return img.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h))

def render(frame_fn, dur, out, audio=None, fps=30, size=(540, 960), sr=48000):
    """frame_fn(t) -> PIL RGBA 1080x1920. audio: np.float32 estéreo (n,2) o None."""
    n = int(round(dur * fps))
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{size[0]}x{size[1]}', '-r', str(fps), '-i', '-']
    tmpa = None
    if audio is not None:
        tmpa = out + '.wav'; write_wav(tmpa, audio, sr); cmd += ['-i', tmpa, '-c:a', 'aac', '-b:a', '160k', '-shortest']
    cmd += ['-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', '-preset', 'veryfast', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        im = frame_fn(i / fps).convert('RGB')
        if im.size != size: im = im.resize(size, Image.LANCZOS)
        p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait()

# ---------------- audio ----------------
SR = 48000
def buf(dur): return np.zeros(int(dur * SR) + SR, np.float32)

def add(b, t, x, gain=1.0):
    i = int(t * SR)
    if i >= len(b) or i < 0: return
    x = x[:len(b) - i]; b[i:i + len(x)] += x * gain

def env(n, a=0.004, d=0.3):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)

def ping(f, dur=0.6, d=0.25, harm=(1, .35, .12), a=0.003):
    """Campanita/seno suave con armónicos."""
    n = int(dur * SR); t = np.arange(n) / SR
    x = sum(h * np.sin(2 * np.pi * f * (k + 1) * t) * np.exp(-t * (k + 1) * 0.6 / d) for k, h in enumerate(harm))
    return (x * env(n, a, d * 2)).astype(np.float32)

def bell(f, dur=1.2, d=0.5):
    n = int(dur * SR); t = np.arange(n) / SR
    x = np.sin(2*np.pi*f*t) + .5*np.sin(2*np.pi*f*2.76*t)*np.exp(-t*4) + .25*np.sin(2*np.pi*f*5.4*t)*np.exp(-t*9)
    return (x * env(n, .002, d)).astype(np.float32)

def thump(f=90, dur=0.5, d=0.12, drop=0.5):
    """Golpe grave: seno con caída de tono."""
    n = int(dur * SR); t = np.arange(n) / SR
    ph = 2 * np.pi * np.cumsum(f * (1 + drop * np.exp(-t * 30))) / SR
    return (np.sin(ph) * env(n, .002, d)).astype(np.float32)

def knock(f=200, d=0.05):
    n = int(0.25 * SR); t = np.arange(n) / SR
    x = np.sin(2*np.pi*f*t) + .6*np.sin(2*np.pi*f*2.3*t) + .3*np.sin(2*np.pi*f*4.1*t)
    return (x * env(n, .001, d)).astype(np.float32)

def glass(rng, n_part=9, dur=0.9):
    """Vidrio que se rompe sin ruido: racimo de campanitas agudas desfasadas."""
    out = np.zeros(int(dur * SR), np.float32)
    for k in range(n_part):
        f = rng.uniform(2200, 4200); t0 = rng.uniform(0, .25)
        x = ping(f, dur - t0, rng.uniform(.04, .12), (1, .2)); i = int(t0 * SR)
        out[i:i + len(x)] += x[:len(out) - i] * rng.uniform(.3, .7)
    return out

def pop(f=520, d=0.07):
    n = int(0.3 * SR); t = np.arange(n) / SR
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.8 * np.exp(-t * 60))) / SR
    return (np.sin(ph) * env(n, .001, d)).astype(np.float32)

def finish(b, room=0.18, lufs_gain=0.35):
    """Sala corta (ecos amortiguados, sin ruido) + suave saturación + estéreo."""
    y = b.copy()
    for dl, g in ((0.031, .5), (0.047, .4), (0.071, .3), (0.113, .22), (0.167, .15)):
        i = int(dl * SR); y[i:] += b[:-i] * g * room / 0.18 * .6
    # paso bajo suave (menos agudos y siseo)
    k = np.exp(-np.arange(6) / 1.5); k /= k.sum()
    y = np.convolve(y, k, 'same')
    pk = np.abs(y).max() or 1
    y = np.tanh(y / pk * 1.2) * 0.85
    return np.stack([y, np.roll(y, 9)], 1).astype(np.float32)

def write_wav(path, x, sr=SR):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(sr), '-ac', '2', '-i', '-', path], input=x.astype(np.float32).tobytes(), check=True)

NOTE = lambda m: 440 * 2 ** ((m - 69) / 12)
