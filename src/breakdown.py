"""Camera and clock of the near half of the breakdown video.

Step m counts from the first frame of the move. Render frame = BASE+m, so it
stays clear of the film's single-plate pause.
"""
from math import radians, log, exp
import numpy as np

FPS, BASE = 24, 205
MOVE, RESUME, END = 48, 196, 249
WIPE = 8
# (variant, first step visible, wipe in)
PEEL = [('full',0,0),('trails',66,WIPE),('smoke',92,WIPE),('clay',118,WIPE),('wire',144,WIPE),
        ('clay',174,0),('smoke',179,0),('trails',184,0),('full',189,0)]


def smooth(x):
    x = min(1.,max(0.,x))
    return x*x*x*(x*(6*x-15)+10)


def clock(m):
    from film_flight import PEAK, integral
    return PEAK+integral((m-RESUME)/FPS,.5)


def pose(m,width):
    u = smooth(m/MOVE)
    # A slow drift continues under the dissolving layers.
    drift = max(0.,m-MOVE*.55)/FPS
    drift = drift*drift/(drift+.8)
    az = radians(-128.+6.6*u+3.3*drift)
    r = exp(log(2450.)*(1-u)+log(749.)*u)
    eye = np.array([r*np.cos(az),r*np.sin(az),155.+60.*u])
    aim = np.array([0.,0.,284.9+7.1*u])
    lens = exp(log(88.3)*(1-u)+log(36.)*u)
    f = aim-eye
    d = float(np.linalg.norm(f))
    f /= d
    right = np.cross(f,(0.,0.,1.))
    right /= np.linalg.norm(right)
    focal = width*lens/36.
    return dict(eye=eye.tolist(),forward=f.tolist(),right=right.tolist(),up=np.cross(right,f).tolist(),
                lens=lens,focal=focal,ortho=None,focus=d,coc=float(focal*.009/d),width=width,height=width*9//16)


def camera(frame,width):
    m = min(END,max(0,frame-BASE))
    shutter = .36
    a, b = max(0.,m-shutter/2), m+shutter/2
    cam = pose(m,width)
    return cam | dict(shutter=shutter,open=pose(a,width),close=pose(b,width),
                      exposure_duration=clock(b)-clock(a),time=clock(m),film=frame/FPS)


def needed():
    """Render frames of every layer, including the overlap under each wipe."""
    out = {}
    for i,(name,start,_) in enumerate(PEEL):
        stop = PEEL[i+1][1]+PEEL[i+1][2] if i+1<len(PEEL) else END
        out.setdefault(name,set()).update(range(start,stop))
    return {k:sorted(v) for k,v in out.items()}
