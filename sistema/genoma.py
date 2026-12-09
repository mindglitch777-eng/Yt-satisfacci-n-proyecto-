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
    """0 = mismo video, 1 = nada en común. Otro formato = otro video (los índices de hook/título no se comparan entre formatos)."""
    if clave(a, "formato") != clave(b, "formato"):
        return 1.0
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


def candidatos(rng, cfg, formato=None):
    """Genera un genoma al azar dentro de lo permitido (formatos activos + variantes en rotación); opcionalmente de un formato."""
    cat = catalogo(solo_activos=True)
    bases = [(f, None) for f in cat] + [(c["formato"], c) for c in combos() if c["formato"] in cat]
    if formato:
        bases = [b for b in bases if b[0] == formato]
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


def elegir(hist, hoy_genomas, rng=None, cfg=None, evitar=()):
    """Elige el próximo genoma en 2 pasos. Devuelve (genoma, avisos).
    1) FORMATO: no repetir el anterior, tope por día, rotación pareja (nadie se adelanta más de `equilibrio`
       videos al menos usado) y, entre los habilitados, el que más rinde según el aprendizaje (Thompson).
    2) VERSIÓN: dentro de ese formato, la combinación de genes más distinta de sus últimos `ventana_formato` videos
       (la distancia mínima se relaja solo para ese formato si tiene pocas combinaciones).
    `evitar`: formatos que hoy no pasaron la vara de satisfacción (no se insiste con ellos)."""
    cfg = cfg or config()
    rng = rng or random.Random()
    ar = cfg["antirrepeticion"]
    pesos = leer(PESOS, {})
    recientes, vistos = [], set()
    for x in [h.get("genoma", h) for h in hist[-ar["ultimos"]:]] + hoy_genomas:   # hoy puede venir también en hist
        k = x.get("seed") or id(x)
        if k not in vistos:
            vistos.add(k); recientes.append(x)
    usados_seed = {h.get("genoma", h).get("seed") for h in hist} | {g.get("seed") for g in hoy_genomas}
    activos = list(catalogo(solo_activos=True))
    activos = [f for f in activos if f not in evitar] or activos
    if not activos:
        raise RuntimeError("no hay formatos activos en sistema/catalogo.json")
    avisos = []
    # 1) formato
    usos = {f: sum(1 for r in recientes if clave(r, "formato") == f) for f in activos}
    hoy_n = {f: sum(1 for g in hoy_genomas if g.get("formato") == f) for f in activos}
    ultimo = clave(recientes[-1], "formato") if recientes else None
    hab = [f for f in activos if len(activos) == 1 or (f != ultimo and hoy_n[f] < ar["max_mismo_formato_por_dia"])] or activos
    tope = min(usos[f] for f in hab) + ar.get("equilibrio", 2)
    hab = [f for f in hab if usos[f] <= tope]
    if rng.random() < cfg["exploracion"]:
        formato = rng.choice(hab)
    else:
        formato = max(hab, key=lambda f: _beta(pesos, "formato", f, rng) - 0.15 * (usos[f] - min(usos[x] for x in hab)))
    # 2) versión dentro del formato
    mismo = [r for r in recientes if clave(r, "formato") == formato][-ar.get("ventana_formato", 4):]
    cupo_prueba = sum(1 for x in hoy_genomas if x.get("prueba")) < cfg.get("pruebas_por_dia", 1)
    cands = []
    for _ in range(ar["intentos"]):
        g = candidatos(rng, cfg, formato)
        if g["seed"] in usados_seed or (g.get("prueba") and not cupo_prueba):
            continue
        cands.append((min((distancia(g, r) for r in mismo), default=1.0), g))
    if not cands:
        raise RuntimeError(f"no se pudo armar un genoma de {formato}")
    umbral = ar["distancia_minima"]
    while True:
        validos = [g for d, g in cands if d >= umbral]
        if validos or umbral <= 0:
            break
        umbral = round(umbral - 0.08, 2)
    if not validos:
        validos = [max(cands, key=lambda x: x[0])[1]]
    if umbral < ar["distancia_minima"]:
        avisos.append(f"anti-repetición: {formato} tiene pocas combinaciones (distancia bajada a {max(umbral, 0)}); "
                      f"sumale hooks, títulos o variantes")
    if rng.random() < cfg["exploracion"]:
        return rng.choice(validos), avisos
    return max(validos, key=lambda g: puntaje(g, pesos, rng)), avisos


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
