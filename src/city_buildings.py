"""Mid-rise and high-rise building families and their roof details."""
from math import hypot
from random import Random

from city_geometry import (
    CONCRETE, COPPER, ICE, IVORY, LED, LIGHT, NIGHT, RED, STEEL, TILES, WARM,
    corners, rectangle, ring, scale,
)


def utilities(b, x, y, w, d, z, count, detail=True):
    """Roof machine rooms of several scales, balustrades, tanks and vents."""
    r = b.rng
    for i in range(count):
        a, c = r.uniform(.09, .29)*w, r.uniform(.08, .28)*d
        a, c = min(a, 14), min(c, 12)
        cx = x+r.uniform(-.41, .41)*(w-a)
        cy = y+r.uniform(-.41, .41)*(d-c)
        h = r.uniform(1.5, 5)
        color = scale(r.choice([CONCRETE, STEEL, TILES, CONCRETE, COPPER]), r.uniform(.62, 1.27))
        b.block(cx, cy, z, a, c, h, color)
        if detail and r.random() < .65:
            b.deck(cx, cy, z+h+.07, a*.71, c*.62, scale(color, .32))
            if i == 0 and z > 65:
                b.headlight(cx, cy, z+h+.41, .54, scale(RED, 5))
    if detail:
        # Banks of cooling towers and rows of transverse fan grilles.
        unit = Random(int((x+1333)*2469 + y*136))
        if unit.random() < .81 and min(w, d) > 24:
            ox = x+unit.uniform(-.25, .25)*w
            oy = y+unit.uniform(-.28, .28)*d
            n = max(2, min(int(w*.16), unit.randint(2, 6)))
            for j in range(n):
                px = ox + (j - n*.5)*3.5
                b.block(px, oy, z, 3.4, 4.8, 2.6, CONCRETE)
                b.closed(ring(px, oy, 2.8, 2.7, 8), z+2.65, NIGHT)
        if z > 33 and min(w, d) > 25:
            for i in range(unit.randint(0, 3)):
                cx, cy = x+unit.uniform(-.44, .44)*w, y+unit.uniform(-.44, .44)*d
                poly = ring(cx, cy, 2.6, 2.6, 8)
                b.perimeter(poly, z, z+3.15, TILES)
                b.closed(poly, z+3.2, CONCRETE)
            # Pools from inspection lamps and stair exits on otherwise dark roofs.
            lamp = unit.choice([WARM, WARM, IVORY, ICE])
            for i in range(unit.randint(1, 6)):
                cx, cy = x+unit.uniform(-.4, .4)*w, y+unit.uniform(-.4, .4)*d
                p = unit.uniform(.19, 1.79)
                for j, strength in enumerate((.019, .057, .14)):
                    b.closed(ring(cx, cy, 9.-2.5*j, 6.-1.8*j, 8), z+.09+j*.04,
                             scale(lamp, p*strength), LIGHT)
                b.headlight(cx, cy, z+1.68, .92, scale(lamp, p*1.44))


def _plant(b, x, y, w, d, z):
    """Lift overruns, ductwork and fans in a fenced roof service area."""
    if min(w, d) < 21:
        return
    rng = Random(int(199*x+3*y+813*z))
    if rng.random() < .25:
        return
    side = rng.choice((-1., 1.))
    length = min(37., w*rng.uniform(.4, .75))
    depth = min(14., d*rng.uniform(.22, .38))
    px = x+rng.uniform(-.28, .28)*(w-length)
    py = y+side*(d-depth)*.28
    level = z+rng.uniform(2.4, 4.3)
    skin = rng.choice([TILES, CONCRETE, STEEL, STEEL])
    b.block(px, py, z, length, depth, level-z, skin)
    b.band(px, py, level, length+.57, depth+.38, .84, .54, skin)
    b.deck(px, py, level+.04, length-.74, depth-.6, NIGHT)
    # The light catches the top lip of the service screen.
    color = rng.choice([WARM, IVORY, ICE])
    b.deck(px, py+side*depth*.5, level+.91, length+.4, .34,
           scale(color, rng.uniform(.05, .33)), LIGHT)
    if rng.random() < .61:
        n = max(2, int(length/4.3))
        for i in range(n):
            a = px+length*((i+.5)/n-.5)
            b.block(a, py, level, length/n-.33, depth*.71, .91, CONCRETE)
            size = min(length/n-.77, depth*.64)
            b.closed(ring(a, py, size, size, 8), level+.96, NIGHT)
            b.deck(a, py, level+1., .43, size*.9, TILES)
    else:
        for j in range(int(depth/1.31)):
            b.block(px, py+depth*.5-1.3*j-.8, level, length-.92, .64, .41, TILES)
    # Maintenance lamps, vents and an offset duct to the machine room.
    for i in range(max(2, int(length/6.1))):
        a = px+length*.5-2.7-6.1*i
        b.panel((a, py+depth*.5+.13), (a+1.72, py+depth*.5+.13),
                z+.81, z+1.72, scale(color, rng.uniform(.057, .39)), LIGHT)
    b.block(px, py-side*depth*.65, z, length*.91, 1.2, .98, STEEL)
    for a in (px-length*.39, px+length*.38):
        b.block(a, py-side*depth*.53, z+.82, .94, 1.69, .95, STEEL)
        if rng.random() < .61:
            b.headlight(a, py-side*depth*.56, z+2.3, .93, scale(color, rng.uniform(.74, 3.57)))
    if rng.random() < .35:
        a = px-.31*length
        high = rng.uniform(5.4, 16.)
        b.block(a, py, level, .41, .44, high, CONCRETE)
        b.block(a, py, level+high*.52, 2.2, .66, 1.2, TILES)
        b.headlight(a, py, level+high, .68, scale(RED, 2.4))


def _cornice(b, x, y, w, d, z, bevel, tint, rng):
    """Interrupted fascia, soffit lights, small lamps on different faces."""
    path = corners(x, y, w, d, bevel) if bevel else rectangle(x, y, w, d)
    mode = rng.randrange(5)
    light = tint or scale(rng.choice(LED), rng.uniform(.25, .9))
    gaps = Random(int(x*136+y*3548+z*11))
    continuous = gaps.random() < .31 or abs(x-251.)+abs(y-225.) < 4.
    for i, q in enumerate(path):
        p = path[i-1]
        dx, dy = q[0]-p[0], q[1]-p[1]
        length = hypot(dx, dy)
        nx, ny = dy/length, -dx/length
        # Mitred top edges continue as parapets in several finishes.
        def pos(f, offset, level):
            return (p[0]+f*dx+nx*offset, p[1]+f*dy+ny*offset, z+level)
        b.quad(pos(0., .19, -.34), pos(1., .19, -.34), pos(1., .19, 1.), pos(0., .19, 1.), STEEL)
        b.quad(pos(0., .19, 1.), pos(1., .19, 1.), pos(1., -.59, 1.), pos(0., -.59, 1.), CONCRETE)
        # Fewer continuous rectangular roof outlines. Some faces are dark.
        if tint is None and rng.random() > .24:
            continue
        if mode == 0 and tint:
            if not continuous and gaps.random() < .55:
                continue
            a, c = (0., 1.) if continuous else (gaps.uniform(.03, .37), gaps.uniform(.62, .94))
            b.quad(pos(a, .22, .59), pos(c, .22, .59), pos(c, .22, 1.05),
                   pos(a, .22, 1.05), scale(light, 1.5), LIGHT)
            b.quad(pos(a, .23, 1.08), pos(c, .23, 1.08), pos(c, -.24, 1.08),
                   pos(a, -.24, 1.08), scale(light, 1.08), LIGHT)
            continue
        if mode == 1 and i % 2 == 1 and tint:
            b.quad(pos(.05, .29, -3.5), pos(.95, .29, -3.5), pos(.95, .29, -2.8),
                   pos(.05, .29, -2.8), scale(light, 1.8), LIGHT)
            continue
        if rng.random() < .22:
            continue
        sections = max(2, int(length/rng.uniform(2.7, 6.2)))
        for j in range(sections):
            left, right = (j+.18)/sections, (j+.87)/sections
            intensity = rng.uniform(.72, 1.9) if tint else rng.uniform(.18, .72)
            if rng.random() < .14:
                intensity *= .023
            h = .8 if mode >= 2 else 1.9
            levels = (.5-h, .5) if mode >= 2 else (-4.6-h, -4.6)
            b.quad(pos(left, .37, levels[0]), pos(right, .37, levels[0]),
                   pos(right, .37, levels[1]), pos(left, .37, levels[1]),
                   scale(light, intensity), LIGHT)
            if mode == 3:
                b.headlight(*pos(left, .2, 1.4), .76, scale(light, 2.1*intensity))


def _pilasters(b, x, y, w, d, low, high, bevel, mode, color, trim, rng):
    """Four alternate curtain wall rhythms, from slab bands to buttresses."""
    if mode in (0, 3):
        step = rng.choice([4.1, 4.5, 8., 11., 15.])
        count = int((high-low-2)/step)
        alpha = rng.uniform(.57, 1.46)
        for j in range(count):
            z = high-4.-step*j
            line = corners(x, y, w+.33, d+.33, bevel) if bevel else rectangle(x, y, w+.33, d+.33)
            b.perimeter(line, z, z+alpha, color)
        if mode == 3:
            return
    for i in range(4):
        front = i % 2 == 1
        side = (-1. if i < 2 else 1.)
        length = (w if front else d)-2*bevel
        stride = rng.choice([4., 7., 8.6, 13.])
        count = max(2, round(length/stride)) if mode else 1
        thickness = min(2.3, stride*rng.uniform(.12, .28))
        for j in range(count+1):
            delta = (length-1.5)*(j/count-.5)
            cx, cy = (x+delta, y+side*d*.5) if front else (x+side*w*.5, y+delta)
            b.block(cx, cy, low, thickness, thickness, high-low+.7, color)
            if j in (0, count) and trim and mode in (1, 2):
                for k in range(int((high-low)/4.25)):
                    z = high-4.25*(k+1)
                    foot = rectangle(cx, cy, thickness+.16, thickness+.16)
                    amp = rng.uniform(.34, 1.26)
                    if rng.random() < .16:
                        amp *= .05
                    b.perimeter(foot, z, z+(1.9 if mode == 1 else .82),
                                scale(trim, amp), LIGHT)


def tower_block(b, x, y, w, d, h, style=None, glow=1., trim=None):
    """Dense central high-rises with occasional interrupted trim lights."""
    r = Random(int(x*482+y*5938))
    mode = r.randrange(5)
    if style is None:
        style = r.choice([0, 1, 2, 2, 2])
    tint = scale(r.choice(LED), glow*r.uniform(.41, 1.56))
    skin = r.choice([STEEL, STEEL, TILES, CONCRETE, NIGHT, scale(COPPER, .83)])
    low = r.uniform(7., 14.)
    b.facade(x, y, 0, w, d, low, 2, scale(r.choice(LED), 3.2), TILES, 2., 4.)
    b.band(x, y, low-.18, w+.5, d+.5, .86, .41, skin)
    # An offset curtain wall inboard of the retail podium.
    width, depth = w*r.uniform(.78, .96), d*r.uniform(.72, .97)
    px, py = x+(w-width)*r.uniform(-.4, .4), y+(d-depth)*r.uniform(-.4, .4)
    bevel = min(width, depth)*r.uniform(.067, .21) if mode in (1, 2, 3) else 0.
    b.facade(px, py, low, width, depth, h-low, style, tint, skin,
             r.uniform(2., 4.2), r.uniform(3.35, 4.6), bevel)
    if h > 35:
        _pilasters(b, px, py, width, depth, low, h, bevel, mode, skin, trim, r)
    _cornice(b, px, py, width, depth, h, bevel, trim, r)
    if mode in (0, 1, 4) and min(width, depth) > 24:
        aw, ad = width*r.uniform(.38, .76), depth*r.uniform(.4, .77)
        ax, ay = px+r.uniform(-.12, .12)*width, py+r.uniform(-.1, .1)*depth
        extra = min(11., h*r.uniform(.07, .23))
        b.facade(ax, ay, h, aw, ad, extra, 2, scale(tint, .32), TILES)
        b.band(ax, ay, h+extra, aw+.36, ad+.36, .52, .48, STEEL)
        if trim and mode == 1:
            b.panel((ax-aw*.32, ay+ad*.5+.19), (ax+aw*.45, ay+ad*.5+.19),
                    h+extra-.43, h+extra-.09, scale(trim, .71), LIGHT)
        utilities(b, ax, ay, aw, ad, h+extra, r.randint(2, 6))
        _plant(b, ax, ay, aw, ad, h+extra)
    else:
        _plant(b, px, py, width, depth, h)
    utilities(b, px, py, width*.84, depth*.85, h, r.randint(3, 8))
    shop_lights(b, x, y, w, d, min(h-5., low), h < 70 and glow > .54)


def shop_lights(b, x, y, w, d, low, retail):
    """Coloured arcade fronts, light spilling over awnings and sidewalks.

    Every building gets its own lighting decisions so changing one block does
    not change all the other towers on the skyline.
    """
    r = Random(int(x*1297+y*3572))
    rect = rectangle(x, y, w+.22, d+.22)
    for i, q in enumerate(rect):
        if r.random() > (.85 if retail else .38):
            continue
        p = rect[i-1]
        length = hypot(q[0]-p[0], q[1]-p[1])
        a, c = (q[0]-p[0])/length, (q[1]-p[1])/length

        def point(f, depth, z):
            return p[0]+f*a+c*depth, p[1]+f*c-a*depth, z

        tint = r.choice([WARM, IVORY, ICE, (1., .2, .13), (.21, .64, 1.)])
        scale_factor = r.uniform(.5, 2.) if retail else r.uniform(.21, .74)
        if retail and r.random() < .46:
            left = length*r.uniform(.03, .48)
            right = left+length*r.uniform(.15, .45)
            for j in range(7):
                z = low+1.45*j
                band = scale(tint, scale_factor * r.uniform(.55, 1.55) if j != 5 else .04)
                b.quad(point(left, .1, z), point(right, .1, z), point(right, .1, z+1.3),
                       point(left, .1, z+1.3), band, LIGHT)
        positions = max(1, int(length/6.))
        for j in range(positions):
            left, right = length*j/positions+.33, length*(j+1)/positions-.33
            tint_j = tint if r.random() < .75 else r.choice(LED)
            power = scale_factor*r.uniform(.1, 1.43)
            if r.random() < .25:
                power *= .058
            b.quad(point(left, 0, 1.), point(right, 0, 1.), point(right, 0, 5.8),
                   point(left, 0, 5.8), scale(tint_j, power), LIGHT)
            b.quad(point(left, 0, 6.4), point(right, 0, 6.4), point(right, 2.3, 6.4),
                   point(left, 2.3, 6.4), scale(tint_j, .21*power), LIGHT)
            # Reflection pools on concrete, staggered between shop fronts.
            b.quad(point(left, 0, .215), point(right, 0, .215),
                   point(right, 5., .215), point(left, 5., .215),
                   scale(tint_j, .044*power), LIGHT)
            if r.random() < .74:
                b.headlight(*point(left, 2.5, 6.9), 1., scale(tint_j, power*6))
