"""Qué formatos del nicho DURAN: foto de vistas de los últimos ~200 videos de cada canal semilla.
  python tools/longevidad.py base   -> research/longevidad/base.json   (~250 unidades de cuota)
  python tools/longevidad.py delta  -> research/longevidad/delta.json  (vuelve a leer vistas de los >30 días: vistas/día ACTUALES)
"""
import json, os, re, sys, time, urllib.request, urllib.parse, datetime as dt
KEY = os.environ["YT_API_KEY"]; D = "research/longevidad"; PAGINAS = 4; MAX_CANALES = 30
gasto = 0
def api(ep, **p):
    global gasto; gasto += 1
    p["key"] = KEY
    return json.load(urllib.request.urlopen(f"https://www.googleapis.com/youtube/v3/{ep}?" + urllib.parse.urlencode(p)))
def seg(d):
    m = re.match(r"P(?:\d+D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d or "")
    return int(m.group(1) or 0)*3600 + int(m.group(2) or 0)*60 + int(m.group(3) or 0) if m else None
def stats(ids):
    out = {}
    for i in range(0, len(ids), 50):
        for it in api("videos", part="snippet,statistics,contentDetails", id=",".join(ids[i:i+50]))["items"]:
            out[it["id"]] = {"id": it["id"], "canal": it["snippet"]["channelTitle"], "canal_id": it["snippet"]["channelId"],
                             "titulo": it["snippet"]["title"], "publicado": it["snippet"]["publishedAt"],
                             "vistas": int(it["statistics"].get("viewCount", 0)), "likes": int(it["statistics"].get("likeCount", 0) or 0),
                             "comentarios": int(it["statistics"].get("commentCount", 0) or 0), "seg": seg(it["contentDetails"]["duration"])}
    return out
ahora = dt.datetime.now(dt.timezone.utc)
if sys.argv[1] == "base":
    s = json.load(open(f"{D}/semillas.json"))
    canales = list(dict.fromkeys(s["canales"] + [v["canal_id"] for v in stats(s["videos"]).values()]))[:MAX_CANALES]
    ups = {}
    for i in range(0, len(canales), 50):
        for it in api("channels", part="contentDetails,snippet,statistics", id=",".join(canales[i:i+50]))["items"]:
            ups[it["id"]] = (it["contentDetails"]["relatedPlaylists"]["uploads"], it["snippet"]["title"], it["statistics"])
    ids = []
    for cid, (pl, nombre, st) in ups.items():
        tok = None
        for _ in range(PAGINAS):
            p = {"part": "contentDetails", "playlistId": pl, "maxResults": 50}
            if tok: p["pageToken"] = tok
            try: r = api("playlistItems", **p)
            except Exception as e: print("falla", nombre, e); break
            ids += [x["contentDetails"]["videoId"] for x in r["items"]]
            tok = r.get("nextPageToken")
            if not tok: break
    vids = stats(list(dict.fromkeys(ids)))
    json.dump({"tomado": ahora.isoformat(), "canales": {k: {"nombre": v[1], **v[2]} for k, v in ups.items()},
               "videos": list(vids.values())}, open(f"{D}/base.json", "w"), ensure_ascii=False)
    print(f"base: {len(ups)} canales, {len(vids)} videos, cuota ~{gasto} unidades")
else:
    b = json.load(open(f"{D}/base.json")); t0 = dt.datetime.fromisoformat(b["tomado"])
    viejos = [v for v in b["videos"] if (ahora - dt.datetime.fromisoformat(v["publicado"].replace("Z","+00:00"))).days > 30 and v["vistas"] >= 20000]
    nue = stats([v["id"] for v in viejos]); horas = (ahora - t0).total_seconds()/3600
    out = [{"id": v["id"], "antes": v["vistas"], "ahora": nue[v["id"]]["vistas"], "por_dia": round((nue[v["id"]]["vistas"]-v["vistas"])*24/horas)}
           for v in viejos if v["id"] in nue]
    json.dump({"desde": b["tomado"], "hasta": ahora.isoformat(), "horas": round(horas,1), "videos": out}, open(f"{D}/delta.json","w"))
    print(f"delta: {len(out)} videos viejos, {horas:.1f} h, cuota ~{gasto} unidades")
