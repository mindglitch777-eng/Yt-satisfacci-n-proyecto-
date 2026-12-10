"""Reglas virales (sección D de reference/virales/FORMATOS_VIRALES.md)."""
import datetime as dt, json, os, random, subprocess
import pytest
from sistema import ficha as F, genoma as G
from sistema.comun import COMBINACIONES, guardar, hoy_local, leer
from growth import learn as L
from tests.conftest import poner_catalogo, CATALOGO, formato

FICHA = {"ref": "rwWCg6b863Q", "timeline": {"5": 4, "23": 300}, "ganchos": [["PART {n}", "Can 1 ball become 300?"]],
         "contador": "Balls: {n} / 300", "final": "FULL!"}


@pytest.fixture(scope="module")
def mp4(tmp_path_factory):
    p = str(tmp_path_factory.mktemp("v") / "v.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=216x384:r=10:d=20", "-pix_fmt", "yuv420p", p], check=True)
    return p


def test_d1_ficha_incompleta_dice_que_falta():
    assert len(F.faltantes_ficha({})) == 5
    assert F.faltantes_ficha({"viral": FICHA}) == []
    malo = {**FICHA, "ganchos": [["solo una línea"]], "contador": "Balls: 4"}
    assert {"gancho de 2 líneas", "contador con meta (ej. 'Balls: {n} / 300')"} <= set(F.faltantes_ficha({"viral": malo}))


def test_paneles_de_las_capturas():
    assert list(F.paneles_ref("rwWCg6b863Q")) == ["portada", "25", "50", "75"]
    assert list(F.paneles_ref("gTFQ-HVPAGU")) == ["25", "50", "75"]


EV_OK = [{"t": 0, "tipo": "hud", "l1": "PART 1", "l2": "Can 1 ball become 300?", "contador": "Balls: 1 / 300", "meta": 300},
         {"t": 1.2, "tipo": "evento", "que": "x4"}, {"t": 18.0, "tipo": "final", "texto": "FULL!"}]


def test_d2_eventos_bien_y_mal(mp4):
    qc, extra, _ = F.revisar(mp4, 20, "f", {"viral": FICHA}, EV_OK, hist=[])
    assert qc["duracion_14_33"] and qc["evento_antes_3s"] and qc["gancho_y_contador"] and qc["final_en_ultimo_15"]
    assert len(extra["huella"]) == 3 and os.path.exists(extra["lado_a_lado"])
    tarde = [EV_OK[0], {"t": 4.0, "tipo": "evento"}, {"t": 10.0, "tipo": "final", "texto": "FULL!"}]
    qc, _, _ = F.revisar(mp4, 40, "f", {"viral": FICHA}, tarde, hist=[])
    assert not qc["duracion_14_33"] and not qc["evento_antes_3s"] and not qc["final_en_ultimo_15"]
    qc, _, _ = F.revisar(mp4, 20, "f", {"viral": FICHA}, [{"t": 0, "tipo": "hud", "l1": "x", "contador": "n"}], hist=[])
    assert not qc["gancho_y_contador"]


def test_d2_huella_repetida_y_paleta_cercana(mp4):
    _, extra, _ = F.revisar(mp4, 20, "f", {"viral": FICHA}, EV_OK, hist=[])
    previo = {"estado": "subido", "formato": "f", "titulo": "otro",
              "qc": {"huella": extra["huella"], "matiz": extra["matiz"], "matiz_fuerza": 1.0}}
    qc, _, notas = F.revisar(mp4, 20, "f", {"viral": FICHA}, EV_OK, hist=[previo])
    assert not qc["huella_unica"] and any("se ve igual" in n for n in notas)
    if extra["matiz_fuerza"] >= .35:
        assert not qc["paleta_distinta"]


def test_d3_composicion_distinta_de_la_referencia(mp4):
    ok, det = F.composicion(mp4, 20, "rwWCg6b863Q")          # barras de colores a pantalla completa ≠ círculo en negro
    assert not ok and any(det.values())


def test_d4_mismo_formato_maximo_una_vez_cada_3_dias():
    hoy = hoy_local().date()
    hist = [{"fecha": (hoy - dt.timedelta(days=1)).isoformat(), "estado": "subido", "genoma": {"formato": "prensa", "seed": 1}},
            {"fecha": (hoy - dt.timedelta(days=2)).isoformat(), "estado": "subido", "genoma": {"formato": "sierra", "seed": 2}}]
    for s in range(10):
        g, _ = G.elegir(hist, [], random.Random(s))
        assert g["formato"] == "capas"


def test_d4_dos_por_dia_de_formatos_distintos():
    rng, hoy = random.Random(4), []
    for _ in range(2):
        hoy.append(G.elegir([], hoy, rng)[0])
    assert hoy[0]["formato"] != hoy[1]["formato"]


def test_d6_lectura_6h_lista_negra_y_ganadora():
    g_malo = {"formato": "prensa", "combo": "base", "hook": 0, "titulo": 1, "seed": 1}
    g_bueno = {"formato": "sierra", "combo": "base", "hook": 1, "titulo": 0, "seed": 2}
    hist = [{"video_id": "A", "titulo": "a", "genoma": g_malo}, {"video_id": "B", "titulo": "b", "genoma": g_bueno}]
    metr = {"A": {"6": {"views": 12}}, "B": {"6": {"views": 4200}}}
    from sistema.comun import config
    combs = {}
    notas = L.clasificar_temprano(hist, metr, combs, config())
    assert G.combinacion(g_malo) in combs["lista_negra"] and G.combinacion(g_bueno) in combs["ganadoras"] and len(notas) == 2
    guardar(COMBINACIONES, combs)
    rng = random.Random(1)
    for _ in range(40):
        g = G.candidatos(rng, config(), "prensa")
        elegido, _ = G.elegir([], [], random.Random(rng.random()))
        assert G.combinacion(elegido) != G.combinacion(g_malo)


def test_d6_la_lectura_de_6h_no_cuenta_para_los_pesos():
    hist = [{"video_id": v, "titulo": v, "genoma": {"formato": "prensa", "seed": i}} for i, v in enumerate("ABCDE")]
    from sistema.comun import config
    _, eval_, _ = L.recalcular_pesos(hist, {v: {"6": {"views": 9}} for v in "ABCDE"}, config())
    assert eval_ == []


def test_d5_formato_viral_pasa_gancho_de_2_lineas_a_la_pagina():
    poner_catalogo({**CATALOGO, "serie_f4": {**formato("serie_f4", hook_zona=None), "viral": FICHA}})
    g = G.candidatos(random.Random(2), __import__("sistema.comun", fromlist=["config"]).config(), "serie_f4")
    assert g["pagina"]["l2"] == "Can 1 ball become 300?" and "hook_texto" not in g
