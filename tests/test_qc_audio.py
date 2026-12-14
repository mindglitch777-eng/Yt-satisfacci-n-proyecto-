"""Control de calidad y master de audio sobre videos generados con ffmpeg (rotos a propósito y uno sano)."""
import subprocess
import numpy as np
import pytest
from render.record import master_audio
from sistema.qc import ebur, revisar

DUR, FPS = 3.0, 30


def video(tmp_path, nombre, v, a):
    out = str(tmp_path / f"{nombre}.mp4")
    v = f"{v}{':' if '=' in v else '='}s=270x480:r={FPS}"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", v, "-f", "lavfi", "-i", a, "-t", str(DUR),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", out], check=True)
    return out


MOVIL, SONIDO = "testsrc2", "sine=f=1000:r=48000,volume=7dB"   # el sine de ffmpeg sale a -18 dBFS


@pytest.mark.parametrize("nombre,v,a,falla", [
    ("negro", "color=c=black", SONIDO, "no_negro"),
    ("congelado", "color=c=gray", SONIDO, "en_movimiento"),
    ("mudo", MOVIL, "anullsrc=r=48000", "con_sonido"),
    ("saturado", MOVIL, "sine=f=1000:r=48000,volume=22dB", "sin_clipping"),
    ("bajo", MOVIL, "sine=f=1000:r=48000,volume=-30dB", "lufs_ok"),
])
def test_qc_detecta_cada_falla(tmp_path, nombre, v, a, falla):
    r = revisar(video(tmp_path, nombre, v, a), DUR, FPS)
    assert r["qc"][falla] is False and r["ok"] is False


def test_qc_aprueba_un_video_sano(tmp_path):
    r = revisar(video(tmp_path, "sano", MOVIL, SONIDO), DUR, FPS)
    assert r["ok"], r["qc"]


def test_qc_detecta_cuadros_faltantes(tmp_path):
    r = revisar(video(tmp_path, "corto", MOVIL, SONIDO), DUR + 1, FPS)
    assert r["qc"]["cuadros_completos"] is False


@pytest.mark.parametrize("tipo", ["golpes", "suave", "silencio"])
def test_master_de_audio_a_menos_14_sin_picos(tmp_path, tipo):
    """El audio de las páginas tiene transitorios muy secos (golpes): el master tiene que dejarlo en -14 LUFS
    y por debajo de -1 dBTP medido sobre el AAC final."""
    sr, n = 48000, int(48000 * 8)
    x = np.zeros((n, 2), np.float32)
    if tipo == "golpes":                      # como el crudo de las páginas: transitorio > 0 dBFS + tono que decae
        t = np.arange(int(0.35 * sr)) / sr
        cola = (0.5 * np.sin(2 * np.pi * 660 * t) * np.exp(-t * 9))[:, None]
        for k, i in enumerate(range(0, n - len(t), sr // 3)):
            x[i:i + len(t)] += cola
            x[i:i + 240] += np.random.default_rng(k).uniform(-1.6, 1.6, (240, 2))
    elif tipo == "suave":
        x[:] = (0.05 * np.sin(2 * np.pi * 220 * np.arange(n) / sr))[:, None]
    raw, wav = tmp_path / "a.f32", str(tmp_path / "a.wav")
    x.tofile(raw)
    master_audio(str(raw), 8.0, wav)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-c:a", "aac", "-b:a", "192k", wav + ".m4a"], check=True)
    m = ebur(wav + ".m4a")
    if tipo == "silencio":
        assert m["lufs"] is None or m["lufs"] < -60          # silencio no se infla
    else:
        assert abs(m["lufs"] + 14) <= 0.6 and m["true_peak_dbfs"] <= -1.0, m


def _largo(tmp_path, nombre, a, dur=12):
    out = str(tmp_path / f"{nombre}.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s=270x480:r={FPS}", "-f", "lavfi", "-i", a,
                    "-t", str(dur), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", out], check=True)
    return out


@pytest.mark.parametrize("nombre,filtro,falla", [
    ("arranque_mudo", "volume=enable='lt(t,1.2)':volume=0", "suena_al_arrancar"),
    ("final_mudo", "volume=enable='gt(t,9)':volume=0", "suena_al_final"),
    ("bache_mudo", "volume=enable='between(t,4,7)':volume=0", "sin_bache_mudo"),
])
def test_qc_frena_silencios_largos(tmp_path, nombre, filtro, falla):
    r = revisar(_largo(tmp_path, nombre, f"sine=f=600:r=48000,volume=7dB,{filtro}"), 12, FPS)
    assert r["qc"][falla] is False, r["sonido"]


def test_qc_golpes_secos_con_silencio_corto_pasan(tmp_path):
    """Golpes cada 0,4 s con silencio entre medio: suena todo el video aunque haya huecos cortos."""
    a = "aevalsrc='0.6*sin(2*PI*700*t)*exp(-30*mod(t\\,0.4))':s=48000"
    r = revisar(_largo(tmp_path, "golpes", a), 12, FPS)
    assert r["qc"]["suena_al_arrancar"] and r["qc"]["suena_al_final"] and r["qc"]["sin_bache_mudo"], r["sonido"]
