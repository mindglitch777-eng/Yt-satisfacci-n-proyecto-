"""Escenarios del Gerente con grabador y YouTube simulados (no graba ni sube de verdad)."""
import datetime as dt, json, os, sys
import pytest
import render.record as REC
from publish import upload as UP
from sistema import gerente as GER
from sistema.comun import ESTADO, HISTORIAL, P, leer

N_DIA = 6          # estos escenarios prueban días de varios videos (la config real de la fase 0 sube 1 por día)


@pytest.fixture(autouse=True)
def dia_de_seis():
    c = json.load(open(os.environ["SISTEMA_CONFIG"]))
    c.update(videos_por_dia=N_DIA, horarios_publicacion=["09:07", "12:07", "15:07", "18:07", "20:37", "23:07"])
    json.dump(c, open(os.environ["SISTEMA_CONFIG"], "w"))


class FalsoYouTube:
    def __init__(self, fallar_en=None, tipo=None):
        self.subidos, self.n, self.fallar_en, self.tipo = [], 0, fallar_en, tipo

    def __call__(self, mp4, meta, cuando):
        self.n += 1
        if self.fallar_en and self.n >= self.fallar_en:
            raise UP.ErrorSubida(self.tipo, "simulado")
        assert cuando.tzinfo and os.path.exists(mp4)
        self.subidos.append((mp4, meta["title"], cuando))
        return f"VID{self.n}"


def grabador(falla_qc=lambda g, n: False):
    llamadas = []

    def grabar(g, salida, workers=0, fps=60, dur=None):
        llamadas.append(g)
        os.makedirs(os.path.dirname(salida), exist_ok=True)
        open(salida, "wb").write(b"mp4")
        ok = not falla_qc(g, len(llamadas))
        vara_ok = not getattr(falla_qc, "vara", None) or g["formato"] != falla_qc.vara
        ok = ok and vara_ok
        return {"ok": ok, "qc": {"lufs_ok": ok, "satisfactorio": vara_ok}, "vara": {"puntaje": 0.44, "fallas": ["x"]}, "lufs": -14.0, "true_peak_dbfs": -1.5, "seg_total": 1, "frames": 2400}
    grabar.llamadas = llamadas
    return grabar


def correr(monkeypatch, *args, yt=None, grab=None, creds=True):
    monkeypatch.setattr(REC, "grabar", grab or grabador())
    monkeypatch.setattr(UP, "hay_credenciales", lambda: creds)
    if yt:
        monkeypatch.setattr(UP, "subir", yt)
    monkeypatch.setattr(sys, "argv", ["gerente", "--salida", os.path.join(os.environ["SISTEMA_DATOS"], "release"), *args])
    with pytest.raises(SystemExit) as e:
        GER.main()
    return e.value.code, leer(HISTORIAL, []), open(ESTADO).read()


def test_dia_normal_sube_y_programa_en_orden(monkeypatch):
    yt = FalsoYouTube()
    code, hist, estado = correr(monkeypatch, yt=yt)
    assert code == 0 and [h["estado"] for h in hist] == ["subido"] * N_DIA
    horas = [c for _, _, c in yt.subidos]
    assert horas == sorted(horas) and horas[0] > dt.datetime.now(dt.timezone.utc)
    assert len({h["genoma"]["seed"] for h in hist}) == N_DIA and f"Videos hechos: {N_DIA}/{N_DIA}" in estado
    assert len({h["formato"] for h in hist}) == min(N_DIA, 3)            # D4: distintos mientras alcancen (catálogo de prueba: 3)


def test_sin_credenciales_quedan_en_release(monkeypatch):
    code, hist, estado = correr(monkeypatch, "--n", "2", creds=False)
    assert code == 0 and all(h["estado"] == "sin_subir" for h in hist)
    assert "faltan los secrets de YouTube" in estado


def test_cuota_agotada_corta_la_subida_y_no_pierde_videos(monkeypatch):
    yt = FalsoYouTube(fallar_en=2, tipo="cuota")
    code, hist, estado = correr(monkeypatch, yt=yt)
    assert [h["estado"] for h in hist] == ["subido"] + ["sin_subir"] * (N_DIA - 1)
    assert yt.n == 2                                           # después de la cuota no reintenta en la misma corrida


def test_token_vencido_avisa_como_renovarlo(monkeypatch):
    code, hist, estado = correr(monkeypatch, "--n", "2", yt=FalsoYouTube(fallar_en=1, tipo="auth"))
    assert "RENOVAR TOKEN" in estado and all(h["estado"] == "sin_subir" for h in hist)


def test_pendientes_se_suben_en_la_corrida_siguiente(monkeypatch):
    correr(monkeypatch, "--n", "2", creds=False)
    yt = FalsoYouTube()
    code, hist, estado = correr(monkeypatch, "--n", "1", yt=yt)
    assert [h["estado"] for h in hist] == ["subido"] * 3 and "pendientes recuperados: 2" in estado


def test_qc_que_falla_regraba_con_otra_semilla(monkeypatch):
    grab = grabador(falla_qc=lambda g, n: n == 1)
    code, hist, _ = correr(monkeypatch, "--n", "1", "--sin-subir", grab=grab)
    a, b = grab.llamadas
    assert code == 0 and a["seed"] != b["seed"] and a["formato"] == b["formato"]


def test_qc_que_siempre_falla_saltea_y_sale_con_error(monkeypatch):
    code, hist, estado = correr(monkeypatch, "--n", "2", "--sin-subir", grab=grabador(falla_qc=lambda g, n: True))
    assert code == 1 and hist == [] and "ningún intento pasó" in estado


def test_historial_se_guarda_despues_de_cada_video(monkeypatch):
    def grab(g, salida, **k):
        if len(leer(HISTORIAL, [])) == 1:
            raise KeyboardInterrupt                          # se corta la corrida en el 2.º video
        return grabador()(g, salida)
    monkeypatch.setattr(REC, "grabar", grab)
    monkeypatch.setattr(sys, "argv", ["gerente", "--n", "3", "--sin-subir", "--salida", os.path.join(os.environ["SISTEMA_DATOS"], "r")])
    with pytest.raises(KeyboardInterrupt):
        GER.main()
    assert len(leer(HISTORIAL, [])) == 1


def test_correr_dos_veces_no_duplica_horarios(monkeypatch):
    """Red de seguridad: varios crons por día. La 2.ª corrida no programa nada nuevo ni repite un horario."""
    yt = FalsoYouTube()
    correr(monkeypatch, yt=yt)
    code, hist, _ = correr(monkeypatch, yt=yt)
    assert code == 0 and len(hist) == N_DIA and len(yt.subidos) == N_DIA
    assert len({h["publicar_en"] for h in hist}) == N_DIA


def test_completa_solo_los_horarios_libres(monkeypatch):
    yt = FalsoYouTube()
    correr(monkeypatch, "--n", "1", yt=yt)
    code, hist, _ = correr(monkeypatch, yt=yt)
    assert code == 0 and len(hist) == N_DIA and len({h["publicar_en"] for h in hist}) == N_DIA


def test_formato_flojo_en_la_vara_se_cambia_por_otro_sin_perder_el_horario(monkeypatch):
    primero = {}
    def falla(g, n):
        primero.setdefault("f", g["formato"]); falla.vara = primero["f"]
        return False
    falla.vara = None
    grab = grabador(falla_qc=falla)
    code, hist, estado = correr(monkeypatch, "--sin-subir", grab=grab)
    flojo = primero["f"]
    assert code == 0 and len(hist) == N_DIA
    assert sum(1 for g in grab.llamadas if g["formato"] == flojo) == 1      # no se insiste con otra semilla
    assert all(h["formato"] != flojo for h in hist) and "vara " + flojo in estado


def test_paleta_repetida_reintenta_sin_caerse(monkeypatch):
    """Una falla solo de genoma (paleta o huella) pide otro genoma; antes tiraba TypeError y cortaba el día."""
    def grabar(g, salida, workers=0, fps=60, dur=None):
        grabar.n += 1
        os.makedirs(os.path.dirname(salida), exist_ok=True)
        open(salida, "wb").write(b"mp4")
        ok = grabar.n % 2 == 0
        return {"ok": ok, "qc": {"paleta_distinta": ok}, "vara": {"puntaje": .9}, "lufs": -14.0,
                "true_peak_dbfs": -1.5, "seg_total": 1, "frames": 2400}
    grabar.n = 0
    code, hist, estado = correr(monkeypatch, yt=FalsoYouTube(), grab=grabar)
    assert code == 0 and [h["estado"] for h in hist] == ["subido"] * N_DIA and "QC falló" in estado


def test_formato_que_repite_paleta_cede_el_horario_a_otro(monkeypatch):
    """18/12: un formato que no sale distinto en 2 genomas deja el horario a otro formato (antes se perdía el horario)."""
    def grabar(g, salida, workers=0, fps=60, dur=None):
        grabar.formatos.append(g["formato"])
        os.makedirs(os.path.dirname(salida), exist_ok=True)
        open(salida, "wb").write(b"mp4")
        ok = g["formato"] != grabar.formatos[0]          # el primero que se elige nunca sale distinto
        return {"ok": ok, "qc": {"paleta_distinta": ok}, "vara": {"puntaje": .9}, "lufs": -14.0,
                "true_peak_dbfs": -1.5, "seg_total": 1, "frames": 2400}
    grabar.formatos = []
    code, hist, estado = correr(monkeypatch, yt=FalsoYouTube(), grab=grabar)
    terco = grabar.formatos[0]
    assert code == 0 and len(hist) == N_DIA and all(h["formato"] != terco for h in hist)
    assert grabar.formatos.count(terco) <= 3      # 1 falla suelta en un horario + 2 seguidas en otro, y cede (29/12)
