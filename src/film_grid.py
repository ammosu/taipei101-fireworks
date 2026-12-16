"""Film lots and roads in the Xinyi basin, in metres.

The civic centre, park and arterial roads keep their original axes.
Beyond them, short streets terminate at an avenue or start again farther
along it. Individual rows of houses have independent frontages and depths.
"""
from functools import lru_cache
from math import hypot, sin
from random import Random

import numpy as np

import city
from city_buildings import shop_lights, utilities
from city_geometry import (
    CONCRETE, COPPER, LED, LIGHT, RED, STEEL, TILES, rectangle, scale,
)


def bend(x, y):
    """Keep straight axes through the landmarks, divert the older streets.

    The same displacements apply to roof edges, streets and traffic lights.
    Shears are piecewise linear to keep terraces mostly straight within a row.
    """
    sx = np.interp(y, [-3500, -2150, -1150, -660, -490, -176, -92, 603,
                        944, 1400, 1770, 2100, 3500],
                       [265, 74, 162, -12, -43, 0, 0, 0,
                        -38, 68, 109, 26, -273])
    sy = np.interp(x, [-3500, -2080, -1570, -1200, -827, 468,
                        720, 1160, 1760, 2200, 3500],
                       [-212, -99, 38, 59, 0, 0, 54, 12, -101, 31, 286])
    radial = np.clip((np.hypot(x, y)-780.)/1110., 0., 1.)
    radial *= radial*(3.-2.*radial)
    return (x + sx + radial*(48.*np.sin(y/277.-x/396.) + 19.*np.cos(x/184.)),
            y + sy + radial*(78.*np.sin(x/371.+y/690.) - 33.*np.cos(y/218.)))


def _core(x, y):
    return (-430 < x < 468 and -92 < y < 603) or (-827 < x < -430 and 274 < y < 603)


@lru_cache(maxsize=1)
def _plan(east, north):
    """Pair adjacent lots. A side street may disappear or move off axis.

    Entries in the changes table index the *original* street by axis, centre
    and starting junction, so that parcels and lamp positions agree exactly.
    """
    rng = Random(7721)
    available = set()
    for i in range(len(east)-1):
        for j in range(len(north)-1):
            x = .5*(east[i][0]+east[i+1][0])
            y = .5*(north[j][0]+north[j+1][0])
            if not _core(x, y):
                available.add((i, j))
    order = sorted(available)
    rng.shuffle(order)
    lots, changes = [], {}
    for i, j in order:
        if (i, j) not in available:
            continue
        available.remove((i, j))
        x0, x1 = east[i:i+2]
        y0, y1 = north[j:j+2]
        for horizontal in rng.sample([False, True], 2):
            other = (i, j+1) if horizontal else (i+1, j)
            line, width = y1 if horizontal else x1
            if width > 20 or other not in available or rng.random() < .17:
                continue
            available.remove(other)
            if horizontal:
                y1 = north[j+2]
                along, left, right = x0[0], y0[0], y1[0]
            else:
                x1 = east[i+2]
                along, left, right = y0[0], x0[0], x1[0]
            address = horizontal, line, along
            changes[address] = None
            if rng.random() < .62:
                # The offset is limited by the smaller of the two parcels.
                shift = min(line-left, right-line)*rng.uniform(.17, .39)
                alley = line+rng.choice((-1, 1))*shift, rng.uniform(7., 13.)
                changes[address] = alley
                if horizontal:
                    lots.append((x0, y0, x1, alley))
                    y0 = alley
                else:
                    lots.append((x0, y0, alley, y1))
                    x0 = alley
            break
        lots.append((x0, y0, x1, y1))
    return lots, changes


def streets(batch, grid):
    _, changes = _plan(*map(tuple, grid))
    batch.deck(0., 0., -.09, 34000., 34000., (.051, .052, .046))
    for axis, (across, along) in enumerate((grid, grid[::-1])):
        for k, width in across:
            for (start, a), (end, c) in zip(along, along[1:]):
                road = changes.get((bool(axis), k, start), (k, width))
                if road is not None:
                    city._street_piece(batch, *road, start, end, bool(axis), (a, c))
    city._flyover(batch)


def _intervals(rng, a, b, span):
    """Independent shop or apartment frontages along one street."""
    count = max(1, round((b-a)/span))
    last = a
    for k in range(1, count):
        p = a+(b-a)*(k+rng.uniform(-.27, .27))/count
        yield last, p
        last = p
    yield last, b


def _roofline(b, r, x, y, w, d, h, light, tall, near):
    """Setbacks, penthouses and the chequered balconies of taller buildings."""
    if tall and min(w, d) > 18.:
        width, depth = w*r.uniform(.37, .85), d*r.uniform(.49, .88)
        a = x+(w-width)*r.uniform(-.42, .42)
        c = y+(d-depth)*r.uniform(-.41, .41)
        extra = r.choice((3.3, 4.2, 6.6, 9.9))
        b.facade(a, c, h, width, depth, extra, r.randrange(3), scale(light, .56), TILES)
        if r.random() < .24:
            b.headlight(a-width*.42, c+depth*.44, h+extra+.75, .92, scale(RED, 2.1))
        if r.random() < .34:
            tint = scale(r.choice(LED), r.uniform(.094, .52))
            b.perimeter(rectangle(a, c, width+.15, depth+.15), h+extra-.93,
                        h+extra-.28, tint, LIGHT)
        if near:
            utilities(b, a, c, width, depth, h+extra, 2, False)
            # Add irregular service-balcony walls on one side of a stack.
            if r.random() < .48:
                side = r.choice((-1., 1.))
                panel = r.choice((TILES, STEEL, CONCRETE))
                for k in range(1, int(h/3.3)):
                    if r.random() > .11:
                        b.panel((x-.39*w, y+side*(.5*d+.24)), (x+.39*w, y+side*(.5*d+.24)),
                                3.3*k, 3.3*k+.74, panel)
    elif r.random() < (.91 if near else .16):
        utilities(b, x, y, w, d, h, r.choice((1, 1, 2)), False)


def _terraces(b, x0, y0, x1, y1, distance, r):
    """Old apartment rows interspersed with redevelopment and retail."""
    near, far = distance < 880., distance > 1830.
    turn = r.random() < (.26 if x1-x0 > y1-y0 else .74)
    if turn:
        x0, y0, x1, y1 = y0, x0, y1, x1
    scale_lot = 1.64 if far else 1.
    storeys = r.choice((4, 5, 5, 6, 6, 7, 8, 9, 11, 13))
    redevelopment = r.random() < .14
    depth = r.uniform(24., 38.)*scale_lot*(1.36 if redevelopment else 1.)
    block_light = r.uniform(.2, .88)
    for left, right in _intervals(r, y0, y1, depth):
        span = r.uniform(22., 38.)*scale_lot*(1.22 if redevelopment else 1.)
        setback = r.uniform(.64, .95)
        row = max(4, storeys+r.randint(-3, 2))
        for start, end in _intervals(r, x0, x1, span):
            w, d = (end-start)*r.uniform(.71, .99), (right-left)*setback
            if min(w, d) < 7. or r.random() < .094:
                continue
            x = .5*(end+start)+(end-start-w)*r.uniform(-.45, .45)
            y = .5*(left+right)+(right-left-d)*r.uniform(-.42, .42)
            if turn:
                w, d, x, y = d, w, y, x
            if -2970 < y < -90. and abs(x-city._artery_x(y)) < w*.5+d*.23+13.:
                continue
            tall = min(w, d) > 16. and r.random() < (.55 if redevelopment else .082)
            h = 3.3*(r.randint(9, 26) if tall else max(3, row+r.randint(-1, 2)))
            style = r.randrange(3) if tall else r.choice((0, 0, 0, 1))
            lamp = scale(r.choice(LED), min(1.56, block_light*r.lognormvariate(-.31, .74)))
            roof = scale(r.choice((STEEL, STEEL, CONCRETE, TILES, COPPER)), r.uniform(.41, 1.32))
            b.facade(x, y, 0., w, d, h, style, lamp, roof, r.uniform(2.31, 4.18), 3.3)
            if r.random() < .68:
                city._district_lights(b, x, y, w, d, h, near, far, tall)
            _roofline(b, r, x, y, w, d, h, lamp, tall, near)
            if near and r.random() < .063:
                shop_lights(b, x, y, w, d, 4., True)


def blocks(batch, grid):
    lots, _ = _plan(*map(tuple, grid))
    for (xa, wa), (ya, da), (xb, wb), (yb, db) in lots:
        x0, y0, x1, y1 = xa+wa*.58, ya+da*.58, xb-wb*.58, yb-db*.58
        x, y = .5*(x0+x1), .5*(y0+y1)
        dist = hypot(x, y)
        if dist > 3510 or city._topography(x, y) > 23.:
            continue
        if abs(y-(2210.-.13*x+124.*sin(x/290.))) < 110.:
            continue
        r = Random(int(411*x+7417*y))
        # Office precincts, pockets of parkland and quieter blocks outside
        # the inner avenues use the existing building and landscape families.
        office = dist < 880. and y > -92. and x > -985.
        if r.random() < (.71 if office else .14):
            city._cell(batch, x0, y0, x1, y1)
        else:
            _terraces(batch, x0, y0, x1, y1, dist, r)
