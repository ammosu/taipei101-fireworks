"""Mesh primitives for the tower in a right-handed, metre-scale frame."""
from math import pi, sin, cos
from contextlib import contextmanager
import bpy
from mathutils import Vector


def turn(v, side):
    """Quarter-turn of a south-facing detail to one of the other faces."""
    x, y, z = v
    if side == 0:
        return v
    if side == 1:
        return (-y, x, z)
    if side == 2:
        return (-x, -y, z)
    return (y, -x, z)


class Part:
    """Batch surface and solid primitives without hundreds of Blender objects."""
    def __init__(self, name, collection):
        self.name = name
        self.collection = collection
        self.side = 0
        self.verts, self.faces, self.indices = [], [], []
        self.mats = {}

    def add(self, points, faces, mat):
        off = len(self.verts)
        if self.side:
            self.verts.extend(turn(v, self.side) for v in points)
        else:
            self.verts.extend(points)
        self.faces.extend(tuple(off+i for i in f) for f in faces)
        self.indices.extend([self.mats.setdefault(mat, len(self.mats))] * len(faces))

    @contextmanager
    def local(self, x, y, z, angle=0., scale=1.):
        """Build an ornament in a local frame then map it onto this face."""
        start = len(self.verts)
        side, self.side = self.side, 0
        try:
            yield
        finally:
            self.side = side
            a, c = scale*cos(angle), scale*sin(angle)
            self.verts[start:] = [turn((x+a*u-c*v, y+c*u+a*v, z+scale*w), side)
                                  for u, v, w in self.verts[start:]]

    def quad(self, mat, *v):
        self.add(v, ((0, 1, 2, 3),), mat)

    def prism(self, mat, lo, hi):
        """Extrude a CCW ring along its normal, end profiles may differ."""
        n = len(lo)
        faces = [(i, (i+1)%n, n+(i+1)%n, n+i) for i in range(n)]
        faces += [tuple(reversed(range(n))), tuple(range(n, 2*n))]
        self.add(lo+hi, faces, mat)

    def loft(self, mat, rings):
        """Cap and join successive profile rings, retaining bevel edges."""
        n = len(rings[0])
        faces = [tuple(reversed(range(n)))]
        for j in range(len(rings)-1):
            a = n*j
            for i in range(n):
                p, q = a+i, a+(i+1)%n
                faces.append((p, q, q+n, p+n))
        end = n*len(rings)
        faces.append(tuple(range(end-n, end)))
        self.add([v for ring in rings for v in ring], faces, mat)

    def box(self, mat, x, y, z, w, d, h):
        self.prism(mat, square(w/2, d/2, z-h/2, x, y), square(w/2, d/2, z+h/2, x, y))

    def beam(self, mat, p0, p1, width, depth=None):
        """A straight solid with rectangular cross-section, local x across."""
        p0, p1 = Vector(p0), Vector(p1)
        w = (p1-p0).normalized()
        ref = (0, 0, 1) if abs(w.z) < .9 else (0, 1, 0)
        u = w.cross(ref).normalized()
        v = w.cross(u)
        u *= width/2
        v *= (depth or width)/2
        ring = (-u-v, u-v, u+v, -u+v)
        self.prism(mat, [tuple(p0+d) for d in ring], [tuple(p1+d) for d in ring])

    def plate(self, mat, outline, y, depth, bevel=0.):
        """Extrude a closed profile in the XZ plane towards the street."""
        area = sum(a[0]*b[1]-a[1]*b[0] for a, b in zip(outline, outline[1:]+outline[:1]))
        if area < 0:
            outline = outline[::-1]
        if not bevel:
            self.prism(mat, [(u, y, v) for u, v in outline], [(u, y-depth, v) for u, v in outline])
            return
        # Relief ornaments are nearly oval. Shrinking their last profile
        # adds a shallow bevel which can catch very small grazing highlights.
        cx = sum(x for x, z in outline)/len(outline)
        cz = sum(z for x, z in outline)/len(outline)
        radius = max(abs(x-cx) for x, z in outline)
        scale = 1-min(bevel/radius, .18)
        drop = min(bevel, .75*depth)
        self.loft(mat, [
            [(u, y, v) for u, v in outline],
            [(u, y-depth+drop, v) for u, v in outline],
            [(cx+(u-cx)*scale, y-depth, cz+(v-cz)*scale) for u, v in outline]])

    def cylinder(self, mat, radius, z, top, taper=None, n=48, x=0., y=0.):
        if taper is None:
            taper = radius
        vectors = [(cos(i*2*pi/n), sin(i*2*pi/n)) for i in range(n)]
        self.prism(mat, [(x+radius*u, y+radius*v, z) for u, v in vectors],
                        [(x+taper*u, y+taper*v, top) for u, v in vectors])

    def disc(self, mat, x, y, z, r, depth, n=48):
        bevel = min(.044, depth*.37, r*.19)
        xy = [(cos(i*2*pi/n), sin(i*2*pi/n)) for i in range(n)]
        rings = [(r, y), (r, y-depth+bevel), (r-bevel, y-depth)]
        self.loft(mat, [[(x+u*radius, v0, z+v*radius) for u, v in xy] for radius, v0 in rings])

    def commit(self):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.verts, [], self.faces)
        for mat in self.mats:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", self.indices)
        mesh.update()
        obj = bpy.data.objects.new(self.name, mesh)
        self.collection.objects.link(obj)
        return obj


def square(rx, ry, z, x=0, y=0):
    return [(x-rx, y-ry, z), (x+rx, y-ry, z), (x+rx, y+ry, z), (x-rx, y+ry, z)]


def plan(r, notch, z):
    """CCW outer perimeter, including the four pairs of wind notches."""
    if not notch:
        return square(r, r, z)
    a, b = r-2*notch, r-notch
    quarter = [(-a, -r, z), (a, -r, z), (a, -b, z), (b, -b, z), (b, -a, z)]
    return [turn(p, side) for side in range(4) for p in quarter]
