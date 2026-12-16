"""Movie score, world-space streamers and finite-aperture light tracing.

The same world-space events feed the smoke, facade lighting, viewport guide,
and the floating-point spark pass. Units are seconds and metres. Nothing in
the source schedule depends on a frame count or on a render resolution.
"""
from __future__ import annotations

from functools import lru_cache
from math import cos, sin, pi, exp, expm1
from random import Random
from typing import NamedTuple

import numpy as np

import variant


GOLD = (1., .54, .177)
STRAW = (1., .71, .43)
PEARL = (1., .84, .69)
RUBY = (1., .035, .015)
FIRE = (1., .17, .027)
SCARLET = (1., .0028, .0012)
JADE = (.094, 1., .093)
HONEY = (1., .355, .041)
STROBE_KEY = 3_300_000_000


class Event(NamedTuple):
    origin: tuple
    velocity: tuple
    age: float
    tint: tuple
    power: float
    level: int
    style: str
    seed: int


def lip_flash(e):
    """Shared short pulse illuminating the sill, glass and nearby smoke."""
    variation = Random(e.seed+3423).random()
    rise = -expm1(-68*e.age)
    fall = exp(-3.8*e.age)
    strength = (.23+2.31*variation**2)*e.power**.54
    return rise * fall * strength


# The close-up point is a member of the gold spray, retained by identity through
# all scales. Its initial attributes are also used by the macro ray integrator.
HERO_EVENT = 113033 + 6*10000 + 6*100 + 1*10
HERO_STAR = HERO_EVENT*100
HERO_LAUNCH = 10.075
HERO_P = (26.65, -16.4, 319.6)
HERO_V = (52., -13., 24.)
HERO_DRAG = .49
HERO_COLOR = (1., .47, .11)


def target(t):
    """Metres and metres/second in scene coordinates, evaluated in double precision."""
    a = np.asarray(max(0., t-HERO_LAUNCH))
    p, v = np.asarray(HERO_P), np.asarray(HERO_V)
    return _position(p, v, a, HERO_DRAG), _speed(v, a, HERO_DRAG)


# A few of the outer sprays open a second time away from the wall. The
# preceding comet and the new luminous cloud share their exact split point.
# Entries carry split time, ledge, side, travel time, initial velocity, tint,
# relative strength, grain count and transverse reach. Longer and shorter
# tails overlap in projection without repeating the tower's deck spacing.
OPENINGS = (
    (5.845, 5, 0, .69, ( 69,-56, 34), SCARLET, .82,  83, 46.),
    (6.08,  7, 2, .61, (-59, 53, 35), HONEY,  1.15, 121, 44.),
    (6.23,  3, 2, .75, (-65, 29, 41), SCARLET, .74,  56, 29.),
    (6.51,  7, 0, .53, ( 42,-62, 39), JADE,    .59,  58, 39.),
    (6.85,  5, 2, .73, (-61, 73, 21), SCARLET, .97, 112, 53.),
    (7.045, 5, 0, .85, ( 72,-68, 33), SCARLET,1.38, 172, 56.),
    (7.19,  4, 2, .57, (-66, 43, 14), JADE,    .91,  84, 44.),
    (7.37,  6, 3, .65, (-74,-42,  7), HONEY,   .67,  82, 39.),
    (7.46,  5, 0, .51, ( 51,-64, 28), HONEY,  1.39,  63, 46.),
    (7.64,  5, 2, .79, (-78, 65, 25), SCARLET, .89, 129, 52.),
    (7.93,  4, 0, .71, ( 55,-84, 11), JADE,    .61,  97, 42.),
    (8.27,  2, 3, .56, (-39,-57, 17), PEARL,  1.04,  92, 17.),
    (8.33,  3, 0, .45, ( 54,-42, 18), PEARL,   .84,  78, 24.),
    (8.42,  5, 2, .63, (-79, 66, 15), SCARLET, .81, 153, 49.),
    (8.61,  7, 0, .79, ( 66,-71, 39), SCARLET,1.18, 174, 55.),
    (8.77,  6, 2, .75, (-69, 39, 54), SCARLET,1.35, 167, 51.),
    (8.93,  3, 2, .77, (-80, 57, 27), HONEY,   .79,  82, 36.),
    (9.105, 5, 0, .65, ( 34,-79, 12), SCARLET,1.47, 151, 55.),
    (9.31,  6, 3, .66, (-78,-41, 15), SCARLET,1.36, 135, 39.),
    (9.52,  4, 2, .86, (-91, 65, 24), SCARLET,1.08, 119, 63.),
    (9.64,  1, 0, .81, ( 73,-52, 38), STRAW,   .64, 101, 41.),
    (9.81,  7, 0, .91, ( 50,-92, 43), SCARLET,1.56, 188, 69.),
    (9.972, 8, 2, .73, (-44, 63, 41), HONEY,   .97, 103, 39.),
    (10.08, 2, 2, .58, (-46, 76, 19), PEARL,   .87,  82, 34.),
    (10.44, 3, 1, .69, ( 94, 33, 19), HONEY,   .63,  85, 46.),
    (10.59, 7, 3, .47, (-61,-65, 12), PEARL,  1.12,  86, 41.),
    (10.98, 5, 0, .61, ( 44,-46, 12), HONEY,   .72,  59, 34.),
    (11.36, 6, 1, .49, ( 62, 39, 22), PEARL,   .59,  74, 37.),
)


def _secondary(time):
    """Paired events at each lip and at the distant point of breakup."""
    for i, row in enumerate(OPENINGS):
        when, level, side, flight, v, tint, power, _, _ = row
        age = time - when
        if age < -flight:
            continue
        x, y = ((1,-1),(1,1),(-1,1),(-1,-1))[side]
        p = (24.3*x, 24.3*y, 118.+33.6*level)
        v = (.61*v[0],.58*v[1],v[2])
        yield Event(p,v,age+flight,HONEY,.27,level,'comet',405000+i)
        if age >= 0.:
            q = _position(np.array(p), np.array(v), np.asarray(flight), .51)
            drift = _speed(np.array(v), np.asarray(flight), .51)*.35
            yield Event(tuple(q),tuple(drift),age,tint,power,level,'scatter',410000+i)


AMBER = (1., .60, .25)
BLUE = (.045, .13, 1.)
ROSE = (1., .16, .24)
PINK = (1., .30, .78)
VIOLET = (.66, .20, 1.)
MINT = (.30, 1., .42)
LIME = (.62, 1., .12)
WHITE = (1., .93, .84)
MODERN = {'sphere','bar','thick','split','field','crackle','flower','strobe'}

# The score is a chain of short phrases, each with its own kind of firework.
# Long comets usually travel with a second, smaller effect.
# kind, start, delay per ledge, order, elevation, side lean, speed, tints,
# strength, positions across each face (1 is the corner), ledges
TRIO, PAIR, CORNERS, FIVE = (-.62,0.,.62,1.), (-.36,.36,1.), (1.,), (-.74,-.37,0.,.37,.74,1.)
ALL = range(variant.LEVELS)
THIRDS = tuple(i for i in ALL if i%3==1)
REST = tuple(i for i in ALL if i%3!=1)
WAVES = (
    # amber comets through a field of blue stars
    ('bar',     2.98, .035, 'up',    .66, .50, 98., (AMBER, AMBER), 1.00, TRIO, ALL),
    ('field',   3.06, .035, 'up',    .52, .60, 74., (BLUE,),        1.00, PAIR, ALL),
    ('bar',     4.45, .030, 'up',    .84, .42, 100., (AMBER, STRAW), 1.00, PAIR, ALL),
    ('field',   4.52, .030, 'up',    .62, .50, 80., (BLUE,),        1.00, PAIR, ALL),
    # a pink fan with green crackle climbs the tower, ledge by ledge
    ('bar',     5.95, .200, 'up',    .60,1.05, 84., (PINK, ROSE),    .80, (-.8,-.6,-.4,-.2,0.,.2,.4,.6,.8,1.), ALL),
    ('crackle', 6.03, .200, 'up',    .40, .70, 52., (MINT,),        1.00, (-.5,.5,1.), ALL),
    ('field',   6.10, .200, 'up',    .56, .60, 76., (PINK,),         .80, (0.,1.), ALL),
    # lime crackle under long gold comets, filling in from three ledges
    ('crackle', 8.62, .000, 'up',    .30, .60, 50., (LIME,),        1.10, (-.6,.6,1.), THIRDS),
    ('bar',     8.64, .000, 'up',    .46, .80, 100., (STRAW, WHITE),  .95, FIVE, THIRDS),
    ('split',   9.30, .030, 'up',    .62, .62, 104., (AMBER,),        .90, PAIR, ALL),
    ('crackle', 9.84, .010, 'up',    .36, .60, 50., (LIME,),        1.10, (-.5,.5,1.), REST),
    ('field',   9.90, .000, 'up',    .50, .55, 84., (BLUE,),        1.00, (0.,1.), ALL),
    ('bar',     9.97, .016, 'up',    .90, .50, 104., (WHITE, STRAW, WHITE), 1.25, (-.6,-.2,.2,.6,1.), ALL),
    # after the pause
    ('split',  10.70, .030, 'up',    .68, .60, 100., (AMBER,),       1.00, TRIO, ALL),
    ('crackle',10.86, .040, 'down',  .40, .60, 52., (LIME,),        1.10, (-.5,.5,1.), ALL),
    ('bar',    11.04, .030, 'up',    .86, .55, 100., (PINK, WHITE),  1.15, TRIO, ALL),
)
FINALE = 12
# The lantern opens as a wide flower above the shaft on the strong beats.
CROWNS = ((4.75, AMBER, 14, .62, 70.), (7.75, PINK, 16, .70, 66.), (9.99, WHITE, 18, .52, 80.),
          (11.10, STRAW, 16, .60, 72.))
# White radial stars: start, ledge, at the corners?, rays
STARS = ()
# Violet blossoms: three strings wind up around the tower.
SPIRAL = (7.00, 0, 34, .030)


def facade(time):
    """Colour of the tower's own lighting, following the phrases."""
    keys = ((0.,(.10,.26,1.)),(5.8,(.10,.26,1.)),(6.8,(.40,.30,1.)),(8.3,(.40,.30,1.)),(9.1,(.16,1.,.62)),(99.,(.16,1.,.62)))
    x = [k for k,_ in keys]
    return tuple(float(np.interp(time,x,[c[i] for _,c in keys])) for i in range(3))


def glow():
    """Wave timing and mean colour, for light in the drifting smoke."""
    gain = dict(bar=.9,split=.7,field=.35,crackle=.55,strobe=.9)
    out = [(w[1],w[2],w[3],np.mean([np.asarray(c) for c in w[7]],axis=0),gain[w[0]]*w[8]) for w in WAVES]
    return out


@lru_cache(maxsize=3)
def events(time):
    """Every charge ignited by this instant, with the older drifting trails."""
    result = []
    if not variant.V['fireworks']:
        return ()
    if time >= HERO_LAUNCH:
        result.append(Event(HERO_P,HERO_V,time-HERO_LAUNCH,HERO_COLOR,1.47,6,'final',HERO_EVENT))

    def add(origin,velocity,age,tint,power,level,style,seed):
        if age > 0.:
            result.append(Event(tuple(origin),tuple(velocity),age,tint,power,level,style,seed))

    for w,(style,start,delay,order,lift,lean,speed,tints,power,places,ledges) in enumerate(WAVES):
        for level in ledges:
            beat = time-start-delay*(variant.LEVELS-1-level if order=='down' else level)
            if beat < -.1:
                continue
            for side in range(4):
                a = .5*pi*side
                x, y = cos(a), sin(a)
                sites = places if level or places==CORNERS else (-.612,.612,1.)
                if variant.V['dense']>1 and style in ('bar','split'):
                    n = variant.V['dense']*(len(sites)-1)
                    sites = tuple(-.9+1.8*(i+.5)/n for i in range(n))+(1.,)
                for slot,fraction in enumerate(sites):
                    seed = 500000+w*1000+level*100+side*10+slot
                    r = Random(seed*7+31)
                    if r.random() < .05:
                        continue
                    # An electric firing system: a few hundredths of scatter.
                    age = beat+r.gauss(0.,.016 if style in ('bar','split') else .075)
                    corner = fraction == 1.
                    # The hero's own slot and its sight line stay open.
                    if age < 0. or (w==FINALE and level==6 and side==1 and corner):
                        continue
                    if corner:
                        u = v = 24.3
                        turn = pi/4
                    else:
                        u, v = fraction*26.8, 26.65
                        if not level:
                            u, v = 16.4*np.sign(fraction), 24.45
                        turn = lean*fraction
                    el = lift+r.gauss(0.,.045)-(.06 if corner else 0.)
                    s = speed*(1.-.012*level)*r.uniform(.88,1.08)
                    turn += r.gauss(0.,.05)
                    tint = tints[(0 if corner else slot)%len(tints)]
                    if variant.V['tint'] and style in ('bar','split'):
                        tint = tuple(variant.V['tint'])
                    if variant.V['kind']=='sphere' and style in ('bar','split'):
                        # Round shells open clear of the wall, two per face and ledge.
                        if w==FINALE and slot==1+2*(level%2):
                            out = np.array([sin(a),-cos(a),0.])
                            right = np.array([cos(a),sin(a),0.])
                            p = out*(72.+r.uniform(-9.,12.))+right*(fraction*95.)+np.array([0.,0.,134.+33.6*level+r.uniform(-9.,9.)])
                            add(p,out*2.,.60+r.uniform(-.10,.10),tint,2.2,level,'sphere',seed)
                        continue
                    add((u*x+v*y,u*y-v*x,118.+33.6*level),
                        (s*cos(el)*sin(a+turn),-s*cos(el)*cos(a+turn),s*sin(el)),
                        age,tint,power*(1.12 if corner else .92)*r.lognormvariate(-.05,.30),level,style,seed)
    for k,(start,tint,count,lift,speed) in enumerate(CROWNS):
        for i in range(count):
            seed = 530000+k*100+i
            r = Random(seed)
            a = 2*pi*(i+.5)/count
            el = lift+r.gauss(0.,.03)
            s = speed*r.uniform(.94,1.06)
            add((5.7*cos(a),5.7*sin(a),457.65+variant.RISE),(s*cos(el)*cos(a),s*cos(el)*sin(a),s*sin(el)),
                time-start-r.uniform(0.,.03),tuple(variant.V['tint'] or tint),1.,variant.LEVELS,'bar',seed)
    for k,(start,level,corner,rays) in enumerate(STARS):
        for side in range(4):
            a = .5*pi*side+(pi/4 if corner else 0.)
            out = np.array([sin(a),-cos(a),0.])
            right = np.array([cos(a),sin(a),0.])
            origin = out*(35.2 if corner else 27.6)+np.array([0.,0.,127.+33.6*level])
            for i in range(rays):
                seed = 540000+k*1000+side*100+i
                r = Random(seed)
                q = 2*pi*i/rays+pi/2
                d = out*.50+(right*cos(q)+np.array([0.,0.,1.])*sin(q))*.87
                add(origin,d*112.*r.uniform(.94,1.06),time-start-r.uniform(0.,.012),WHITE,1.1,level,'thick',seed)
    start,strings,count,gap = SPIRAL
    for k in range(strings):
        for i in range(count):
            seed = 550000+k*1000+i
            r = Random(seed)
            a = 2*pi*(k/strings+i*.027)+.5+r.gauss(0.,.035)
            rad = 66.-.65*i+r.gauss(0.,2.6)
            add((rad*cos(a),rad*sin(a),122.+10.*i+r.gauss(0.,3.)),(cos(a)*4.,sin(a)*4.,2.),
                time-start-i*gap-r.uniform(0.,.05),VIOLET,r.uniform(.45,1.5),min(8,i//3),'flower',seed)
    return tuple(result)


class Stars(NamedTuple):
    p: np.ndarray
    v: np.ndarray
    age: np.ndarray
    life: np.ndarray
    drag: np.ndarray
    color: np.ndarray
    energy: np.ndarray
    decay: np.ndarray
    key: np.ndarray
    fray: np.ndarray
    rain: np.ndarray

    def select(self, ids):
        return Stars(*(a[ids] for a in self))


def _comet(e):
    duration = OPENINGS[e.seed-405000][3]
    return Stars(np.asarray([e.origin]), np.asarray([e.velocity]), np.array([e.age]),
                 np.array([duration]), np.array([.51]), np.asarray([HONEY]),
                 np.array([.64]), np.array([.24]), np.array([e.seed*100],dtype='u4'),
                 np.array([.59]),np.zeros(1))


def _bar(e,span=None,tail=1.):
    """One stout comet. Two fine strands twist beside the core, so the bar
    resolves into burning threads when the lens comes close."""
    g = np.random.default_rng(e.seed)
    n = 3
    v = np.asarray(e.velocity)*np.array([1.,.985,.955])[:,None]
    v = v+g.normal(0.,.55,(n,3))*np.array([0.,1.,1.4])[:,None]
    p = np.asarray(e.origin)+g.normal(0.,.05,(n,3))
    life = (span or g.uniform(1.10,1.50))*np.array([1.,.86,.72])
    color = np.asarray(e.tint)*g.uniform(.93,1.06,(n,3))
    return Stars(p,v,np.full(n,e.age),life,np.full(n,.56),color,
                 BAR_ENERGY*e.power*np.array([1.,.30,.17]),
                 np.array([1.7,1.1,.8])*tail,np.uint32(e.seed*100)+np.arange(n,dtype='u4'),
                 np.array([.03,.22,.40]),np.zeros(n))


def _modern(e):
    g = np.random.default_rng(e.seed+5)
    if e.style == 'bar':
        group = _bar(e)
        yield group
        if e.seed%3 == 0:
            yield _tips(group,g)
    elif e.style == 'thick':
        yield _thick(e,g)
    elif e.style == 'sphere':
        yield _sphere(e,g)
    elif e.style == 'split':
        group = _bar(e,.46+.10*g.random(),.62)
        yield group
        yield _crossette(group,g)
    else:
        yield _points(e,g)


def _thick(e,g):
    """Fat white comet: a dense brush of short strands shedding silver."""
    n = 11
    v = np.asarray(e.velocity)
    v = v*g.uniform(.82,1.02,(n,1))+g.normal(0.,1.9,(n,3))
    v[0] = e.velocity
    return Stars(np.asarray(e.origin)+g.normal(0.,.25,(n,3)),v,np.full(n,e.age),
                 g.uniform(.72,.98,n),np.full(n,1.12),np.asarray(e.tint)*g.uniform(.92,1.05,(n,1)),
                 BAR_ENERGY*e.power*np.r_[.85,g.uniform(.16,.50,n-1)],g.uniform(.20,.36,n),
                 np.uint32(e.seed*100)+np.arange(n,dtype='u4'),np.r_[.12,g.uniform(.25,.75,n-1)],np.zeros(n))


def _sphere(e,g):
    """A peony: even spokes from one point, each with a short glowing tail."""
    n = 130
    z = 1.-2.*(np.arange(n)+.5)/n
    q = np.arange(n)*2.39996+g.uniform(0.,2*pi)
    s = np.sqrt(1.-z*z)
    d = np.stack((s*np.cos(q),s*np.sin(q),z),1)
    v = d*66.*g.uniform(.95,1.05,(n,1))+np.asarray(e.velocity)
    return Stars(np.tile(np.asarray(e.origin),(n,1)),v,np.full(n,e.age),g.uniform(1.0,1.4,n),np.full(n,1.1),
                 np.asarray(e.tint)*g.uniform(.9,1.08,(n,1)),1.5*g.lognormal(-.05,.25,n),g.uniform(.22,.34,n),
                 np.uint32(e.seed*100)+np.arange(n,dtype='u4'),np.full(n,.12),np.zeros(n))


def _crossette(parent,g):
    """The comet breaks into four arms at right angles."""
    when = float(parent.life[0])*.97
    p = _position(parent.p[:1],parent.v[:1],np.array([when]),parent.drag[:1])
    v = _speed(parent.v[:1],np.array([when]),parent.drag[:1])[0]
    front = v/np.linalg.norm(v)
    right = np.cross(front,(0.,0.,1.))
    right /= np.linalg.norm(right)
    up = np.cross(right,front)
    q = g.uniform(0.,pi/2)+np.arange(4)*pi/2
    arms = np.outer(np.cos(q),right)+np.outer(np.sin(q),up)
    n = 4
    return Stars(np.repeat(p,n,0),v*.42+arms*g.uniform(21.,27.,(n,1)),np.full(n,parent.age[0]-when),
                 g.uniform(.74,1.02,n),np.full(n,.9),parent.color[0]*g.uniform(.92,1.06,(n,1)),
                 1.15*BAR_ENERGY/3.4*np.ones(n),g.uniform(.75,1.05,n),
                 np.uint32(2_100_000_000)+np.uint32(parent.key[0])*np.uint32(8)+np.arange(n,dtype='u4'),
                 g.uniform(.10,.35,n),np.zeros(n))


def _points(e,g):
    """Stars without tails: coloured field, crackle, blossoms and strobes."""
    v = np.asarray(e.velocity)
    speed = np.linalg.norm(v)
    if e.style == 'field':
        n, spread, life, drag, flux = 9, .24*speed, (1.15,1.85), (.75,1.05), .120
    elif e.style == 'crackle':
        n, spread, life, drag, flux = 46, .30*speed, (.30,.95), (1.7,2.9), .034
    elif e.style == 'flower':
        n, spread, life, drag, flux = 56, 21.*e.power**.4, (.45,1.45), (1.5,2.5), .040
    else:
        n, spread, life, drag, flux = 6, .17*speed, (1.5,2.35), (1.05,1.4), .170
    d = g.normal(0.,1.,(n,3))
    if e.style == 'flower':
        d /= np.linalg.norm(d,axis=1)[:,None]
        d *= g.uniform(.12,1.1,(n,1))
    else:
        v = v*g.uniform(.45,1.08,(n,1))
    vel = v+d*spread
    # Nothing flies back into the facade.
    out = np.array([e.origin[0],e.origin[1],0.])
    out /= np.linalg.norm(out)
    back = np.minimum(0.,vel@out-3.)
    vel = vel-back[:,None]*out
    color = np.asarray(e.tint)*g.uniform(.85,1.12,(n,1))
    if e.style in ('crackle','flower'):
        pale = g.random(n) < .22
        color[pale] = np.asarray(e.tint)*.4+np.asarray(WHITE)*.6
    delay = g.uniform(0.,.22,n) if e.style=='crackle' else g.uniform(0.,.05,n)
    return Stars(np.asarray(e.origin)+g.normal(0.,.2,(n,3)),vel,e.age-delay,g.uniform(*life,n),
                 g.uniform(*drag,n),color,flux*e.power**.5*g.lognormal(-.12,.5,n),g.uniform(.015,.04,n),
                 np.uint32(STROBE_KEY)+np.uint32(e.seed-500000)*np.uint32(64)+np.arange(n,dtype='u4'),
                 np.ones(n),np.zeros(n))


def _tips(parent,g):
    """A small sparkle as some of the comets burn out."""
    n = int(g.integers(7,15))
    when = parent.life[0]*.93
    p = _position(parent.p[:1],parent.v[:1],np.array([when]),parent.drag[:1])
    v = _speed(parent.v[:1],np.array([when]),parent.drag[:1])*.5
    v = v+g.normal(0.,7.5,(n,3))
    return Stars(np.repeat(p,n,0),v,np.full(n,parent.age[0]-when)-g.uniform(0.,.10,n),
                 g.uniform(.28,.72,n),g.uniform(1.1,1.8,n),np.tile(np.asarray(PEARL),(n,1)),
                 g.uniform(.10,.42,n),g.uniform(.05,.13,n),
                 np.uint32(2_000_000_000)+np.uint32(parent.key[0])*np.uint32(16)+np.arange(n,dtype='u4'),
                 g.uniform(.2,.6,n),np.zeros(n))


BAR_ENERGY = 3.4


def _cluster(e):
    """Several skewed lobes of free grains, with a dark gap before ignition.

    Once separated, each point is a 3-D trajectory in its own right. Warm
    clusters include a smaller number of white glints and fading ruby flecks.
    """
    rng = np.random.default_rng(e.seed)
    serial = e.seed-410000
    n, extent = OPENINGS[serial][-2:]
    lobes = int(rng.integers(4,9))
    axis = rng.normal(0.,1.,(lobes,3))
    axis /= np.linalg.norm(axis,axis=1)[:,None]
    order = rng.integers(0,lobes,n)
    directions = axis[order] + rng.normal(0.,rng.uniform(.38,.96),(n,3))
    directions /= np.linalg.norm(directions,axis=1)[:,None]
    spread = rng.uniform(.86,1.32,lobes)[order]
    vel = directions * (extent*spread*rng.uniform(.97,2.17,n))[:,None]
    vel[:,2] *= rng.uniform(.67,.92)
    vel += np.asarray(e.velocity)
    vel[:,2] += rng.uniform(.3,6.1)
    p = np.asarray(e.origin)+rng.normal(0.,.25,(n,3))
    # Grouped delays briefly leave holes in the spray. Advance each point
    # along its trajectory while dark so it appears clear of the centre.
    delay = rng.uniform(.05,.37,lobes)[order] + rng.uniform(.03,.30,n)
    drag = rng.uniform(.63,1.24,n)
    position = _position(p,vel,delay,drag)
    speed = _speed(vel,delay,drag)
    age = e.age-delay
    life = rng.uniform(.66,2.19,n)
    # In plan view the drag solution is a straight ray with a nonlinear
    # parameter. Retire inward-going debris at the tower envelope so it
    # cannot reappear on a different facade. Use the inverse drag curve to
    # turn the first hit back into a show time, including the dark interval.
    a, b = (-26.9-p[:,:2])/vel[:,:2], (26.9-p[:,:2])/vel[:,:2]
    enter = np.maximum(0.,np.minimum(a,b).max(axis=1))
    leave = np.maximum(a,b).min(axis=1)
    travel = -np.expm1(-drag*(life+delay))/drag
    hit = (enter<leave)&(enter<travel)
    elapsed = -np.log1p(-drag[hit]*enter[hit])/drag[hit]
    life[hit] = np.maximum(0.,elapsed-delay[hit])
    tints = np.asarray([e.tint,PEARL,HONEY,SCARLET])
    colors = (.59,.21,.1,.1) if e.tint==JADE else (.72,.09,.11,.08)
    color = tints[rng.choice(4,n,p=colors)]
    color *= rng.uniform(.83,1.14,(n,3))
    # These short-lived lights carry much less hot smoke than long
    # streamers. Their display intensity is handled by the tip pass.
    energy = rng.uniform(.11,1.,n)**1.68 * min(.19,.115*e.power**.61)
    decay = rng.uniform(.011,.037,n)
    key = STROBE_KEY + serial*1000 + np.arange(n,dtype='u4')
    # The colour follows the individual glint. More orange surrounds some
    # scarlet sparks, while a few burn pale at their hottest point.
    red = color[:,1] < .02
    color[red,1] += .005+.061*_hash(key[red]+13)**2.7
    color[red,2] += .002+.027*_hash(key[red]+31)**2.1
    return Stars(position,speed,age,life,drag,color,energy,decay,key,
                 np.ones(n),np.zeros(n))


@lru_cache(maxsize=2)
def _stars(time):
    """Each star has a persistent key. The visible set changes continuously."""
    groups = []
    for e in events(time):
        if e.age > 7.5:
            continue
        if e.style == 'scatter':
            groups.append(_cluster(e))
            continue
        if e.style == 'comet':
            groups.append(_comet(e))
            continue
        if e.style in MODERN:
            if e.age < 3.4:
                groups.extend(_modern(e))
            continue
        corner = e.power > 1.
        if e.style == 'willow':
            n, life, drag, decay, flux, spread = 14, 3., .61, .48, .58, .47
        elif e.style == 'cascade':
            n, life, drag, decay, flux, spread = 4, 1.05, .59, .48, 2.1, .46
        elif e.style == 'ember':
            n, life, drag, decay, flux, spread = 12, 2.14, .49, .223, 2.48, .56
        elif e.style == 'cross':
            n, life, drag, decay, flux, spread = 18, 1.13, .67, .444, .61, .166
        elif e.style == 'final':
            n, life, drag, decay, flux, spread = 8, 1.68, .49, .78, 2.04, .29
        else:
            n, life, drag, decay, flux, spread = 6, 1.75, .58, .4, 3.1, .27
        if corner and e.style != 'cascade':
            n += 5
            spread *= 1.26
            flux *= 1.27
        g = np.random.default_rng(e.seed)
        n = max(2, n + int(g.integers(-2, 3)))
        spread *= g.uniform(.8, 1.15)
        # A pair of local axes in the tangent plane of the central ray.
        vel = np.asarray(e.velocity)
        front = vel / np.linalg.norm(vel)
        right = np.cross((0, 0, 1), front)
        right /= np.linalg.norm(right)
        up = np.cross(front, right)
        roll = g.uniform(-.58, .58)
        p = np.asarray(e.origin) + g.normal(0., .046, (n, 3))
        phase = np.linspace(-1, 1, n) + g.normal(0, .052, n)
        side = phase * spread
        tip = g.normal(0., .42 * spread, n)
        dirs = front + np.outer(side, right*cos(roll) + up*sin(roll))
        dirs += np.outer(tip, up*cos(roll) - right*sin(roll))
        vel = dirs * (np.linalg.norm(vel) / np.linalg.norm(dirs, axis=1))[:, None]
        vel *= g.normal(.97, .08, (n, 1))
        age = e.age - g.uniform(0., .048, n)
        life = life * np.clip(g.normal(1., .22, n), .45, 1.25)
        drag = drag * g.uniform(.80, 1.25, n)
        color = np.asarray(e.tint) * g.uniform(.87, 1.14, (n, 3))
        if e.style == 'cross':
            # The flame itself has a richer amber spectrum than the light
            # scattered through smoke. Keep the pale outer bouquets.
            color *= (1., .69, .326) if corner else (1., .44, .15)
        energy = flux * np.clip(g.lognormal(-.38, .88, n), .07, 3.1)
        decay = decay * g.uniform(.48, 1.31, n)
        if e.style == 'final':
            # The finale includes longer burning gold and red tracers.
            # Their continuous cores trail behind faster pale stars.
            if e.level == 9:
                vel *= g.uniform(.81,1.26,(n,1))
                vel[:,0] += g.normal(0,5.2,n)
                energy *= g.uniform(.33,.86,n)
            if e.tint in (RUBY,FIRE):
                decay *= 1.26
                energy *= 1.23
        energy *= np.clip((e.power / (1.9 if corner else .56))**.72,.31,2.35)
        if e.seed == HERO_EVENT:
            p[0], vel[0], age[0], drag[0] = HERO_P,HERO_V,e.age,HERO_DRAG
            color[0], life[0], energy[0], decay[0] = HERO_COLOR,1.84,5.1,.35
        key = 100 * e.seed + np.arange(n, dtype=np.uint32)
        # Sparse outriders from the older golden rain travel across the
        # adjacent face, leaving smaller, cooler flecks near the flight path.
        if e.style == 'willow':
            angle = np.arctan2(front[0], -front[1]) + g.choice([-.99, 1.01])
            vel[:3, :2] = g.normal(37., 3., (3, 1)) * [sin(angle), -cos(angle)]
            vel[:3, 2] = g.normal(25., 5., 3)
            energy[:3] *= .31
        fray = g.uniform(.63, 1., n) if e.style == 'willow' else .28 * g.random(n) ** 2
        if e.style == 'ember':
            fray = g.uniform(.46, .93, n)
        if e.style == 'rise' and e.seed < 300000:
            # The opening overlaps a fading layer of amber light. Leave
            # some long streaks against the smaller coloured showers.
            energy *= .51
            decay *= .75
            fray += .19
            if e.level > 3 and e.seed%5 < 2:
                color *= (1.,.51,.26)
        if e.style == 'final':
            # Vary the fragmentation up whole rows. The brightest thin
            # wires break into pearls while a few pale tails stay legible.
            fray += .11 + .32*g.uniform(.0,1.,n)**1.6
            decay *= .86
        if e.seed in (173637,173644,173645):
            # Peripheral comets adjacent to the chosen cluster are smaller
            # and cool faster. This is a property of these stars from birth.
            fray = g.uniform(.37,.77,n)
            decay *= .72
            energy *= .255
        if e.seed == HERO_EVENT:
            # The larger central gold star hangs in a paler, sparse fan.
            # Do not recolour or move the hero as the lens approaches.
            fray[1:] = g.uniform(.47,.79,n-1)
            color[1:] = np.asarray(STRAW)*g.uniform(.67,1.09,(n-1,3))
            decay[1:] *= .56
            energy[1:] *= .105
            energy[8:9] *= .49
            fray[0] = .49
        if e.seed in (183637,183639,183644):
            # The last crossfire sheds a thicker layer of grains as it
            # breaks free. These cues all begin after the held instant.
            fray = g.uniform(.28,.76,n)
            decay *= g.uniform(.37,.79,n)
            energy *= g.uniform(.58,.91,n)
            color[:,1:] *= g.uniform(.67,1.14,(n,1))
        if e.seed in (301000,301001):
            # Fine broken comets across the two intermediate decks.
            fray[:] = g.uniform(.48,.93,n)
            decay *= .78
            energy *= .48
        group = Stars(p, vel, age, life, drag, color, energy, decay, key, fray, np.zeros(n))
        groups.append(group)
        if e.style == 'cascade':
            groups.append(_cascade(group, g))
        if e.style == 'final' and (corner or e.seed%3 == 0):
            groups.append(_frost(group, g))
    if not groups:
        return None
    stars = Stars(*(np.concatenate(attr, axis=0).astype(
        np.uint32 if name == 'key' else np.float32) for name, attr in zip(Stars._fields, zip(*groups))))
    keep = np.where(stars.key >= STROBE_KEY, 0., 3.45)
    return stars.select((stars.age > 0.) & (stars.age < stars.life + keep))


def _position(p, v, t, k):
    """Exact solution for linear drag and gravity, broadcast over samples."""
    distance = -np.expm1(-k*t) / k
    pt = p + distance[..., None] * v
    pt[..., 2] -= (9.81/k) * (t - distance)
    return pt


def _speed(v, t, k):
    vel = np.exp(-k*t)[..., None] * v
    vel[..., 2] += (9.81/k)*np.expm1(-k*t)
    return vel


def _frost(parent, rng):
    """A short spray at the outside of each fan.

    Uneven groups shed hot grains as they reach the top of their arc. The
    daughter motion is continuous at the split, with added transverse spread.
    """
    n = len(parent.p)
    count = rng.integers(4, 17, n) * (rng.random(n)<.58)
    idx = np.repeat(np.arange(n),count)
    m = len(idx)
    when = np.minimum(parent.life*.71,rng.uniform(.34,.84,n))[idx]
    p = _position(parent.p[idx],parent.v[idx],when,parent.drag[idx])
    v = _speed(parent.v[idx],when,parent.drag[idx])
    v *= rng.uniform(.38,.92,(m,1))
    v += rng.normal(0.,1.,(m,3))*rng.uniform(2.3,7.7,(n,1))[idx]
    v[:,0] += rng.uniform(.1,4.1,m)
    v[:,2] -= rng.uniform(.5,8.1,m)
    age = parent.age[idx]-when
    life = rng.uniform(.52,1.53,m)
    drag = rng.uniform(.96,1.74,m)
    color = parent.color[idx]*.55 + np.array(PEARL)*.45
    energy = rng.uniform(.038,.33,m)**1.4 * np.sqrt(parent.energy[idx])
    decay = rng.uniform(.27,.71,m)
    serial = np.arange(m)-(np.cumsum(count)-count)[idx]
    key = 2_000_000_000 + parent.key[idx]*16 + serial
    return Stars(p,v,age,life,drag,color,energy,decay,key,rng.uniform(.26,.89,m),np.zeros(m))


def _cascade(parent, g):
    """A few wide final trails split into streamers which rain down.

    The new stars inherit part of their parent's momentum at the breakup.
    Their low vertical impulse allows a hanging veil to form below the
    younger red and white fans during the finale.
    """
    count = int(g.integers(12, 37))
    idx = np.repeat(np.arange(len(parent.p)), count)
    n = len(idx)
    p = _position(parent.p, parent.v, parent.life, parent.drag)[idx]
    v = _speed(parent.v, parent.life, parent.drag)[idx]
    right = np.stack([-v[:, 1], v[:, 0]], axis=1)
    right /= np.linalg.norm(right, axis=1)[:, None]
    spread = g.uniform(5., 25., (len(parent.p), 1))[idx]
    skew = g.uniform(-.86, .68, (len(parent.p), 1))[idx]
    v *= g.uniform(.22, .76, (n, 1))
    v[:, :2] += right * spread * (skew + g.uniform(-1., 1., (n, 1)))
    v[:, 2] = g.uniform(-10., 12., len(parent.p))[idx] + g.normal(0., 6.8, n)
    # A lighter falling filament takes up part of the downwind velocity.
    v[:, 0] += g.uniform(2.,8.,(len(parent.p),))[idx]
    age = parent.age[idx] - parent.life[idx] - g.uniform(0., .052, n)
    life = g.uniform(1.87, 4.83, n)
    drag = g.uniform(.12, .49, n)
    color = np.asarray(PEARL) * .69 + parent.color[idx] * .31
    energy = g.uniform(.09, 1.0, n)**2 * g.uniform(.12, .64, len(parent.p))[idx]
    decay = g.uniform(1.44, 4.73, n)
    key = 300_000_000 + parent.key[idx] * 64 + (np.arange(n) % count)
    fray = g.uniform(.105, .43, n)
    return Stars(p, v, age, life, drag, color, energy, decay, key, fray, np.ones(n))


def _smooth(x):
    a = np.clip(x, 0., 1.)
    return a*a*(3. - 2.*a)


def proxy(time, detailed=False, preview=False):
    """World-space polylines for a lightweight guide inside Blender."""
    stars = _stars(time)
    if stars is None:
        return []
    reflective = (stars.energy > (.038 if detailed else .95)) | (
        (stars.key>=STROBE_KEY) & (stars.energy > .054))
    s = stars.select((stars.age <= stars.life + .04) & reflective)
    span = np.minimum(s.age, s.decay * (1.86 if detailed else 1.5))
    if preview:
        # Dispersed stars are mostly an incandescent mist. Draw their heads
        # and let the separate 3-D dust mesh supply the disconnected tails.
        broken = _smooth((s.fray-.36)/.53) * (1.-s.rain)
        span *= 1.-.78*broken
    t = s.age[:, None] - span[:, None] * np.linspace(1., 0., 12)
    p = _position(s.p[:, None], s.v[:, None], t, s.drag[:, None])
    color = s.color
    if detailed:
        flux = (.45 + s.energy**.75) * _smooth((s.life+.04-s.age)/.22)
        flux *= 1. - .7*s.rain
        if preview:
            flux *= 1.-.61*broken
        color = color * flux[:, None]
    return list(zip(p, color))


class _View:
    """Projection onto the sensor at one instant within the shutter."""
    def __init__(self, cam):
        self.w, self.h = cam['width'], cam['height']
        self.f = cam['focal']
        self.eye = np.asarray(cam['eye'], dtype=np.float32)
        self.matrix = np.array([cam[k] for k in ('right', 'up', 'forward')],
                               dtype=np.float32)
        self.matrix[1] *= -1.

    def project(self, p):
        q = (p - self.eye) @ self.matrix.T
        scale = self.f / np.maximum(q[..., 2], .025)
        return (self.w*.5 + q[..., 0]*scale, self.h*.5 + q[..., 1]*scale, q[..., 2])


class _Film(_View):
    """Bilinear additive splats with distance and smoke transmittance."""
    def __init__(self, cam, visibility, shot, time):
        # Integrate a fixed overscan before cropping the sensor. In the
        # macro shot, disks have to cross the border continuously even
        # while their centres are outside the frame.
        self.sensor_width = cam['width']
        self.sensor_height = cam['height']
        self.pad = max(8, int(np.ceil(.05*self.sensor_width/8.))*8)
        def overscan(pose):
            return dict(pose,width=self.sensor_width+2*self.pad,
                        height=self.sensor_height+2*self.pad)
        super().__init__(overscan(cam))
        self.visibility = visibility
        self.fine = np.zeros((self.h, self.w, 3), dtype=np.float32)
        self.broad = np.zeros_like(self.fine)
        self.tips = np.zeros_like(self.fine)
        self.near = None
        self.focus = float(cam.get('focus',50.))
        self.coc = float(cam.get('coc',0.))
        self.shutter = float(cam.get('exposure_duration', 0.))
        self.open = _View(overscan(cam.get('open',cam)))
        self.close = _View(overscan(cam.get('close',cam)))
        travel = np.linalg.norm(self.open.eye-self.close.eye)
        parallax = np.linalg.norm(self.open.matrix-self.close.matrix)
        self.moving = travel + parallax + abs(self.open.f-self.close.f) > 1.e-6

    def stream(self, xyz, strip):
        """Integrate each moving strip at subpixel shutter spacing.

        With uniform time samples a close fly-by produces a comb of parallel
        lines. Sample each short segment according to its actual sensor
        travel instead, keeping the frame-independent world curve intact.
        """
        if not self.moving:
            x,y,z = self.project(xyz)
            self.lines((x[:,:-1],y[:,:-1],z[:,:-1]),
                       (x[:,1:],y[:,1:],z[:,1:]), strip)
            return
        a, b = self.open.project(xyz), self.close.project(xyz)
        keep = strip[...,0] > 1.e-9
        for u,v,lim in zip(a[:2],b[:2],(self.w,self.h)):
            lo,hi = np.minimum(u,v), np.maximum(u,v)
            keep &= (np.minimum(lo[:,:-1],lo[:,1:])<lim)
            keep &= (np.maximum(hi[:,:-1],hi[:,1:])>0.)
        z = np.minimum(a[2],b[2])
        keep &= (np.minimum(z[:,:-1],z[:,1:])>.05)
        if not keep.any():
            return
        travel = np.hypot(a[0]-b[0],a[1]-b[1])
        delta = np.maximum(travel[:,:-1],travel[:,1:])[keep]
        counts = np.clip(np.ceil(delta*1.12),1,80).astype('i')
        color = strip[keep]
        endpoints = [tuple(axis[:,side][keep] for axis in pos)
                     for pos in (a,b) for side in (slice(None,-1),slice(1,None))]
        start,end,shifted_start,shifted_end = endpoints
        for first in range(0,len(counts),8192):
            take = counts[first:first+8192]
            ids = np.repeat(np.arange(len(take),dtype='i'),take)
            sample = np.arange(len(ids),dtype='i')-(np.cumsum(take)-take)[ids]
            q = ((sample+.5)/take[ids]).astype('f')
            weight = np.exp(-15.*(q-.5)**2)
            weight /= np.bincount(ids,weights=weight)[ids]
            ids += first
            def at(u,v):
                return tuple(x[ids]+(y[ids]-x[ids])*q for x,y in zip(u,v))
            self.lines(at(start,shifted_start),at(end,shifted_end),color[ids]*weight[:,None])

    def lines(self, a, b, rgb, broad=False, radius=.00088):
        """Integrate shutter energy along clipped, short projected segments.

        Input energy per segment is measured at unit magnification. Splitting
        by screen length preserves a hairline even on a close fly-through.
        """
        x0, y0, z0 = (r.ravel() for r in a)
        x1, y1, z1 = (r.ravel() for r in b)
        good = ((z1 > .05) & (z0 > .05) &
                (np.minimum(x0, x1) < self.w) & (np.maximum(x0, x1) > 0.) &
                (np.minimum(y0, y1) < self.h) & (np.maximum(y0, y1) > 0.))
        if not good.any():
            return
        x, y, z = x0[good], y0[good], z0[good]
        dx, dy, dz = x1[good]-x, y1[good]-y, z1[good]-z
        steps = np.clip(np.ceil(np.hypot(dx, dy) * 1.3), 1., 2048.).astype(np.int32)
        ids = np.repeat(np.arange(len(steps)), steps)
        offsets = np.cumsum(steps) - steps
        f = (np.arange(len(ids)) - offsets[ids] + .5).astype(np.float32) / steps[ids]
        f = f.astype(np.float32)
        xx, yy, zz = x[ids]+dx[ids]*f, y[ids]+dy[ids]*f, z[ids]+dz[ids]*f
        weights = rgb.reshape(-1, 3)[good] / steps.astype(np.float32)[:, None]
        self.splat(xx, yy, zz, weights[ids], broad, radius)

    def splat(self, x, y, z, rgb, broad, radius):
        good = ((x > .5) & (x < self.w-.5) & (y > .5) & (y < self.h-.5) & (z > .05))
        if not good.any():
            return
        x, y, z = x[good], y[good], z[good]
        # Depth and the accumulated volume are stored only on the sensor.
        # Continue their border samples over the out-of-frame PSF support.
        u = np.clip(x-self.pad,0.,self.sensor_width-.01)
        v = np.clip(y-self.pad,0.,self.sensor_height-.01)
        trans = self.visibility(u, v, z)
        # A point emitter subtends a solid angle inversely proportional to
        # squared distance. The minimum denominator simulates a finite core.
        # Within a few metres the cooling stream resolves into separate
        # embers. The concentrated light falls off faster than their width.
        factor = self.f**2 * trans / (z*z + 6.5**2)
        factor *= .028 + .972*_smooth(z/5.7)
        color = (rgb[good] * factor[:, None]).astype(np.float32)
        x = x - .5
        y = y - .5
        ix, iy = x.astype(np.int32), y.astype(np.int32)
        fx, fy = (x - ix).astype(np.float32), (y - iy).astype(np.float32)
        idx = iy*self.w + ix
        target = self.broad if broad else self.fine
        # A millimetric emitter eventually spans many sensor sites. Split
        # energy smoothly between the point and finite-width kernels. The
        # hero has its own explicitly ray-traced surface at this scale.
        sigma = radius*self.f/z
        spread = max(.42,.53*self.sensor_width/1920.)
        blend = _smooth((sigma-spread*.61)/(spread*3.8))
        wide = blend > 0.
        if wide.any():
            if self.near is None:
                self.near = np.zeros_like(self.fine)
            self.deposit(self.near,idx[wide],fx[wide],fy[wide],color[wide]*blend[wide,None])
            color[wide] *= 1.-blend[wide,None]
        if radius >= .004 and not broad:
            self.deposit_tips(ix,iy,fx,fy,color)
        else:
            self.deposit(target,idx,fx,fy,color)

    def deposit_tips(self,ix,iy,fx,fy,color):
        """Cubic sensor footprints keep glints from pulsing as they cross
        pixel centres. The sum and second moment are phase-independent."""
        def spline(t):
            return ((1.-t)**3/6., (4.-6.*t*t+3.*t**3)/6.,
                    (1.+3.*t+3.*t*t-3.*t**3)/6., t**3/6.)
        # At the outer overscan boundary one texel of safety suffices.
        ix = np.clip(ix,1,self.w-3)
        iy = np.clip(iy,1,self.h-3)
        start = (iy-1)*self.w + (ix-1)
        wx, wy = spline(fx), spline(fy)
        dest = self.tips.reshape(-1,3)
        for j,y in enumerate(wy):
            for i,x in enumerate(wx):
                index, alpha = start+j*self.w+i, x*y
                for ch in range(3):
                    np.add.at(dest[:,ch],index,color[:,ch]*alpha)

    def deposit(self,target,idx,fx,fy,color):
        dest = target.reshape(-1, 3)
        for offset, alpha in ((0, (1-fx)*(1-fy)), (1, fx*(1-fy)),
                              (self.w, (1-fx)*fy), (self.w+1, fx*fy)):
            index = idx+offset
            # Independent channels allow NumPy's one-dimensional fast path
            # without changing the order of additions at any pixel.
            for ch in range(3):
                np.add.at(dest[:,ch],index,color[:,ch]*alpha)

    def finish(self):
        import cv2
        # These two filters model finite emitter width. Lens bloom comes later.
        soft = cv2.GaussianBlur(self.broad, (0, 0), max(.43, 1.32 * self.sensor_width / 1920))
        core = cv2.GaussianBlur(self.fine, (0, 0), max(.39, .5 * self.sensor_width / 1920))
        image = core + soft
        image += cv2.GaussianBlur(self.tips,(3,3),.37)
        if self.near is not None:
            image += cv2.GaussianBlur(self.near,(0,0),max(1.38,2.3*self.sensor_width/1920))
        # The hero pellet has its own optical integrator. Other stars lie
        # many focal distances away throughout the macro passage.
        image = bokeh(image,self.coc)
        return image[self.pad:-self.pad,self.pad:-self.pad].copy()


def bokeh(image, diameter):
    """Circular stop with smooth interpolation across filter footprints."""
    if diameter <= .03:
        return image
    # Blend adjacent filter scales to retain stable disk edges throughout
    # a rack focus. Two powers of two overlap in a narrow transition band.
    q = max(0., np.log2(diameter/18.))
    level = int(q)
    step = 2 ** level
    weight = _smooth((q-level-.56)/.44)
    a = _disk(image,diameter,step)
    if weight <= 0.:
        return a
    b = _disk(image,diameter,2*step)
    return a + (b-a)*np.float32(weight)


def _disk(image, diameter, step):
    import cv2
    h,w = image.shape[:2]
    if step>1:
        # Together with area decimation this half-box makes a tent
        # footprint. Small emitters can now travel continuously across
        # the reduced sensor instead of jumping by a full bin at a time.
        tap = np.ones(step+1,dtype='f')/step
        tap[0] = tap[-1] = .5/step
        image = cv2.sepFilter2D(image,-1,tap,tap)
        small = cv2.resize(image,(w//step,h//step),interpolation=cv2.INTER_AREA)
    else:
        small = image
    r = diameter*.5/step
    m = int(np.ceil(r+.5))
    x = np.arange(-m,m+1,dtype='f')
    d = np.hypot(x[:,None],x)
    disk = np.clip(.5+r-d,0,1)
    disk *= 1. + .19*(d/max(.5,r))**3
    disk /= np.sum(disk)
    # Below one pixel a sampled circular aperture collapses to a single
    # pixel, then abruptly excites four neighbours. Match the per-axis
    # variance d^2/16 of a uniform aperture at small scales.
    if diameter < 4.:
        fade = _smooth((diameter-1.6)/2.4)
        v = diameter**2/16.
        tap = np.array([.5*v, 1.-v, .5*v], dtype='f')
        disk *= fade
        disk[m-1:m+2, m-1:m+2] += (1.-fade)*np.outer(tap,tap)
    blurred = cv2.filter2D(small,-1,disk)
    if step>1:
        blurred = cv2.resize(blurred,(w,h),interpolation=cv2.INTER_LINEAR)
    return np.maximum(blurred,0.)


def _strips(film, stars):
    """The smooth core fades quickly. Its disconnected dust survives longer."""
    s = stars.select(stars.age < stars.life + .96)
    # The sampling density is attached to a star's initial energy and
    # remains identical for every view. Reflection proxies share the paths.
    full = (s.energy > .35) & (s.rain < .5)
    hero = s.key == HERO_STAR
    _ribbon(film,s.select(hero),229)
    _ribbon(film,s.select(full & ~hero),59)
    _ribbon(film,s.select(~full & (s.key<STROBE_KEY)),19)
    _heads(film,s)


def _ribbon(film,s,steps):
    if not len(s.key):
        return
    dt = np.minimum(s.age, s.decay * 2.35)
    end = np.minimum(s.age, s.life)
    dt = np.minimum(dt, end)
    times = end[:, None] - dt[:, None] * np.linspace(1., 0., steps+1, dtype=np.float32)
    xyz = _position(s.p[:, None], s.v[:, None], times, s.drag[:, None])
    # Small streaks of spent material drift off the exact path. Disturbance
    # tends to zero at the head and stays attached to a point on the arc.
    delay = s.age[:,None]-times
    arc = times*(59.+125.*_hash(s.key+3)[:,None])
    for i,k in enumerate((.71,1.34,.84)):
        phase = 6.283*_hash(s.key+711+i)[:,None]
        xyz[...,i] += (.079*delay)*(np.sin(arc*k*.22+phase)+.34*np.cos(arc*k+phase))
    t = .5 * (times[:, :-1] + times[:, 1:])
    cool = (s.age[:, None] - t) / s.decay[:, None]
    age = t/s.life[:, None]
    strength = _smooth((1.-age)/.22) * np.exp(-2.9*cool) * np.exp(-.74*age)
    strength *= 1. - _smooth(s.fray[:, None] * 1.35) * _smooth(.16 + cool*2.8)
    strength *= _smooth((s.life[:, None]+.96-s.age[:, None])/.62)
    strength *= 1. - .19*s.rain[:, None]
    phase = t * (58.+114.*_hash(s.key+807)[:,None]) + (s.key%113)[:,None]
    pulse = .53+.47*np.sin(phase)**2
    # Coarse pulsation along the tracer. Detached droplets carry the
    # higher frequencies, avoiding luminous segmented tube silhouettes.
    strength *= pulse * (1. - .26*_smooth(cool*.92))
    strength *= 1. - .42*_smooth(.52+np.sin(phase*.19)*.86)
    flecked = _smooth(.12 + 1.54*s.fray[:,None] + _hash(s.key+3079)[:,None]*.48)
    strength *= 1.-flecked*_smooth(cool*4.)*_smooth((np.sin(phase*.59)-.11)*2.)
    special = s.key == HERO_STAR
    strength[~special] *= .65
    if np.any(special):
        # The immediate tail becomes a volumetric wake, shared with the
        # macro model. Keep only older streamers as the lens arrives.
        distance = np.linalg.norm(target(HERO_LAUNCH+float(s.age[special][0]))[0]-film.eye)
        strength[special] *= _smooth((distance-1.)/5.5)
        # Break the older thread into knots. The leading few centimetres
        # remain continuous with the macro star's luminous exhaust.
        q = t[special]
        knots = .5+.27*np.sin(q*201.)+.38*np.cos(q*619.)+.18*np.sin(q*977.)
        strength[special] *= 1.-_smooth(cool[special]*12.)*_smooth((.64-knots)*2.8)
    # The hot straw shifts towards orange and then a deep ember.
    temp = np.exp(-1.45*cool)
    rgb = s.color[:, None, :] * temp[..., None]
    rgb += np.array([.84, .088, .006], dtype=np.float32) * (1.-temp[..., None])
    energy = strength * (dt[:, None] / steps) * s.energy[:, None] * 48.
    strip = rgb * energy[..., None]
    film.stream(xyz,strip)


def _heads(film,s):
    # Integrate the shutter separately for the very bright burning tip.
    s = s.select(s.age < s.life)
    t0 = np.maximum(s.age - .5*film.shutter, 0.)
    t1 = np.minimum(s.age + .5*film.shutter, s.life)
    p0 = _position(s.p, s.v, t0, s.drag)
    p1 = _position(s.p, s.v, t1, s.drag)
    age = s.age/s.life
    pulse = _smooth((1.-age)/.2) * np.exp(-.9*age) * _smooth(s.age/.023)
    pulse *= (.85 + .15*np.cos(s.age*64.8 + (s.key % 101)*3.)) * (1.-.96*s.rain)
    hot = s.color * .79 + .21
    pulse *= .166 + .75*_hash(s.key+7179)**2.
    special = s.key == HERO_STAR
    if np.any(special):
        distance = np.linalg.norm(target(HERO_LAUNCH+float(s.age[special][0]))[0]-film.eye)
        pulse[special] *= _smooth((distance-2.2)/4.8)
    light = hot * (s.energy * pulse * 2.05 * (1.-.48*_smooth((s.fray-.49)/.48)))[:, None]
    glints = s.key >= STROBE_KEY
    if glints.any():
        g = s.select(glints)
        # Point showers have a bright colour-selective core. Stagger their
        # pulses but keep the temporal frequencies below the 24fps Nyquist.
        u = g.age/g.life
        wave = (9.+23.*_hash(g.key+8))*g.age + 6.283*_hash(g.key+1)
        glow = (.39+.61*(.5+.5*np.cos(wave))**2)
        glow *= _smooth(g.age/.105)*_smooth((1.-u)/.34)*np.exp(-.42*u)
        # The pinprick is small next to the luminous gas around the split.
        power = glow*g.energy*(58.+140.*_hash(g.key+16)**2)
        light[glints] = (g.color*.992+.008) * power[:,None]
        _glint_tails(film,g,light[glints])
    halo = light*.205
    if glints.any():
        # Hot white pinpricks stay inside their coloured halation.
        white = _smooth((_hash(g.key+404)-.48)/.52)**1.72
        white *= .23+.36*_hash(g.key+76)
        light[glints] += (power*white)[:,None]
    a, b = film.open.project(p0), film.close.project(p1)
    film.lines(a, b, light, radius=.0045)
    film.lines(a, b, halo, broad=True, radius=.0065)


def _glint_tails(film,g,light):
    """A fraction of the detached points retain a fine broken wisp."""
    keep = _hash(g.key+617) > .59
    if not keep.any():
        return
    s = g.select(keep)
    span = np.minimum(s.age,.044+.103*_hash(s.key+878)**1.5)
    ages = s.age[:,None]-span[:,None]*np.linspace(1.,0.,11,dtype='f')
    xyz = _position(s.p[:,None],s.v[:,None],ages,s.drag[:,None])
    wobble = (.21+.79*np.sin(ages[:,1:]*137.+_hash(s.key+729)[:,None]*9.)**2)
    weight = np.linspace(.09,1.,10,dtype='f')[None,:]**1.7*wobble
    weight *= (.045+.095*_hash(s.key+644))[:,None]
    film.stream(xyz,light[keep,None,:]*weight[...,None])


def _hash(keys):
    """Reproducible random values attached to droplet IDs, not draw order."""
    a = keys.astype(np.uint32)
    a ^= a >> 16
    a *= np.uint32(0x7FEB352D)
    a ^= a >> 15
    a *= np.uint32(0x846CA68B)
    a ^= a >> 16
    return (a >> 8).astype(np.float32) * (1. / 16777216.)


def droplets(s, shutter):
    """Glitter peeled from the main curves, losing speed much faster.

    Emission instants and velocities are attached to a particular parent, so
    the same specks survive between frames even when that parent burns out.
    """
    s = s.select(s.key < STROBE_KEY)
    count = np.ceil((172. + 534.*s.fray) * s.life).astype(np.int32)
    rate = count.astype(np.float32) / s.life
    # Generate only the interval where droplets might still be alive.
    first = np.maximum(0., np.floor((s.age-1.31) * rate)).astype(np.int32)
    last = np.minimum(count, np.ceil(s.age * rate).astype(np.int32))
    size = np.maximum(0, last - first)
    sid = np.repeat(np.arange(len(count)), size)
    serial = np.arange(len(sid)) - (np.cumsum(size) - size - first)[sid]
    key = np.uint32(4099) * s.key[sid] + serial.astype(np.uint32)
    t = (serial.astype(np.float32) + _hash(key)) / count[sid].astype(np.float32) * s.life[sid]
    age = s.age[sid] - t
    life = .16 + 1.15 * _hash(key + 711) ** 2
    mask = (age > 0.) & (age < life)
    if not mask.any():
        return
    t, age, life, key = t[mask], age[mask], life[mask], key[mask]
    sid = sid[mask]
    v = _speed(s.v[sid], t, s.drag[sid])
    p = _position(s.p[sid], s.v[sid], t, s.drag[sid])
    v *= (.045 + .36 * _hash(key+341))[:, None]
    scatter = np.column_stack([_hash(key+i) for i in (13, 1, 5)]) - .5
    v += scatter * (3. + 12.*_hash(key+789)**3)[:, None]
    drag = 2.2 + 4.2 * _hash(key + 915)
    p0 = _position(p, v, np.maximum(0., age - .5*shutter), drag)
    p1 = _position(p, v, age + .5*shutter, drag)
    cool = age / life
    strength = _smooth((1.-cool)/.35) * np.exp(-2.4*cool)
    strength *= .009 + .26 * _hash(key+412)**6
    strength *= .86 + 1.9 * s.fray[sid] + 4.1 * s.rain[sid]
    strength *= 1. - .15*_smooth((s.fray[sid]-.6)/.24)
    strength *= _smooth(age/.013)
    strength *= .67 + .33 * np.cos(age * 81. + _hash(key+43)*6.28)
    # A loose willow sheds many faint sparks. Its dust dies down faster
    # than the well-defined bands of the younger gold fans.
    strength *= 1. - .49*_smooth((s.fray[sid]-.4)/.46)*(1.-s.rain[sid])
    strength *= _smooth((1. - t/s.life[sid]) / .3)
    silver = _hash(key+1987) * s.fray[sid]
    c = s.color[sid] * (1.-silver[:, None]) + silver[:, None]
    temp = np.exp(-2.6*cool)
    color = c * temp[:, None] + np.array([.94, .115, .009], np.float32) * (1.-temp[:, None])
    energy = color * (strength * s.energy[sid])[:, None]
    return p0, p1, energy, key


def _gold_threads(film, time):
    """Persistent grains filling the gap between the pencil line and flame.

    Timestamps are fixed to the hero trajectory. A grain inherits the parent
    location exactly and decelerates independently after detachment. The very
    newest material, within 25 cm of the head, belongs to the volume pass.
    """
    age = time - HERO_LAUNCH
    if age < 0.:
        return
    eye_dist = np.linalg.norm(target(time)[0]-film.eye)
    rate = 1963.
    key = np.arange(int(np.ceil(age*rate)), dtype='u4') + np.uint32(750415)
    birth = ((key-750415).astype('f')+_hash(key+13))/rate
    elapsed = age-birth
    life = .17+.54*_hash(key+211)**1.17
    active = (elapsed>0.) & (elapsed<life)
    if not active.any():
        return
    key,birth,elapsed,life = (a[active] for a in (key,birth,elapsed,life))
    p = _position(np.asarray(HERO_P),np.asarray(HERO_V),birth,HERO_DRAG)
    v = _speed(np.asarray(HERO_V),birth,HERO_DRAG)
    v *= (.15+.47*_hash(key+27))[:,None]
    crooked = np.column_stack([_hash(key+j) for j in (398,547,73)])-.5
    v += crooked*(1.28+6.5*_hash(key+1)**4)[:,None]
    drag = 1.22+3.44*_hash(key+56)
    p0 = _position(p,v,np.maximum(0.,elapsed-.5*film.shutter),drag)
    p1 = _position(p,v,elapsed+.5*film.shutter,drag)
    delta = np.linalg.norm(.5*(p0+p1)-target(time)[0],axis=1)
    heat = .62+.25*np.sin(birth*156.)+.33*np.cos(birth*61.)
    heat *= _smooth((1.-elapsed/life)/.53)*np.exp(-1.61*elapsed/life)
    heat *= _smooth((delta-.19)/.33)*_smooth((eye_dist-.41)/.85)
    energy = heat*(.00078+.058*_hash(key+138)**7)
    tint = np.column_stack([np.ones_like(heat),.57*np.exp(-3.7*elapsed),
                            .15*np.exp(-9.6*elapsed)]).astype('f')
    film.lines(film.open.project(p0),film.close.project(p1),
               tint*energy[:,None],radius=.00062)


@lru_cache(maxsize=1)
def _shed(time, shutter):
    """One deterministic world-space shower can serve the entire hold."""
    stars = _stars(time)
    active = np.flatnonzero(stars.age < stars.life + 1.32)
    batches = []
    for start in range(0, len(active), 512):
        particles = droplets(stars.select(active[start:start+512]), shutter)
        if particles is not None:
            batches.append(particles)
    return batches


def _dust(film, particles):
    p0, p1, energy, key = particles
    a, b = film.open.project(p0), film.close.project(p1)
    # During the stopped show the full camera shutter records every glint.
    # Only an advancing clock can shorten the glint within the exposure.
    if film.shutter > 0.:
        duration = 1. - .91*_smooth(film.shutter/.013)*(1.-_hash(key+967)**2.5)
        phase = (1.-duration) * _hash(key+409)
        start = tuple(u+(v-u)*phase for u,v in zip(a,b))
        stop = tuple(u+(v-u)*(phase+duration) for u,v in zip(a,b))
        film.lines(start, stop, energy)
    else:
        film.lines(a,b,energy)


def render(cam, depth, visibility, shot, time):
    """Return additive scene-linear HDR RGB. Visibility includes the Z test."""
    film = _Film(cam, visibility, shot, time)
    stars = _stars(time)
    if stars is None:
        return np.zeros((cam['height'],cam['width'],3),dtype='f')
    _strips(film, stars)
    _gold_threads(film,time)
    for particles in _shed(time, film.shutter):
        _dust(film, particles)
    return film.finish()
