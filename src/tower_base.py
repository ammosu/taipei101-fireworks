"""Lobby, maintenance bands and lower curtain-wall relief."""
from math import pi

from tower_ornament import bezier, gilt_line, pendant


def radius(z):
    """The frame continues behind the mechanical casing on the last floor."""
    return 32.9 - 8.4*z/113.4


def louvres(b, p, lo, hi, first, last):
    """A sloping louvre screen divided into vertical bays. Boundaries are
    specified by the window grid rather than a fixed offset in metres.
    """
    def at(z, i, offset):
        r = radius(min(z, 113.4))
        return ((i-16.5)*r/16.5, -r-offset, z)
    b.quad(p.shadow, at(lo, first, .141), at(lo, last, .141),
           at(hi, last, .141), at(hi, first, .141))
    for i in range(first, last+1):
        b.beam(p.frame, at(lo, i, .197), at(hi, i, .197), .085, .114)
    n = int((hi-lo)/.206)
    for i in range(n):
        z = lo+(i+.5)*(hi-lo)/n
        b.beam(p.grate, at(z, first, .237), at(z, last, .237), .123, .059)
    for z in (lo, (lo+hi)/2, hi):
        b.beam(p.frame, at(z, first, .213), at(z, last, .213), .167, .115)


def corner_seal(b, p):
    """A folded double cloud caps the shorter side of each grille."""
    profile = bezier((0, 2.41),
        ((1.45, 1.87), (2.37, .94), (2.16, -.45)),
        ((2.03, -1.39), (1.02, -1.59), (0, -1.05)))
    for sign in (1, -1):
        outline = [(u*sign, h) for u, h in profile]
        b.plate(p.rail, outline, .127, .286)
        line = bezier((.05, 1.91),
            ((1.67, 1.06), (1.71, -.37), (.84, -.38)),
            ((.26, -.38), (.27, .53), (.75, .51)),
            ((1.1, .55), (1.02, .14), (.86, .13)))
        gilt_line(b, p.shadow, [(x*sign, z) for x, z in line], .126, -.161)
        lower = bezier((.06, -.85),
            ((1.93, .47), (2.25, -2.24), (1.25, -2.34)),
            ((.46, -2.43), (.16, -2.19), (.06, -2.04)))
        b.plate(p.rail, [(u*sign, h) for u, h in lower], -.134, .152)
        line = bezier((.09, -1.07),
            ((1.08, -.23), (1.94, -1.25), (1.14, -1.67)),
            ((.82, -1.84), (.54, -1.42), (.87, -1.35)))
        gilt_line(b, p.shadow, [(x*sign, z) for x, z in line], .131, -.289)


def portal(b, p):
    """Curtain-wall inset, two-storey entry doors, canopy and stone panels."""
    for i in range(3):
        b.box(p.roof, 0, -32.5, .13+.26*i, 25.-2*i, 10.-2*i, .26)
    b.box(p.frame, 0, -32.29, 11.64, 17.9, 2.62, 21.9)
    for i in range(-7, 7):
        x = (i+.5)*1.18
        b.box(p.glass, x, -33.702, 5.81, 1.157, .213, 10.09)
        b.box(p.rail, i*1.18, -33.813, 5.81, .057, .193, 10.18)
        for z in (2.95, 6.77, 9.67):
            b.box(p.frame, x, -33.824, z, 1.174, .173, .091)
    for i in range(-4, 4):
        x = (i+.5)*1.53
        b.box(p.inlay, x, -33.91, 2.95, 1.39, .148, 4.25)
        b.box(p.frame, x-.66, -34., 2.89, .106, .13, 4.21)
        b.box(p.rail, x+.41, -34., 2.7, .06, .23, 1.36)
    for x in (-8.54, 8.54):
        b.box(p.rail, x, -33.7, 6.03, .78, 1.21, 10.72)
    # The upper hood and lower glass canopy cast two distinct shadows.
    b.box(p.grate, 0, -35.57, 6.03, 17.95, 5.26, .39)
    for i in range(-8, 9):
        b.box(p.rail, i, -35.72, 6.26, .093, 5.31, .16)
    b.box(p.silver, 0, -34., 22.82, 18.36, 6.26, .39)
    b.box(p.shadow, 0, -34., 22.53, 18.21, 6.02, .192)
    for i in range(-5, 5):
        for j in range(7):
            b.box(p.rail, (i+.5)*1.784, -33.649, 11.87+1.614*j, 1.767, .103, 1.586)
    for sign in (-1, 1):
        for i in range(12):
            def point(u):
                return sign*(2.16+6.77*u), -33.78, 19.2+1.33*(2*u-u*u)
            b.beam(p.silver, point(i/12), point((i+1)/12), .21, .26)
    with b.local(0, -34.14, 19.21, scale=.784):
        pendant(b, p)


def lower_details(b, p):
    b.side = 0
    b.box(p.grate, 0, 0, 115., 49., 49., 3.22)
    b.box(p.roof, 0, 0, .127, 66.12, 66.12, .254)
    for side in range(4):
        b.side = side
        if side in (0, 1):
            portal(b, p)
        for z in (25.18, 25.45, 25.72, 25.99):
            r = radius(z)
            b.box(p.frame, 0, -r-.16, z, 2*r, .286, .134)
        # Office bay edges and deep central spandrels.
        for level in range(7, 25):
            z = 37.8+4.2*(level-7)
            width = radius(z)*26/33
            for offset, mat in ((-.29, p.rail), (.29, p.frame)):
                b.box(mat, 0, -radius(z+offset)-.184, z+offset, width, .237, .381)
        for lo in (37.8, 79.8):
            for first, last in ((6, 8), (10, 23), (25, 27)):
                louvres(b, p, lo+.43, lo+7.97, first, last)
            z = lo+4.2
            r = radius(z)
            for sign in (-1, 1):
                x = 27*r/33*sign
                b.box(p.shadow, x, -r-.174, z, 12*r/33, .218, .806)
                b.box(p.frame, x, -r-.281, z+.19, 12*r/33, .226, .34)
                b.box(p.rail, x, -r-.277, z-.31, 12*r/33, .214, .073)
            with b.local(r+.409, -r-.409, z, pi/4):
                start = len(b.verts)
                corner_seal(b, p)
                # Wrap the two leaves around the corner and lean them back
                # against the tapered curtain wall, continuing its slope.
                b.verts[start:] = [(.707107*u, v+.707107*abs(u)+.10476*h, h)
                                   for u,v,h in b.verts[start:]]
                b.beam(p.shadow,(0,-.427,-2.12),(0,.024,2.19),.038,.035)
        # This is the break in the inward taper. Make the two halves
        # separately to keep the metal slats clear of the backing plate.
        louvres(b, p, 109.31, 113.40, 0, 33)
        louvres(b, p, 113.40, 116.78, 0, 33)
        b.box(p.rail, 0, -radius(113.4)-.266, 113.4, 49.13, .248, .183)
