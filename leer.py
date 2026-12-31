"""Lectura de datos públicos de YouTube. Nunca imprime la clave, la URL ni los resultados.
Gasto: 1 búsqueda por consulta (tope de 100 por día) y unas 200 unidades del cupo general."""
import json,os,re,urllib.error,urllib.parse,urllib.request
from concurrent.futures import ThreadPoolExecutor
K=os.environ["YT_API_KEY"]
def api(r,**p):
    u="https://www.googleapis.com/youtube/v3/"+r+"?"+urllib.parse.urlencode({**p,"key":K})
    try:
        with urllib.request.urlopen(u,timeout=30) as x:return json.load(x),None
    except urllib.error.HTTPError as e:
        try:m=json.load(e)["error"]["errors"][0]["reason"]
        except Exception:m="http"
        return None,f"{e.code} {m}"
    except Exception as e:return None,type(e).__name__
Q=json.load(open("consultas.json"));desde=Q.pop("desde");V={};err=[];n=0
def buscar():
    global n
    for m,qs in Q.items():
        for t,q in qs.items():
            d,e=api("search",part="snippet",q=q,type="video",videoDuration="short",order="viewCount",maxResults=50,publishedAfter=desde,regionCode=m,relevanceLanguage="es" if m=="AR" else "en");n+=1
            if e:
                err.append([m,t,e])
                if "quota" in e.lower() or "limit" in e.lower():return
                continue
            for i in d["items"]:V.setdefault(i["id"]["videoId"],{"q":[]})["q"].append([m,t])
buscar()
ids=list(V)
for i in range(0,len(ids),50):
    d,e=api("videos",part="snippet,statistics,contentDetails",id=",".join(ids[i:i+50]))
    if e:err.append(["videos",i,e]);continue
    for x in d["items"]:
        s,c=x["snippet"],x["statistics"]
        g=re.match(r"P(?:\d+D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?",x["contentDetails"]["duration"]).groups()
        num=lambda k:int(c[k]) if k in c else None
        V[x["id"]].update(title=s["title"],channel=s["channelTitle"],channel_id=s["channelId"],published=s["publishedAt"][:10],lang=s.get("defaultAudioLanguage"),desc=s.get("description","")[:300],tags=s.get("tags",[])[:12],views=num("viewCount"),likes=num("likeCount"),comments=num("commentCount"),dur=int(g[0]or 0)*3600+int(g[1]or 0)*60+int(g[2]or 0))
ch=list({v["channel_id"] for v in V.values() if "channel_id" in v});C={}
for i in range(0,len(ch),50):
    d,e=api("channels",part="snippet,statistics",id=",".join(ch[i:i+50]))
    if e:err.append(["channels",i,e]);continue
    for x in d.get("items",[]):C[x["id"]]={"subs":int(x["statistics"].get("subscriberCount",0)) or None,"country":x["snippet"].get("country")}
pick=set()
for m,qs in Q.items():
    for t in qs:
        c=[k for k,v in V.items() if [m,t] in v["q"] and (v.get("comments") or 0)>=10]
        pick.update(sorted(c,key=lambda k:-(V[k]["views"] or 0))[:6])
def com(k):
    d,e=api("commentThreads",part="snippet",videoId=k,maxResults=100,order="relevance",textFormat="plainText")
    if e:return k,{"error":e}
    T=[i["snippet"]["topLevelComment"]["snippet"] for i in d["items"]]
    return k,[[t["textDisplay"][:200],t["likeCount"]] for t in T if t.get("authorChannelId",{}).get("value")!=V[k]["channel_id"]]
with ThreadPoolExecutor(6) as ex:
    for k,o in ex.map(com,pick):V[k]["com"]=o
json.dump({"videos":V,"canales":C,"errores":err,"busquedas":n},open("/tmp/resultado.json","w"),ensure_ascii=False)
print("listo; busquedas:",n,"errores:",len(err),sorted({e[-1] for e in err}))
