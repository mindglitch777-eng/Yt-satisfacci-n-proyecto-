"""Genoma de un video = todo lo que lo hace distinto. Elegir, medir distancia y evitar repeticiones.

Genes: formato, combo (variante aprobada por el Arquitecto), tono, hook, acento, controles (perillas del panel),
pagina (genes propios de la página: grupo, material, paleta, meta…, sorteados de `genes_pagina` del catálogo),
camara (dinamismo común: render/camara.py), titulo, seed.
- Distancia: suma ponderada de genes distintos (0 = idéntico, 1 = nada en común). La semilla no cuenta.
  `pagina` y `controles` cuentan en proporción a cuántos de sus valores cambian.
- Anti-repetición: se descarta todo genoma a menos de `distancia_minima` de alguno de los últimos N publicados.
- Elección: Thompson sampling sobre growth/weights.json (lo que retuvo sale más) + exploración pura.
"""
import datetime as dt, itertools, json, random
from sistema.comun import catalogo, combos, config, hoy_local, leer, COMBINACIONES, PESOS

PESO_GEN = {"formato": .24, "combo": .10, "pagina": .20, "tono": .08, "hook": .12, "controles": .08, "camara": .07,
            "titulo": .07, "acento": .04}
NO_GEN_PAGINA = {"l1", "l2", "parte", "pieza", "proxima"}   # textos del HUD: van por el gen hook


def clave(g, gen):
    """Valor comparable de un gen (también para registros viejos de history.json)."""
    if gen == "formato":
        return g.get("formato") or g.get("format")
    v = g.get(gen)
    if gen == "pagina":
        return ",".join(f"{k}={x}" for k, x in sorted((v or {}).items()) if k not in NO_GEN_PAGINA) or "-"
    if gen == "camara":
        return v or "fija"
    if gen == "controles":
        return ",".join(f"{k}={int(bool(x)) if isinstance(x, bool) else x}" for k, x in sorted((v or {}).items())) or "-"
    return "-" if v is None else str(v)


def distancia(a, b):
    """0 = mismo video, 1 = nada en común. Otro formato = otro video (los índices de hook/título no se comparan entre formatos)."""
    if clave(a, "formato") != clave(b, "formato"):
        return 1.0
    d, total = 0.0, 0.0
    for gen, w in PESO_GEN.items():
        if gen == "formato":                                 # mismo formato: no suma (ver arriba)
            continue
        if gen in ("pagina", "controles"):
            pa, pb = a.get(gen) or {}, b.get(gen) or {}
            if not (set(pa) | set(pb)) - NO_GEN_PAGINA:     # el formato no tiene esos genes: no cuentan
                continue
            d += w * _frac(pa, pb)
        elif clave(a, gen) != clave(b, gen):
            d += w
        total += w
    # proporción de lo que cambió entre los genes que este formato puede variar, en la escala de siempre (máx. 1 − peso del formato)
    return round(d / total * (1 - PESO_GEN["formato"]), 4) if total else 0.0


def _frac(a, b):
    """Qué fracción de los valores de página/perillas cambia entre dos videos (0 = iguales, 1 = todos distintos)."""
    ks = (set(a) | set(b)) - NO_GEN_PAGINA
    return sum(1 for k in ks if str(a.get(k)) != str(b.get(k))) / len(ks) if ks else 0.0


def espacio(fmt_id, fmt, cfg, combo=None):
    """Todos los valores posibles de cada gen para un formato (o una variante aprobada)."""
    ganchos = (fmt.get("viral") or {}).get("ganchos")
    if ganchos and not fmt.get("hook_zona"):            # formato viral: la página dibuja el gancho de 2 líneas
        fmt = {**fmt, "hooks": [" / ".join(x) for x in ganchos], "hook_zona": "pagina"}
    hooks = (combo or {}).get("hooks") or fmt.get("hooks") or []
    titulos = (combo or {}).get("titulos") or fmt.get("titulos") or []
    ctl = {**fmt.get("controles", {}), **(combo or {}).get("controles_fijos", {})}
    ctl = {k: (v if isinstance(v, list) else [v]) for k, v in ctl.items()}
    return {
        "tono": cfg["tonos"] if fmt.get("tono_ok") else [0],
        "hook": list(range(len(hooks))) if fmt.get("hook_zona") and hooks else [None],
        "acento": list(range(6)) if fmt.get("hook_zona") not in (None, "pagina") and hooks else [None],
        "controles": [dict(zip(ctl, vs)) for vs in itertools.product(*ctl.values())] or [{}],
        "titulo": list(range(max(1, len(titulos)))),
        "camara": fmt.get("camaras") or cfg.get("camaras") or ["fija"],
        "_hooks": hooks, "_titulos": titulos,
        "_pagina": {k: (v if isinstance(v, list) else [v]) for k, v in (fmt.get("genes_pagina") or {}).items()},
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
    ganchos = (cat[f].get("viral") or {}).get("ganchos")
    # genes de página: se sortean todos; la variante aprobada (combo) fija los suyos encima
    g["pagina"] = {**{k: rng.choice(v) for k, v in e["_pagina"].items() if v}, **((combo or {}).get("pagina") or {})}
    if g["hook"] is not None and ganchos and not cat[f].get("hook_zona"):
        g["acento"] = None
        g["pagina"] = {**g.get("pagina", {}), "l1": ganchos[g["hook"]][0], "l2": ganchos[g["hook"]][1]}
    elif g["hook"] is not None:
        g["hook_texto"] = e["_hooks"][g["hook"]]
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
    hab = [f for f in activos if f != ultimo] or activos
    hab = [f for f in hab if hoy_n[f] < ar["max_mismo_formato_por_dia"]] or hab
    # favoritos (config): los que mejor rinden salen todos los días, 1 vez cada uno, sin esperar la rotación
    fav = [f for f in cfg.get("favoritos", []) if f in hab and hoy_n[f] == 0]
    if fav:
        hab, dias, ar = [rng.choice(fav)], 0, {**ar, "equilibrio": 10 ** 6}
    else:
        dias = ar.get("dias_entre_mismo_formato", 0)            # D4: el mismo formato, máx. 1 vez cada N días
    if dias:
        hoy = hoy_local(cfg).date()
        ult = {}
        for h in hist:
            if h.get("fecha") and h.get("estado") in ("subido", "sin_subir", None):
                f = clave(h.get("genoma", h), "formato")
                ult[f] = max(ult.get(f, ""), h["fecha"])
        libres = [f for f in hab if (f not in ult or (hoy - dt.date.fromisoformat(ult[f])).days >= dias)]
        if libres:
            hab = libres
        else:
            hab = sorted(hab, key=lambda f: ult.get(f, ""))[:1]
            avisos.append(f"rotación: no hay formato libre hace {dias} días; uso el que hace más que no sale ({hab[0]}). "
                          f"Hacen falta más formatos activos")
    tope = min(usos[f] for f in hab) + ar.get("equilibrio", 2)
    hab = [f for f in hab if usos[f] <= tope]
    if rng.random() < cfg["exploracion"]:
        formato = rng.choice(hab)
    else:
        formato = max(hab, key=lambda f: _beta(pesos, "formato", f, rng) - 0.15 * (usos[f] - min(usos[x] for x in hab)))
    # 2) versión dentro del formato
    mismo = [r for r in recientes if clave(r, "formato") == formato][-ar.get("ventana_formato", 4):]
    cupo_prueba = sum(1 for x in hoy_genomas if x.get("prueba")) < cfg.get("pruebas_por_dia", 1)
    combs = leer(COMBINACIONES, {})
    negra, ganadoras = set(combs.get("lista_negra", [])), set(combs.get("ganadoras", []))
    tonos_prev = [r.get("tono") for r in [x for x in recientes if clave(x, "formato") == formato][-cfg.get("qc", {}).get("virales", {}).get("paleta_ultimos", 5):] if r.get("tono") is not None]
    grados = cfg.get("qc", {}).get("virales", {}).get("paleta_grados", 60)
    cands, descartes = [], {"negra": 0, "paleta": 0}
    for _ in range(ar["intentos"]):
        g = candidatos(rng, cfg, formato)
        if g["seed"] in usados_seed or (g.get("prueba") and not cupo_prueba):
            continue
        if combinacion(g) in negra:                              # D6: < 50 vistas a las 6 h
            descartes["negra"] += 1
            continue
        g["_paleta_ok"] = all(_dif(g.get("tono") or 0, t) >= grados for t in tonos_prev)
        cands.append((min((distancia(g, r) for r in mismo), default=1.0), g))
    if not cands:
        raise RuntimeError(f"no se pudo armar un genoma de {formato}" + (" (todo en lista negra)" if descartes["negra"] else ""))
    # Regla 15/12 (anti-repetición real): nunca la misma combinación de página + color + cámara que en los últimos
    # `ventana_exacta` videos del formato, y contra el video anterior del formato tiene que cambiar al menos la mitad
    # de sus genes de página (color, cantidad, tamaño de bolitas, ritmo, piezas…).
    ventana = [r for r in recientes if clave(r, "formato") == formato]
    hist_f = [h.get("genoma", h) for h in hist if clave(h.get("genoma", h), "formato") == formato]
    exactas = {firma(r) for r in (hist_f + ventana)[-ar.get("ventana_exacta", 40):]}
    previo = (hist_f + ventana)[-1] if (hist_f + ventana) else None
    for _, g in cands:
        g["_nueva"] = firma(g) not in exactas
        g["_cambia"] = previo is None or _frac(_sin_hud(g.get("pagina")), _sin_hud(previo.get("pagina"))) >= ar.get("cambio_minimo_pagina", .5) \
            or len(_sin_hud(g.get("pagina"))) < 2
    for marca, aviso in (("_nueva", "repite una combinación ya publicada"), ("_cambia", "cambia menos de la mitad de sus genes de página")):
        if any(g[marca] for _, g in cands):
            cands = [(d, g) for d, g in cands if g[marca]]
        else:
            avisos.append(f"anti-repetición: todo candidato de {formato} {aviso}; sumale genes de página")
    for _, g in cands:
        g.pop("_nueva", None); g.pop("_cambia", None)
    if any(g["_paleta_ok"] for _, g in cands):                  # D2: paleta a ≥ 60° de los últimos 5 del formato
        cands = [(d, g) for d, g in cands if g["_paleta_ok"]]
    elif catalogo()[formato].get("tono_ok"):
        avisos.append(f"paleta: {formato} no tiene un tono a ≥{grados}° de sus últimos videos; sumá tonos en config.json")
    for _, g in cands:
        g.pop("_paleta_ok", None)
        if combinacion(g) in ganadoras:
            g["ganadora"] = True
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
    return max(validos, key=lambda g: puntaje(g, pesos, rng) + (0.5 if g.get("ganadora") else 0)), avisos


def _sin_hud(p):
    return {k: v for k, v in (p or {}).items() if k not in NO_GEN_PAGINA}


def firma(g):
    """Lo que se ve de un video (sin la semilla): genes de página, color y cámara. Dos videos con la misma firma se ven iguales."""
    return "|".join((clave(g, "pagina"), str(g.get("tono") or 0), clave(g, "camara")))


def combinacion(g):
    """Clave de una combinación para la lista negra / ganadoras (sección D6): formato + variante + gancho + título."""
    return "|".join(clave(g, k) for k in ("formato", "combo", "hook", "titulo"))


def _dif(a, b):
    d = abs(float(a) - float(b)) % 360
    return min(d, 360 - d)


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
