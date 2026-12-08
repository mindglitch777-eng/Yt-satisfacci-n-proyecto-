"""ARQUITECTO (semanal): propone variantes nuevas, las graba, las juzga y las pone A PRUEBA solo (sin humano).
config.aprobacion_humana = true vuelve al modo PR (mergear = aprobar).

    python -m architect.propose                  # lo que corre el workflow de los sábados
    python -m architect.propose --sin-grabar     # solo propone (prueba)
    python -m architect.propose --dur 3          # graba candidatos cortos (prueba)

Tipos de candidato (de más barato a más nuevo):
1. VARIANTE: genes de página nuevos (para formatos que declaran "genes_pagina" en el catálogo: colores, ×2/×3, piel…).
2. ÁNGULO: ganchos + títulos nuevos (motor de ideas por datos, sin IA: ver ARQUITECTURA_V3.md, se construye en la fase 2).
3. HÍBRIDO: máquina de un formato + arena/regla/final de otro (se activa cuando existan piezas en architect/parts/).
Elige según los pesos del aprendizaje (lo que rinde) + novedad, y deja `candidatos_por_semana`.

Juez: graba cada candidato y lo rechaza si falla el QC, rompe sistema/REGLAS.json (duración, clímax, primer premio,
hook de 3–8 palabras con 1–2 resaltadas) o queda por debajo de la vara de satisfacción calibrada con los virales.
Los que pasan entran a sistema/combos.json como "prueba"; growth/learn.py los aprueba o retira según retención.
"""
import argparse, datetime as dt, itertools, json, os, random, re
from sistema.comun import D, P, PESOS, anotar_estado, catalogo, combos, config, guardar, leer
from sistema.hook import dibujar

REGLAS = leer(P("sistema", "REGLAS.json"))


def hook_valido(h, zona):
    palabras = h.split()
    res = len(re.findall(r"\*[^*]+\*", h))
    if not (REGLAS["hook_palabras"][0] <= len(palabras) <= REGLAS["hook_palabras"][1]):
        return False
    if not (REGLAS["hook_resaltadas"][0] <= res <= REGLAS["hook_resaltadas"][1]):
        return False
    try:
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            dibujar(h, zona or [0.05, 0.25], os.path.join(td, "h.png"))
        return True
    except ValueError:
        return False


def variantes(fmt):
    """Combinaciones de perillas reales de la página (catálogo → genes_pagina), sin la de fábrica.
    Los textos pueden usar {otra_perilla} para que el gancho diga la verdad (ej. "splits into {split}")."""
    gp = fmt.get("genes_pagina") or {}
    libres = {k: v for k, v in gp.items() if not (isinstance(v, str) and "{" in v)}
    plantillas = {k: v for k, v in gp.items() if k not in libres}
    out = []
    for vals in itertools.product(*libres.values()):
        ctl = dict(zip(libres, vals))
        if all(v == libres[k][0] for k, v in ctl.items()):
            continue                                   # igual al formato aprobado: no es variante
        ctl.update({k: t.format(**ctl) for k, t in plantillas.items()})
        out.append(ctl)
    return out


def peso_formato(pesos, f):
    a, b = pesos.get("formato", {}).get(f, [1, 1])
    return a / (a + b)


def proponer(cfg, rng):
    cat, existentes, pesos = catalogo(solo_activos=True), combos(False), leer(PESOS, {})
    radar = sorted(os.listdir(D("research", "radar"))) if os.path.isdir(D("research", "radar")) else []
    radar_tit = [v["titulo"] for v in leer(D("research", "radar", radar[-1]), [])] if radar else []
    ganadores = sorted(((v, a / (a + b)) for v, (a, b) in pesos.get("hook", {}).items()), key=lambda x: -x[1])[:5]
    cands, notas = [], []
    hoy = dt.date.today().isoformat()
    for f, fmt in cat.items():
        # 1) variantes de genes de página
        for ctl in variantes(fmt):
            if ctl not in [c.get("ctl") for c in existentes if c["formato"] == f]:
                c = {"tipo": "variante", "formato": f, "ctl": ctl,
                     "controles_fijos": {k: [v] for k, v in ctl.items()}, "novedad": 1.0}
                if fmt.get("titulos_variante"):          # títulos honestos: dicen el número real de la variante
                    c["titulos"] = [t.format(**ctl) for t in fmt["titulos_variante"]]
                cands.append(c)
    piezas = leer(P("architect", "parts", "index.json"), {})
    if not all(piezas.get(k) for k in ("maquinas", "arenas")):
        notas.append("híbridos en espera: faltan piezas en architect/parts/ (paso 6 de SISTEMA.md)")
    if not any(fmt.get("genes_pagina") for fmt in cat.values()):
        notas.append("ningún formato activo declara genes_pagina: no hay variantes de página")
    for c in cands:
        c["puntaje"] = c["novedad"] * (0.5 + peso_formato(pesos, c["formato"])) + rng.random() * 0.2
    cands.sort(key=lambda c: -c["puntaje"])
    elegidos, por_formato = [], {}
    for c in cands:                                   # variedad: como mucho 2 por formato
        if por_formato.get(c["formato"], 0) < 2:
            elegidos.append(c)
            por_formato[c["formato"]] = por_formato.get(c["formato"], 0) + 1
        if len(elegidos) >= cfg["arquitecto"]["candidatos_por_semana"]:
            break
    for i, c in enumerate(elegidos):
        c["id"] = f"{c['formato']}-{c['tipo']}-{hoy}-{i + 1}"
        c["creado"] = hoy
    return elegidos, notas


def juzgar(c, inf):
    fallas = [k for k, v in (inf.get("qc") or {}).items() if not v]
    if not inf.get("ok") and not fallas:
        fallas.append(inf.get("error", "el grabador falló"))
    dur = inf.get("seg") or 0
    if not (REGLAS["duracion_seg"][0] <= dur <= REGLAS["duracion_seg"][1]):
        fallas.append(f"duración {dur}s fuera de {REGLAS['duracion_seg']}")
    ev = inf.get("eventos") or []
    premios = [e["t"] for e in ev if e.get("tipo") == "premio"]
    if premios and not (REGLAS["primer_premio_seg"][0] <= premios[0] <= REGLAS["primer_premio_seg"][1]):
        fallas.append(f"primer premio a los {premios[0]}s")
    clim = [e["t"] for e in ev if e.get("tipo") == "climax"]
    if clim and not (REGLAS["climax_seg"][0] <= clim[0] <= REGLAS["climax_seg"][1]):
        fallas.append(f"clímax a los {clim[0]}s")
    v = inf.get("vara")
    if v and v["puntaje"] < v.get("umbral", 0):          # un formato nuevo tiene que estar a la altura de los virales
        fallas.append(f"poco satisfactorio ({v['puntaje']} < {v['umbral']}): {'; '.join(v['fallas'][:3])}")
    return fallas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sin-grabar", action="store_true")
    ap.add_argument("--dur", type=float)
    ap.add_argument("--escribir-combos", action="store_true", help="(workflow) agrega los candidatos a combos.json en la rama del PR")
    a = ap.parse_args()
    cfg = config()
    semana = dt.date.today().strftime("%G-W%V")
    out = D("architect", "propuestas", semana)
    os.makedirs(out, exist_ok=True)
    rng = random.Random(semana)
    elegidos, notas = proponer(cfg, rng)
    aprobables = []
    for c in elegidos:
        if a.sin_grabar:
            aprobables.append(c)
            continue
        from render.record import grabar
        fmt = catalogo()[c["formato"]]
        g = {"formato": c["formato"], "combo": c["id"], "seed": rng.randrange(1, 2 ** 31), "tono": 0,
             "pagina": c.get("pagina", {}), "controles": {**{k: v[0] for k, v in fmt.get("controles", {}).items()},
                                                          **(c.get("ctl") or {})}, "titulo": 0}
        if c.get("hooks") and fmt.get("hook_zona"):
            g["hook_texto"] = c["hooks"][0]
        inf = grabar(g, os.path.join(out, c["id"] + ".mp4"), dur=a.dur)
        if a.dur:
            inf["seg"] = fmt["duracion"]                     # prueba corta: no se juzga la duración
        c["juez"] = juzgar(c, inf)
        c["cuadros"] = os.path.relpath(inf.get("cuadros_control", ""), D()) if inf.get("cuadros_control") else None
        if c["juez"]:
            notas.append(f"juez rechazó {c['id']}: {', '.join(c['juez'])}")
        else:
            aprobables.append(c)
    guardar(os.path.join(out, "candidatos.json"), aprobables)
    humano = cfg.get("aprobacion_humana", False)
    if (a.escribir_combos or not humano) and aprobables and not a.sin_grabar:
        from sistema.comun import COMBOS
        estado = "aprobado" if humano else "prueba"   # sin humano: entra a prueba; el aprendizaje decide si queda
        nuevos = [{k: v for k, v in c.items() if k not in ("puntaje", "novedad", "juez")} | {"estado": estado}
                  for c in aprobables]
        guardar(COMBOS, combos(False) + nuevos)
    L = [f"## Arquitecto — propuestas de la semana {semana}", "",
         ("**Mergear este PR = aprobar.** Cerrar = rechazar." if humano else
          "Pasaron juez + QC + vara de satisfacción → entran **a prueba** (máx. "
          f"{cfg.get('pruebas_por_dia', 1)} por día). El aprendizaje las aprueba o retira solo según retención."), ""]
    for c in aprobables:
        L += [f"### {c['id']} ({c['tipo']})", f"- Formato: `{c['formato']}`"]
        if c.get("ctl"):
            L.append(f"- Perillas: `{json.dumps(c['ctl'], ensure_ascii=False)}`")
        if c.get("hooks"):
            L += [f"- Ángulo: {c.get('angulo', '')}", f"- Ganchos: {' · '.join(c['hooks'])}", f"- Títulos: {' · '.join(c['titulos'])}"]
        if c.get("cuadros"):
            L.append(f"\n![6 cuadros]({os.environ.get('URL_IMAGENES', '')}{c['cuadros']})")
        L.append("")
    L += ["### Notas", ""] + [f"- {n}" for n in notas] if notas else []
    with open(os.path.join(out, "PR.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    anotar_estado("Arquitecto", [f"- Semana {semana}: {len(aprobables)} variantes " + ("para aprobar" if humano else "a prueba")] + [f"- {n}" for n in notas])
    print("\n".join(L))


if __name__ == "__main__":
    main()
