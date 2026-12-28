"""Frena los videos programados que todavía no salieron: quedan privados y sin fecha (no se borra nada).
Guarda la fecha original para poder volver a programarlos."""
import datetime as dt, json, sys
from googleapiclient.discovery import build
from publish.upload import credenciales

ahora = dt.datetime.now(dt.timezone.utc)
h = json.load(open("history.json"))
ids = [x["video_id"] for x in h[-30:] if x.get("video_id") and x.get("publicar_en") and dt.datetime.fromisoformat(x["publicar_en"]) > ahora]
yt = build("youtube", "v3", credentials=credenciales(), cache_discovery=False)
out = {"revisados": ids, "frenados": [], "errores": {}}
for it in yt.videos().list(part="status", id=",".join(ids)).execute().get("items", []) if ids else []:
    s = it["status"]
    if s.get("privacyStatus") != "private" or not s.get("publishAt"):
        continue
    try:
        yt.videos().update(part="status", body={"id": it["id"], "status": {"privacyStatus": "private",
            "selfDeclaredMadeForKids": s.get("selfDeclaredMadeForKids", False), "embeddable": s.get("embeddable", True),
            "license": s.get("license", "youtube"), "publicStatsViewable": s.get("publicStatsViewable", True)}}).execute()
        out["frenados"].append({"id": it["id"], "fecha_original": s["publishAt"]})
    except Exception as e:
        out["errores"][it["id"]] = str(e)[:400]
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(json.dumps(out))
