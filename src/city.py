"""Procedural night district. Coordinates in metres from Taipei 101, +Y north.

The neighbouring landmarks and the main civic axis are placed individually.
The wider basin is stylised, with irregular parcels moulded onto curved roads
and a sparse outer ring of lights disappearing behind the foothills.
"""
from math import cos, exp, hypot, pi, sin
from random import Random
from time import perf_counter

import bpy

from city_bounce import Bounce
from city_buildings import shop_lights, tower_block, utilities
from city_landmarks import celebration, landmarks, nan_shan, shopping_mall, sky_tower, trade_center
from city_park import memorial_park
from city_skin import materials
from city_geometry import (
    AMBER, CONCRETE, COPPER, FOREST, ICE, IVORY, LED, LIGHT, NIGHT, RED, STEEL,
    STREET, TILES, WARM, Batch, quad_uv, rectangle, scale, tree,
)


def _street_grid():
    # Centre lines, with street widths. A few broader routes traverse town.
    east = [(-430, 36), (-287, 10), (-104, 18), (84, 27), (308, 24), (468, 30)]
    north = [(-92, 36), (169, 18), (274, 12), (378, 17), (477, 13), (603, 30)]
    rng = Random(501)
    for lines in (east, north):
        for side, edge in ((-1, lines[0][0]), (1, lines[-1][0])):
            while abs(edge) < 3400.:
                edge += side * rng.uniform(84., 203.)
                width = rng.choice([9, 10, 12, 13, 15, 18, 20, 27])
                lines.append((edge, width))
        lines.sort()
    return east, north


def _crossings(b, pos, width, start, end, transverse, rng, exposure):
    """Paint two zebra crossings outside the intersection, one stop bar per approach."""
    for station, sign, across in ((start, 1., transverse[0]), (end, -1., transverse[1])):
        center = station+sign*(across*.48+2.9)
        stripes = round(width*.48)
        spread = width*.39
        local = rng.uniform(.33, .67)*min(1.5, exposure)
        def paint(left, right, a, c, z, tint):
            b.quad(pos(left, center+a, z), pos(right, center+a, z),
                   pos(right, center+c, z), pos(left, center+c, z), tint, LIGHT)
        paint(-spread, spread, -2.1, 2.1, .242, scale(IVORY, local*.14))
        for i in range(stripes):
            lateral = ((i+.5)/stripes*2.-1.)*spread
            paint(lateral-.39, lateral+.39, -1.93, 1.93, .249,
                  scale(IVORY, local*rng.uniform(.71, 1.13)))
        paint(-sign*spread, -sign*.21, sign*3.5, sign*4.17, .25, scale(IVORY, local))
        tint = rng.choice([RED, RED, (.04, .9, .43)])
        for side in (-1., 1.):
            b.headlight(*pos(side*width*.413, center, 5.2), .81, scale(tint, 4.1))
            b.headlight(*pos(side*width*.481, center+3.8*sign, 7.), 1.06, scale(IVORY, 4.9))


def _street_piece(b, k, width, start, end, horizontal, transverse):
    """Lit pavement, offset lamps and sparse pairs of travelling lights.
    Camera rays see the strokes directly, while roof lamps remain sparse.
    """
    r = b.rng
    x, y = ((start+end)*.5, k) if horizontal else (k, (start+end)*.5)
    dist = hypot(x, y)
    if -825. < x < -432. and 275. < y < 600.:
        return
    if dist > 3470. or _topography(x, y) > 65.:
        return
    level = .132 if horizontal else .16
    length = end-start
    interval = r.uniform(24, 32) if width >= 17 else r.uniform(27, 35)
    first = r.randrange(16)
    exposure = r.uniform(.52, 1.19) * (1.48 if width > 20 else .65)
    if dist > 1280.:
        exposure *= 1.29 if width > 19 else .71
    if -430 < x < 468 and -114 < y < 605:
        exposure *= 1.3
    avenue = horizontal and k in (-92,169,603)
    if avenue:
        exposure *= 1.71 if abs(x)<770 else 1.31
    if not horizontal and k in (468,308):
        exposure *= .61 if k==468 else .82

    def pos(offset, travel, height):
        if horizontal:
            return travel, k-offset, height
        return k+offset, travel, height

    uv = quad_uv(0., first/16, 1., (first+length/interval)/16)
    local = Random(int(k*7131+start*4771))
    road_tint = local.choice([(1., 1., 1.), (1., .77, .55), (.79, 1., 1.36)])
    if avenue:
        road_tint = (1.21,1.04,.83)
    b.quad(pos(-width*.5, start, level), pos(width*.5, start, level),
           pos(width*.5, end, level), pos(-width*.5, end, level),
           scale(road_tint, exposure), STREET, uv)
    if width < 15 and dist > 1570.:
        return
    light = r.choice([AMBER, AMBER, WARM, WARM, IVORY, ICE])
    lanes = 2 if width >= 20 else 1
    for i in range(round(length/interval)):
        for lane in range(lanes):
            side = 1 if (lane if lanes > 1 else i % 2) else -1
            t = start+(i+r.uniform(.25, .83))*interval
            a, c, _ = pos(width*side*r.uniform(.31, .43), t, 0)
            if r.random() < (.91 if width >= 20 else .72):
                size = r.uniform(.69, 1.37) * (1.35 if dist > 1060. else 1.)
                b.headlight(a, c, 8., size, scale(light, r.uniform(2.7, 11.)*exposure), True)
                if local.random() < .49:
                    b.headlight(*pos(side*width*.46, t+local.uniform(-1.8, 1.8), 6.),
                                size*.71, scale(light, local.uniform(.83, 4.7)))
            if dist < 1110 and r.random() < .69:
                for j in range(r.randint(1, 3)):
                    a, c, _ = pos(width*side*r.uniform(.39, .64), t+r.uniform(-.35, .36)*interval, 0)
                    tree(b, a, c, r.uniform(2.2, 5.9))
            # Small amber and white buildings along commercial strips.
            if r.random() < (.33 if width > 15 else .16):
                base = r.choice([IVORY, WARM, WARM, ICE, (1., .17, .052)])
                count = r.randint(1, 4)
                for j in range(count):
                    travel = t + 2.13*j
                    gain = r.uniform(.35, 2.17)
                    b.headlight(*pos(side*width*.56, travel, r.uniform(3., 6.)),
                                r.uniform(1.31, 2.28), scale(base, gain))
                b.quad(pos(side*width*.39, t, .19), pos(side*width*.57, t, .19),
                       pos(side*width*.57, t+2.3*count, .19), pos(side*width*.39, t+2.3*count, .19),
                       scale(base, r.uniform(.04, .18)), LIGHT)
    if dist < 1040 and width >= 15:
        _crossings(b, pos, width, start, end, transverse, local, exposure)
    if -376 < x < 181 and -116 < y < 302:
        return
    if dist > 2420 or width < 12 or (-430 < x < 468 and -114 < y < 610 and r.random() < .61):
        return
    traffic = .24 if width > 17 else .091
    if not horizontal and k==468:
        traffic *= .58
    for i in range(r.randint(1, int(length*traffic))):
        side = r.choice((-1, 1))
        lane = side * r.uniform(.12, .31)*width
        t = r.uniform(start+5, end-5)
        if width >= 20 and r.random() < .53:
            q = (.4*length)*r.random()**2
            t = end-15.-q if side > 0. else start+15.+q
        bulbs = scale((1., .091, .032) if side == -1 else IVORY, r.uniform(1., 6.7))
        a, c, _ = pos(lane, t, 0)
        b.deck(a, c, 1.55, 3.9 if horizontal else 1.85, 1.85 if horizontal else 3.9,
               r.choice([CONCRETE, NIGHT, STEEL, TILES]))
        for offset in (-.65, .65):
            a, c, _ = pos(lane+offset, t+side*2.3, 0)
            b.headlight(a, c, .84, .79, bulbs, True)


def _streets(b, grid):
    b.deck(0., 0., -.09, 34000., 34000., (.051, .052, .046))
    for axis, (across, stations) in enumerate((grid, grid[::-1])):
        for k, width in across:
            for (start, a), (end, c) in zip(stations, stations[1:]):
                _street_piece(b, k, width, start, end, bool(axis), (a, c))
    _flyover(b)


def _artery_x(y):
    """Approximate bend of the arterial road southwest of the civic centre."""
    s = max(0., -y-155.)
    return -430.-.265*s*(1.-exp(-s/370.))+56.*sin(s/226.)


def _flyover(b):
    """A brighter stream of lamps, flowing across the residential grid."""
    r = Random(236)
    width = 22.
    for j in range(156):
        t0 = 65.-j*19.
        t1 = t0-19.
        def point(y, offset, extra=0.):
            z = .36+min(1., max(0., (-y-120.)/350.))*15.
            return (_artery_x(y)+offset, y, z+extra)
        if _topography(_artery_x(t0), t0) > 20.:
            continue
        uv = quad_uv(0., j/16., 1., (j+1)/16.)
        tint = scale(WARM, r.uniform(1.34, 2.56))
        b.quad(point(t0, width*.5), point(t0, -width*.5), point(t1, -width*.5),
               point(t1, width*.5), tint, STREET, uv)
        for side in (-1, 1):
            k = side*width*.5
            b.quad(point(t0, k, -2.), point(t1, k, -2.), point(t1, k, .71),
                   point(t0, k, .71), STEEL)
            b.quad(point(t0, k, .71), point(t1, k, .71),
                   point(t1, k*.94, .71), point(t0, k*.94, .71),
                   scale(WARM, r.uniform(.12, .32)), LIGHT)
            if r.random() < .82:
                b.headlight(*point(t0-r.uniform(4., 12.), k*.84, 7.), r.uniform(.93, 1.69),
                            scale(WARM, r.uniform(4., 11.)))
            for _ in range(r.choice([0, 1, 2, 3, 4])):
                y = r.uniform(t1, t0)
                dx = side*r.choice([2.1, 5.9, 8.3])
                color = IVORY if side < 0 else (1., .13, .04)
                b.headlight(*point(y, dx, .9), 1.64, scale(color, r.uniform(.42, 4.57)))
        if j % 2 == 0 and t0 < -170:
            x, y, z = point(t0, 0.)
            b.block(x, y, 0., 7., 2.7, z-.12, TILES)


def _district_lights(b, x, y, w, d, h, near, far, actual_tower):
    """Small warm residential light clusters and isolated cool shopfronts."""
    rng = Random(int(997*x+59*y))
    if rng.random() < (.21 if actual_tower else .35):
        return
    factor = rng.uniform(.46, 2.18)
    for _ in range(rng.choice([1, 1, 2, 3])):
        side = rng.choice((-1, 1))
        cx = x+rng.uniform(-.38, .38)*w
        cy = y+side*(d*.5+.17)
        z = min(h-2.5, rng.uniform(2., h*.96))
        tint = rng.choice(LED)
        size = rng.uniform(.82, 1.8) * (1.42 if far else 1.)
        count = rng.randint(1, min(6, max(1, int(w*.13))))
        for i in range(count):
            px = cx+(i-count*.5)*2.73
            if abs(px-x) > w*.51:
                continue
            b.headlight(px, cy, z, size, scale(tint, factor*rng.uniform(.28, 1.59)))
    if rng.random() < .19:
        led = scale(rng.choice([WARM, IVORY, ICE, (1., .26, .081)]), rng.uniform(.32, 1.94))
        y0 = y+d*.5+.25
        b.panel((x-w*.25, y0), (x+w*.25, y0), 2., 4.2, led, LIGHT)
    if near and rng.random() < .24:
        shop_lights(b, x, y, w, d, 5., False)


def _cell(b, x0, y0, x1, y1):
    r = b.rng
    x, y = (x0+x1)*.5, (y0+y1)*.5
    dist = hypot(x, y)
    if dist > 3510 or _topography(x, y) > 23.:
        return
    if -430 < x < 468 and -92 < y < 603:
        return
    if -827 < x < -430 and 274 < y < 603:
        return
    if abs(y - (2210 - .13*x + 124*sin(x/290))) < 110.:
        return
    if r.random() < .047 and dist > 1050.:
        # Small garden courtyards, not featureless slabs of bare ground.
        for k in range(9):
            a, c = r.uniform(x0, x1), r.uniform(y0, y1)
            if not k % 3:
                b.headlight(a, c, 4.5, 2., scale(r.choice(LED), r.uniform(.68, 1.65)))
            tree(b, a, c, r.uniform(3., 7.3))
        return
    # A few standing office towers mixed with rows of five-storey walk-ups.
    near = dist < 880.
    far = dist > 1950.
    office = (near and y > -92 and x > -985) or r.random() < .12
    interval = r.uniform(20, 36) if not office else r.uniform(43, 72)
    interval *= 1.66 if far else 1.
    nx = max(1, round((x1-x0)/interval))
    ny = max(1, round((y1-y0)/(interval*r.uniform(.8, 1.35))))
    xs = [x0] + [x0+(x1-x0)*(i+r.uniform(-.26, .26))/nx for i in range(1, nx)] + [x1]
    ys = [y0] + [y0+(y1-y0)*(i+r.uniform(-.26, .26))/ny for i in range(1, ny)] + [y1]
    floors = r.choice([3, 4, 5, 5, 6, 7, 8, 11])
    wash = r.uniform(.25, 1.24) * (1.04 if far else 1.)
    for a, c in zip(xs, xs[1:]):
        for p, q in zip(ys, ys[1:]):
            cx, cy = (a+c)*.5, (p+q)*.5
            w, d = (c-a)*r.uniform(.73, .97), (q-p)*r.uniform(.71, .96)
            if min(w, d) < 6. or r.random() < .075:
                continue
            if -2900. < cy < -90. and abs(cx-_artery_x(cy)) < .51*w+14.:
                continue
            tall = min(w, d) > 17 and (office or r.random() < .091)
            if office and near:
                h = r.uniform(28., 121.)
                trim = scale(r.choice(LED), r.uniform(.32, 1.53)) if r.random() < .17 else None
                tower_block(b, cx, cy, w, d, h, trim=trim)
                continue
            if tall:
                h = r.uniform(31., 82.)
                style = r.choice([1, 2, 1, 0])
                w, d = min(w, 47.), min(d, 52.)
            else:
                h = max(3, floors+r.randint(-2, 3))*3.3
                style = r.choice([0, 0, 0, 1])
            top = scale(r.choice([STEEL, STEEL, CONCRETE, CONCRETE, COPPER, TILES]), r.uniform(.6, 1.1))
            emission = scale(r.choice(LED), r.uniform(.34, 1.08)*wash)
            b.facade(cx, cy, 0., w, d, h, style, emission, top, r.uniform(2.4, 4.4))
            _district_lights(b, cx, cy, w, d, h, near, far, tall)
            if not near and not far and r.random() < .48:
                utilities(b, cx, cy, w, d, h, 1, False)
            if near:
                utilities(b, cx, cy, w, d, h, r.randint(1, 3), False)
                if r.random() < .22:
                    sign = scale(r.choice([RED, ICE, WARM, IVORY, (.14, .38, 1.)]), r.uniform(.24, 1.4))
                    b.panel((cx-w*.25, cy+d*.5+.12), (cx+w*.25, cy+d*.5+.12),
                            h-5., h-3.9, sign, LIGHT)
            if (tall or near) and r.random() < .25:
                b.headlight(cx-w*.41, cy+d*.41, h+.73, 1.41, scale(r.choice(LED), r.uniform(.68, 2.3)))
            if tall and r.random() < .09:
                b.perimeter(rectangle(cx, cy, w+.12, d+.12), h-1.5, h-.62,
                            scale(r.choice(LED), r.uniform(.25, .75)), LIGHT)


def _blocks(b, grid):
    columns, rows = grid
    for (xa, wa), (xb, wb) in zip(columns, columns[1:]):
        for (ya, da), (yb, db) in zip(rows, rows[1:]):
            _cell(b, xa+wa*.58, ya+da*.58, xb-wb*.58, yb-db*.58)


def _topography(x, y):
    """Soft eastern highlands and a southern saddle, in metres."""
    def knoll(cx, cy, a, c, height):
        return height*exp(-((x-cx)/a)**2-((y-cy)/c)**2)
    return (knoll(1380, -720, 409, 456, 186) + knoll(2270, -945, 571, 712, 237)
            + knoll(3680, -415, 960, 771, 210) + knoll(420, -2370, 888, 566, 153)
            + knoll(1830, -2640, 679, 382, 143) + knoll(2960, -3720, 513, 940, 222)
            + knoll(-1920, -2950, 1067, 458, 112))


def _terrain_z(x, y):
    rough = (1. + .11*sin(x/72.-y/133.) + .079*cos(x/144.+y/77.)
             + .048*sin(x/34.)*cos(y/44.) + .16*cos(x/268.+y/145.))
    return _topography(x, y)*rough-11.


def _valley_lights(b):
    """The town thins out gradually. Smaller clusters follow the contours."""
    r = b.rng
    for _ in range(820):
        x, y = r.uniform(-2640., 3900.), r.uniform(-3810., 400.)
        z = _terrain_z(x, y)
        if not 4. < z < 136. or (z > 52 and r.random() > .29):
            continue
        lamp = r.choice(LED)
        for _ in range(r.choice([5, 11, 17, 32])):
            a, c = r.gauss(x, 51.), r.gauss(y, 43.)
            height = max(3., _terrain_z(a, c)+r.uniform(4., 24.))
            gain = r.uniform(.11, 2.21) * (1. if height < 64. else .33)
            b.headlight(a, c, height, r.uniform(.92, 3.1), scale(lamp, gain))
    # Winding amber hillside routes, with dark sections in the outer valleys.
    for k in range(7):
        spacing = Random(2191+731*k)
        for j in range(-118, 134):
            t = j*24.+spacing.uniform(-8.5, 8.5)
            if k < 4:
                x = t-200.
                y = -1820.-k*766.+.16*x+175.*sin(x/508.+k*3)+74.*cos(x/248.-k)
                y += 41.*cos(x/79.+k*3.4)
            else:
                x = (k-4)*520.+941.+76.*cos(t/248.+k) + 47.*sin(t/149.-k)
                y = t-850.
            elevation = _terrain_z(x, y)
            if elevation > 136 or r.random() < .12:
                continue
            z = max(7., elevation+r.uniform(6., 12.))
            size = r.uniform(.85, 2.11) + hypot(x, y)*.00022
            gain = .12 if elevation > 29. else 1.
            stretch = sin(t/133.+k*2.6)-cos(t/371.+k*1.4)
            if stretch < -.49:
                gain *= .08
            elif stretch > .81 and elevation < 66.:
                for _ in range(spacing.randint(1, 6)):
                    u, v = spacing.gauss(x, 16.), spacing.gauss(y, 23.)
                    hue = spacing.choice([IVORY, RED, WARM, WARM, ICE])
                    b.headlight(u, v, z+spacing.uniform(0., 17.),
                                size*spacing.uniform(.6, 1.4), scale(hue, spacing.uniform(.36, 2.8)*gain))
            b.headlight(x, y, z, size, scale(WARM, r.uniform(.35, 3.2)*gain))


def _hills(b):
    r = b.rng
    forest = (.018, .024, .023)
    # Near relief. The gridded foothills grow into the irregular outer rim.
    def hill(x, y):
        return (x, y, _terrain_z(x, y)+r.uniform(-2.5, 2.5))
    prev = []
    for x in range(-4000, 5100, 52):
        row = [hill(x+r.uniform(-16, 16), y+r.uniform(-14, 14)) for y in range(-4550, 1680, 52)]
        if prev:
            for i in range(1, len(row)):
                if max(row[i][2], row[i-1][2], prev[i][2], prev[i-1][2]) > -2:
                    b.quad(prev[i-1], row[i-1], row[i], prev[i],
                           scale(forest, r.uniform(.81, 1.23)), FOREST)
        prev = row
    for depth, base in [(6900, 265), (9600, 462), (13900, 735)]:
        def ridge(j):
            t = 2*pi*(j % 640)/640
            d = depth*(1+.058*sin(t*16)+.111*cos(t*6))
            h = base*(.93+.29*cos(t*5+base)+.17*sin(t*11)+.15*sin(t*21)+.093*sin(t*51))
            return cos(t)*d, sin(t)*d, h*r.uniform(.95, 1.05)
        p = ridge(0)
        for j in range(1, 641):
            q = ridge(j)
            b.quad((p[0]*.79, p[1]*.79, -5.), p, q, (q[0]*.79, q[1]*.79, -5.), forest, FOREST)
            p = q
    _valley_lights(b)
    # Far settlements occupy discrete valleys, leaving large swathes of
    # unlit forest between them. Avoid a continuous bright line at infinity.
    for _ in range(530):
        a = r.uniform(0., 2*pi)
        d = r.uniform(2450.+400.*cos(5.*a), 6050.+630.*sin(a*7.))
        x, y = cos(a)*d, sin(a)*d
        density = .57+.21*sin(5*a)+.25*cos(14*a)-.28*sin(8*a)
        if r.random() > density or _topography(x, y) > 42:
            continue
        tint, power = r.choice(LED), r.uniform(.16, .86)
        for _ in range(r.randint(6, 69)):
            cx, cy = r.gauss(x, 189.), r.gauss(y, 211.)
            z = min(77., r.expovariate(.059)+4.)
            b.headlight(cx, cy, z, r.uniform(1.25, 3.45), scale(tint, power*r.uniform(.26, 2.1)),
                        r.random() < .85)
    apartments_on_slope(b)


def apartments_on_slope(b):
    """Small groups of lit rooms and streets, interrupted by ridgelines."""
    r = Random(67192)
    for _ in range(330):
        x, y = r.uniform(-2950.,4050.), r.uniform(-4320.,870.)
        z = _terrain_z(x,y)
        if z < 12 or z > 125.:
            continue
        heading = r.uniform(-pi,pi)
        width, gap = r.uniform(7.,19.),r.uniform(15.,37.)
        hue = r.choice((WARM,AMBER,IVORY,WARM,ICE))
        for i in range(r.randint(4,14)):
            a = heading+.41*sin(i*.69)
            x,y = x+gap*cos(a),y+gap*sin(a)
            base = _terrain_z(x,y)
            if base < 2. or base>130.:
                continue
            if base > 76. and r.random() < .46:
                continue
            glow = scale(hue,r.uniform(.095,1.25))
            h = r.uniform(13.,37.)
            if r.random() < .73:
                b.facade(x,y,base-6.,width,gap*.56,h,0,glow,NIGHT)
            for j in range(r.randint(2,7)):
                b.headlight(x+r.uniform(-width*.5,width*.5),y+gap*.33,
                            base+r.uniform(4.,h),r.uniform(.81,2.35),
                            scale(glow,r.uniform(.74,4.6)))


def build():
    tic = perf_counter()
    collection = bpy.data.collections.new('City | Xinyi and distant basin')
    bpy.context.scene.collection.children.link(collection)
    mats = materials()
    lighting = Bounce()
    grid = _street_grid()
    for index, (title, generator, warp) in enumerate([
        ('Xinyi | Civic centre, retail and plazas', landmarks, False),
        ('Xinyi | Traffic and tree-lined roads', lambda b: _streets(b, grid), True),
        ('Basin | Residential and commercial blocks', lambda b: _blocks(b, grid), True),
        ('Basin | Hills, ridges and distant lights', _hills, False),
        ('Xinyi | Vaulted shopping podium', shopping_mall, False),
        ('Xinyi | Folded tower', nan_shan, False),
        ('Xinyi | Sky tower', sky_tower, False),
        ('Xinyi | Exhibition hall and hotels', trade_center, False),
        ('Xinyi | West park and memorial', memorial_park, True),
        ('Xinyi | NYE crowds and stalls', celebration, False),
    ]):
        batch = Batch(681+197*index)
        generator(batch)
        batch.finish(title, collection, mats, warp)
        lighting.collect(batch)
        print(title, len(batch.mat), 'quads', round(perf_counter()-tic, 2), 's', flush=True)
    lighting.apply(mats)
    return collection
