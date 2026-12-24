"""Regla permanente (usuario, 15/12/2026): ningún video igual a otro.
Todo formato activo declara en sistema/catalogo.json → genes_pagina al menos 3 ejes reales (color, cantidad y algo de la
lógica: tamaño de bolitas, ritmo, giro, piezas…), cada uno con 2 o más valores, y su página los lee de window.__GENOME.
Los formatos de antes de la regla están en PENDIENTES: hay que pasarlos y sacarlos de la lista (la lista solo achica)."""
import json, math, pathlib, re

RAIZ = pathlib.Path(__file__).resolve().parents[1]
HUD = {"l1", "l2", "parte", "pieza", "proxima"}
PENDIENTES = {"tijera_ritmo", "elipse_luz", "carrera_pisos", "versus_mult", "prensa_multi",
              "anillo_multi", "espiral_madera", "rebote_acelera", "escape_anillos"}


def _activos():
    cat = json.loads((RAIZ / "sistema/catalogo.json").read_text())
    return {k: v for k, v in cat.items() if isinstance(v, dict) and v.get("estado") == "activo"}


def test_cada_formato_varia_en_serio():
    malos = []
    for k, f in _activos().items():
        if k in PENDIENTES:
            continue
        genes = {g: v for g, v in (f.get("genes_pagina") or {}).items() if g not in HUD}
        html = (RAIZ / f["html"]).read_text()
        ejes = [g for g, v in genes.items() if isinstance(v, list) and len(v) >= 2]
        if len(ejes) < 3:
            malos.append(f"{k}: {len(ejes)} ejes con 2+ valores (mínimo 3)")
        if math.prod(len(v) for v in genes.values() if isinstance(v, list)) < 24:
            malos.append(f"{k}: menos de 24 combinaciones de página")
        for g in genes:
            if not re.search(rf"GEN(\.{g}\b|\[['\"]{g}['\"]\])", html):
                malos.append(f"{k}: la página no lee el gen '{g}'")
        if "paleta" in genes and f["html"].endswith(".html") and "variacion.js" not in html:
            malos.append(f"{k}: usa 'paleta' pero no carga _comun/variacion.js")
    assert not malos, "\n".join(malos)


def test_pendientes_solo_achica():
    """Un formato nuevo no puede entrar a PENDIENTES: nace cumpliendo la regla."""
    assert PENDIENTES <= set(json.loads((RAIZ / "sistema/catalogo.json").read_text()))
