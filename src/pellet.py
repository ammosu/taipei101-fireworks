"""The burning star, evaluated in a moving orthonormal frame.

The +X axis points along the parent trajectory. We subtract the large world
translation in double precision, then work in units of one pellet radius.
All advection and births use the show clock. The camera affects only the
projection, optical blur and the cross-over with the far-field streak.
"""
from functools import lru_cache

import numpy as np

from compute import CL
from pellet_shader import SHADER

RADIUS = .017
LOOK = 2          # see pellet_shader.py; 0 is the earlier cracked ember
TILE = 16


def weight(cam, p):
    d = np.linalg.norm(np.asarray(cam['eye'], dtype=float) - p)
    u = np.clip((7.0 - d) / 4.8, 0., 1.)
    return float(u * u * (3. - 2. * u))


@lru_cache(maxsize=1)
def _noise():
    return np.random.default_rng(1410).uniform(-1., 1., (64, 64, 64, 4)).astype('f')


@lru_cache(maxsize=1)
def _births():
    """Surface spall and a handful of coherent jets of fine embers."""
    rng = np.random.default_rng(5151)
    n = 9800
    rand = lambda: rng.uniform(0., 1., n)
    # Breakaway times in milliseconds relative to the held moment.
    birth = ((np.arange(n)+rand())/n-.65)*110.
    streams = rng.integers(0, 52, size=n)
    theta = np.where(rand()<.5, rand()*6.28,
                     rng.uniform(0., 6.28, 52)[streams]+.048*rng.normal(size=n))
    x = rand()*1.70-.94
    side = np.sqrt(1.-x*x)
    radial = np.column_stack((np.zeros(n), np.cos(theta), np.sin(theta)))
    origin = radial*side[:,None]
    origin[:,0] = x
    speed = .027+.228*rand()**2+.19*rand()**6
    drift = .12+1.65*rand()**1.5
    radius = (.0021+.015*rand()**4+.03*rand()**23)
    heat = (.007+1.26*rand()**2+.74*rand()**6)
    velocity = radial*speed[:,None]

    # Chips break off in groups. Fine hot splinters diverge from a heavier,
    # darker fragment with an incandescent edge. Indexing the launch rather
    # than the visible fragments keeps the groups stable through the orbit.
    group = np.arange(20,n,38)
    drift[group] *= .49
    radius[group] *= 1.73
    speed = rng.uniform(.14,.31,len(group))
    velocity[group] = radial[group]*speed[:,None]
    frag = np.repeat(group,21)
    jitter = lambda sigma: rng.normal(scale=sigma,size=len(frag))
    birth = np.r_[birth,birth[frag]+jitter(.074)]
    origin = np.vstack([origin,origin[frag]+rng.normal(scale=.029,size=(len(frag),3))])
    velocity = np.vstack([velocity,velocity[frag]+rng.normal(scale=.021,size=(len(frag),3))])
    drift = np.r_[drift,drift[frag]+np.abs(jitter(.059))]
    radius = np.r_[radius,.0027+.0085*rng.random(len(frag))**4]
    heat = np.r_[heat,1.45*rng.random(len(frag))**1.7]
    radius[group] += .036
    heat[group] *= .28
    seed = rng.random(len(birth))
    return birth, origin, velocity, drift, radius, heat, seed


def _visible_radius(age):
    """Ease the exposed area as a fragment separates, then oxidises away.

    Fading only emission leaves an abrupt, opaque silhouette for a cold
    fragment. Age and the breakaway windows are both in show milliseconds.
    """
    a = np.minimum(1., np.minimum(age/.31, (31.-age)/4.2))
    return a*a*(3.-2.*a)


def _bounds(size, defocus, wake, seed, direction, motion, color):
    """Bounds of a moving, uneven disk plus the narrow tails of flare.

    The shader softens an elongated silhouette whose extent can exceed the
    sum of the physical disk and its out-of-focus radius. Project both axes
    before tiling. Keep the jet out to 1e-4 per channel in linear light.
    """
    radius = np.sqrt(.18 + size*size + defocus*defocus)
    focus = size/radius
    stretch = 1.+focus*(.12+.63*seed)
    edge = np.minimum(radius*1.5+1.21, radius*(1.17+.376*focus)+.66)
    u,v = np.abs(direction.T)
    x,y = edge*np.hypot(u*stretch,v), edge*np.hypot(v*stretch,u)

    sigma = .44+.66*defocus+.41*size
    amplitude = .21*np.max(color,axis=1)*np.minimum(1.,.52*size/sigma)
    across = .34*size+sigma*np.sqrt(np.log(np.maximum(1.,amplitude*1.e4)))
    along = np.maximum(.1, size*wake)
    dx,dy = np.abs(motion.T)
    return (np.maximum(x,u*along+v*across)+dx*.51+.6,
            np.maximum(y,v*along+u*across)+dy*.51+.6)


def _particles(eye, axes, w, h, f, ms, focus, slope):
    """Bin the projected silhouettes with their thin-lens circles of confusion."""
    birth, origin, velocity, drift, radius, heat, seed = _births()
    age = ms-birth
    live = (age>0.) & (age<31.)
    age = age[live]
    origin = origin[live]
    points = origin+velocity[live]*age[:,None]
    points[:,0] -= drift[live]*(age-.56*(1.-np.exp(-age/.56)))
    points[:,2] += .0035*age**1.84
    seed = seed[live]
    r = radius[live]
    # Cooling flecks, some almost black except where the core lights them.
    heat = heat[live] * np.exp(-age*.14)
    heat *= np.clip(age*5., 0., 1.) * np.clip((31.-age)*.24,0.,1.)
    dist2 = np.sum(points*points,axis=1)
    spill = .65/np.maximum(dist2,1.)
    color = np.column_stack((13.*heat+.63*spill,
                             1.78*heat+5.8*heat**2+.17*spill,
                             .12*heat+3.3*heat**3+.025*spill))
    if LOOK:
        # Yellow-white droplets from a hotter parent.
        color *= (1.15,1.75,2.4)
    pos = (points-eye) @ axes.T
    z = np.maximum(.15,pos[:,0])
    x = .5*w+pos[:,1]*f/z
    y = .5*h-pos[:,2]*f/z
    size = r*f/z*_visible_radius(age)
    defocus = (.0034/RADIUS)*f*np.abs(1./z-1./focus)
    # Direction of tiny gas tails follows relative air speed. A surface normal
    # on each resolved droplet catches reflections of the luminous parent.
    air = -velocity[live].copy()
    air[:,0] += drift[live]-2.45
    tail = air @ axes.T
    delta = (tail[:,1:]-pos[:,1:]*tail[:,:1]/z[:,None])*[1.,-1.]
    mag = np.linalg.norm(delta,axis=1)
    direction = delta / np.maximum(.0001,mag[:,None])
    wake = np.minimum(22.,(.009+seed**6*.18)*mag/r)
    wake *= np.minimum(1.,heat*2.2)
    light = -points @ axes.T / np.sqrt(dist2[:,None])
    # Differentiate the projected position, including camera movement and
    # magnification, over this portion of the exposure. A finite glint then
    # traces a short continuous capsule instead of several detached dots.
    speed = velocity[live].copy()
    speed[:,0] -= drift[live]*(1.-np.exp(-age/.56))
    speed[:,2] += .00644*age**.84
    dq = (speed*slope[0,3]-slope[0,:3])@axes.T+(points-eye)@slope[1:,:3].T
    delta = (dq[:,1:] + pos[:,1:]*(slope[1,3]/f-dq[:,0]/z)[:,None])
    motion = delta*[f,-f]/z[:,None]
    motion = np.clip(motion,-.8*w,.8*w)
    ex,ey = _bounds(size,defocus,wake,seed,direction,motion,color)
    ok = ((pos[:,0]>.16)&(x+ex>0)&(x-ex<w)&(y+ey>0)&(y-ey<h))
    # Observed glints are sparse. Bin once on the host, not per subpixel ray.
    nx, ny = (w+TILE-1)//TILE, (h+TILE-1)//TILE
    bins = [[] for _ in range(nx*ny)]
    order = np.flatnonzero(ok)
    order = order[np.argsort(-z[order])]
    entries = np.column_stack((x,y,z,size,color,defocus,
                               direction,wake,seed,light,spill,motion))[order]
    entries = np.pad(entries,((0,0),(0,2)))
    for j,i in enumerate(order):
        y0, y1 = max(0,int(y[i]-ey[i])//TILE), min(ny,1+int(y[i]+ey[i])//TILE)
        x0, x1 = max(0,int(x[i]-ex[i])//TILE), min(nx,1+int(x[i]+ex[i])//TILE)
        for row in range(y0,y1):
            for col in range(x0,x1):
                bins[row*nx+col].append(j)
    starts = np.cumsum([0]+[len(b) for b in bins],dtype=np.int32)
    ids = np.asarray([j for b in bins for j in b] or [0],dtype=np.int32)
    if len(entries)==0:
        entries = np.zeros((1,20))
    return entries.astype('f'), starts, ids


def _pose(cam, p, basis, dt):
    """Project a camera sample relative to the primitive's own origin."""
    mix = weight(cam,p)
    f = float(cam['focal'])
    eye = basis @ (np.asarray(cam['eye'],dtype=float)-p)/RADIUS
    axes = np.asarray([cam[k] for k in ('forward','right','up')]) @ basis.T
    z = np.dot(-eye,axes[0])
    focus = max(1.4,float(cam.get('focus',z*RADIUS))/RADIUS-.862)
    ms = float(dt*1000.)
    return np.array([[*eye,ms],[*axes[0],f],[*axes[1],focus],[*axes[2],mix]])


def _screen(params):
    v = -(params[1:,:3]@params[0,:3])
    mag = params[1,3]/max(1.,v[0])
    return np.r_[mag*v[1:],mag]


def _shutter(cam, p, v, dt, shutter=True):
    x = np.asarray(v,dtype=float)
    x = x / np.linalg.norm(x)
    y = np.cross((0.,0.,1.),x)
    y /= np.linalg.norm(y)
    basis = np.stack((x,y,np.cross(x,y)))
    current = _pose(cam,p,basis,dt)
    if not shutter or 'open' not in cam:
        return [(current,np.zeros_like(current),1.)]
    half = .5*cam.get('exposure_duration',0.)
    opened = _pose(cam['open'],p-half*v,basis,dt-half)
    closed = _pose(cam['close'],p+half*v,basis,dt+half)
    speed = np.linalg.norm(_screen(closed)-_screen(opened))
    # Couple the thin-lens and time samples. Keep the same total number
    # of lens rays on the orbit, and increase temporal resolution on exit.
    n = 3 if speed<7. else 5 if speed<19. else 8 if speed<74. else 11
    if -np.dot(current[0,:3],current[1,:3]) < 1.:
        n = 4
    slope = closed-opened
    curve = 2.*(closed+opened-2.*current)
    q = (np.arange(n)+.5)/n-.5
    envelope = np.exp(-6.*q*q)
    return [(current+a*(slope+a*curve),(slope+2*a*curve)/n,float(b))
            for a,b in zip(q,envelope/envelope.sum())]


def apply(rgb, cam, p, v, dt, shutter=True):
    """Return scene-linear RGB with the close star and its luminous wake."""
    if weight(cam,p) <= 0.:
        return rgb
    h,w = rgb.shape[:2]
    samples = _shutter(cam,p,v,dt,shutter)
    if max(-np.dot(a[0,:3],a[1,:3]) for a,b,c in samples)<-36.:
        return rgb
    dst = np.empty((h,w,3),dtype='f')
    with CL() as gpu:
        gpu.build(f'#define LOOK {LOOK}\n'+SHADER)
        texture = gpu.texture((64,)*3,_noise())
        out = gpu.empty(dst.nbytes)
        background = gpu.buffer(np.asarray(rgb,dtype='f'))
        n = len(samples)
        for index,(a,slope,weighting) in enumerate(samples):
            details = np.array([index,n,weighting,max(6 if n>=8 else 3,round((19 if w>1250 else 11)/n))])
            camera = np.vstack((a,slope,details)).astype('f')
            bits, starts, ids = _particles(a[0,:3],a[1:,:3],w,h,a[1,3],a[0,3],a[2,3],slope)
            gpu.run('pellet',(w,h),gpu.buffer(camera),texture,gpu.buffer(bits),
                    gpu.buffer(starts),gpu.buffer(ids),background,out)
        gpu.read(out,dst)
    # On the very fast final pass, filter residual subinterval structure in
    # the integrated foreground. The in-focus orbit needs no such filtering.
    if n>=5:
        import cv2
        projected = np.linalg.norm(_screen(samples[-1][0])-_screen(samples[0][0]))
        sigma = min(.69*w/960., .014*projected)
        if sigma>.27:
            dst = np.maximum(0., rgb+cv2.GaussianBlur(dst-rgb,(0,0),sigma))
    return dst
