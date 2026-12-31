"""Lectura de datos publicos de YouTube para investigacion de productos. Nunca imprime la clave ni la URL."""
import json,os,re,sys,urllib.parse,urllib.request,urllib.error
from relevancia import REL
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
Q=json.load(open("consultas2.json"));V={};err=[]
for m,qs in Q.items():
    for t,q in qs.items():
        d,e=api("search",part="snippet",q=q,type="video",videoDuration="short",maxResults=25,publishedAfter="2023-06-01T00:00:00Z",regionCode=m,relevanceLanguage="es" if m=="AR" else "en")
        if e:
            err.append([m,t,e])
            if "quota" in e.lower():break
            continue
        for i in d["items"]:
            v=V.setdefault(i["id"]["videoId"],{"q":[]});v["q"].append([m,t])
ids=list(V)
for i in range(0,len(ids),50):
    d,e=api("videos",part="snippet,statistics,contentDetails",id=",".join(ids[i:i+50]))
    if e:err.append(["videos",i,e]);continue
    for x in d["items"]:
        s,c=x["snippet"],x["statistics"]
        g=re.match(r"P(?:\d+D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?",x["contentDetails"]["duration"]).groups()
        V[x["id"]].update(title=s["title"],channel=s["channelTitle"],published=s["publishedAt"][:10],lang=s.get("defaultAudioLanguage"),desc=s.get("description","")[:300],views=int(c.get("viewCount",0)),likes=int(c["likeCount"]) if "likeCount" in c else None,comments=int(c.get("commentCount",0)),dur=int(g[0]or 0)*3600+int(g[1]or 0)*60+int(g[2]or 0))
prev=json.load(open("resultado.json"))["videos"]
pick=set()
for m,ts in REL.items():
    for t,r in ts.items():
        c=[k for k,v in prev.items() if [m,t] in v["q"] and v.get("comments",0)>=5 and re.search(r,v["title"],re.I)]
        pick.update(sorted(c,key=lambda k:-prev[k]["comments"])[:7])
for m,ts in Q.items():
    for t in ts:
        c=[k for k,v in V.items() if [m,t] in v["q"] and v.get("comments",0)>=5]
        pick.update(sorted(c,key=lambda k:-V[k]["comments"])[:7])
OWN={**{k:v.get("channel") for k,v in prev.items()},**{k:v.get("channel") for k,v in V.items()}}
R={"compra":r"(?!)|d[oó]nde (?:lo |la |los |las )?(?:compr|consig|venden)|link|enlace|precio|cu[aá]nto (?:sale|cuesta|vale|est[aá])|lo quiero|la quiero|me lo compr|lo compr[eé]|la compr[eé]|where (?:can|do|did) (?:i|you) (?:get|buy)|how much|need (?:this|one)|i want (?:this|one)|just (?:bought|ordered)|i bought|ordering|what brand|price",
"objecion":r"no (?:sirve|funciona|dura)|se (?:rompe|rompi[oó]|cae|quema)|p[eé]simo|estafa|mala calidad|doesn'?t work|didn'?t work|waste of|broke|stopped working|junk|scam|falls? off|useless|dangerous|peligros"}
def com(k):
    d,e=api("commentThreads",part="snippet",videoId=k,maxResults=100,order="relevance",textFormat="plainText")
    if e:return k,{"error":e}
    T=[i["snippet"]["topLevelComment"]["snippet"] for i in d["items"]];T=[t for t in T if t.get("authorChannelId",{}).get("value")!=t.get("channelId") and t.get("authorDisplayName")!=OWN.get(k)];o={"n":len(T)}
    for n,r in R.items():
        h=[t for t in T if re.search(r,t["textDisplay"],re.I)]
        o[n]=len(h);o[n+"_ej"]=[[t["textDisplay"][:160],t["likeCount"]] for t in h[:6]]
    q=[t for t in T if "?" in t["textDisplay"]];o["preguntas"]=len(q);o["preguntas_ej"]=[[t["textDisplay"][:160],t["likeCount"]] for t in q[:8]]
    return k,o
C={}
with ThreadPoolExecutor(6) as ex:
    for k,o in ex.map(com,pick):C[k]=o
json.dump({"videos":V,"comentarios":C,"errores":err},open("resultado2.json","w"),ensure_ascii=False,indent=0)
print(len(V),"videos",len(pick),"con comentarios; errores:",err)
