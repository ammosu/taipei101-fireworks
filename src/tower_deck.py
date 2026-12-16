"""The setbacks between bamboo sections.

Elevations are relative to the crest of the outer parapet. The maintenance
walk is lower than the crest and has its own drainage and handling rails.
"""
import random

from tower_geometry import plan


def light_ribbons(b, p, z, foot, rim, height):
    """Two plain dot-matrix light ribbons on the uppermost bamboo section.
    Leave the gaps open, exposing mullions and glass behind the lights.
    """
    for side in range(4):
        b.side = side
        for low in (4.19, 7.01):
            for row in range(8):
                h = low+.219*row
                y = -foot-(rim-foot)*h/height-.22
                b.box(p.grate, 0, y, z+h, 28.23, .091, .094)
                m = p.pixels[min(row, 7-row)]
                for i in range(-64, 65):
                    x = i*.218
                    d = .053
                    b.quad(m, (x-d, y-.053, z+h-d), (x+d, y-.053, z+h-d),
                             (x+d, y-.064, z+h+d), (x-d, y-.064, z+h+d))
            for i in range(-8, 9):
                y = -foot-(rim-foot)*(low+.77)/height-.15
                b.beam(p.grate, (i*1.69, y+.067, z+low-.04),
                       (i*1.69, y-.067, z+low+1.58), .076, .121)


def wing(b, p, z, r, extent, sign):
    """A pair of shallow arches shelter each deck. The middle stays low,
    so the ruyi pendant stands out in silhouette against the cove lights.
    """
    def crown(u):
        return z - .72 + 2.76*u - 2.33*u*u

    # Individual folded panels. Narrow seams catch the flash of the show.
    n = 12
    notch = 3.46
    for i in range(n):
        a, c = i/n, (i+1)/n
        x0 = sign*(notch + (extent-notch)*a)
        x1 = sign*(notch + (extent-notch)*c)
        h0, h1 = crown(a), crown(c)
        mat = p.rail if i == 0 else p.spandrel
        b.plate(mat, [(x0, z-1.78), (x1, z-1.78), (x1, h1), (x0, h0)], -r+.09, .19)
        b.box(p.frame, x0, -r-.103, (z-1.78+h0)/2, .071, .097, h0-z+1.78)
        for mat, dy, dep, lower, upper in (
                (p.shadow, .11, .29, -.27, -.13),
                (p.rail, .10, .39, -.13, .095),
                (p.accent, -.27, .051, -.026, .042),
                (p.silver, .12, .48, .085, .14)):
            b.plate(mat, [(x0, h0+lower), (x1, h1+lower), (x1, h1+upper), (x0, h0+upper)],
                    -r+dy, dep)
    b.box(p.rail, extent*sign, -r-.065, z-1.01, .19, .28, 1.72)
    b.box(p.rail, notch*sign, -r-.093, z-1.035, .17, .38, 1.12)


def equipment(b, p, x, y, z):
    """Dark banks of stage equipment on silver sill plates, with small
    access lights on their backs. Align these accents with the shot cues.
    """
    b.box(p.grate, x, y+.34, z-.38, 1.28, .89, .86)
    b.box(p.rail, x, y+.27, z+.056, 1.43, 1.13, .092)
    b.box(p.shadow, x, y+.17, z+.218, 1.12, .78, .28)
    for u in (-.46, -.16, .16, .46):
        b.box(p.grate, x+u, y+.166, z+.338, .24, .65, .096)
    for u in (-.49, .49):
        b.box(p.frame, x+u, y+.44, z-.114, .068, .84, .798)
    b.box(p.cove, x, y+.566, z+.185, .35, .046, .079)


def maintenance(b, p, z, r, rng, upper):
    """Modular walkway, guard rails, recessed light banks and service boxes."""
    # Most of this disappears from street level. It matters to a diving camera.
    back, front = -r+(3.55 if upper else 1.47), -r+.24
    for i in range(-14, 15):
        x = i*1.48
        material = rng.choice((p.roof, p.roof, p.grate, p.shadow))
        b.box(material, x, (back+front)/2, z-.868, 1.434, back-front, .078)
    for y in (back-.23, back-.43, front+.28, front+.59):
        b.box(p.frame, 0, y, z-.80, 42.42, .065, .091)
    for i in (-1, 1):
        # Open-grid channel at the outside edge.
        for j in range(4):
            b.box(p.grate, 10.7*i, front+.82+.093*j, z-.79, 21.38, .046, .107)
        x0, x1 = 3.51*i, 21.46*i
        for h in (.18, .89):
            b.beam(p.rail, (x0, front+.16, z-.81+h), (x1, front+.16, z-.81+h), .037, .067)
        for j in range(13):
            b.box(p.frame, (3.55+1.49*j)*i, front+.16, z-.34, .057, .067, .974)
        # Pairs of practical lamps wash the curtain wall near the middle.
        for j in range(3):
            x = i*(.77+1.6*j)
            b.box(p.shadow, x, front+.90, z-.47, .67, .40, .23)
            b.box(p.pearl, x, front+.95, z-.338, .57, .32, .048)
            b.box(p.frame, x, front+.89, z-.69, .33, .21, .29)
        sites = (3.75, 5.55, 10.85, 16.40, 17.96) if upper else (16.4,)
        for x in sites:
            equipment(b, p, i*x, -r+.15, z)
        if not upper:
            continue
        # Recessed step lights and a maintenance gate at the far end.
        for x in (7.53, 14.09, 20.3):
            b.box(p.grate, x*i, back-.2, z-.34, .54, .41, .95)
            b.box(p.cove, x*i, back-.26, z+.153, .38, .24, .047)
        for x in (18.71, 20.63):
            b.box(p.frame, i*x, front+1.82, z+.24, .093, .146, 2.13)
        b.box(p.grate, i*19.67, front+1.82, z+1.26, 2.04, .161, .156)
        b.beam(p.frame, (18.71*i, front+1.82, z-.71),
               (20.63*i, front+1.82, z+1.26), .075)
        for j in range(rng.randrange(2, 6)):
            x = rng.uniform(7.1, 20.1)*i
            y = back-rng.uniform(.54, 1.37)
            h = rng.uniform(.33, .81)
            b.box(p.grate, x, y, z-.81+h*.5, .89, .65, h)
            b.box(p.frame, x, y, z-.8+h, .94, .69, .047)


def ledge(b, p, z, r, notch):
    rng = random.Random(round(10*z))
    b.side = 0
    extent = r-2*notch
    for offset, low, high, mat in (
        (-.14, -1.81, -1.26, p.shadow), (-.08, -1.27, -.91, p.frame),
        (-.018, -.91, -.84, p.grate)):
        b.prism(mat, plan(r+offset, notch, z+low), plan(r+offset, notch, z+high))
    for side in range(4):
        b.side = side
        maintenance(b, p, z, r, rng, notch > 0)
        if not notch:
            b.box(p.frame, r-.38, -r+.38, z-.25, .91, .91, 1.015)
            b.box(p.grate, r-.38, -r+.38, z+.302, .87, .87, .16)
            continue
        for sign in (-1, 1):
            wing(b, p, z, r, extent, sign)
        # The small shoulder around the notches has a second, lower rim.
        u = r-notch
        for x, y, w, d in ((extent, -r+notch/2, .29, notch),
                        (u-notch/2, -u, notch, .29),
                        (u, -u+notch/2, .29, notch),
                        (r-notch/2, -extent, notch, .29)):
            b.box(p.frame, x, y, z-1.035, w, d, 1.08)
            b.box(p.rail, x, y, z-.419, w+.1, d+.1, .16)
        b.box(p.shadow, u-.44, -u+.44, z-.482, 1.49, 1.49, .73)
        b.box(p.rail, u-.57, -u+.57, z-.094, 1.46, 1.46, .15)
        b.box(p.grate, u-.08, -u+.08, z+.216, 1.02, 1.02, .314)
        b.box(p.frame, u-1.08, -u+1.08, z+.127, .18, .18, .46)
        b.cylinder(p.red, .152, z+.34, z+.773, n=10, x=u-1.08, y=-u+1.08)
