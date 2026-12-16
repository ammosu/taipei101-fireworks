"""Measured by eye from street and telephoto views. Bronze relief, inlaid
scrolls, and polished aluminium share a small number of reusable profiles.
"""
from math import cos, pi, sin, sqrt


def bezier(start, *segments, steps=7):
    """Concatenate cubic arcs. Each segment is (handle A, handle B, end)."""
    pts = [start]
    for a, b, c in segments:
        origin = pts[-1]
        for i in range(1, steps+1):
            u, v = i/steps, 1-i/steps
            pts.append(tuple(v**3*o+3*v*v*u*x+3*v*u*u*y+u**3*z
                             for o, x, y, z in zip(origin, a, b, c)))
    return pts


def gilt_line(b, mat, points, width, y):
    """A tapered inlay with sloping edges that also reads in a clay view."""
    mesh = []
    faces = []
    for i, (x, z) in enumerate(points):
        x0, z0 = points[max(i-1, 0)]
        x1, z1 = points[min(i+1, len(points)-1)]
        dx, dz = x1-x0, z1-z0
        w = width*(1-.61*i/len(points))/(2*sqrt(dx*dx+dz*dz))
        for side, lift in ((1., 0.), (.74, .032), (-.74, .032), (-1., 0.)):
            mesh.append((x+side*dz*w, y+(lift if y > 0 else -lift), z-side*dx*w))
        if i:
            for j in range(3):
                k = 4*i+j
                f = (k-4, k, k+1, k-3)
                faces.append(f[::-1] if y > 0 else f)
    b.add(mesh, faces, mat)


def head(b, p):
    """Symmetric lingzhi-cloud motif. Keep the dipped lower middle open."""
    half = bezier((0, 1.64),
        ((1.51, 1.54), (2.51, .55), (2.52, -.47)),
        ((2.55, -1.68), (1.16, -1.91), (0, -1.17)), steps=12)
    silhouette = half + [(-x, z) for x, z in reversed(half[1:-1])]
    for m, s, y, d in ((p.frame, .98, .81, .51), (p.silver, 1., .30, .31),
                    (p.shadow, .96, -.01, .028), (p.rail, .93, -.038, .045)):
        b.plate(m, [(x*s, z*s) for x, z in silhouette], y, d, bevel=.059)

    curl = bezier((.12, -.84),
        ((1.27, -1.84), (2.00, -1.22), (1.99, -.48)),
        ((2.04, .72), (.48, 1.04), (.47, .03)),
        ((.45, -.68), (1.30, -.52), (1.17, -.03)),
        ((1.12, .085), (.95, .09), (.93, -.15)))
    cap = bezier((-.82, .75), ((-.18, 1.53), (.21, 1.53), (.82, .75)), steps=13)
    gilt_line(b, p.shadow, cap, .105, -.086)
    for sign in (-1, 1):
        path = [(sign*x, z) for x, z in curl]
        gilt_line(b, p.shadow, path, .225, -.086)
        gilt_line(b, p.silver, path, .067, -.089)
    for mat, r, y, d in ((p.frame, .62, -.063, .085), (p.silver, .54, -.148, .16),
                      (p.shadow, .41, -.308, .033), (p.rail, .36, -.341, .094)):
        b.disc(mat, 0, y, -.96, r, d, n=28)


def pendant(b, p):
    head(b, p)
    # The pin behind the drop crosses the horizontal floor transom.
    b.box(p.frame, 0, 1.08, -2.75, .56, 1.24, 5.24)
    for mat, w, y, d in ((p.silver, .344, .52, .49), (p.frame, .226, .03, .052),
                      (p.rail, .184, -.022, .035)):
        b.plate(mat, [(-w, -1.09), (w, -1.09), (w*.58, -5.19), (-w*.58, -5.19)], y, d)
    for mat, r, y, d in ((p.frame, 1.04, 1.72, 1.53), (p.silver, 1.1, .19, .19),
                      (p.frame, .931, 0, .027), (p.rail, .859, -.027, .067),
                      (p.shadow, .565, -.094, .082), (p.silver, .508, -.176, .21),
                      (p.rail, .391, -.386, .057)):
        b.disc(mat, 0, y, -5.17, r, d, n=32)


def corner_scroll(b, p):
    """The corner ruyi is seen in profile. It is a projecting fin with
    scrollwork on both broad faces, set at 45 degrees to the curtain wall.
    """
    outer = bezier((1.39, -1.52),
        ((2.78, -2.12), (3.21, -4.55), (1.87, -4.60)),
        ((1.49, -4.60), (1.29, -4.39), (1.21, -4.15)), steps=30)
    outline = [(-.39, 0), (2.21, 0)] + outer + [(1.62, -6.11), (-.9, -6.11)]
    b.plate(p.frame, outline, .666, 1.332)
    inset = [(.59+(x-.59)*.949, -3.+(z+3.)*.971) for x, z in outline]
    curl = bezier((2.21, -4.39),
        ((1.60, -4.72), (1.02, -4.03), (1.43, -3.72)),
        ((1.73, -3.48), (2.14, -3.78), (1.95, -4.01)),
        ((1.86, -4.12), (1.63, -4.04), (1.73, -3.89)))
    for side in (-1, 1):
        b.plate(p.rail, inset, .016+.681*side, .032)
        gilt_line(b, p.shadow, curl, .103, .705*side)
        b.disc(p.silver, 1.73, .03+.711*side, -3.89, .108, .063, n=14)
    for i in range(4):
        b.box(p.silver, .94-.1*i, 0, .061-.155*i, 2.83-.21*i, 1.51, .08)
    b.box(p.grate, .37, 0, -6.086, 2.61, 1.43, .147)


def ornaments(b, p, z):
    for side in range(4):
        b.side = side
        with b.local(0, -27.51, z-.67):
            pendant(b, p)
        with b.local(24.04, -24.04, z+.19, -pi/4):
            corner_scroll(b, p)


def coin(b, p, z):
    """Recessed glazed medallion in a jointed drum with turned metal rims."""
    n = 120
    def vertex(i, r, d):
        a = 2*pi*i/n
        return (r*cos(a), -d, z+r*sin(a))
    def skin(mat, r0, d0, r1, d1):
        v = [vertex(i, r0, d0) for i in range(n)]+[vertex(i, r1, d1) for i in range(n)]
        faces = [(i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n)]
        b.add(v, faces, mat)
    # A narrow seam separates each course of the steel cladding.
    skin(p.shadow, 7.28, 23., 7.28, 29.95)
    for d0, d1 in ((23.55, 25.97), (26.02, 27.73), (27.78, 29.56)):
        skin(p.frame, 7.323, d0, 7.323, d1)
    for i in range(0, n, 5):
        b.quad(p.shadow, vertex(i, 7.334, 23.55), vertex(i+.144, 7.334, 23.55),
               vertex(i+.144, 7.334, 29.57), vertex(i, 7.334, 29.57))
    # Metallic reveal: outer bead, subtle practical, return into the recess.
    skin(p.shadow, 7.34, 29.57, 7.34, 29.70)
    skin(p.rail, 7.34, 29.70, 7.38, 29.89)
    skin(p.silver, 7.38, 29.89, 7.29, 29.99)
    skin(p.rail, 7.29, 29.99, 6.84, 29.99)
    skin(p.cove, 6.84, 29.99, 6.739, 29.99)
    skin(p.silver, 6.739, 29.99, 6.65, 29.90)
    skin(p.grate, 6.65, 29.90, 6.65, 29.46)
    skin(p.frame, 6.65, 29.46, 6.52, 29.44)
    b.disc(p.spandrel, 0, -29.13, z, 6.58, .293, n)
    for i in range(-4, 5):
        x = 1.49*i
        h = 2*sqrt(6.55**2-x*x)
        b.box(p.frame, x, -29.454, z, .067, .073, h)
    for i in range(-6, 7):
        dz = (i//2)*2.095 + (1.09 if i%2 else 0)
        w = 2*sqrt(6.55**2-dz*dz)
        b.box(p.frame, 0, -29.448, z+dz, w, .068, .046)
    # The "hole" is itself a smaller glazed and framed opening.
    b.box(p.shadow, 0, -29.476, z, 5.01, .115, 5.01)
    b.box(p.frame, 0, -29.534, z, 4.93, .08, 4.93)
    b.box(p.grate, 0, -29.559, z, 4.58, .039, 4.58)
    for i in range(-1, 2):
        for j in range(-1, 2):
            b.box(p.inlay, 1.488*i, -29.589, z+1.488*j, 1.436, .047, 1.439)


def medallions(b, p, z):
    for side in range(4):
        b.side = side
        coin(b, p, z)
        with b.local(24.21, -24.21, z+3.76, -pi/4):
            corner_scroll(b, p)
