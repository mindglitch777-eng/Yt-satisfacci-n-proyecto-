"""Vistas, duración y canal de una lista de ids (YouTube Data API videos.list: 1 unidad cada 50 ids)."""
import json, os, re, sys, urllib.request
ids = [l.strip() for l in open(sys.argv[1]) if l.strip() and not l.startswith("#")]
out = []
for i in range(0, len(ids), 50):
    q = ",".join(ids[i:i+50])
    url = f"https://www.googleapis.com/youtube/v3/videos?part=snippet,statistics,contentDetails&id={q}&key={os.environ['YT_API_KEY']}"
    for it in json.load(urllib.request.urlopen(url))["items"]:
        d = it["contentDetails"]["duration"]; m = re.match(r"PT(?:(\d+)M)?(?:(\d+)S)?", d)
        seg = int(m.group(1) or 0) * 60 + int(m.group(2) or 0) if m else None
        out.append({"id": it["id"], "vistas": int(it["statistics"].get("viewCount", 0)), "seg": seg,
                    "publicado": it["snippet"]["publishedAt"][:10], "canal": it["snippet"]["channelTitle"],
                    "titulo": it["snippet"]["title"]})
out.sort(key=lambda x: -x["vistas"])
json.dump(out, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
for x in out: print(x["vistas"], x["seg"], x["publicado"], x["id"], x["canal"], "|", x["titulo"][:70])
