"""Expanding and wind-borne firework smoke.

Particle envelopes are continuous in time. The volume is shaded in world space
on an OpenCL 3-D grid, then warped with advected fractal noise during integration.
The output includes a low-resolution deep opacity map for the spark renderer.
"""
from math import exp, expm1, sin, cos
from random import Random

import numpy as np

from compute import CL
import variant
from sparks import events, lip_flash
from volume_shader import SHADER

# Scene units are metres. Box covers the maiden salvo and the downwind wake.
LOW = np.array([-120., -126., 72.])
SIZE = np.array([414., 252., 450.])
TILE = 18.
BINS = (SIZE/TILE).astype(int)
SLICES = 72


def wind(t, alt):
    # Drag accelerates the newly emitted material toward the free stream.
    t = t + expm1(-2.3*t)/2.3
    return t*np.array([11+1.2*sin(alt*.049), 2+1.55*cos(alt*.083), 3+.6*cos(alt*.043)])


# Film override: (start, delay, order, colour, gain) of the waves which light
# the older drifting plume. None keeps the stage-one pulses.
GLOW = None
MODERN = {'sphere','bar','thick','split','field','crackle','flower','strobe'}


def elements(time):
    """Each item holds position, support, RGB lighting, and extinction coefficient."""
    for i in range(variant.LEVELS):
        for x,y in ((1,0),(0,1),(-1,0),(0,-1)):
            yield np.array([25.8*x,25.8*y,118.2+33.6*i]), 22., (51.,79.,93.), 0
    # The second pass over the ledges deposits slow cooling material at
    # different heights. The coarse envelopes represent turbulent mixing
    # farther downwind than the individual visible streams.
    for e in events(time):
        if e.style not in ('rise','cascade','ember') or time-e.age<5.85 or e.age>8.:
            continue
        rng = Random(e.seed+311)
        a = e.age
        p,v = np.array(e.origin),np.array(e.velocity)
        launch = rng.uniform(.17,.66)
        age = a-launch
        if age <= 0:
            continue
        center = p+v*(-expm1(-launch*.69)/.69)
        # Additional spread only in the older, fully entrained layer.
        spread = max(0.,min(1.,(age-1.4)/2.5))
        center += wind(age,p[2])*rng.uniform(1.16+.06*spread,1.85+.26*spread)
        center += np.array([rng.uniform(-1.,1.) for _ in range(3)])*(age*4.6)
        radius = 4.2+age*rng.uniform(9.+spread,16.+3.*spread)
        tau = .061*e.power**.61*(-expm1(-age*3.8))/(1.+.39*age)**2.7
        yield center,radius,(0,0,0),tau
    if GLOW is not None:
        for start,delay,order,colour,gain in GLOW:
            for i in range(variant.LEVELS):
                x = time-start-delay*(variant.LEVELS-1-i if order=='down' else i)
                if not 0.<x<4.:
                    continue
                pulse = (-expm1(-9.*x))*exp(-2.1*x)*gain
                pos = np.array([-4.+14.*sin(i*1.7), 52.+9.*sin(i), 139.+33.6*i])
                yield pos, 120., 420.*np.asarray(colour)*pulse, 0.
    elif time>8.62:
        # Soft indirect light in the old drifting plume, modulated by the
        # red wave that travels downward, then the finale climbing back up.
        for i in range(9):
            a,b = time-(8.62+.0475*(8-i)), time-(9.43+.076*i)
            def pulse(x):
                return (-expm1(-5.*x))*exp(-1.23*x) if x>0. else 0.
            energy = pulse(a)+2.06*pulse(b)
            pos = np.array([36.+i*1.1, 19.*sin(i*1.5), 139.+33.6*i])
            yield pos, 248., np.array([2450.,198.,106.])*energy, 0.
            # Slow, amber fill in older smoke downstream of the red pulse.
            # Keep it spatially broad with a soft core displaced by the wind.
            warm = np.array([1150.,441.,213.])*pulse(b)*.81
            center = pos + np.array([68.+17.*sin(i), -26., 12.])
            for offset in (-52.,-20.,21.,68.):
                yield center+np.array([offset,-8.,0.]), 237., warm*.25, 0.
    for e in events(time):
        a, level = e.age, e.level
        if a > 10.5:
            continue
        if GLOW is not None and e.style in MODERN:
            yield from bar_smoke(e)
            continue
        rng = Random(e.seed+988)
        p, v = np.array(e.origin), np.array(e.velocity)
        gain = e.power**.72
        tint = np.array(e.tint)*.84+.16
        if e.style == 'final':
            tint = np.array(e.tint)*.96+.04
        # The residual aerosol expands in three dimensions. Its mass falls
        # with age as the plume dilutes into the surrounding air.
        diluted = (1+(a/2.8)**2)**(-.84)
        if e.style == 'cross':
            # Very young smoke clings to the lip before joining the wind.
            # It is still hot where it silhouettes the lower end of a fan.
            fresh = p + v*(.029*(-expm1(-8*a))) + wind(a,p[2])*.77
            residence = (-expm1(-43*a))*exp(-2.56*a)
            yield fresh, 3.25+min(a*6,6), (0,0,0), 2.02*residence*gain
            yield p+v*.023, 19., 940.*lip_flash(e)*np.array([1.,.548,.309]), 0.
        # Powder cloud thrown off the lip, then broken up into unequal pieces.
        for j in range(3):
            u = rng.uniform(.04,.185)
            h = np.array([rng.uniform(-1,1) for _ in range(3)])
            center = p + v*u*(-expm1(-4*a)) + wind(a,p[2])
            center += h*(.56+2.8*a**.84)
            radius = (.57+3.37*a**.91)*rng.uniform(.71,1.36)
            tau = .29 * gain * (-expm1(-a*26)) / (1+1.56*a)**1.54
            yield center, radius*2.9, (0,0,0), tau*diluted
        # Exhaust left along the outgoing fan. Older smoke drifts with the wind.
        for j in range(8):
            dt = (j+rng.random())*.14
            age = a-dt
            drift = np.array([rng.uniform(-1,1) for _ in range(3)])
            if age < 0:
                break
            trail = p + v*(-expm1(-.58*dt)/.58)
            trail[2] -= 4.2*dt**2
            trail += wind(age, trail[2]) + drift*(1.7*age+dt*2.3)
            radius = 1.34+2.31*age+dt*1.9
            tau = .071*gain*exp(-dt*1.92)*(-expm1(-age*20)) / (1+age)**1.8
            yield trail, radius*2.9, (0,0,0), tau*diluted
        if a>2.45:
            continue
        # A short flash at the base. A moving source and light from the hot tail.
        head = p+v*(-expm1(-a*.58)/.58)
        head[2] -= 4.2*a*a
        fade = max(0.,1-a/2.45)
        gain *= dict(final=4.45, ember=2.9, rise=2.6, cross=1.76).get(e.style,1.)
        flash = 121*gain*exp(-5.6*a)
        yield p+v*.034, 45., flash*tint, 0
        yield head, 63., 124*gain*fade**2*tint, 0
        yield .5*(head+p), 49., 39*gain*fade**3*tint, 0
        # Wider light field around each corner bouquet. This approximates
        # multiple scattering from the cloud of incandescent fragments.
        if e.power > 1.3:
            warmth = np.array((1.,.60,.37))
            if e.style in ('ember','final'):
                warmth = np.array((1.,.086,.047))
            if e.style == 'cross':
                warmth = np.array((1.54,.976,.725))
            yield .25*p+.75*head, 121., 76*gain*fade*warmth, 0


def bar_smoke(e):
    """Low-smoke comet: a thin wake, a small puff at the mortar, its light."""
    a = e.age
    if a > 4.2:
        return
    # Stars, crackle and blossoms mainly contribute light.
    soot = {'bar':1.,'split':.8,'thick':1.1}.get(e.style,.30)
    rng = Random(e.seed+988)
    p, v = np.array(e.origin), np.array(e.velocity)
    tint = np.array(e.tint)*.80+.20
    thin = max(0.,1.-a/4.2)
    puff = p+v*.05*(-expm1(-5*a))+wind(a,p[2])
    yield puff, 4.+7.5*a, (0,0,0), .30*soot*(-expm1(-a*22))/(1+1.5*a)**1.6*thin
    for j in range(5):
        dt = (j+.2+.6*rng.random())*.17
        age = a-dt
        if age <= 0.:
            break
        q = p+v*(-expm1(-.56*dt)/.56)
        q[2] -= 4.2*dt*dt
        q = q+wind(age,q[2])+np.array([rng.uniform(-1,1) for _ in range(3)])*1.5*age
        yield q, 4.+6.2*age, (0,0,0), .085*soot*(-expm1(-age*16))/(1+age)**1.9*thin
    if a > 1.5:
        return
    head = p+v*(-expm1(-a*.56)/.56)
    head[2] -= 4.2*a*a
    fade = 1.-a/1.5
    yield p+v*.03, 34., 150.*exp(-7.*a)*e.power*tint, 0
    yield head, 46., 46.*fade*e.power*tint, 0
    yield .5*(p+head), 46., 30.*fade**2*e.power*tint, 0


def classify(items):
    """Group indices into the 18 m cells touched by each envelope or light."""
    rows, blocks = [], [[] for _ in range(np.prod(BINS))]
    for p, radius, rgb, tau in items:
        first = np.maximum(0, np.floor((p-LOW-radius)/TILE).astype(int))
        last = np.minimum(BINS, np.ceil((p-LOW+radius)/TILE).astype(int))
        start = len(rows)
        rows.append((*p, 1./(radius*radius), *rgb, tau))
        for k in range(first[2], last[2]):
            for j in range(first[1], last[1]):
                base = (k*BINS[1]+j)*BINS[0]
                for i in range(first[0], last[0]):
                    blocks[base+i].append(start)
    index = np.cumsum([0]+[len(block) for block in blocks],dtype='i')
    ids = [item for block in blocks for item in block]
    return (np.array(rows or [[0.]*8],dtype='f'), index, np.array(ids or [0],dtype='i'))


def noise_volume():
    rng = np.random.default_rng(536)
    return rng.uniform(-1.,1.,(64,64,64,4)).astype('f')


class Transmittance:
    """Sample the ray's remaining visibility at a known camera-forward depth."""
    def __init__(self, w, h, z0, dz):
        self.z0, self.dz = z0, dz
        self.data = np.empty((SLICES,(h+1)//2,(w+1)//2), dtype='u1')

    def __call__(self,x,y,z):
        layer = np.clip((z-self.z0)/self.dz, 0, SLICES-1.001)
        i = layer.astype('i')
        a = (layer-i).astype('f')
        u,v = (x*.5).astype('i'),(y*.5).astype('i')
        return ((1.-a)*self.data[i,v,u]+a*self.data[i+1,v,u]) * (1./255)



def volume(cl, cam, t, z0=0., dz=1., *, sources=None, shader=None):
    meta = np.array([(*cam['eye'],t), (*cam['forward'],cam['focal']),
                     (*cam['right'],z0), (*cam['up'],dz),
                     (*LOW,TILE), (*SIZE,SLICES)],dtype='f')
    field = classify(elements(t)) if sources is None else sources
    grid = tuple(int(x/1.5) for x in SIZE)
    cl.build(SHADER if shader is None else shader)
    fluid, direction = cl.texture(grid),cl.texture(grid)
    table = cl.buffer(meta)
    noise = cl.texture((64,64,64),noise_volume())
    cl.run('voxelize',grid,table,*(cl.buffer(f) for f in field),fluid,direction)
    return table, fluid, noise, direction


def snapshot(cam, t, path, spacing):
    """Cache a camera-independent lattice for inspecting this instant in Blender."""
    grid = tuple(round(x/spacing) for x in SIZE)
    data = np.empty((*grid[::-1],4),'f')
    with CL() as cl:
        params = volume(cl,cam,t)
        values = cl.empty(data.nbytes)
        cl.run('snapshot',grid,*params,values)
        cl.read(values,data)
    # Trim empty space. Preserve the exact scene-space coordinates of the voxels.
    mask = data[...,3] > 0
    first,last = [],[]
    for axis in range(3):
        active = np.flatnonzero(mask.any(axis=tuple(i for i in range(3) if i!=axis)))
        first.append(max(0,active[0]-1) if active.size else 0)
        last.append(min(data.shape[axis],active[-1]+2) if active.size else 1)
    start = LOW + SIZE*np.array(first[::-1])/grid
    end = LOW + SIZE*np.array(last[::-1])/grid
    block = data[tuple(slice(a,b) for a,b in zip(first,last))]
    np.savez(path, grid=block.astype('f2'), start=start, end=end)


def march(cam, depth, normal, t, *, sources=None, shader=None, air=None):
    from wakes import tiles
    w,h = cam['width'],cam['height']
    forward, eye = np.array(cam['forward']),np.array(cam['eye'])
    dist = np.dot(np.array((0,0,274))-eye,forward)
    z0 = max(0., dist-244)
    dz = (dist+265-z0)/(SLICES-1)
    lookup = Transmittance(w,h,z0,dz)
    strands = tiles(cam,t)
    output = np.empty((h,w,4),dtype='f')
    with CL() as cl:
        table,fluid,noise,direction = volume(cl,cam,t,z0,dz,sources=sources,shader=shader)
        rays = cl.empty(output.nbytes)
        visibility = cl.empty(lookup.data.nbytes)
        z = cl.buffer(depth)
        cl.run('integrate',(w,h),table,z,fluid,noise,direction,rays,visibility)
        cl.run('weave',(w,h),table,z,fluid,noise,rays,visibility,
               *(cl.buffer(f) for f in strands))
        if air is not None:
            air(cl,cam,t,table,z,noise,rays,visibility)
        cl.read(rays,output)
        cl.read(visibility,lookup.data)
        reflected = np.empty_like(output)
        cl.run('reflected_clouds',(w,h),table,z,cl.buffer(normal),fluid,noise,direction,rays)
        cl.read(rays,reflected)
    return output[...,:3], output[...,3], lookup, reflected
