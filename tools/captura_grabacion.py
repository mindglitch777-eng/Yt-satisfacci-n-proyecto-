"""Captura de referencia desde una grabación de pantalla del celular: portada, 25, 50 y 75 %, recortada a 9:16 y con la barra de la app y los iconos tapados en negro.
Uso: python tools/captura_grabacion.py GRABACION.mp4 reference/virales/grab_<formato>.jpg"""
import sys,subprocess,json
from PIL import Image
vid,out=sys.argv[1],sys.argv[2]
info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration:stream=width,height','-of','json',vid]))
d=float(info['format']['duration']);w=info['streams'][0]['width'];h=info['streams'][0]['height']
ch=min(h,int(w*16/9));y=max(0,int(h*.823)-ch)   # termina antes de los textos de la app
pan=[]
for f in [0.02,.25,.5,.75]:
    subprocess.run(['ffmpeg','-loglevel','error','-y','-ss',str(d*f),'-i',vid,'-frames:v','1','-vf',f'crop={w}:{ch}:0:{y},scale=360:640','/tmp/_p.png'],check=True)
    p=Image.open('/tmp/_p.png').convert('RGB')
    from PIL import ImageDraw
    dr=ImageDraw.Draw(p)
    dr.rectangle([0,0,360,int(640*.12)],fill='black')          # barra de la app y avisos
    dr.rectangle([int(360*.86),int(640*.55),360,640],fill='black')  # iconos de me gusta / compartir
    pan.append(p)
o=Image.new('RGB',(30+4*390,40+640+20),'white')
for i,p in enumerate(pan):o.paste(p,(30+i*390,40))
o.save(out,quality=90);print(out,o.size,d)
