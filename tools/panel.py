"""Datos del panel del canal (solo lectura): canal, vistas por día, últimos videos y robots (workflows)."""
import datetime as dt, json, os, re, sys, urllib.request
from googleapiclient.discovery import build
from publish.upload import credenciales

out = sys.argv[1]; os.makedirs(out, exist_ok=True)
ahora = dt.datetime.now(dt.timezone.utc)
cred = credenciales()
yt = build("youtube", "v3", credentials=cred, cache_discovery=False)
ya = build("youtubeAnalytics", "v2", credentials=cred, cache_discovery=False)
w = lambda n, rows: json.dump(rows, open(os.path.join(out, n), "w"), ensure_ascii=False, indent=1)

ch = yt.channels().list(part="statistics", mine=True).execute()["items"][0]["statistics"]
w("canal.json", [{"suscriptores": int(ch["subscriberCount"]), "vistas_totales": int(ch["viewCount"]),
                  "videos": int(ch["videoCount"]), "leido": ahora.isoformat(timespec="minutes")}])

ini = (ahora - dt.timedelta(days=30)).date().isoformat(); fin = ahora.date().isoformat()
r = ya.reports().query(ids="channel==MINE", startDate=ini, endDate=fin, dimensions="day",
                       metrics="views,engagedViews,subscribersGained,subscribersLost", sort="day").execute()
cols = [c["name"] for c in r["columnHeaders"]]
w("dias.json", [dict(zip(["dia", "vistas", "vistas_comprometidas", "subs_ganados", "subs_perdidos"], row)) for row in r.get("rows", [])])

h = json.load(open("history.json")); m = json.load(open("growth/metricas.json"))
ult = [x for x in h if x.get("video_id")][-30:]
st = {}
ids = [x["video_id"] for x in ult]
for i in range(0, len(ids), 50):
    for it in yt.videos().list(part="statistics,status", id=",".join(ids[i:i + 50])).execute().get("items", []):
        st[it["id"]] = (int(it["statistics"].get("viewCount", 0)), it["status"]["privacyStatus"])
filas = []
for x in reversed(ult):
    v = x["video_id"]; vis, priv = st.get(v, (None, "eliminado"))
    filas.append({"video": v, "publica": (x.get("publicar_en") or "")[:16].replace("T", " "), "formato": x["formato"],
                  "titulo": re.sub(r" #shorts$", "", x.get("titulo") or ""), "vistas_6h": ((m.get(v) or {}).get("6") or {}).get("views"),
                  "vistas_hoy": vis, "estado": priv})
w("videos.json", filas)

API = f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}"
def gh(p):
    rq = urllib.request.Request(API + p, headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"})
    return json.load(urllib.request.urlopen(rq, timeout=30))
QUE = {"fabrica.yml": "Graba, revisa y programa los videos del día", "aprendizaje.yml": "Lee vistas y retención, aprende y vigila la alarma",
       "arquitecto.yml": "Propone variantes nuevas de la semana", "radar.yml": "Mira qué explota en el nicho",
       "pruebas.yml": "Prueba todo el sistema cada noche", "longevos.yml": "Busca formatos que duran (a pedido)",
       "muestra.yml": "Graba muestras para revisar (a pedido)", "diag_canal.yml": "Diagnóstico y datos de este panel"}
robots = []
for wf in gh("/actions/workflows")["workflows"]:
    f = wf["path"].split("/")[-1]
    if f not in QUE:
        continue
    runs = gh(f"/actions/workflows/{wf['id']}/runs?per_page=1").get("workflow_runs", [])
    ult_run = runs[0] if runs else {}
    try:
        crons = re.findall(r'cron:\s*"([^"]+)"', urllib.request.urlopen(f"https://raw.githubusercontent.com/{os.environ['GITHUB_REPOSITORY']}/main/{wf['path']}", timeout=30).read().decode())
    except Exception:
        crons = []
    robots.append({"robot": wf["name"], "archivo": f, "hace": QUE[f], "estado": "prendido" if wf["state"] == "active" else "pausado",
                   "horario": ", ".join(crons) or "a pedido", "ultima_vez": (ult_run.get("created_at") or "")[:16].replace("T", " "),
                   "resultado": ult_run.get("conclusion") or ult_run.get("status") or "-"})
w("robots.json", robots)
print("panel ok", len(filas), len(robots))
