"""Optical model and display transform. All scattering happens before clipping."""
import cv2
import numpy as np


def blur(frame, radius):
    """Resolution-independent Gaussian via low-pass reduction for large kernels."""
    h,w = frame.shape[:2]
    sigma = radius*w/1920.
    scale = max(1,round(sigma/3.5))
    if scale > 1:
        frame = cv2.resize(frame,(w//scale,h//scale),interpolation=cv2.INTER_AREA)
    frame = cv2.GaussianBlur(frame,(0,0),max(.36,sigma/scale))
    if scale>1:
        frame = cv2.resize(frame,(w,h),interpolation=cv2.INTER_CUBIC)
    return frame


def airlight(show, cam):
    """Light scattered from bright particles on the long path to the drone.

    Approximate a forward scattering lobe with three angular scales. The
    source already includes plume transmission and the tower silhouette.
    """
    distance = np.linalg.norm(np.subtract(cam['eye'],(0,0,248)))
    factor = min(1.,(distance/1092.)**1.4)
    source = show / (1.+show.max(axis=-1,keepdims=True)/147.)
    glint = blur(source,39)*.26 + blur(source,113)*.24 + blur(source,253)*.18
    return glint * np.float32(factor)


def bloom(rgb):
    """A narrow core, halation and two levels of diffuse internal reflection."""
    source = np.maximum(rgb-.235, 0)
    source /= 1.+source.max(axis=-1,keepdims=True)/87.
    for radius,weight in ((1.75,.153),(4.2,.119),(12,.094),(30,.072),(79,.037)):
        rgb += blur(source,radius)*weight
    return rgb


def warp(rgb, r2, x, y, shot):
    """Mild residual barrel distortion and lateral colour at the image corners."""
    h,w = r2.shape
    lens = (.018 if shot=='hero' else .007)*(r2-1.34)
    frame = np.empty_like(rgb)
    for ch,mul in enumerate((.00046,0.,-.00062)):
        m = 1.+lens+mul*r2
        tx = x*m+.5*(w-1)
        ty = y*m+.5*(h-1)
        frame[...,ch] = cv2.remap(rgb[...,ch],tx,ty,cv2.INTER_LINEAR,
                                  borderMode=cv2.BORDER_REPLICATE)
    return frame


def develop(rgb, shot, t):
    h,w = rgb.shape[:2]
    y,x = np.mgrid[:h,:w].astype('f')
    x -= .5*(w-1)
    y -= .5*(h-1)
    r2 = (x*x+y*y)/(.25*w*w)
    exposure = dict(hero=.735,wide=1.12,open=1.21)[shot]
    rgb = np.maximum(rgb,0)
    rgb *= (exposure/(1.+.29*r2**1.5))[...,None]
    rgb = bloom(rgb)
    rgb = warp(rgb,r2,x,y,shot)
    rgb = cv2.GaussianBlur(rgb,(5,5),.46 if shot=='hero' else .34)
    # Slightly cooler shadows, passing the warm whites unmodified.
    peak = rgb.max(axis=-1,keepdims=True)
    shade = 1./(1.+peak*4.5)
    rgb *= 1.+np.array([-.105,.018,.17],'f')*shade
    # A soft shoulder rolls off saturated highlights. A slight toe compresses
    # shadow grain without crushing the neighbouring ridgelines.
    rgb = (rgb*(1.61*rgb+.071))/(rgb*(1.535*rgb+.855)+.194)
    rgb = np.clip(rgb,0,1)**(1/2.23)
    if shot in ('hero','wide'):
        # Slight local contrast from in-camera sharpening. Limit overshoot
        # so a very bright point doesn't leave a visible dark ring.
        lum = .28*rgb[...,0]+.58*rgb[...,1]+.14*rgb[...,2]
        detail = (lum-blur(lum,3.4))*.24+(lum-blur(lum,24))*.085
        rgb += np.clip(detail,-.022,.051)[...,None]
    rgb = rgb*.978+.014
    rng = np.random.default_rng(round(t*600))
    grain = rng.standard_normal((h,w,1),dtype='f')
    grain = .81*grain + .35*cv2.GaussianBlur(grain,(3,3),.77)[...,None]
    rgb += grain*.0053 + rng.standard_normal((h,w,3),dtype='f')*.0018
    return np.uint8(np.clip(rgb*255+.5,0,255))

