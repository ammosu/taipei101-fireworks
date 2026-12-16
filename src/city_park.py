"""Open spaces and night landscape lighting west of the shopping district."""
from math import cos, pi, sin

from city_geometry import (
    AMBER, CONCRETE, ICE, IVORY, LED, LIGHT, NIGHT, ROOF, STEEL, TILES,
    WARM, quad_uv, rectangle, ring, scale, tree,
)


def _memorial(b, x, y):
    """Simplified yellow tiled roof, swept corners, four rows of pillars."""
    b.deck(x, y, .11, 158., 169., (.26, .23, .19), ROOF, quad_uv(0., 0., 1., 1.))
    for j in range(7):
        b.block(x, y, .15+j*.28, 115.-j*2., 115.-j*2., .29, TILES)
    b.block(x, y, 2., 79., 80., 17., (.087, .043, .031))
    for k, q in enumerate(rectangle(x, y, 88., 88.)):
        p = rectangle(x, y, 88., 88.)[k-1]
        for j in range(14):
            px = p[0]+(q[0]-p[0])*j/13.
            py = p[1]+(q[1]-p[1])*j/13.
            b.block(px, py, 1.8, 1.44, 1.45, 17.1, CONCRETE)
            b.headlight(px, py, 3.3, 1.09, scale(WARM, .91))
    b.perimeter(rectangle(x, y, 82., 82.), 4.2, 11.9, (.083, .037, .013), LIGHT)

    # The roof is a four-sided saddle. Raised tips overhang the colonnade.
    def roof(u, v):
        eave = max(abs(u), abs(v))
        h = 30.4-13.5*eave**.87+8.8*(u*v)**4
        return x+u*50., y+v*50., h

    n = 13
    for i in range(-n, n):
        for j in range(-n, n):
            a, c = i/n, (i+1)/n
            p, q = j/n, (j+1)/n
            wash = (.137, .049, .012) if j < 0 else (.095, .036, .011)
            b.quad(roof(a, p), roof(c, p), roof(c, q), roof(a, q),
                   scale(wash, b.rng.uniform(.87, 1.13)), LIGHT)
    for side in (-1., 1.):
        for i in range(-n, n):
            for p, q in ((roof(i/n, side), roof((i+1)/n, side)),
                         (roof(side, i/n), roof(side, (i+1)/n))):
                b.quad(p, q, (q[0], q[1], q[2]-1.17), (p[0], p[1], p[2]-1.17), TILES)


def _path(b, fn, lamp, count):
    for i in range(count):
        t0, t1 = i/count, (i+1)/count
        p, q = fn(t0), fn(t1)
        dx, dy = q[0]-p[0], q[1]-p[1]
        m = 2.1/max(.01, (dx*dx+dy*dy)**.5)
        a, c = dy*m, -dx*m
        tint = scale(lamp, b.rng.uniform(.014, .038))
        b.quad((p[0]-a, p[1]-c, .23), (p[0]+a, p[1]+c, .23),
               (q[0]+a, q[1]+c, .23), (q[0]-a, q[1]-c, .23), tint, LIGHT)
        if i % 2 and b.rng.random() < .83:
            b.headlight(p[0]+a, p[1]+c, 4.2, 1.26, scale(lamp, b.rng.uniform(1.2, 4.5)))
            b.closed(ring(p[0]+a, p[1]+c, 11., 10., 8), .247, scale(lamp, .061), LIGHT)


def memorial_park(b):
    """Trees, paths and the lake occupying a single continuous city park."""
    r = b.rng
    x, y = -625., 477.
    b.deck(-628., 433., .074, 375., 301., (.024, .033, .027))
    _memorial(b, x, y)
    # Crescent-shaped water at the southwest corner, with a lit walkway.
    def lake(t, size):
        u = 2*pi*t
        c = 1.+.12*cos(3.*u)-.08*sin(4.*u)
        return (-745.+size*51.*c*cos(u), 361.+size*(46.*c*sin(u)+18.*cos(u)))
    for i in range(42):
        p, q = i/42., (i+1)/42.
        b.quad(lake(p, .26)+(.09,), lake(p, 1.)+(.09,), lake(q, 1.)+(.09,),
               lake(q, .26)+(.09,), (.018, .024, .037))
    _path(b, lambda t: lake(t, 1.075), WARM, 43)
    _path(b, lambda t: (-584.+76.*t+35.*sin(2*pi*t), 285.+286.*t), IVORY, 27)
    _path(b, lambda t: (-799.+335.*t, 574.+12.*sin(3*pi*t)), WARM, 26)
    _path(b, lambda t: (-469.+11.*cos(5*pi*t), 292.+283.*t), ICE, 26)
    _path(b, lambda t: (-687.+218.*t, 335.+14.*cos(4*pi*t)), WARM, 23)
    for _ in range(1320):
        px, py = r.uniform(-809., -450.), r.uniform(293., 575.)
        if (abs(px-x) < 75. and abs(py-y) < 86.) or ((px+745.)/58.)**2+((py-361.)/53.)**2 < 1.:
            continue
        if ((px+619.)/43.)**2+((py-352.)/45.)**2 < 1.:
            continue
        tree(b, px, py, r.uniform(3., 8.4))
        if r.random() < .17:
            b.headlight(px+r.uniform(-8., 7.), py, 4., 1.35, scale(r.choice(LED), r.uniform(.9, 3.7)))
    for radius, color in ((39., STEEL), (36., NIGHT)):
        b.closed(ring(-620., 355., radius, radius, 32), .43+(39.-radius)*.07, color)
    for px, py in ring(-620., 355., 37., 37., 18):
        b.headlight(px, py, 1.1, 1.05, scale(AMBER, 1.47))
    # A discontinuous string of lamps and the occasional phone in the crowd.
    for _ in range(930):
        px, py = r.gauss(x, 51.), r.gauss(375., 32.)
        b.headlight(px, py, 2.21, r.uniform(.21, .67), scale(r.choice(LED), r.uniform(.7, 3.)), False)
