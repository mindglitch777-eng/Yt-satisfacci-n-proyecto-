"""Hoja lado a lado: arriba la grabación original, abajo nuestro render, en los mismos momentos relativos.
Además, perfil de sonido por segundo de los dos (dB de energía) para comparar ritmo y silencios.
Uso: python -m tools.lado_a_lado ORIGINAL.mp4 NUESTRO.mp4 -o hoja.jpg [--n 10] [--json perfil.json]"""
import argparse, json, subprocess, tempfile, os
import numpy as np
from PIL import Image, ImageDraw

def dur(p):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]).decode().strip())

def cuadro(p, t, h):
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f: out=f.name
    subprocess.run(["ffmpeg","-v","error","-y","-ss",f"{t:.3f}","-i",p,"-frames:v","1","-vf",f"scale=-2:{h}",out],check=True)
    im=Image.open(out).convert("RGB"); os.unlink(out); return im

def perfil(p, sr=22050):
    a=subprocess.run(["ffmpeg","-v","error","-i",p,"-ac","1","-ar",str(sr),"-f","f32le","-"],capture_output=True).stdout
    x=np.frombuffer(a,dtype=np.float32)
    if not len(x): return {"db_s":[], "golpes_s":[]}
    n=len(x)//sr; db=[]; golpes=[]
    w=sr//50; e=np.array([np.mean(x[i:i+w]**2) for i in range(0,len(x)-w,w)])+1e-12
    ed=10*np.log10(e); on=(ed[1:]-ed[:-1]>6)&(ed[1:]>-45)
    for s in range(n):
        seg=x[s*sr:(s+1)*sr]; db.append(round(float(10*np.log10(np.mean(seg**2)+1e-12)),1))
        golpes.append(int(on[s*50:(s+1)*50].sum()))
    return {"db_s":db,"golpes_s":golpes}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("orig"); ap.add_argument("nuestro"); ap.add_argument("-o",required=True)
    ap.add_argument("--n",type=int,default=10); ap.add_argument("--h",type=int,default=420); ap.add_argument("--json")
    a=ap.parse_args(); d0,d1=dur(a.orig),dur(a.nuestro)
    fr=[(i+.5)/a.n for i in range(a.n)]
    top=[cuadro(a.orig,f*d0,a.h) for f in fr]; bot=[cuadro(a.nuestro,f*d1,a.h) for f in fr]
    cw=max(im.width for im in top+bot); W=cw*a.n; H=a.h*2+40
    hoja=Image.new("RGB",(W,H),(30,30,30)); dr=ImageDraw.Draw(hoja)
    for i,(t,b) in enumerate(zip(top,bot)):
        hoja.paste(t,(i*cw,20)); hoja.paste(b,(i*cw,a.h+40))
        dr.text((i*cw+4,4),f"orig {fr[i]*d0:.1f}s",fill=(255,255,0)); dr.text((i*cw+4,a.h+24),f"nuestro {fr[i]*d1:.1f}s",fill=(0,255,255))
    hoja.save(a.o,quality=82)
    if a.json:
        json.dump({"orig":{"dur":d0,**perfil(a.orig)},"nuestro":{"dur":d1,**perfil(a.nuestro)}},open(a.json,"w"))

if __name__=="__main__": main()
