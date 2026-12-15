"""Formatos virales que DURAN y los que EXPLOTAN hoy (solo lectura, YouTube Data API con YT_API_KEY).

    python -m research.longevos -o out/longevos.json --miniaturas out/mini

Junta los Shorts (<= 3 min) de los canales de research/canales.json y de los canales que aparecen en
búsquedas del nicho. Por video: vistas, edad en días, vistas/día. Marca:
  dura    = >= 1M vistas y >= 120 días de edad
  explota = <= 45 días y >= 50.000 vistas/día
Baja la miniatura de los mejores para mirarlos sin abrir YouTube.
"""
import argparse, datetime as dt, json, os, re, urllib.parse, urllib.request
from pathlib import Path

API = "https://www.googleapis.com/youtube/v3/"
BUSQUEDAS = ["satisfying ball multiply", "1 ball vs", "can 1 ball fill", "ball escape ring satisfying",
             "bouncing ball satisfying shorts", "will the ball escape", "marble race satisfying",
             "satisfying physics simulation shorts", "ball multiplies every bounce", "who wins ball battle",
             "satisfying algorithm visualization", "oddly satisfying simulation", "ball bounce speed every bounce",
             "until the planck length"]


def get(recurso, **q):
    q["key"] = os.environ["YT_API_KEY"]
    with urllib.request.urlopen(API + recurso + "?" + urllib.parse.urlencode(q), timeout=30) as r:
        return json.load(r)


def dur_s(iso):
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    return sum(int(x or 0) * k for x, k in zip(m.groups(), (3600, 60, 1))) if m else 9999


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("-o", required=True); ap.add_argument("--miniaturas")
    ap.add_argument("--por_canal", type=int, default=400); ap.add_argument("--max_canales", type=int, default=45)
    ap.add_argument("--ids", default="", help="solo bajar miniaturas de estos ids (coma)")
    a = ap.parse_args()
    if a.ids:
        Path(a.miniaturas).mkdir(parents=True, exist_ok=True)
        for i in [x.strip() for x in a.ids.split(",") if x.strip()]:
            for cual in ("hqdefault", "hq1", "hq2", "hq3"):
                try:
                    urllib.request.urlretrieve(f"https://i.ytimg.com/vi/{i}/{cual}.jpg", f"{a.miniaturas}/{i}_{cual}.jpg")
                except Exception as e:
                    print("mini falló", i, cual, e)
        return
    canales = dict(json.load(open("research/canales.json")).get("ids", {}))
    desde_busqueda = {}
    for q in BUSQUEDAS:
        try:
            r = get("search", part="snippet", q=q, type="video", videoDuration="short", order="viewCount", maxResults=50)
        except Exception as e:
            print("búsqueda falló", q, e); continue
        for it in r.get("items", []):
            c = it["snippet"]["channelId"]; desde_busqueda[c] = desde_busqueda.get(c, 0) + 1
    for c, n in sorted(desde_busqueda.items(), key=lambda x: -x[1]):
        if len(canales) >= a.max_canales: break
        canales.setdefault(c, "?")
    ahora = dt.datetime.now(dt.timezone.utc); videos = []
    info = get("channels", part="snippet,statistics,contentDetails", id=",".join(list(canales)[:50]))
    for ch in info.get("items", []):
        up = ch["contentDetails"]["relatedPlaylists"]["uploads"]; nombre = ch["snippet"]["title"]
        subs = int(ch["statistics"].get("subscriberCount", 0)); ids, tok = [], None
        while len(ids) < a.por_canal:
            try:
                r = get("playlistItems", part="contentDetails", playlistId=up, maxResults=50, **({"pageToken": tok} if tok else {}))
            except Exception as e:
                print("lista falló", nombre, e); break
            ids += [x["contentDetails"]["videoId"] for x in r.get("items", [])]; tok = r.get("nextPageToken")
            if not tok: break
        for i in range(0, len(ids), 50):
            r = get("videos", part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50]))
            for v in r.get("items", []):
                if dur_s(v.get("contentDetails", {}).get("duration")) > 180: continue
                pub = dt.datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))
                edad = max((ahora - pub).days, 1); vis = int(v["statistics"].get("viewCount", 0))
                videos.append({"id": v["id"], "titulo": v["snippet"]["title"], "canal": nombre, "subs": subs,
                               "publicado": pub.date().isoformat(), "edad_dias": edad, "vistas": vis,
                               "vistas_dia": round(vis / edad), "likes": int(v["statistics"].get("likeCount", 0)),
                               "dura": vis >= 1_000_000 and edad >= 120, "explota": edad <= 45 and vis / edad >= 50_000,
                               "url": f"https://www.youtube.com/shorts/{v['id']}"})
    videos.sort(key=lambda x: -x["vistas"])
    Path(a.o).parent.mkdir(parents=True, exist_ok=True)
    json.dump({"fecha": ahora.isoformat(), "canales": len(info.get("items", [])), "videos": videos}, open(a.o, "w"), ensure_ascii=False, indent=1)
    print(len(videos), "shorts;", sum(x["dura"] for x in videos), "duran;", sum(x["explota"] for x in videos), "explotan")
    if a.miniaturas:
        Path(a.miniaturas).mkdir(parents=True, exist_ok=True)
        elegidos = [x for x in videos if x["dura"] or x["explota"]][:160]
        for x in elegidos:
            try:
                urllib.request.urlretrieve(f"https://i.ytimg.com/vi/{x['id']}/hqdefault.jpg", f"{a.miniaturas}/{x['id']}.jpg")
            except Exception as e:
                print("mini falló", x["id"], e)


if __name__ == "__main__":
    main()
