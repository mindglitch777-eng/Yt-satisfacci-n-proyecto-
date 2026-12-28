"""Diagnóstico de solo lectura: estado en YouTube de los últimos videos subidos (privacidad, para niños, restricciones, vistas)."""
import json, sys
from googleapiclient.discovery import build
from publish.upload import credenciales

h = json.load(open("history.json"))
ids = [x["video_id"] for x in h[-60:] if x.get("video_id")]
yt = build("youtube", "v3", credentials=credenciales(), cache_discovery=False)
out = {"videos": {}}
for i in range(0, len(ids), 50):
    r = yt.videos().list(part="status,statistics,contentDetails,snippet", id=",".join(ids[i:i + 50])).execute()
    for it in r.get("items", []):
        s, st, cd, sn = it["status"], it.get("statistics", {}), it.get("contentDetails", {}), it["snippet"]
        out["videos"][it["id"]] = {"privacy": s.get("privacyStatus"), "upload": s.get("uploadStatus"),
            "rechazo": s.get("rejectionReason"), "falla": s.get("failureReason"), "kids": s.get("madeForKids"),
            "kids_decl": s.get("selfDeclaredMadeForKids"), "publishAt": s.get("publishAt"), "licencia": s.get("license"),
            "embeb": s.get("embeddable"), "stats_publicas": s.get("publicStatsViewable"), "views": st.get("viewCount"),
            "likes": st.get("likeCount"), "comentarios": st.get("commentCount"), "rating": cd.get("contentRating"),
            "region": cd.get("regionRestriction"), "dur": cd.get("duration"), "publicado": sn.get("publishedAt"),
            "categoria": sn.get("categoryId"), "idioma": sn.get("defaultAudioLanguage"), "titulo": sn.get("title")}
out["faltan"] = [i for i in ids if i not in out["videos"]]
ch = yt.channels().list(part="status,statistics,brandingSettings,contentDetails", mine=True).execute().get("items", [{}])[0]
out["canal"] = {"status": ch.get("status"), "stats": ch.get("statistics"), "kids_default": ch.get("brandingSettings", {}).get("channel", {}).get("madeForKids")}
json.dump(out, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
print("ok", len(out["videos"]), "faltan", out["faltan"])
