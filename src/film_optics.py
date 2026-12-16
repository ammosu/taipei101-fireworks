"""Film-only compositing in linear light. The plate never includes the smoke
or the direct image of the fireworks. Project both from the same camera.
"""
import sys
from functools import lru_cache
from time import perf_counter

import numpy as np
import cv2

import film_sparks as sparks
import variant
sys.modules['sparks'] = sparks
from film_flight import PEAK, ease
from develop import haze, visibility_fn
from lens import airlight, blur
from film_lens import capture
import plate
import smoke
import wakes
import pellet
import film_atmosphere
from film_silver import silver_wash

# Carry old smoke into the northern part of the basin. The near southeast
# face remains on the windward side of the plume, even in the long shot.
wakes.WIND = (-1.,15.5,3.)
smoke.LOW = np.array([-120., -126., 72.])
smoke.SIZE = np.array([342., 360., 450.+18.*np.ceil(max(0.,variant.RISE)/18.)])
smoke.BINS = (smoke.SIZE/smoke.TILE).astype(int)
_wind = smoke.wind


def wind(age,alt):
    q = age + np.expm1(-2.3*age)/2.3
    return _wind(age,alt)+q*np.array([-12.,13.5,0.])


smoke.wind = wind
smoke.GLOW = sparks.glow()
# Viewpoint independent. Reuse the simulation state while the show is held.
wakes.particles = lru_cache(maxsize=1)(wakes.particles)
smoke.noise_volume = lru_cache(maxsize=1)(smoke.noise_volume)



@lru_cache(maxsize=1)
def field(time):
    from itertools import chain
    return smoke.classify(chain(smoke.elements(time),film_atmosphere.split_clouds(time,wind)))


# One sampling rule across the full flight, including the descent into
# the plume. The sampling jitter is always a function of pixel coordinates.
smoke.SHADER = '#define CONTINUOUS_FILM 1\n' + smoke.SHADER


def medium(cam,depth,normal,t):
    return smoke.march(cam,depth,normal,t,sources=field(t),
                       shader=smoke.SHADER+film_atmosphere.WEATHER,
                       air=film_atmosphere.integrate)


def mix_clouds(rgb,depth,normal,cam,t):
    emitted, trans, vis, reflected = medium(cam,depth,normal,t)
    spread = max(.55, 1.45*cam['width']/1920)
    reflected = cv2.GaussianBlur(reflected,(0,0),spread)
    rgb += .82*(reflected[...,:3]-rgb*reflected[...,3:])
    kernel = np.ones((3,3),np.uint8)
    jumps = cv2.morphologyEx(depth,cv2.MORPH_GRADIENT,kernel)
    edge = cv2.dilate((jumps>3).astype('f'),kernel)
    edge = cv2.GaussianBlur(edge,(5,5),.72)
    emitted += (cv2.GaussianBlur(emitted,(9,9),1.4)-emitted)*edge[...,None]
    trans += (cv2.GaussianBlur(trans,(9,9),1.4)-trans)*edge
    rgb *= trans[...,None]
    rgb += emitted
    return emitted,vis


def plain(rgb):
    """Neutral display transform for the studio and wireframe passes."""
    x = np.maximum(rgb,0.)
    x = x*(2.51*x+.03)/(x*(2.43*x+.59)+.14)
    return np.uint8(np.clip(x,0.,1.)**(1/2.2)*255.+.5)


def expose(cam,path):
    start = perf_counter()
    t = cam['time']
    rgb,depth,normal = plate.read(path)
    assert depth.shape == (cam['height'],cam['width'])
    dist = np.linalg.norm(np.subtract(cam['eye'], (0,0,268)))
    long_lens = ease((dist-120)/1730.)
    if variant.V['look']!='film':
        return plain(rgb)
    silver_wash(rgb,depth,normal,cam)
    haze(rgb,depth,cam,'wide')
    rgb *= 1.-.55*long_lens
    clean = rgb.copy()
    emitted,vis = mix_clouds(rgb,depth,normal,cam,t)
    if not variant.V['smoke']:
        rgb, emitted = clean, np.zeros_like(emitted)
    first = perf_counter()
    rgb = sparks.bokeh(rgb,cam['coc'])
    trails = sparks.render(cam,depth,visibility_fn(depth,cam,vis),'wide',t) if variant.V['fireworks'] and variant.V['trails'] else np.zeros_like(rgb)
    rgb += trails*(1.+.73*long_lens)
    rgb += airlight(trails+emitted*.47,cam)*.98
    second = perf_counter()
    pos,vel = sparks.target(t)
    if variant.V['fireworks'] and not variant.V['camera']:
        rgb = pellet.apply(rgb,cam,pos,vel,t-PEAK)
    third = perf_counter()
    picture = capture(rgb,cam,long_lens)
    print('passes',*(round(b-a,3) for a,b in zip([start,first,second,third],
          [first,second,third,perf_counter()])), flush=True)
    return picture
