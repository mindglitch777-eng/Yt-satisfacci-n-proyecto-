"""Verifica que cada link de la tanda 1 abra el video esperado (YouTube Data API, solo lectura)."""
import json, os, sys, urllib.request
t = json.load(open("tools/tanda1.json")); ids = [r["url"].rsplit("/", 1)[-1] for r in t]
u = "https://www.googleapis.com/youtube/v3/videos?part=snippet,statistics,status,contentDetails&id=" + ",".join(ids) + "&key=" + os.environ["YT_API_KEY"]
it = {x["id"]: x for x in json.load(urllib.request.urlopen(u, timeout=30))["items"]}
out = []
for r, i in zip(t, ids):
    x = it.get(i)
    out.append({"n": r["n"], "id": i, "existe": bool(x), "canal_ok": bool(x) and x["snippet"]["channelTitle"] == r["canal"],
                "titulo": x and x["snippet"]["title"], "canal": x and x["snippet"]["channelTitle"], "vistas": x and int(x["statistics"].get("viewCount", 0)),
                "privacidad": x and x["status"]["privacyStatus"], "insertable": x and x["status"].get("embeddable"), "duracion": x and x["contentDetails"]["duration"]})
json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False, indent=1); print("links", sum(o["existe"] and o["canal_ok"] for o in out), "/", len(out))
