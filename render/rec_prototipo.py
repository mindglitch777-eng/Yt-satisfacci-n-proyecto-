"""Graba una página de formato a MP4 1080x1920 60 fps con su audio, usando reloj virtual (exacto aunque la máquina sea lenta)."""
import base64, subprocess, sys, os
from playwright.sync_api import sync_playwright
page_path, out, dur = sys.argv[1], sys.argv[2], float(sys.argv[3]); FPS = 60
INIT = """
window.__vt=0;window.__raf=[];
performance.now=()=>window.__vt*1000;
window.requestAnimationFrame=cb=>{window.__raf.push(cb);return 1};
window.__tick=dt=>{window.__vt+=dt;const q=window.__raf;window.__raf=[];for(const f of q)f(window.__vt*1000)};
window.AudioContext=window.webkitAudioContext=function(){const c=new OfflineAudioContext(2,44100*%d,44100);
 Object.defineProperty(c,'currentTime',{get:()=>Math.max(0,window.__vt-window.__t0)});c.resume=()=>Promise.resolve();window.__oac=c;return c};
window.__t0=0;
""" % int(dur + 3)
WAV = """async()=>{const b=await window.__oac.startRendering(),n=b.length,ch=[b.getChannelData(0),b.getChannelData(1)],ab=new ArrayBuffer(44+n*4),dv=new DataView(ab),w=(o,s)=>{for(let i=0;i<s.length;i++)dv.setUint8(o+i,s.charCodeAt(i))};
 w(0,'RIFF');dv.setUint32(4,36+n*4,true);w(8,'WAVE');w(12,'fmt ');dv.setUint32(16,16,true);dv.setUint16(20,1,true);dv.setUint16(22,2,true);dv.setUint32(24,44100,true);dv.setUint32(28,176400,true);dv.setUint16(32,4,true);dv.setUint16(34,16,true);w(36,'data');dv.setUint32(40,n*4,true);
 for(let i=0;i<n;i++)for(let c=0;c<2;c++)dv.setInt16(44+i*4+c*2,Math.max(-1,Math.min(1,ch[c][i]))*32767,true);
 let s='';const u=new Uint8Array(ab);for(let i=0;i<u.length;i+=8192)s+=String.fromCharCode.apply(null,u.subarray(i,i+8192));return btoa(s)}"""
tmpv, tmpa = out + '.v.mp4', out + '.wav'
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = b.new_page(viewport={'width': 540, 'height': 960}, device_scale_factor=2)
    pg.add_init_script(INIT)
    pg.goto('file://' + os.path.abspath(page_path), wait_until='load'); pg.wait_for_timeout(1500)
    if len(sys.argv) > 4: pg.evaluate(sys.argv[4])
    pg.evaluate("document.getElementById('go').click()")
    pg.wait_for_timeout(400)                      # start() usa setTimeout(250) real
    pg.evaluate("window.__t0=window.__vt")         # el audio arranca junto con el video
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-',
                           '-vf', 'scale=1080:1920', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', tmpv], stdin=subprocess.PIPE)
    n = int(dur * FPS)
    for i in range(n):
        pg.evaluate("window.__tick(1/60)")
        d = pg.evaluate("document.getElementById('c').toDataURL('image/jpeg',.93)")
        ff.stdin.write(base64.b64decode(d.split(',', 1)[1]))
        if i % 600 == 0: print('frame', i, '/', n, flush=True)
    ff.stdin.close(); ff.wait()
    open(tmpa, 'wb').write(base64.b64decode(pg.evaluate(WAV)))
    b.close()
import json, re
# loudnorm en 2 pasadas: -14 LUFS y pico real <= -1 dBTP (estándar YouTube)
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', tmpa, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
j = json.loads(re.findall(r'\{[^{}]*\}', m)[-1])
af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
      f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,alimiter=limit=0.89")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmpv, '-i', tmpa, '-af', af, '-t', str(dur),
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', out], check=True)
os.remove(tmpv); os.remove(tmpa); print('ok', out)
