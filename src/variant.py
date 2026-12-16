"""One set of parameters read by the tower, fireworks, lights and smoke.

Pass a JSON object in TAIPEI101_VARIANT. Without it the film is unchanged.
"""
import json
import os

DEFAULT = dict(
    sections=8,        # bamboo sections of eight floors, 33.6 m each
    tint=None,         # replacement colour of the long comets, linear RGB
    kind='bar',        # 'bar' or 'sphere'
    dense=1,           # comets per launch site
    fireworks=True, trails=True, smoke=True, look='film',   # film, clay, wire
    camera=None,       # dict(eye, aim, lens) or None for the film's own
)
V = DEFAULT | json.loads(os.environ.get('TAIPEI101_VARIANT','{}'))
unknown = set(V)-set(DEFAULT)
if unknown:
    raise ValueError(f'Unknown variant settings {unknown}')
EXTRA = V['sections']-8
LEVELS = 9+EXTRA
RISE = 33.6*EXTRA


def fixed_camera(width,frame=0):
    """Still camera at the arrested instant."""
    import numpy as np
    from film_flight import PEAK
    c = V['camera']
    if c=='breakdown':
        import breakdown
        return breakdown.camera(frame,width)
    eye, aim = np.array(c['eye'],float), np.array(c['aim'],float)
    f = aim-eye
    distance = float(np.linalg.norm(f))
    f /= distance
    r = np.cross(f,(0.,0.,1.))
    r /= np.linalg.norm(r)
    focal = width*c['lens']/36.
    cam = dict(eye=eye.tolist(),forward=f.tolist(),right=r.tolist(),up=np.cross(r,f).tolist(),
               lens=c['lens'],focal=focal,ortho=None,focus=distance,coc=float(focal*.009/distance),
               width=width,height=width*9//16)
    return cam | dict(shutter=.2,open=cam,close=cam,exposure_duration=0.,time=PEAK,film=0.)
