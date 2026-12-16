"""Fine smoke left by selected tracers, resolved below the main voxel spacing.

Puffs are placed in 3-D at past positions along each trajectory. Camera tile
lists limit the work in the ray integral. The GPU samples the same light
field, wind, depth and opacity as the main smoke plume.
"""
import numpy as np

from sparks import _hash, _stars, _position, _speed, _smooth


WIND = (11.,2.,3.)


def particles(time):
    stars = _stars(time)
    if stars is None:
        return
    choice = _hash(stars.key + 6541)
    s = stars.select((choice < .19 + .12*stars.fray) & (stars.energy > .2))
    if not len(s.p):
        return
    # Roughly 20 cm apart on a newly launched tracer. The spacing decreases
    # with speed and the particles spread and diffuse as the smoke ages.
    rate = 215.
    count = np.ceil(np.minimum(s.age, s.life)*rate).astype('i')
    i = np.repeat(np.arange(len(count)), count)
    seq = np.arange(len(i))-(np.cumsum(count)-count)[i]
    serial = s.key[i]*np.uint32(6251)+seq.astype('u4')
    t = (seq.astype('f') + .2+.6*_hash(serial))/rate
    age = s.age[i]-t
    valid = (age>.0) & (age<3.45)
    i,t,age,serial = i[valid],t[valid],age[valid],serial[valid]
    p = _position(s.p[i],s.v[i],t,s.drag[i])
    v = _speed(s.v[i],t,s.drag[i])
    p += v*((1.-np.exp(-8.*age))*.022)[:,None]
    altitude = p[:,2]
    wind = np.column_stack([WIND[0]+1.2*np.sin(altitude*.049), WIND[1]+1.55*np.cos(altitude*.083),
                            WIND[2]+.6*np.cos(altitude*.043)])
    drift = age + np.expm1(-2.3*age)/2.3
    p += wind*drift[:,None]

    arc = np.linalg.norm(s.v[i],axis=1)*-np.expm1(-s.drag[i]*t)/s.drag[i]
    phase = np.column_stack([_hash(s.key+n) for n in (131,309,1021)])[i]*53.
    amp = _smooth(age/.59)*(.10+.43*age)
    phase += age[:,None]*np.array((.37,.55,-.68),'f')
    for k,weight in ((.45,.72),(1.25,.41),(2.69,.26),(6.8,.142),(14.,.089)):
        p += (amp*weight)[:,None]*np.sin(
            arc[:,None]*np.array((1.08,.95,1.17),'f')*k+phase*(k+.4))
    turb = np.column_stack([_hash(serial+j) for j in (1,3,7)])-.5
    size = (.147+.22*age) * (.78+.5*_hash(serial+313))
    p += turb*size[:,None]*.48

    strength = (.55+.9*_hash(serial+820)) * (.6+.52*np.sin(arc*2.7+phase[:,0])**2)
    strength *= _smooth(age/.086)*_smooth((3.45-age)/1.7)
    strength *= _smooth((1.-t/s.life[i])/.16)
    strength *= np.sqrt(s.energy[i]) * np.exp(-.59*age)
    strength *= (.29+.66*_hash(s.key+443)[i]) / (1.+1.73*age)
    return p,size,strength


def tiles(cam, t):
    """Project only the bounding boxes. Integrate in world coordinates."""
    w,h,f = cam['width'],cam['height'],cam['focal']
    nx, ny = (w+15)//16, (h+15)//16
    value = particles(t)
    empty = np.zeros((1,8),'f'),np.zeros(nx*ny+1,'i'),np.zeros(1,'i')
    if value is None:
        return empty
    p,r,s = value
    view = np.array([cam['right'],cam['up'],cam['forward']],'f')
    xyz = (p-np.asarray(cam['eye'],'f')) @ view.T
    z = xyz[:,2]
    x,y = (xyz[:,:2]*np.array([f,-f],'f')/np.maximum(.5,z[:,None])).T
    radius = (3.38 if 'film' in cam else 2.78)*r
    size = radius*f/np.maximum(.5,z-radius)*np.sqrt(1+(x*x+y*y)/(f*f))
    x += w*.5
    y += h*.5
    # Frustum plane tests in world units also reject spheres behind the lens.
    if 'film' in cam:
        # A puff crossing the projection plane has unbounded projected
        # support. The ray integral will keep just its visible fraction.
        straddle = z <= radius+.5
        size[straddle] = max(w,h)
        x[straddle],y[straddle] = .5*w,.5*h
        front = z+radius>0.
    else:
        front = z>1.1
    valid = (front & (np.abs(xyz[:,0]) < z*w/(2*f)+radius*np.hypot(1.,w/(2*f)))
             & (np.abs(xyz[:,1]) < z*h/(2*f)+radius*np.hypot(1.,h/(2*f))))
    if not valid.any():
        return empty
    x,y,size = x[valid], y[valid], size[valid]
    payload = np.column_stack([p[valid],r[valid],s[valid],x,y,size]).astype('f')
    if 'film' in cam:
        # How far the camera ray through the centre of this puff travels
        # across its tangent plane during one shutter. Work in world units
        # for translation and rotation alike, including a moving zoom.
        def sample(at):
            m = np.array([at['right'],at['up'],at['forward']])
            m[:2] *= f/at['focal']
            return np.asarray(at['eye']),m
        a,u = sample(cam['open'])
        b,v = sample(cam['close'])
        path = b-a+xyz[valid]@(v-u)
        sight = p[valid]-cam['eye']
        norm = np.linalg.norm(sight,axis=1)
        sight /= np.maximum(.001,norm)[:,None]
        path -= sight*np.einsum('ij,ij->i',path,sight)[:,None]
        path /= r[valid,None]
        # Keep the elongated Gaussian inside its conservative tile bounds.
        path /= np.sqrt(1.+np.einsum('ij,ij->i',path,path)/5.76)[:,None]
        payload[:,5:8] = path
    x0 = np.maximum(0,((x-size)/16).astype('i'))
    y0 = np.maximum(0,((y-size)/16).astype('i'))
    x1 = np.minimum(nx,((x+size)/16).astype('i')+1)
    y1 = np.minimum(ny,((y+size)/16).astype('i')+1)
    count = (x1-x0)*(y1-y0)
    idx = np.repeat(np.arange(len(x),dtype='i'),count)
    seq = np.arange(len(idx))-(np.cumsum(count)-count)[idx]
    j,i = np.divmod(seq,(x1-x0)[idx])
    tile = (j+y0[idx])*nx+i+x0[idx]
    order = np.argsort(tile,kind='stable')
    offsets = np.cumsum(np.r_[0,np.bincount(tile,minlength=nx*ny)],dtype='i')
    return payload,offsets,idx[order]

