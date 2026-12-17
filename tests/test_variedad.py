"""Anti-repetición y dinamismo: genes de página sorteados, distancia que los cuenta y cámara."""
import collections, random
from sistema import genoma as G
from sistema.comun import config
from render import camara
from tests.conftest import CATALOGO, formato, poner_catalogo


def _cat_con_genes():
    cat = dict(CATALOGO)
    cat["prensa"] = formato("prensa", genes_pagina={"grupo": ["a", "b", "c"], "n": ["4", "6", "8"]})
    poner_catalogo(cat)


def test_genes_de_pagina_se_sortean():
    _cat_con_genes()
    rng, cfg = random.Random(2), config()
    gs = [G.candidatos(rng, cfg, "prensa") for _ in range(60)]
    assert {g["pagina"]["grupo"] for g in gs} == {"a", "b", "c"}
    assert {g["pagina"]["n"] for g in gs} == {"4", "6", "8"}
    assert {g["camara"] for g in gs} >= {"pulso", "deriva"}


def test_variante_aprobada_manda_sobre_el_sorteo(monkeypatch):
    _cat_con_genes()
    monkeypatch.setattr(G, "combos", lambda *a, **k: [{"id": "v1", "formato": "prensa", "pagina": {"grupo": "z"}}])
    rng, cfg = random.Random(5), config()
    gs = [G.candidatos(rng, cfg, "prensa") for _ in range(40)]
    con = [g for g in gs if g["combo"] == "v1"]
    assert con and all(g["pagina"]["grupo"] == "z" for g in con)


def test_distancia_cuenta_pagina_y_camara():
    base = {"formato": "prensa", "combo": "base", "tono": 0, "hook": 0, "controles": {}, "titulo": 0, "acento": None,
            "camara": "pulso", "pagina": {"grupo": "a", "n": "6", "l1": "x", "l2": "y"}}
    assert G.distancia(base, dict(base)) == 0
    otro_texto = {**base, "pagina": {**base["pagina"], "l1": "otra cosa"}}        # los textos del HUD no son genes de página
    assert G.distancia(base, otro_texto) == 0
    medio = {**base, "pagina": {**base["pagina"], "grupo": "b"}}
    todo = {**base, "pagina": {**base["pagina"], "grupo": "b", "n": "8"}}
    assert 0 < G.distancia(base, medio) < G.distancia(base, todo)
    assert G.distancia(base, {**base, "camara": "deriva"}) > 0


def test_sin_genes_de_pagina_la_distancia_se_normaliza():
    a = {"formato": "x", "combo": "base", "tono": 0, "hook": 0, "controles": {}, "titulo": 0, "acento": 0, "camara": "fija"}
    b = {"formato": "x", "combo": "otro", "tono": 90, "hook": 1, "controles": {}, "titulo": 1, "acento": 1, "camara": "pulso"}
    # con genes de página, todo distinto:
    ap = {**a, "pagina": {"grupo": "a"}}
    bp = {**b, "pagina": {"grupo": "b"}}
    # un formato sin genes de página llega al mismo máximo que uno con genes (el peso de `pagina` no queda inalcanzable)
    assert G.distancia(a, b) == G.distancia(ap, bp) > 0.6


def test_produccion_varia_la_pagina():
    _cat_con_genes()
    rng, hist, hoy = random.Random(7), [], []
    for _ in range(24):
        g, _ = G.elegir(hist, hoy[-2:], rng)
        hoy.append(g); hist.append({"genoma": g})
    pren = [G.clave(g, "pagina") for g in hoy if g["formato"] == "prensa"]
    assert len(pren) >= 4 and len(set(pren)) >= len(pren) - 1     # casi nunca la misma variante de página


def test_camara_filtros():
    ev = [{"t": 1.0, "tipo": "evento"}, {"t": 1.2, "tipo": "evento"}, {"t": 6.0, "tipo": "evento"}, {"t": 20, "tipo": "final"}]
    assert camara.filtro("fija", ev, 25) is None
    for e in ("pulso", "deriva", "pulso_deriva", "respira"):
        f = camara.filtro(e, ev, 25)
        assert f and "eval=frame" in f and "crop=1080:1920" in f
    z = camara.zoom_expr("pulso", ev, 25)
    assert z.count("exp(") == 2                    # 1.0 y 1.2 están pegados: un solo golpe
    assert camara.zoom_expr("pulso", [], 25) is None


def test_regla_ningun_video_igual():
    """Regla 15/12: nunca la misma firma visual (página + color + cámara) en la ventana, y contra el video anterior
    del formato cambia al menos la mitad de sus genes de página."""
    poner_catalogo({"prensa": formato("prensa", genes_pagina={"paleta": ["a", "b", "c", "d"], "meta": ["1", "2", "3"],
                                                              "bola": ["x", "y"]})})
    rng, cfg, hist = random.Random(3), config(), []
    for _ in range(35):
        g, _ = G.elegir(hist, [], rng, cfg)
        hist.append({"genoma": g})
    gs = [h["genoma"] for h in hist]
    firmas = [G.firma(g) for g in gs]
    assert len(set(firmas)) == len(firmas)
    for a, b in zip(gs, gs[1:]):
        assert G._frac(G._sin_hud(a["pagina"]), G._sin_hud(b["pagina"])) >= .5


def test_favoritos_salen_todos_los_dias():
    import random
    from sistema.comun import config
    from sistema import genoma as G
    cat = list(__import__("sistema.comun", fromlist=["catalogo"]).catalogo(solo_activos=True))
    cfg = {**config(), "favoritos": cat[:2]}
    hoy, rng = [], random.Random(3)
    for _ in range(3):
        g, _ = G.elegir([], hoy, rng, cfg)
        hoy.append(g)
    assert {g["formato"] for g in hoy[:2]} == set(cat[:2]) and hoy[2]["formato"] not in cat[:2]
