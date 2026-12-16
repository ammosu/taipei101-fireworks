"""Light scattering, a continuous distant-air response and camera processing."""
from math import cos, floor, pi, sin

import cv2
import numpy as np

from lens import blur, bloom, warp
from film_flight import PEAK


def sensor_noise(h,w,t):
    """Coherent grain on show time, including fractional-speed playback."""
    phase = 1200. + (t-PEAK)*24.
    seed = floor(phase)
    angle = (phase-seed)*pi*.5

    def field(key):
        rng = np.random.default_rng(key)
        grain = rng.standard_normal((h,w,1),dtype='f')
        grain = .72*grain+.44*cv2.GaussianBlur(grain,(3,3),.73)[...,None]
        return grain*.0051+rng.standard_normal((h,w,3),dtype='f')*.00176

    # Equal variance at all subframes. No changes while the show is held.
    if angle<1.e-7:
        return field(seed)
    return cos(angle)*field(seed)+sin(angle)*field(seed+1)


def capture(light, cam, distant):
    """A single response curve for the entire negative.

    All optical diffusion acts on unclipped irradiance. Keep the shot's black
    point below the sky pedestal of the inspection stills. Colour is balanced
    before the shoulder so the brightest spark centres approach warm white.
    """
    h,w = light.shape[:2]
    x = np.arange(w,dtype='f')[None,:]-.5*(w-1)
    y = np.arange(h,dtype='f')[:,None]-.5*(h-1)
    r2 = (x*x+y*y)/(.25*w*w)
    rgb = np.maximum(light,0.)
    rgb *= ((.718+.32*distant)/(1.+.35*r2**1.44))[...,None]
    rgb = bloom(rgb)
    rgb = warp(rgb,r2,x,y,'wide')
    # Far-away glints suffer more than just sensor diffusion. Tiny specks
    # are softened to a fraction of their halo size by air-path turbulence.
    sigma = np.hypot(.487,(.623*w/1920.)*distant)
    rgb = cv2.GaussianBlur(rgb,(7,7),sigma)
    peak = rgb.max(axis=-1,keepdims=True)
    shade = 1./(1.+peak*4.5)
    rgb *= 1.+np.array([-.052,.021,.102],'f')*shade
    # Suppress cross-talk from the strongest channel. Keep soft dark detail
    # through the bend and let the hottest points just reach channel clipping.
    chroma = .04+.174*distant
    rgb *= ((rgb+.022)/(peak+.022))**chroma
    # A saturated photosite spills charge into adjacent filtered pixels.
    # Keep the colour in the halo while the centre approaches white.
    bleed = np.maximum(0.,peak-2.7-2.3*rgb.min(axis=-1,keepdims=True))
    rgb += (.019+.069*distant)*bleed/(1.+.024*bleed)
    rgb = (rgb*(1.71*rgb+.056))/(rgb*(1.575*rgb+.878)+.204)
    rgb = np.clip(rgb,0,1)**(1/2.19)
    lum = .27*rgb[...,0]+.59*rgb[...,1]+.14*rgb[...,2]
    detail = (lum-blur(lum,3.4))*.217+(lum-blur(lum,20))*.093
    rgb += np.clip(detail,-.028,.054)[...,None]
    # One toe. Modulate its depth by sky path, continuous with perspective.
    rgb *= (1.+.037*distant)
    rgb -= (.008+.019*distant)/(1.+4.*rgb)
    rgb = np.maximum(rgb,0.)+.006
    rgb += sensor_noise(h,w,cam['time'])
    return np.uint8(np.clip(rgb*255+.5,0,255))
