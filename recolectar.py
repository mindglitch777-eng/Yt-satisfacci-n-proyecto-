"""Recolector de datos públicos de YouTube (Data API v3). Lee pedido.json y escribe datos/<fase>.json.

fases:
  descubrir  search.list por cuadrante -> videos.list -> channels.list
  canales    Shorts recientes y populares de cada canal elegido
  detalle    comentarios principales y fotogramas públicos de videos elegidos
Cuota: search.list tiene un cupo aparte de 100 llamadas por día; el resto cuesta 1 unidad de 10.000.
"""
import datetime as dt, io, json, os, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

API = "https://www.googleapis.com/youtube/v3/"
USO = {"search": 0, "otras": 0}
ERRORES = []


def get(recurso, **q):
    USO["search" if recurso == "search" else "otras"] += 1
    q["key"] = os.environ["YT_API_KEY"]
    try:
        with urllib.request.urlopen(API + recurso + "?" + urllib.parse.urlencode(q), timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            motivo = json.load(e)["error"]["errors"][0]["reason"]
        except Exception:
            motivo = str(e.code)
        ERRORES.append({"recurso": recurso, "motivo": motivo,
                        "q": {k: v for k, v in q.items() if k != "key" and len(str(v)) < 200}})
        return {}


def lotes(xs, n=50):
    xs = list(xs)
    return [xs[i:i + n] for i in range(0, len(xs), n)]


def videos(ids):
    def uno(lote):
        return get("videos", part="snippet,statistics,contentDetails,status", id=",".join(lote)).get("items", [])
    sal = {}
    with ThreadPoolExecutor(6) as ex:
        for items in ex.map(uno, lotes(ids)):
            for v in items:
                s, e, c = v["snippet"], v.get("statistics", {}), v.get("contentDetails", {})
                sal[v["id"]] = {
                    "id": v["id"], "titulo": s["title"], "canal_id": s["channelId"], "canal": s["channelTitle"],
                    "publicado": s["publishedAt"], "duracion": c.get("duration"), "vistas": e.get("viewCount"),
                    "likes": e.get("likeCount"), "comentarios": e.get("commentCount"),
                    "idioma": s.get("defaultAudioLanguage") or s.get("defaultLanguage"),
                    "tags": s.get("tags", [])[:15], "desc": s.get("description", "")[:300],
                    "para_ninos": v.get("status", {}).get("madeForKids"), "captions": c.get("caption")}
    return sal


def canales(ids):
    sal = {}
    for lote in lotes(ids):
        for c in get("channels", part="snippet,statistics,status", id=",".join(lote)).get("items", []):
            s, e = c["snippet"], c.get("statistics", {})
            sal[c["id"]] = {
                "id": c["id"], "nombre": s["title"], "handle": s.get("customUrl"), "creado": s["publishedAt"],
                "pais": s.get("country"), "desc": s.get("description", "")[:400], "subs": e.get("subscriberCount"),
                "vistas": e.get("viewCount"), "videos": e.get("videoCount"),
                "para_ninos": c.get("status", {}).get("madeForKids")}
    return sal


def descubrir(p):
    trabajos = [(cuad, q, orden) for cuad, g in p["cuadrantes"].items() for q, orden in g["busquedas"]]
    assert len(trabajos) <= p["max_busquedas"], "demasiadas búsquedas"

    def uno(t):
        cuad, q, orden = t
        r = get("search", part="id", q=q, type="video", videoDuration="short", order=orden, maxResults=50,
                publishedAfter=p["desde"], relevanceLanguage=p["cuadrantes"][cuad]["idioma"])
        return t, [i["id"]["videoId"] for i in r.get("items", [])]

    origen = {}
    with ThreadPoolExecutor(6) as ex:
        for (cuad, q, orden), ids in ex.map(uno, trabajos):
            for i in ids:
                origen.setdefault(i, []).append([cuad, q, orden])
    vs = videos(origen)
    for i, v in vs.items():
        v["origen"] = origen[i]
    return {"videos": vs, "canales": canales({v["canal_id"] for v in vs.values()} | set(p.get("canales_extra", [])))}


def de_canal(p):
    def uno(cid):
        sal = {}
        # UUSH = Shorts del canal; UUPS = Shorts populares. Prefijos no documentados por Google.
        for lista, pref in (("recientes", "UUSH"),) + ((("populares", "UUPS"),) if p.get("populares", 1) else ()):
            sal[lista], tok = [], None
            for _ in range(p.get("paginas", 1) if lista == "recientes" else 1):
                r = get("playlistItems", part="contentDetails", playlistId=pref + cid[2:], maxResults=50,
                        **({"pageToken": tok} if tok else {}))
                sal[lista] += [i["contentDetails"]["videoId"] for i in r.get("items", [])]
                tok = r.get("nextPageToken")
                if not tok:
                    break
        return cid, sal

    with ThreadPoolExecutor(6) as ex:
        listas = dict(ex.map(uno, p["canales"]))
    ids = {i for l in listas.values() for xs in l.values() for i in xs}
    return {"listas": listas, "videos": videos(ids), "canales": canales(p["canales"])}


def bajar(url):
    try:
        with urllib.request.urlopen(url, timeout=15) as r:
            return r.read()
    except Exception:
        return None


def detalle(p):
    from PIL import Image
    os.makedirs("datos/fotogramas", exist_ok=True)

    def uno(vid):
        r = get("commentThreads", part="snippet", videoId=vid, order="relevance", maxResults=20, textFormat="plainText")
        com = [{"texto": c["snippet"]["topLevelComment"]["snippet"]["textDisplay"][:300],
                "likes": c["snippet"]["topLevelComment"]["snippet"]["likeCount"]} for c in r.get("items", [])]
        ims = []
        for n in ("oardefault", "hq1", "hq2", "hq3"):      # portada vertical y fotogramas al 25/50/75 %
            b = bajar(f"https://i.ytimg.com/vi/{vid}/{n}.jpg")
            if b:
                im = Image.open(io.BytesIO(b)).convert("RGB")
                if im.width > im.height:                    # el Short viene centrado con barras a los lados
                    w = round(im.height * 9 / 16)
                    im = im.crop(((im.width - w) // 2, 0, (im.width + w) // 2, im.height))
                ims.append(im.resize((203, 360)))
        if ims:
            hoja = Image.new("RGB", (203 * len(ims), 360))
            for k, im in enumerate(ims):
                hoja.paste(im, (203 * k, 0))
            hoja.save(f"datos/fotogramas/{vid}.jpg", quality=80)
        return vid, {"comentarios": com, "fotogramas": len(ims)}

    with ThreadPoolExecutor(8) as ex:
        return {"videos": dict(ex.map(uno, p["videos"]))}


def correr(p):
    USO.update(search=0, otras=0)
    ERRORES.clear()
    sal = {"descubrir": descubrir, "canales": de_canal, "detalle": detalle}[p["fase"]](p)
    sal["meta"] = {"recolectado": dt.datetime.now(dt.timezone.utc).isoformat(), "uso": dict(USO), "errores": list(ERRORES)}
    with open(f"datos/{p.get('salida', p['fase'])}.json", "w", encoding="utf-8") as f:
        json.dump(sal, f, ensure_ascii=False)
    print({k: len(v) for k, v in sal.items()}, USO, ERRORES[:5])


if __name__ == "__main__":
    pedido = json.load(open("pedido.json", encoding="utf-8"))
    os.makedirs("datos", exist_ok=True)
    for tarea in pedido.get("tareas", [pedido]):
        correr(tarea)
