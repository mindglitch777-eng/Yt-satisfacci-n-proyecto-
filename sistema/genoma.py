"""Genoma de un video = todo lo que lo hace distinto. Elegir, medir distancia y evitar repeticiones.

Genes: formato, combo (variante aprobada por el Arquitecto), tono, hook, acento, controles (ej. música), titulo, seed.
- Distancia: suma ponderada de genes distintos (0 = idéntico, 1 = nada en común). La semilla no cuenta.
- Anti-repetición: se descarta todo genoma a menos de `distancia_minima` de alguno de los últimos N publicados.
- Elección: Thompson sampling sobre growth/weights.json (lo que retuvo sale más) + exploración pura.
"""
import itertools, json, random
from sistema.comun import catalogo, combos, config, leer, PESOS

PESO_GEN = {"formato": .30, "combo": .20, "tono": .12, "hook": .14, "controles": .10, "titulo": .08, "acento": .06}


def clave(g, gen):
    """Valor comparable de un gen (también para registros viejos de history.json)."""
    if gen == "formato":
        return g.get("formato") or g.get("format")
    v = g.get(gen)
    if gen == "controles":
        return ",".join(f"{k}={int(bool(x)) if isinstance(x, bool) else x}" for k, x in sorted((v or {}).items())) or "-"
    return "-" if v is None else str(v)


def distancia(a, b):
    return round(sum(w for gen, w in PESO_GEN.items() if clave(a, gen) != clave(b, gen)), 4)


def espacio(fmt_id, fmt, cfg, combo=None):
    """Todos los valores posibles de cada gen para un formato (o una variante aprobada)."""
    hooks = (combo or {}).get("hooks") or fmt.get("hooks") or []
    titulos = (combo or {}).get("titulos") or fmt.get("titulos") or []
    ctl = {**fmt.get("controles", {}), **(combo or {}).get("controles_fijos", {})}
    ctl = {k: (v if isinstance(v, list) else [v]) for k, v in ctl.items()}
    return {
        "tono": cfg["tonos"] if fmt.get("tono_ok") else [0],
        "hook": list(range(len(hooks))) if fmt.get("hook_zona") and hooks else [None],
        "acento": list(range(6)) if fmt.get("hook_zona") and hooks else [None],
        "controles": [dict(zip(ctl, vs)) for vs in itertools.product(*ctl.values())] or [{}],
        "titulo": list(range(max(1, len(titulos)))),
        "_hooks": hooks, "_titulos": titulos,
    }


def _beta(pesos, gen, valor, rng):
    a, b = (pesos.get(gen, {}).get(str(valor)) or [1, 1])
    return rng.betavariate(a, b)


def candidatos(rng, cfg):
    """Genera un genoma al azar dentro de lo permitido (formatos activos + variantes aprobadas)."""
    cat = catalogo(solo_activos=True)
    bases = [(f, None) for f in cat] + [(c["formato"], c) for c in combos() if c["formato"] in cat]
    if not bases:
        raise RuntimeError("no hay formatos activos en sistema/catalogo.json")
    f, combo = rng.choice(bases)
    e = espacio(f, cat[f], cfg, combo)
    g = {"formato": f, "combo": combo["id"] if combo else "base", "seed": rng.randrange(1, 2 ** 31),
         **({"prueba": True} if combo and combo.get("estado") == "prueba" else {}),
         **{k: rng.choice(v) for k, v in e.items() if not k.startswith("_")}}
    if g["hook"] is not None:
        g["hook_texto"] = e["_hooks"][g["hook"]]
    if combo:
        g["pagina"] = combo.get("pagina", {})
    return g


def puntaje(g, pesos, rng):
    return sum(w * _beta(pesos, gen, clave(g, gen), rng) for gen, w in PESO_GEN.items())


def elegir(hist, hoy_genomas, rng=None, cfg=None):
    """Elige el próximo genoma. Devuelve (genoma, avisos)."""
    cfg = cfg or config()
    rng = rng or random.Random()
    ar = cfg["antirrepeticion"]
    pesos = leer(PESOS, {})
    recientes = [h.get("genoma", h) for h in hist[-ar["ultimos"]:]] + hoy_genomas
    usados_seed = {h.get("genoma", h).get("seed") for h in hist}
    n_activos = len(catalogo(solo_activos=True))
    avisos, umbral = [], ar["distancia_minima"]
    while umbral >= 0:
        validos = []
        for _ in range(ar["intentos"]):
            g = candidatos(rng, cfg)
            if g["seed"] in usados_seed:
                continue
            if g.get("prueba") and sum(1 for x in hoy_genomas if x.get("prueba")) >= cfg.get("pruebas_por_dia", 1):
                continue
            if n_activos > 1:
                if sum(1 for x in hoy_genomas if x["formato"] == g["formato"]) >= ar["max_mismo_formato_por_dia"]:
                    continue
                if recientes and clave(recientes[-1], "formato") == g["formato"]:
                    continue
            if all(distancia(g, r) >= umbral for r in recientes):
                validos.append(g)
        if validos:
            if rng.random() < cfg["exploracion"]:
                return rng.choice(validos), avisos
            return max(validos, key=lambda g: puntaje(g, pesos, rng)), avisos
        umbral = round(umbral - 0.08, 2)
        avisos.append(f"anti-repetición: pocas combinaciones libres, bajo la distancia mínima a {umbral} "
                      f"(sumá formatos o hooks al catálogo)")
    raise RuntimeError("no se pudo elegir un genoma")


def genes_de(g):
    """Pares (gen, valor) que el aprendizaje acredita."""
    return [(gen, clave(g, gen)) for gen in PESO_GEN]


if __name__ == "__main__":
    rng = random.Random(1)
    hoy = []
    for _ in range(5):
        g, av = elegir([], hoy, rng)
        hoy.append(g)
        print(json.dumps(g, ensure_ascii=False), av)
