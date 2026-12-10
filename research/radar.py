"""RADAR (semanal): qué está explotando en el nicho, con la YouTube Data API (YT_API_KEY).

    python -m research.radar            -> research/radar/AAAA-Www.json + RADAR.md
    python -m research.radar --falso    -> datos inventados (prueba sin clave)

Puntajes por video: velocidad = vistas/día; outlier = vistas / mediana del canal; canal nuevo explotando
(< 60 días y un video > 1M). Para cada outlier adivina la mecánica por el título; si no está en las piezas
que tenemos, la marca como "PIEZA QUE FALTA".
Gasto de cuota: ~100 unidades por búsqueda (máx. config.radar.max_busquedas) + ~1 por cada 50 videos.
"""
import argparse, datetime as dt, json, os, random, re, statistics, urllib.parse, urllib.request
from sistema.comun import D, P, anotar_estado, catalogo, config, guardar, leer

API = "https://www.googleapis.com/youtube/v3/"
# palabra del título → mecánica. Las que tenemos se cruzan con los tags del catálogo.
MECANICAS = {
    r"press|crush|hydraulic|squeez": "prensa", r"saw|blade|cut": "sierra", r"jaw|bite": "mandíbulas",
    r"layer|drill|break.*line": "capas", r"scissor|needle|drop": "tijera", r"ellipse|light|laser|ray": "elipse de luz",
    r"race|vs|versus|first|bottom": "carrera", r"center|reach|spiral": "llegar al centro", r"dodge|prime": "esquivar",
    r"song|melod|note": "canción", r"escape|hole|gap": "aro con hueco", r"ring|circle.*break": "anillos que se rompen",
    r"merge|evolv|suika": "merge", r"color|team|battle|war": "batalla de colores", r"hexagon|polygon|zigzag": "polígonos",
    r"hammer|pendulum|slam": "martillo", r"spin|rotat|fan|propeller": "aspas", r"soft|rigid|0%|100%": "blando vs rígido",
    r"multipl|split|double|×2|x2|x3": "multiplicar", r"fill|overflow|full": "llenar",
}
TENEMOS = {"prensa", "sierra", "mandíbulas", "capas", "tijera", "elipse de luz", "carrera", "llegar al centro",
           "esquivar", "canción", "multiplicar", "llenar"}


def get(recurso, **q):
    q["key"] = os.environ["YT_API_KEY"]
    with urllib.request.urlopen(API + recurso + "?" + urllib.parse.urlencode(q), timeout=30) as r:
        return json.load(r)


def mecanicas(titulo):
    t = titulo.lower()
    return sorted({m for pat, m in MECANICAS.items() if re.search(pat, t)})


def datos_reales(cfg, can):
    rc = cfg["radar"]
    desde = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=rc["dias"])).strftime("%Y-%m-%dT%H:%M:%SZ")
    for nombre in can["por_nombre"]:                                   # resolver canales una sola vez
        if nombre not in can["ids"].values():
            it = get("search", part="snippet", q=nombre, type="channel", maxResults=1).get("items", [])
            if it:
                can["ids"][it[0]["snippet"]["channelId"]] = nombre
    vids = set()
    for kw in rc["palabras"][:rc["max_busquedas"]]:
        r = get("search", part="id", q=kw, type="video", videoDuration="short", order="viewCount",
                publishedAfter=desde, maxResults=50)
        vids |= {i["id"]["videoId"] for i in r.get("items", [])}
    for cid in list(can["ids"])[:20]:                                  # últimos videos de cada canal semilla
        up = "UU" + cid[2:]
        try:
            r = get("playlistItems", part="contentDetails", playlistId=up, maxResults=25)
            vids |= {i["contentDetails"]["videoId"] for i in r.get("items", [])}
        except Exception:
            pass
    vids, videos = list(vids), []
    for i in range(0, len(vids), 50):
        r = get("videos", part="snippet,statistics,contentDetails", id=",".join(vids[i:i + 50]))
        for v in r.get("items", []):
            videos.append({"id": v["id"], "titulo": v["snippet"]["title"], "canal_id": v["snippet"]["channelId"],
                           "canal": v["snippet"]["channelTitle"], "publicado": v["snippet"]["publishedAt"],
                           "vistas": int(v["statistics"].get("viewCount", 0))})
    canales = {}
    cids = list({v["canal_id"] for v in videos})
    for i in range(0, len(cids), 50):
        r = get("channels", part="snippet,statistics", id=",".join(cids[i:i + 50]))
        for c in r.get("items", []):
            canales[c["id"]] = {"subs": int(c["statistics"].get("subscriberCount", 0)), "creado": c["snippet"]["publishedAt"]}
    return videos, canales


def datos_falsos():
    r = random.Random(3)
    tit = ["Will the ball escape the ring?", "Every crush = 3 balls", "1 ball vs 10,000 layers", "Merge to the final form",
           "Which color wins the battle?", "Hexagon zigzag x10", "The hydraulic press never misses", "When did you recognize the song?"]
    hoy = dt.datetime.now(dt.timezone.utc)
    vids = [{"id": f"v{i}", "titulo": r.choice(tit), "canal_id": f"c{i % 6}", "canal": f"Canal {i % 6}",
             "publicado": (hoy - dt.timedelta(days=r.randint(1, 14))).isoformat(), "vistas": int(r.lognormvariate(11, 2))}
            for i in range(60)]
    cans = {f"c{k}": {"subs": r.randint(100, 2_000_000), "creado": (hoy - dt.timedelta(days=r.randint(10, 900))).isoformat()}
            for k in range(6)}
    return vids, cans


def analizar(videos, canales):
    hoy = dt.datetime.now(dt.timezone.utc)
    por_canal = {}
    for v in videos:
        por_canal.setdefault(v["canal_id"], []).append(v["vistas"])
    for v in videos:
        dias = max(1, (hoy - dt.datetime.fromisoformat(v["publicado"].replace("Z", "+00:00"))).days)
        med = statistics.median(por_canal[v["canal_id"]]) or 1
        c = canales.get(v["canal_id"], {})
        edad_canal = (hoy - dt.datetime.fromisoformat(c["creado"].replace("Z", "+00:00"))).days if c.get("creado") else 9999
        v.update({"velocidad": round(v["vistas"] / dias), "outlier": round(v["vistas"] / med, 1) if len(por_canal[v["canal_id"]]) > 2 else None,
                  "canal_nuevo_explota": edad_canal < 60 and v["vistas"] > 1_000_000, "subs": c.get("subs"),
                  "mecanicas": mecanicas(v["titulo"]), "url": f"https://www.youtube.com/shorts/{v['id']}"})
        v["falta"] = [m for m in v["mecanicas"] if m not in TENEMOS]
    return sorted(videos, key=lambda v: -(v["velocidad"] * (v["outlier"] or 1)))


def sumar_referencias(top, falso=False, n=8):
    """D7: las portadas de los mejores outliers pasan a reference/virales/radar/ + una línea en RADAR_REFS.md
    (para armar la ficha hace falta sumarles los fotogramas 25/50/75 % y el análisis segundo a segundo)."""
    carpeta = P("reference", "virales", "radar")
    os.makedirs(carpeta, exist_ok=True)
    indice = os.path.join(carpeta, "RADAR_REFS.md")
    ya = open(indice, encoding="utf-8").read() if os.path.exists(indice) else "# Referencias nuevas del radar\n\n"
    nuevas = []
    for v in top[:n]:
        if v["id"] in ya or (v["outlier"] or 0) < 3:
            continue
        if not falso:
            try:
                urllib.request.urlretrieve(f"https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg", os.path.join(carpeta, f"{v['id']}.jpg"))
            except Exception:
                continue
        nuevas.append(f"- {dt.date.today().isoformat()} · [{v['titulo'][:70]}]({v['url']}) · {v['vistas']:,} vistas · "
                      f"{v['outlier']}× · {', '.join(v['mecanicas']) or '?'}")
    if nuevas:
        with open(indice, "w", encoding="utf-8") as f:
            f.write(ya + "\n".join(nuevas) + "\n")
    return nuevas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--falso", action="store_true")
    a = ap.parse_args()
    cfg, can = config(), leer(P("research", "canales.json"))
    if not a.falso and not os.environ.get("YT_API_KEY"):
        anotar_estado("Radar", ["- ⚠️ falta el secret YT_API_KEY: el radar no corrió (MANUAL.md → Credenciales)."])
        print("sin YT_API_KEY")
        return
    videos, canales = datos_falsos() if a.falso else datos_reales(cfg, can)
    top = analizar(videos, canales)[:20]
    for v in top:                                                       # los canales de outliers pasan a ser semillas
        if (v["outlier"] or 0) >= 5 and not a.falso:
            can["ids"].setdefault(v["canal_id"], v["canal"])
    if not a.falso:
        guardar(P("research", "canales.json"), can)
    semana = dt.date.today().strftime("%G-W%V")
    guardar(D("research", "radar", f"{semana}.json"), top)
    refs = sumar_referencias(top, a.falso) if not a.falso else []
    faltan = {}
    for v in top:
        for m in v["falta"]:
            faltan.setdefault(m, []).append(v)
    L = [f"# Radar {semana}", "", f"{len(videos)} videos revisados. Top 20 por velocidad × outlier.", "",
         "| # | video | canal | vistas | vistas/día | outlier | mecánica |", "|---|---|---|---|---|---|---|"]
    for i, v in enumerate(top, 1):
        L.append(f"| {i} | [{v['titulo'][:60]}]({v['url']}) | {v['canal']} | {v['vistas']:,} | {v['velocidad']:,} | "
                 f"{v['outlier'] or '–'}× | {', '.join(v['mecanicas']) or '?'}{' 🆕' if v['canal_nuevo_explota'] else ''} |")
    L += ["", "## Piezas que faltan (mecánicas que todavía no tenemos)", ""]
    L += [f"- **{m}** — {len(vs)} outliers. Ej.: {vs[0]['url']} → grabar 2–3 de estos y subirlos a `reference/videos/raw/`."
          for m, vs in sorted(faltan.items(), key=lambda x: -len(x[1]))] or ["- Ninguna: todo lo que explota ya lo podemos hacer."]
    with open(D("RADAR.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    anotar_estado("Radar", [f"- Semana {semana}: {len(videos)} videos, piezas que faltan: {', '.join(faltan) or 'ninguna'}"
                            f" · referencias nuevas en reference/virales/radar/: {len(refs)}"])
    print(f"radar {semana}: {len(top)} outliers, faltan {list(faltan)}")


if __name__ == "__main__":
    main()
