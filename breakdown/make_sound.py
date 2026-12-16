"""Sound for the breakdown video. The orchestra stops with the fireworks and
picks up from the same note; a soft tick marks each changed parameter.

Run:  python -B breakdown/make_sound.py   -> out/breakdown.wav
"""
import subprocess,sys
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(R/'src'),str(R/'sound')];sys.dont_write_bytecode=True
import times as V
import breakdown as B
import importlib.util
spec=importlib.util.spec_from_file_location('film_sound',R/'sound/make_sound.py');A=importlib.util.module_from_spec(spec);spec.loader.exec_module(A)
SR=A.SR;N=round(V.TOTAL/24*SR);T=np.arange(N)/SR;out=np.zeros((N,2))
far,near,people=A.level(A.band(A.show(False),45,1500),-33.),A.level(A.band(A.show(True),45,4200),-29.),A.crowd()
music=A.orchestra(A.STOP-A.START+3.)
live=V.LIVE/24;cut=int(live*SR);off=int((A.flight.LOCK-live)*SR);lock=int(A.flight.LOCK*SR)
out[:cut]=A.fade((music+0)[off:off+cut]+far[off:off+cut]+.42*people[off:off+cut],.10,.004)
move=V.MOVE/24;res=(V.MOVE+B.RESUME)/24
# one held chord under the flight
still=A.level(A.frozen(music[lock-int(.55*SR):lock],res-move+.6),-27.)
env=np.clip((np.arange(len(still))/SR)/1.2,0,1)*np.clip((res+.35-move-np.arange(len(still))/SR)/.5,0,1)
A.put(out,A.band(still,None,2600)*env[:,None],move)
# resume: read the show at its own clock
s=(T-move)*24;c=np.array([B.clock(m) for m in range(B.END+2)])
pos=(np.interp(s,np.arange(len(c)),c)-A.START)*SR;n=min(len(near),len(people),len(music))
mix=music[:n]+near[:n]+.5*people[:n]
rate=np.clip((T-res)/.5,0,1)
print('clock end',pos.max()/SR,'mix',n/SR)
out+=np.stack([np.interp(pos,np.arange(n),mix[:,k]) for k in (0,1)],1)*(rate**.35)[:,None]
def tick(f,g):
    t=np.arange(int(.22*SR))/SR
    x=np.sin(2*np.pi*f*t)*np.exp(-t*34)+.35*np.sin(2*np.pi*2.76*f*t)*np.exp(-t*70)
    return A.stereo(g*x*(1-np.exp(-t*2500)),0.)
for i,f in enumerate(V.CUTS):A.put(out,tick((740,830,932,740)[i],.11),f/24)
for i,(_,m,w) in enumerate(B.PEEL[1:]):
    A.put(out,tick((932,830,740,659,740,830,932,1109)[i],.10),(V.MOVE+m)/24)
out=A.fade(out,.03,.6);out=np.tanh(out*.5)/.5
from scipy.ndimage import minimum_filter1d,uniform_filter1d
out*=A.db(-1.6)/np.percentile(np.abs(out),99.985)
need=np.minimum(1,A.db(-2.)/np.maximum(np.abs(out).max(1),1e-9));out*=uniform_filter1d(minimum_filter1d(need,481),241)[:,None]
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-c:a','pcm_s24le',str(R/'out/breakdown.wav')],input=out.astype('f4').tobytes(),check=True)
print(N/SR,[(round(a,2),round(20*np.log10(A.rms(out[int(a*SR):int(b*SR)])),1)) for a,b in ((0,live),(live+.05,live+.9),(move+1,res-.2),(res+.5,N/SR-.6))])
