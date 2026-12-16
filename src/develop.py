"""Combine scene-linear Cycles, participating media and light trails; simulate a lens."""
from time import perf_counter
import cv2
import numpy as np
from PIL import Image

from lens import airlight, develop
import plate
import sparks

cv2.setNumThreads(8)


def haze(image, depth, cam, shot):
    """Aerial perspective in the valley, with separate paths to the clear sky."""
    # Direction of each primary ray, including bank. A low, warm layer
    # of light pollution sits under the cooler, darker upper atmosphere.
    h,w = depth.shape
    x = (np.arange(w,dtype='f')-(w-1)*.5) / cam['focal']
    y = ((h-1)*.5-np.arange(h,dtype='f'))[:,None] / cam['focal']
    length = np.sqrt(1.+x*x+y*y)
    elevation = (cam['forward'][2]+x*cam['right'][2]+y*cam['up'][2])/length
    dist = np.minimum(depth*length,18000.)
    sky = depth>30000.
    band = np.exp(-((elevation+.051)*6.8)**2)
    shade = np.array([.0027,.0036,.0054],'f')
    valley = np.array([.0066,.0049,.0031],'f')
    haze = shade + band[...,None]*valley
    amount = 1.-np.exp(-dist/3980.)
    # Separate the crests of the distant hills from the sky. Smooth the
    # transition only once, before adding bright local scatter and halation.
    back = np.clip((dist-4250.)/7800.,0.,1.)
    dome = np.array([.0032,.004,.0062],'f')+band[...,None]*np.array([.010,.009,.009],'f')
    if shot == 'wide':
        # The opposite side of the basin is seen through a much longer
        # layer of aerosol than the central shopping district.
        far = np.clip((dist-1960.)/3080.,0.,1.)
        far *= far*(3.-2.*far)
        amount += (1.-amount)*(.37*far)
        dome *= (.54 + .23*band)[...,None]
        haze *= (1.-.21*far)[...,None]
    haze += back[...,None]*(dome-haze)
    amount[sky] = 1.
    if shot == 'hero':
        # Retain shadow detail behind the short, bright foreground flashes.
        image *= (1. - .26*np.clip((dist-119.)/207.,0.,1.))[...,None]
    image += (haze-image)*amount[...,None]


def visibility_fn(depth, cam, media):
    h,w = depth.shape
    def visible(x,y,z):
        ix,iy = np.clip(x.astype('i'),0,w-1),np.clip(y.astype('i'),0,h-1)
        # Blender 5.2 Cycles exports camera-forward Z, verified by backprojection.
        vis = (z <= depth[iy,ix]+.05).astype('f')
        if media is not None:
            vis *= media(x,y,z)
        return vis
    return visible


def finish(cam, shot, t, path, result, args):
    tic = perf_counter()
    rgb, depth, normal = plate.read(path)
    assert depth.shape == (cam['height'],cam['width']), 'Cached plate size differs'
    haze(rgb, depth, cam, shot)
    vis = None
    emitted = 0.
    if not args.no_smoke:
        import smoke
        emitted, trans, vis, reflected = smoke.march(cam, depth, normal, t)
        # Roughness of the low-E coating softens the secondary smoke path.
        spread = max(.55, 1.45*cam['width']/1920)
        reflected = cv2.GaussianBlur(reflected,(0,0),spread)
        reflection_gain = .82
        # Existing plate values include transmitted office light and direct
        # highlights. Only part of each pixel is a reflected background.
        rgb += reflection_gain*(reflected[...,:3]-rgb*reflected[...,3:])
        # The Z pass has point samples at subpixel silhouettes. Reconstruct
        # just the thin edge region to match the antialiased color pass.
        kernel = np.ones((3,3),np.uint8)
        jumps = cv2.morphologyEx(depth,cv2.MORPH_GRADIENT,kernel)
        edge = cv2.dilate((jumps>3).astype('f'),kernel)
        edge = cv2.GaussianBlur(edge,(5,5),.72)
        emitted = emitted + (cv2.GaussianBlur(emitted,(9,9),1.4)-emitted)*edge[...,None]
        trans = trans + (cv2.GaussianBlur(trans,(9,9),1.4)-trans)*edge
        rgb = rgb*trans[...,None]+emitted
        print('With smoke',round(perf_counter()-tic,2),'sec',flush=True)
    if not args.no_sparks:
        trails = sparks.render(cam, depth, visibility_fn(depth,cam,vis), shot, t)
        rgb += trails
        rgb += airlight(trails+emitted, cam)
    print('Before lens',round(perf_counter()-tic,2),'sec',flush=True)
    frame = develop(rgb,shot,t)
    Image.fromarray(frame).save(result, compress_level=3)
