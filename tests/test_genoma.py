import random
import pytest
from sistema import genoma as G
from sistema.comun import config
from tests.conftest import CATALOGO, formato, poner_catalogo


def elegir_n(n, seed=1, hist=None, avisos=None):
    rng, hist, hoy = random.Random(seed), list(hist or []), []
    for _ in range(n):
        g, av = G.elegir(hist, hoy[-2:], rng)
        hoy.append(g)
        hist.append({"genoma": g})
        if avisos is not None:
            avisos.append(av)
    return hoy


def test_distancia_extremos():
    g = {"formato": "a", "combo": "base", "tono": 0, "hook": 1, "controles": {}, "titulo": 0, "acento": 0}
    assert G.distancia(g, dict(g, seed=99)) == 0                       # la semilla no cuenta
    otro = {"formato": "b", "combo": "x", "tono": 9, "hook": 2, "controles": {"m": 1}, "titulo": 3, "acento": 4}
    assert G.distancia(g, otro) == pytest.approx(1.0)


def test_registro_viejo_de_history_se_compara_por_formato():
    assert G.clave({"format": "slam", "seed": 3}, "formato") == "slam"


def test_nunca_repite_semilla_ni_formato_seguido():
    gs = elegir_n(40)
    assert len({g["seed"] for g in gs}) == 40
    assert all(a["formato"] != b["formato"] for a, b in zip(gs, gs[1:]))
    assert {g["formato"] for g in gs} == {"prensa", "sierra", "capas"}   # nunca el pendiente


def test_tope_por_dia_del_mismo_formato():
    rng, hoy = random.Random(3), []
    for _ in range(3):
        g, _ = G.elegir([], hoy, rng)
        hoy.append(g)
    tope = config()["antirrepeticion"]["max_mismo_formato_por_dia"]
    assert max(sum(g["formato"] == f for g in hoy) for f in ("prensa", "sierra", "capas")) <= tope


def test_antirrepeticion_respeta_distancia_minima():
    avisos = []
    gs = elegir_n(30, avisos=avisos)
    umbral = config()["antirrepeticion"]["distancia_minima"]
    estrictos = 0
    for i, g in enumerate(gs):
        if avisos[i]:                       # si se relajó, lo avisó: eso también está bien
            continue
        estrictos += 1
        mismo = [p for p in gs[:i] if p["formato"] == g["formato"]][-config()["antirrepeticion"]["ventana_formato"]:]
        for prev in mismo:                  # se compara contra los últimos videos de SU formato
            assert G.distancia(g, prev) >= umbral
    assert estrictos >= 10


def test_rotacion_pareja_entre_formatos():
    from collections import Counter
    c = Counter(g["formato"] for g in elegir_n(30))
    assert max(c.values()) - min(c.values()) <= config()["antirrepeticion"]["equilibrio"] + 1


def test_sin_musica_nunca():
    assert all(g["controles"].get("mus") is False for g in elegir_n(25))


def test_espacio_chico_se_relaja_y_avisa():
    poner_catalogo({"unico": formato("unico", tono_ok=False, hooks=["Can it reach *2048*?"], titulos=["t"])})
    rng, hist, avisos = random.Random(0), [], []
    for _ in range(6):
        g, av = G.elegir(hist, [], rng)
        hist.append({"genoma": g})
        avisos += av
    assert avisos and "anti-repetición" in avisos[0]


def test_sin_formatos_activos_falla_claro():
    poner_catalogo({"x": formato("x", estado="pendiente")})
    with pytest.raises(RuntimeError, match="no hay formatos activos"):
        G.elegir([], [], random.Random(0))


def test_pesos_sesgan_la_eleccion(entorno):
    from sistema.comun import PESOS, guardar
    guardar(PESOS, {"formato": {"sierra": [60, 2], "prensa": [2, 60], "capas": [2, 60]}})
    cfg = dict(config(), exploracion=0.0)
    rng, cuenta = random.Random(5), {}
    for i in range(60):
        g, _ = G.elegir([], [], rng, cfg)
        cuenta[g["formato"]] = cuenta.get(g["formato"], 0) + 1
    assert cuenta.get("sierra", 0) > 30


def test_variante_aprobada_entra_en_la_rotacion():
    import json, os
    json.dump([{"id": "prensa-angulo-1", "formato": "prensa", "estado": "aprobado", "hooks": ["Will it hit *999*?", "Guess the *end*"],
                "titulos": ["New angle"], "pagina": {"x3": True}}], open(os.environ["SISTEMA_COMBOS"], "w"))
    combos = [g for g in elegir_n(40) if g["combo"] != "base"]
    assert combos and all(g["pagina"] == {"x3": True} for g in combos)

