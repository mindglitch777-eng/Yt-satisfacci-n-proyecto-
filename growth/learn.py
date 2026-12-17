"""APRENDIZAJE (cada 3 h): cómo le fue a cada video → pesos de cada pieza del genoma → reporte.

    python -m growth.learn                 # lo que corre el workflow
    python -m growth.learn --falso         # simula métricas (para probar sin YouTube)

0. A las 6 h (Data API, casi en vivo): < 50 vistas → la combinación (formato+variante+gancho+título) va a
   growth/combinaciones.json "lista_negra" y no se vuelve a elegir; > 1K → "ganadora" (se prefiere).
1. Para cada video subido, a las 48 h y a los 7 días, lee YouTube Analytics: vistas, retención (averageViewPercentage),
   duración media, suscriptores ganados, likes y comentarios. Si el token no tiene permiso de Analytics, usa la Data API
   (vistas, likes, comentarios) y avisa.
2. Puntaje = retención × log10(vistas+1) + suscriptores × peso.
3. Recalcula growth/weights.json DESDE CERO cada vez (idempotente): cada video arriba de la mediana es un "éxito"
   para cada valor de gen que usó (Beta(a, b) por valor). El gerente elige con Thompson sampling sobre esos pesos.
4. Escribe growth/REPORTE.md: qué piezas ganan, qué videos superaron 2× la mediana y qué probar.
"""
import argparse, os, datetime as dt, math, random, statistics
from sistema.comun import (COMBINACIONES, METRICAS, PESOS, D, anotar_estado, config, guardar, historial, leer)
from sistema.genoma import combinacion, genes_de

CAMPOS = "views,averageViewPercentage,averageViewDuration,subscribersGained,likes,comments"


def leer_analytics(ids_fechas, falso=False):
    """{video_id: fecha_publicación} → {video_id: métricas}. Devuelve (datos, aviso)."""
    if falso:
        r = random.Random(7)
        return {v: {"views": int(r.lognormvariate(7, 1.3)), "averageViewPercentage": r.uniform(40, 110),
                    "subscribersGained": r.randint(0, 40), "likes": r.randint(0, 300), "comments": r.randint(0, 40)}
                for v in ids_fechas}, None
    from publish.upload import credenciales, hay_credenciales
    if not hay_credenciales() or not ids_fechas:
        return {}, None if ids_fechas == {} else "sin credenciales de YouTube: no se pueden leer métricas"
    from googleapiclient.discovery import build
    out, aviso = {}, None
    try:
        ya = build("youtubeAnalytics", "v2", credentials=credenciales(), cache_discovery=False)
        hoy = dt.date.today().isoformat()
        for vid, fecha in ids_fechas.items():
            r = ya.reports().query(ids="channel==MINE", startDate=fecha[:10], endDate=hoy, metrics=CAMPOS,
                                   filters=f"video=={vid}").execute()
            if r.get("rows"):                                    # sin filas = Analytics todavía no procesó ese video
                out[vid] = dict(zip(CAMPOS.split(","), r["rows"][0]))
        faltan = [v for v in ids_fechas if v not in out]
        if not faltan:
            return out, None
    except Exception as e:                                       # típico: el token no tiene el permiso de Analytics
        aviso = f"Analytics no disponible ({str(e)[:120]}); uso la Data API (sin retención). Renová el token con tools/obtener_token.py"
        faltan = list(ids_fechas)
    yt = build("youtube", "v3", credentials=credenciales(), cache_discovery=False)
    ids = faltan                                                 # Data API: vistas reales aunque Analytics tarde
    for i in range(0, len(ids), 50):
        for it in yt.videos().list(part="statistics", id=",".join(ids[i:i + 50])).execute().get("items", []):
            s = it["statistics"]
            out[it["id"]] = {"views": int(s.get("viewCount", 0)), "likes": int(s.get("likeCount", 0)),
                             "comments": int(s.get("commentCount", 0)), "averageViewPercentage": None, "subscribersGained": 0}
    return out, aviso


def leer_vistas(ids, falso=False):
    """Vistas al momento (Data API: casi en vivo; Analytics tarda ~2 días en tener datos)."""
    if falso:
        r = random.Random(len(ids))
        return {v: int(r.lognormvariate(5, 1.5)) for v in ids}
    from publish.upload import credenciales, hay_credenciales
    if not ids or not hay_credenciales():
        return {}
    from googleapiclient.discovery import build
    yt, out = build("youtube", "v3", credentials=credenciales(), cache_discovery=False), {}
    for i in range(0, len(ids), 50):
        for it in yt.videos().list(part="statistics", id=",".join(ids[i:i + 50])).execute().get("items", []):
            out[it["id"]] = int(it["statistics"].get("viewCount", 0))
    return out


def clasificar_temprano(hist, metr, combs, cfg):
    """D6: a las 6 h, < 50 vistas → la combinación va a lista negra; > 1K → ganadora. Devuelve notas."""
    p, notas = cfg["puntaje"], []
    negra, gan = set(combs.get("lista_negra", [])), set(combs.get("ganadoras", []))
    for h in hist:
        lec = metr.get(h.get("video_id") or "", {}).get(str(p.get("lectura_temprana_horas", 6)))
        if not lec or "views" not in lec:
            continue
        k = combinacion(h["genoma"])
        if lec["views"] < p.get("lista_negra_vistas", 50) and k not in negra and k not in gan:
            negra.add(k); notas.append(f"lista negra: {k} ({lec['views']} vistas a las 6 h · «{h['titulo']}»)")
        elif lec["views"] > p.get("ganadora_vistas", 1000) and k not in gan:
            gan.add(k); negra.discard(k); notas.append(f"ganadora: {k} ({lec['views']} vistas a las 6 h · «{h['titulo']}»)")
    combs["lista_negra"], combs["ganadoras"] = sorted(negra), sorted(gan)
    return notas


def puntaje(m, cfg):
    ret = (m.get("averageViewPercentage") or 50) / 100
    return ret * math.log10((m.get("views") or 0) + 1) + (m.get("subscribersGained") or 0) * cfg["puntaje"]["peso_suscriptores"]


def recalcular_pesos(hist, metr, cfg):
    eval_ = []
    for h in hist:
        snaps = metr.get(h.get("video_id") or "", {})
        if not snaps:
            continue
        largas = {k: v for k, v in snaps.items() if int(k) >= 48}     # la lectura de 6 h solo decide lista negra/ganadora
        if not largas:
            continue
        ult = largas[max(largas, key=int)]
        peso = 1.0 if int(max(largas, key=int)) >= 168 else 0.5     # una lectura de 48 h vale la mitad que una de 7 días
        eval_.append((h, puntaje(ult, cfg), peso, ult))
    pesos = {}
    if len(eval_) < 4:
        return pesos, eval_, None
    med = statistics.median(p for _, p, _, _ in eval_)
    for h, p, w, _ in eval_:
        for gen, val in genes_de(h["genoma"]):
            ab = pesos.setdefault(gen, {}).setdefault(val, [1.0, 1.0])
            ab[0 if p >= med else 1] += w
    return pesos, eval_, med


def decidir_pruebas(combos_, eval_, cfg):
    """Variantes "prueba" → "aprobado" o "retirado" según rindan contra su formato base. Sin humano.
    Devuelve (combos actualizados, notas)."""
    r = cfg.get("pruebas") or {"videos_min": 3, "aprobar_si": 0.9, "retirar_si": 0.7, "videos_max": 6, "decidir_max_en": 0.8}
    notas = []
    for c in combos_:
        if c.get("estado") != "prueba":
            continue
        suyos = [p for h, p, _, _ in eval_ if h["genoma"].get("combo") == c["id"]]
        base = [p for h, p, _, _ in eval_ if h["genoma"].get("formato") == c["formato"] and h["genoma"].get("combo") == "base"]
        if len(suyos) < r["videos_min"] or not base:
            continue
        ratio = statistics.mean(suyos) / max(statistics.mean(base), 1e-9)
        if ratio >= r["aprobar_si"] or (len(suyos) >= r["videos_max"] and ratio >= r["decidir_max_en"]):
            c["estado"] = "aprobado"
        elif ratio < r["retirar_si"] or len(suyos) >= r["videos_max"]:
            c["estado"] = "retirado"
        else:
            continue
        c["decidido"] = {"fecha": dt.date.today().isoformat(), "rinde_vs_base": round(ratio, 2), "videos": len(suyos)}
        notas.append(f"variante {c['id']}: {c['estado'].upper()} (rinde {ratio:.0%} de su formato base en {len(suyos)} videos)")
    return combos_, notas


def reporte(pesos, eval_, med, avisos):
    L = [f"# Reporte de crecimiento — {dt.date.today().isoformat()}", "",
         f"Videos evaluados: **{len(eval_)}**" + (f" · puntaje mediano {med:.2f}" if med else ""), ""]
    if med:
        L += ["## Piezas que ganan (probabilidad de superar la mediana)", "", "| gen | valor | prob. | videos |", "|---|---|---|---|"]
        filas = [(g, v, a / (a + b), a + b - 2) for g, vs in pesos.items() for v, (a, b) in vs.items()]
        for g, v, pr, n in sorted(filas, key=lambda x: -x[2])[:15]:
            L.append(f"| {g} | {v} | {pr:.0%} | {n:g} |")
        L += ["", "## Videos que superaron 2× la mediana", ""]
        top = [(h, p, m) for h, p, _, m in eval_ if p >= 2 * med]
        L += [f"- [{h['titulo']}](https://youtube.com/shorts/{h['video_id']}) — {m.get('views')} vistas, "
              f"retención {m.get('averageViewPercentage') or '?'}%" for h, p, m in top] or ["- Ninguno todavía."]
        flojos = [(g, v) for g, v, pr, n in filas if n >= 6 and pr < .3]
        poco = [(g, v) for g, v, pr, n in filas if n < 2]
        L += ["", "## Qué probar", ""]
        L += [f"- Bajar el uso de **{g}={v}** (rinde por debajo de la mediana en ≥6 videos)." for g, v in flojos[:5]]
        L += [f"- Probar más **{g}={v}** (casi sin datos)." for g, v in poco[:5]]
        if not flojos and not poco:
            L.append("- Sin cambios: el sistema ya reparte bien. Lo que más suma ahora son formatos nuevos.")
    else:
        L.append("Todavía no hay suficientes videos con métricas (hacen falta 4 con al menos 48 h).")
    L += [""] + [f"> ⚠️ {a}" for a in avisos]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--falso", action="store_true")
    a = ap.parse_args()
    cfg = config()
    hist = historial()
    metr = leer(METRICAS, {})
    ahora = dt.datetime.now(dt.timezone.utc)
    pedir = {}                                                # videos que cumplieron 48 h o 7 días y no tienen esa lectura
    for h in hist:
        if not h.get("video_id") or not h.get("publicar_en"):
            continue
        edad = (ahora - dt.datetime.fromisoformat(h["publicar_en"])).total_seconds() / 3600
        for corte in [cfg["puntaje"].get("lectura_temprana_horas", 6)] + cfg["puntaje"]["evaluar_a_las_horas"]:
            if edad >= corte and str(corte) not in metr.get(h["video_id"], {}):
                pedir[h["video_id"]] = (h["publicar_en"], corte)
    temprano = str(cfg["puntaje"].get("lectura_temprana_horas", 6))
    pedir_6h = [v for v, (_, c) in pedir.items() if str(c) == temprano]
    pedir = {v: x for v, x in pedir.items() if str(x[1]) != temprano}
    vistas = leer_vistas(pedir_6h, a.falso)
    for v, n in vistas.items():
        metr.setdefault(v, {})[temprano] = {"views": n, "leido": ahora.isoformat(timespec="minutes")}
    datos, aviso = leer_analytics({v: f for v, (f, _) in pedir.items()}, a.falso)
    for v, m in datos.items():
        metr.setdefault(v, {})[str(pedir[v][1])] = {**m, "leido": ahora.isoformat(timespec="minutes")}
    guardar(METRICAS, metr)
    combs = leer(COMBINACIONES, {})
    notas_6h = clasificar_temprano(hist, metr, combs, cfg)
    if notas_6h:
        guardar(COMBINACIONES, combs)
    pesos, eval_, med = recalcular_pesos(hist, metr, cfg)
    if pesos:
        guardar(PESOS, pesos)
    avisos = ([aviso] if aviso else []) + notas_6h
    from sistema.comun import COMBOS, combos
    cs, notas = decidir_pruebas(combos(False), eval_, cfg)
    if notas:
        guardar(COMBOS, cs)
        avisos += notas
    os.makedirs(D("growth"), exist_ok=True)
    with open(D("growth", "REPORTE.md"), "w", encoding="utf-8") as f:
        f.write(reporte(pesos, eval_, med, avisos))
    anotar_estado("Aprendizaje", [f"- Última lectura: {ahora.isoformat(timespec='minutes')} · métricas nuevas: {len(datos)}"
                                  f" · videos evaluados: {len(eval_)}"] + [f"- ⚠️ {x}" for x in avisos])
    print(f"métricas nuevas: {len(datos)} · evaluados: {len(eval_)}")


if __name__ == "__main__":
    main()
