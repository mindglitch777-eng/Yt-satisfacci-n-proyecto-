"""GERENTE: la fábrica diaria. Una corrida = los videos del día, grabados, revisados, subidos y anotados.

    python -m sistema.gerente                      # lo que hace el workflow todos los días
    python -m sistema.gerente --n 1 --sin-subir    # prueba local
    python -m sistema.gerente --simulacro          # prueba rápida de punta a punta (videos de 3 s, nada se sube)

Escenarios cubiertos:
- sin credenciales de YouTube → los MP4 quedan en el Release de GitHub y en history.json como 'sin_subir';
- cuota de YouTube agotada → deja de subir, los que faltan se suben solos en la próxima corrida;
- token vencido/revocado → avisa en sistema/ESTADO.md con el paso a paso para renovarlo;
- un video falla el control de calidad → se regraba con otra semilla y, si sigue fallando, se cambia de genoma;
- pocas combinaciones libres → la anti-repetición se relaja de a poco y lo anota;
- ningún formato activo → corta con error claro.
"""
import argparse, datetime as dt, os, random, shutil, subprocess, sys, time, traceback
from zoneinfo import ZoneInfo
from sistema.comun import (ROOT, HISTORIAL, D, P, anotar_estado, catalogo, config, guardar, historial, leer)
from sistema.genoma import elegir
from publish.metadata import hacer
from publish import upload as UP


# fallas que dependen del formato (otra semilla no las arregla) y fallas de ese genoma puntual (sección D2)
DE_FORMATO = {"satisfactorio", "ficha_completa", "duracion_14_33", "evento_antes_3s", "gancho_y_contador",
              "final_en_ultimo_15", "composicion_como_ref"}
DE_GENOMA = {"huella_unica", "paleta_distinta"}


def horarios(cfg, n, ahora, ocupados=()):
    """Horarios de las próximas 24 h que todavía no tienen video. Idempotente: si la fábrica corre 2 veces
    (o GitHub se saltea un cron y corre el siguiente), nunca programa 2 videos en el mismo horario."""
    tz = ZoneInfo(cfg["zona_horaria"])
    ahora = ahora.astimezone(tz)
    ocup = {dt.datetime.fromisoformat(o).astimezone(dt.timezone.utc).replace(second=0, microsecond=0) for o in ocupados if o}
    res = []
    for hhmm in cfg["horarios_publicacion"]:
        h, m = map(int, hhmm.split(":"))
        t = ahora.replace(hour=h, minute=m, second=0, microsecond=0)
        if t < ahora + dt.timedelta(minutes=30):
            t += dt.timedelta(days=1)
        if t.astimezone(dt.timezone.utc) not in ocup:
            res.append(t)
    return sorted(res)[:n]


def subir_pendientes(hist, avisos, dir_tmp):
    """Reintenta los videos que no se pudieron subir antes (cuota, token, etc.). Los baja del Release si hace falta."""
    hechos = 0
    for h in hist:
        if h.get("estado") != "sin_subir" or not UP.hay_credenciales():
            continue
        mp4 = h.get("archivo", "")
        if not os.path.exists(mp4) and h.get("release_tag"):
            os.makedirs(dir_tmp, exist_ok=True)
            subprocess.run(["gh", "release", "download", h["release_tag"], "-p", os.path.basename(mp4), "-D", dir_tmp, "--clobber"],
                           capture_output=True)
            mp4 = os.path.join(dir_tmp, os.path.basename(mp4))
        if not os.path.exists(mp4):
            continue
        cuando = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1 + hechos)
        try:
            h["video_id"] = UP.subir(mp4, h["meta"], cuando)
            h["estado"], h["publicar_en"] = "subido", cuando.isoformat()
            hechos += 1
        except UP.ErrorSubida as e:
            avisos.append(f"pendiente {os.path.basename(mp4)}: {e.tipo} ({e})")
            if e.tipo in ("cuota", "auth"):
                break
    return hechos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, help="videos de hoy (por defecto config.videos_por_dia)")
    ap.add_argument("--salida", default=P("release"))
    ap.add_argument("--release-tag", default="")
    ap.add_argument("--sin-subir", action="store_true")
    ap.add_argument("--dur", type=float, help="acortar videos (solo pruebas)")
    ap.add_argument("--historial", default=HISTORIAL)
    ap.add_argument("--simulacro", action="store_true")
    a = ap.parse_args()
    if a.simulacro:
        a.dur, a.sin_subir, a.n = a.dur or 3, True, a.n or 2
        if "SISTEMA_DATOS" not in os.environ:
            sys.exit("el simulacro se corre con `python -m sistema.simulacro` (usa una carpeta aparte, no ensucia el repo)")
        a.salida = D("release")
    cfg = config()
    n = max(1, min(a.n or cfg["videos_por_dia"], 6, len(cfg["horarios_publicacion"])))
    if n > 5:
        print("aviso: YouTube permite ~6 subidas por día con la cuota estándar (10.000 unidades)")
    os.makedirs(a.salida, exist_ok=True)
    hist = leer(a.historial, [])
    avisos, ok, fallidos, t0 = [], [], [], time.time()
    if not catalogo(solo_activos=True):
        anotar_estado("Fábrica", ["**ERROR:** no hay formatos activos en sistema/catalogo.json."])
        sys.exit(1)
    if not a.sin_subir and not UP.hay_credenciales():
        avisos.append("faltan los secrets de YouTube: los videos quedan en el Release (MANUAL.md → Credenciales)")
    subidos_previos = 0 if a.sin_subir else subir_pendientes(hist, avisos, os.path.join(a.salida, "pendientes"))

    ahora = dt.datetime.now(dt.timezone.utc)
    hoy = ahora.astimezone(ZoneInfo(cfg["zona_horaria"])).date().isoformat()
    rng = random.Random(f"{hoy}-{len(hist)}")
    slots = horarios(cfg, n, ahora, [h.get("publicar_en") for h in hist if h.get("estado") in ("subido", "sin_subir")])
    if not slots:
        print("Los horarios de las próximas 24 h ya tienen video: nada que hacer.")
        sys.exit(0)
    hoy_genomas, cortar_subida = [], a.sin_subir
    flojos = set()                  # formatos que hoy no pasaron la vara: no se insiste con otra semilla
    for i, cuando in enumerate(slots):
        g = None
        fallas_genoma = {}          # formato → fallas de genoma (paleta/huella) en este horario
        for intento in range(3 + cfg["qc"]["reintentos"]):
            if g is None or g["formato"] in flojos or intento >= 1 + cfg["qc"]["reintentos"]:
                g, av = elegir(hist, hoy_genomas, rng, cfg, evitar=flojos)
                avisos += av
            else:
                g = {**g, "seed": rng.randrange(1, 2 ** 31)}          # mismo genoma, otra semilla
            serie = catalogo()[g["formato"]].get("serie", g["formato"])
            parte = 1 + sum(1 for h in hist if h.get("serie") == serie)
            piezas = (catalogo()[g["formato"]].get("viral") or {}).get("piezas_serie")
            if piezas:                                                   # D5: Part N cambia una pieza y anuncia la próxima
                g = {**g, "pagina": {**g.get("pagina", {}), "parte": parte, "pieza": piezas[(parte - 1) % len(piezas)],
                                     "proxima": piezas[parte % len(piezas)]}}
            base = os.path.join(a.salida, f"{hoy}_{i + 1}_{g['formato']}")
            try:
                from render.record import grabar
                inf = grabar(g, base + ".mp4", dur=a.dur)
            except Exception as e:
                inf = {"ok": False, "error": repr(e), "detalle": traceback.format_exc()[-600:]}
            if inf.get("ok"):
                break
            fallidos.append({"genoma": g, "qc": inf.get("qc"), "error": inf.get("error")})
            g_f, s_f = g["formato"], g["seed"]
            malos = {k for k, v in (inf.get("qc") or {}).items() if not v}
            if malos & DE_FORMATO:
                flojos.add(g["formato"])   # la semilla no cambia la estructura del formato: probar otro
                vara = inf.get("vara") or {}
                if "satisfactorio" in malos:
                    avisos.append(f"vara {g['formato']}: {vara.get('puntaje')} {vara.get('fallas')}")
            elif malos and malos <= DE_GENOMA:
                g = None                   # se ve igual a otro o repite paleta: otro genoma del mismo formato
                fallas_genoma[g_f] = fallas_genoma.get(g_f, 0) + 1
                if fallas_genoma[g_f] >= 2:   # 18/12: si insiste y no sale distinto, el horario pasa a otro formato
                    flojos.add(g_f)           # (antes se perdía el horario entero; mañana el formato vuelve a probar)
            avisos += [f"{g_f}: {n}" for n in inf.get("notas_virales", [])]
            avisos.append(f"QC falló en {g_f} (seed {s_f}): "
                          f"{[k for k, v in (inf.get('qc') or {}).items() if not v] or inf.get('error')}")
        else:
            avisos.append(f"slot {i + 1}: ningún intento pasó el control de calidad, se saltea")
            continue
        hoy_genomas.append(g)
        usados = [str(h.get("titulo") or "").split(" | ")[0] for h in hist[-30:]]   # fase 0: sin títulos repetidos
        meta = hacer(g, parte, usados)
        reg = {"fecha": hoy, "slot": i, "formato": g["formato"], "serie": serie, "parte": parte, "genoma": g, "meta": meta,
               "titulo": meta["title"], "archivo": os.path.relpath(base + ".mp4", ROOT), "release_tag": a.release_tag,
               "publicar_en": cuando.astimezone(dt.timezone.utc).isoformat(), "video_id": None, "estado": "sin_subir",
               "qc": {k: inf.get(k) for k in ("lufs", "true_peak_dbfs", "seg_total", "frames", "huella", "matiz", "matiz_fuerza")}}
        if not cortar_subida and UP.hay_credenciales():
            try:
                reg["video_id"] = UP.subir(base + ".mp4", meta, cuando.astimezone(dt.timezone.utc))
                reg["estado"] = "subido"
            except UP.ErrorSubida as e:
                avisos.append(f"subida: {e.tipo} — {e}")
                if e.tipo in ("cuota", "auth"):
                    cortar_subida = True
        if a.sin_subir and not a.simulacro:
            reg["estado"] = "solo_local"
        guardar(base + ".meta.json", reg)
        hist.append(reg)
        ok.append(reg)
        guardar(a.historial, hist)                                    # se guarda tras cada video: nada se pierde si se corta

    if any("auth" in x for x in avisos):
        avisos.append("→ RENOVAR TOKEN: correr `python tools/obtener_token.py` en tu compu y actualizar el secret YT_REFRESH_TOKEN.")
    lineas = [f"- Última corrida: {ahora.isoformat(timespec='minutes')} ({int(time.time() - t0)} s)",
              f"- Videos hechos: {len(ok)}/{n} · subidos ahora: {sum(r['estado'] == 'subido' for r in ok)}"
              f" · pendientes recuperados: {subidos_previos}",
              f"- Formatos activos: {', '.join(catalogo(solo_activos=True))}"]
    lineas += [f"  - {r['titulo']} → {r['estado']} ({r['publicar_en'][:16]} UTC)" for r in ok]
    lineas += [f"- ⚠️ {x}" for x in dict.fromkeys(avisos)] or ["- Sin avisos."]
    anotar_estado("Fábrica", lineas)
    print("\n".join(lineas))
    if fallidos:
        guardar(os.path.join(a.salida, "fallidos.json"), fallidos)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
