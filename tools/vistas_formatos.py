"""Solo lectura: vistas actuales (Data API) y retención (Analytics) de cada video subido, agrupadas por formato.
python -m tools.vistas_formatos -o vistas.json"""
import argparse, json
from sistema.comun import HISTORIAL, leer
from growth.learn import leer_analytics, leer_vistas

ap = argparse.ArgumentParser(); ap.add_argument("-o", default="vistas.json"); a = ap.parse_args()
hist = [h for h in leer(HISTORIAL, []) if h.get("video_id")]
ids = {h["video_id"]: h["fecha"] for h in hist}
an, aviso = leer_analytics(ids)
vis = leer_vistas(list(ids))
out = {"aviso": aviso, "videos": [{"fecha": h["fecha"], "formato": h["formato"], "id": h["video_id"], "titulo": h.get("titulo"),
                                   "publicar_en": h.get("publicar_en"), "vistas": vis.get(h["video_id"]),
                                   **{k: v for k, v in (an.get(h["video_id"]) or {}).items() if k != "views"}} for h in hist]}
json.dump(out, open(a.o, "w"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False)[:3000])
