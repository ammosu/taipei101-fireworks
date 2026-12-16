"""Observation terrace, lantern, louvred penthouse and 508 m pinnacle."""
from math import cos, pi, sin
from random import Random

from tower_geometry import square
from tower_ornament import corner_scroll, pendant


def terrace(b, p):
    """90F–91F. A sequence of splayed shoulders, service galleries, and
    open screens break up the junction of the two main tower widths.
    """
    b.side = 0
    b.box(p.grate, 0, 0, 387.93, 36.4, 36.4, 4.83)
    b.box(p.roof, 0, 0, 390.42, 37.8, 37.8, .36)
    b.box(p.glass, 0, 0, 392.26, 28.8, 28.8, 3.34)
    b.box(p.shadow, 0, 0, 394., 30.2, 30.2, .21)
    for side in range(4):
        b.side = side
        # Centre arc above the ledge, separated from the perimeter grille.
        for i in range(16):
            u, v = i/16, (i+1)/16
            def top(t):
                return 388.65+1.62*sin(pi*t)
            x0, x1 = 27*(u-.5), 27*(v-.5)
            b.plate(p.frame, [(x0, 385.57), (x1, 385.57), (x1, top(v)), (x0, top(u))], -18.2, .36)
            b.beam(p.rail, (x0, -18.6, top(u)), (x1, -18.6, top(v)), .21, .18)
            b.box(p.shadow, x0, -18.57, (385.58+top(u))/2, .042, .07, top(u)-385.58)
        for i in range(12):
            b.box(p.grate, 0, -18.66, 385.78+i*.197, 26.51, .141, .068)
        for sign in (-1, 1):
            # The perimeter rail is set back a little from the coping.
            for h in (.53, .97):
                b.box(p.frame, 9.21*sign, -18.44, 390.6+h, 18.44, .054, .052)
            for i in range(12):
                b.box(p.frame, (.75+1.58*i)*sign, -18.44, 391.08, .068, .057, .99)
            for i in range(8):
                b.box(p.glass, (.88+1.77*i)*sign, -14.43, 392.35, 1.72, .11, 3.01)
                b.box(p.rail, (.03+1.77*i)*sign, -14.5, 392.35, .076, .08, 3.10)
            # Diagonal roof trusses and their box-section chord.
            b.beam(p.rail, (8.4*sign, -14.61, 394.), (7.1*sign, -8.11, 400.4), .86, 1.18)
            b.beam(p.grate, (8.4*sign, -14.61, 394.), (7.1*sign, -8.18, 397.7), .58, .62)
            b.box(p.rail, 10.97*sign, -14.83, 393.42, 7.18, .35, .85)
            b.box(p.accent, 10.97*sign, -15.13, 393.56, 7.18, .37, .074)
        # Dark perforated-looking service screens at the terrace corners.
        x = 12.71
        for i in range(5):
            b.box(p.grate, x-2.1+1.05*i, -14.21, 396.42, .151, .16, 4.95)
            b.box(p.frame, x, -14.21, 394.49+i, 4.33, .146, .12)
            b.box(p.frame, 14.21, -x, 394.49+i, .146, 4.33, .12)
            b.box(p.grate, 14.21, -x+2.1-1.05*i, 396.42, .16, .151, 4.95)
        b.box(p.red, 14.2, -14.2, 399.03, .21, .21, .26)


def lantern(b, p):
    """Fluted glass bays below three heavier eaves and the 438 m roof."""
    rng = Random(438)
    z0, z1 = 394.1, 438.

    def radius(z):
        return 8.04 + .0554*(z-z0)

    # Band spacing records the *visible* divisions. Several mechanical
    # floors behind these bands have different structural heights.
    edges = [394.1, 397.5, 401.47, 405.44, 409.41, 413.38, 417.35, 421.32,
             425.29, 427.41, 430.94, 434.47, 438.]
    for level, (lo, hi) in enumerate(zip(edges, edges[1:])):
        r, s = radius(lo), radius(hi)
        beam = level == 8
        heavy = level >= 9
        b.side = 0
        b.prism(p.shadow, square(r-.22, r-.22, lo), square(s-.22, s-.22, hi))
        # Three ledges of different widths, with only the very outer tip lit.
        reach = 1.09 if heavy else .55
        for i in range(3):
            z = hi-1.17+i*.42
            extent = s+reach*(.75+.125*i)
            b.box(p.frame, 0, 0, z, 2*extent, 2*extent, .139)
            if i == 2 and heavy:
                b.box(p.border, 0, 0, z+.093, 2*extent-.059, 2*extent-.059, .062)
        for side in range(4):
            b.side = side
            def sash(x, z, offset=0):
                return (x*radius(z)/6, -radius(z)-offset, z)
            top = hi-1.183
            for i in range(-6, 6):
                pane = p.glass
                if 0 < level < 8 and (i not in (-6, 5) or rng.random() < .5):
                    pane = rng.choice(p.lantern)
                    if rng.random() < .067:
                        pane = p.glass
                if p.night and heavy and rng.random() < .38:
                    pane = rng.choice(p.office)[rng.randint(2, 4)]
                if beam:
                    pane = p.frame
                b.quad(pane, sash(i, lo), sash(i+1, lo), sash(i+1, top), sash(i, top))
                b.quad(p.spandrel, sash(i, top), sash(i+1, top), sash(i+1, hi), sash(i, hi))
                b.beam(p.frame, sash(i, lo, .028), sash(i, hi, .028), .085, .112)
            b.beam(p.frame, sash(-6, (lo+top)/2, .057), sash(6, (lo+top)/2, .057), .114, .082)
            if 0 < level < 8:
                # Slender paired horizontal trims, interrupted by a narrow
                # central service bay. Every second level has dark louvres.
                for h in (.31, .63):
                    z = lo+h*(top-lo)
                    for sign in (-1, 1):
                        b.beam(p.frame, sash(1.02*sign, z, .056),
                               sash(5.98*sign, z, .056), .063, .069)
            if level == 9:
                for first, last in [(-3., -.96), (.96, 3.)]:
                    b.quad(p.grate, sash(first,lo,.09), sash(last,lo,.09),
                           sash(last,top,.09), sash(first,top,.09))
                    for j in range(8):
                        z = lo+(top-lo)*(j+.5)/8
                        b.beam(p.frame,sash(first,z,.13),sash(last,z,.13),.089,.072)
            if level < 9:
                b.beam(p.grate, sash(-5.9, lo, .042), sash(-5.9, hi, .042), .36, .21)
            if level in (1, 3, 5, 7):
                b.box(p.shadow, 0, -s+.02, hi-1.11, 3.96, .36, 1.49)
                for k in range(6):
                    b.box(p.frame, 0, -s-.211, hi-1.73+k*.234, 3.9, .14, .074)
            if beam:
                # Flared aluminium cornice with a shallow scallop.
                for sign in (-1, 1):
                    for i in range(14):
                        x0, x1 = sign*10.*i/14, sign*10.*(i+1)/14
                        u, v = i/14, (i+1)/14
                        b.plate(p.rail, [(x0, lo-.42), (x1, lo-.42),
                              (x1, lo+.51+1.56*v), (x0, lo+.51+1.56*u)], -s-.05, .19)
                        b.box(p.grate, x0, -s-.225, lo+.045+.78*u, .028, .057, .93+1.56*u)
                for k in range(11):
                    length = max(2., 20.*(1-k/10))
                    for sign in (-1, 1):
                        b.box(p.frame, (10.-.25*length)*sign, -s-.29, lo-.26+k*.218, length*.5, .095, .053)
                with b.local(0, -s-.98, lo+.46, scale=.712):
                    pendant(b, p)
                with b.local(s-.13, -s+.13, lo+1.81, -pi/4, .787):
                    corner_scroll(b, p)
    b.side = 0
    b.box(p.roof, 0, 0, z1-.095, 21.27, 21.27, .19)
    for side in range(4):
        b.side = side
        for h in (.51, 1.02):
            b.box(p.rail, 0, -10.38, z1+h, 20.76, .067, .059)
        for i in range(16):
            x = i*1.2975-10.38
            b.box(p.frame, x, -10.38, z1+.503, .08, .071, 1.05)
            b.box(p.pearl, x+.65, -10.36, z1+.17, .44, .196, .133)


def penthouse(b, p):
    """Louvred base and the stacked circular fins under the mast."""
    b.side = 0
    # A structural cap at 448 m. The outer mechanical screens and platform
    # continue higher. Their dimensions are fitted to the telephoto photograph.
    b.box(p.rail, 0, 0, 443., 9.68, 9.68, 10.)
    b.box(p.frame, 0, 0, 449.78, 9.67, 9.67, 3.56)
    for i in range(19):
        b.box(p.frame, 0, 0, 438.44+i*.726, 10.66, 10.66, .095)
    for side in range(4):
        b.side = side
        b.box(p.shadow, 0, -4.84, 445.39, 4.21, .53, 2.39)
        for j in range(12):
            b.box(p.grate, 0, -5.14, 444.39+j*.185, 4.26, .061, .053)
        for j in range(8):
            b.box(p.grate, 1.38*j-4.83, -4.86, 444.74, .052, .049, 13.46)
        b.box(p.rail, 3.61, -3.61, 452.63, 1.13, 1.13, 2.18)
        for i in range(6):
            b.box(p.grate, 3.61, -3.61, 451.71+.344*i, 1.18, 1.18, .044)
    b.side = 0
    b.cylinder(p.grate, 3.68, 451.5, 457.09, 7.55, 64)
    for i in range(8):
        r = 3.83+4.19*sin(.5*pi*(i+1)/8)
        z = 452.18 + i*.684
        b.cylinder(p.silver, r, z, z+.112, n=64)
        b.cylinder(p.cove, r-.032, z+.112, z+.143, n=64)
    b.cylinder(p.roof, 7.72, 456.96, 457.16, n=64)
    for i in range(36):
        a, c = 2*pi*i/36, 2*pi*(i+1)/36
        x, y = 7.49*cos(a), 7.49*sin(a)
        b.cylinder(p.rail, .043, 457.14, 457.83, n=6, x=x, y=y)
        b.beam(p.frame, (x,y,457.83), (7.49*cos(c),7.49*sin(c),457.83), .072)
    b.cylinder(p.rail,.046,457.1,459.24,n=8,x=3.8,y=3.2)
    b.box(p.frame,3.8,3.2,459.19,.65,.087,.081)
    for i in range(20):
        a = 2*pi*i/20
        b.cylinder(p.pearl, .18, 457.15, 457.49, n=8, x=4.11*cos(a), y=4.11*sin(a))


def spire(b, p):
    """Tapered square shaft and the nine round balconies of the beacon."""
    b.side = 0
    def radius(z):
        return 2.20-.97*(z-457.16)/48.
    zs = [457.16+i*1.52 for i in range(20)]+[486.04+i*2. for i in range(1, 10)]
    for i, (lo, hi) in enumerate(zip(zs, zs[1:])):
        r, s = radius(lo), radius(hi)
        shade = p.mast[min(len(p.mast)-1, i//2)] if i < 19 else p.amber
        b.side = 0
        b.prism(shade, square(r, r, lo), square(s, s, hi))
        b.box(p.shadow, 0, 0, lo+.046, 2*r+.09, 2*r+.09, .092)
        for side in range(4):
            b.side = side
            for offset in (-1., 0.):
                b.beam(p.shadow, (r*offset, -r, lo), (s*offset, -s, hi), .084, .071)
        b.side = 0
        if i >= 19:
            b.cylinder(p.frame, 2.45, lo, lo+.33, n=48)
            b.cylinder(p.silver, 2.48, lo+.33, lo+.43, n=48)
            for j in range(16):
                a, c = 2*pi*j/16, 2*pi*(j+1)/16
                x, y = 2.34*cos(a), 2.34*sin(a)
                b.cylinder(p.frame, .039, lo+.43, lo+1.20, n=6, x=x, y=y)
                b.beam(p.rail,(x,y,lo+1.19),(2.34*cos(c),2.34*sin(c),lo+1.19),.056)
                if j%2 == 0:
                    b.cylinder(p.grate, .133, lo+.42, lo+.73, n=8, x=x, y=y)
                    b.cylinder(p.amber, .109, lo+.73, lo+.83, n=8, x=x, y=y)
            # One face carries a narrow maintenance ladder.
            for k in range(5):
                b.box(p.frame, .12, -r-.16, lo+.52+k*.35, .69, .076, .054)
            for u in (-.22,.46):
                b.beam(p.rail, (u,-r-.14,lo+.4),(u,-s-.14,hi),.061)
    b.cylinder(p.frame, 1.83, zs[-1], 505.11, n=32)
    b.cylinder(p.rail, 2.13, 505.11, 505.31, n=32)
    b.cylinder(p.frame, 1.37, 505.31, 506.03, n=32)
    b.cylinder(p.rail, 1.15, 506.01, 506.93, n=24)
    for i in range(5):
        a, c = i*pi/10, (i+1)*pi/10
        b.cylinder(p.tip, 1.02*cos(a), 506.89+.84*sin(a), 506.89+.84*sin(c),
                   max(.04, 1.02*cos(c)), 24)
    b.cylinder(p.rail, .055, 507.67, 508., n=8)


def crown(b, p):
    terrace(b, p)
    lantern(b, p)
    penthouse(b, p)
    spire(b, p)
