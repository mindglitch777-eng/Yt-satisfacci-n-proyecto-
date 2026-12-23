import numpy as np,sys,subprocess
def load(f,sr=22050):
    r=subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar',str(sr),'-f','f32le','-'],capture_output=True).stdout
    return np.frombuffer(r,np.float32),sr
def onsets(a,sr,k=2.5):
    hop=256;n=len(a)//hop;fr=a[:n*hop].reshape(n,hop)
    S=np.abs(np.fft.rfft(fr*np.hanning(hop),axis=1))
    flux=np.maximum(0,np.diff(np.log1p(S*10),axis=0)).sum(1);flux=np.r_[0,flux]
    thr=np.convolve(flux,np.ones(40)/40,'same')*k+np.median(flux)
    on=[i for i in range(2,n-2) if flux[i]>thr[i] and flux[i]==flux[i-3:i+4].max()]
    return [i*hop/sr for i in on]
def pitch(a,sr,t,w=0.12):
    s=a[int(t*sr):int((t+w)*sr)]
    if len(s)<512:return 0,0
    F=np.abs(np.fft.rfft(s*np.hanning(len(s))));f=np.fft.rfftfreq(len(s),1/sr)
    F[f<60]=0;return f[F.argmax()],float((F*f).sum()/F.sum())
if __name__=='__main__':
    a,sr=load(sys.argv[1]);on=onsets(a,sr)
    print('n',len(on),'per s',len(on)/(len(a)/sr))
    for t in on[:int(sys.argv[2]) if len(sys.argv)>2 else 60]:
        p,c=pitch(a,sr,t);print(f'{t:6.2f} f0~{p:6.0f} cent {c:5.0f} rms {np.sqrt((a[int(t*sr):int((t+.1)*sr)]**2).mean()):.3f}')
