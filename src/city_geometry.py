"""Shared palette, planar mesh batches and reusable primitives for Xinyi."""
from array import array
from math import cos, hypot, pi, sin
from random import Random

import bpy
import numpy as np


MATTE, GLASS, WALL, ROOF, STREET, LIGHT, CURTAIN, FOREST = range(8)
CONCRETE = (.21, .204, .19)
STEEL = (.129, .16, .18)
NIGHT = (.024, .037, .045)
TILES = (.118, .14, .146)
COPPER = (.25, .135, .094)
AMBER = (1., .54, .19)
WARM = (1., .73, .51)
IVORY = (1., .91, .77)
ICE = (.57, .86, 1.)
RED = (1., .025, .013)
LED = (AMBER, AMBER, WARM, WARM, WARM, IVORY, ICE, IVORY, IVORY)
NO_UV = (0.,) * 8


def scale(rgb, gain):
    return (rgb[0]*gain, rgb[1]*gain, rgb[2]*gain)


def quad_uv(u0, v0, u1, v1):
    return u0, v0, u1, v0, u1, v1, u0, v1


def rectangle(x, y, width, depth):
    a, b = width*.5, depth*.5
    return ((x-a, y-b), (x+a, y-b), (x+a, y+b), (x-a, y+b))


def corners(x, y, width, depth, chamfer):
    a, b, c = width*.5, depth*.5, chamfer
    return ((x-a+c, y-b), (x+a-c, y-b), (x+a, y-b+c), (x+a, y+b-c),
            (x+a-c, y+b), (x-a+c, y+b), (x-a, y+b-c), (x-a, y-b+c))


def ring(x, y, w, d, segments=16):
    return [(x+w*.5*cos(2*pi*i/segments), y+d*.5*sin(2*pi*i/segments))
            for i in range(segments)]


def rounded_tower(x, y, w, d, radius, n=5):
    """Rounded glass corners on the four sides of a rectangular tower."""
    paths = []
    for k, (dx, dy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        cx, cy = x+dx*(w*.5-radius), y+dy*(d*.5-radius)
        for i in range(n):
            a = (k+i/(n-1))*pi*.5
            paths.append((cx+radius*cos(a), cy+radius*sin(a)))
    return paths


def _warp(x, y):
    """Preserve the straight Xinyi core, then turn streets in layered waves."""
    t = np.clip((np.hypot(x, y)-615.)/1130., 0., 1.)
    t = t*t*(3.-2.*t)
    return (x+t*(75.*np.sin(y/442.+x/600.) + 25.*np.cos(x/234.) - .072*y
                 + 38.*np.sin(y/201.-x/289.)),
            y+t*(131.*np.sin(x/517.-y/934.) - 54.*np.cos(y/257.) + .047*x
                 + 39.*np.sin(y/323.+x/202.)))


class Batch:
    """Avoid thousands of Blender objects. A group has a single face tint
    attribute, UV sets and shared materials. Geometry uses independent quads.
    """
    def __init__(self, seed):
        self.rng = Random(seed)
        self.xyz = array('f')
        self.uv = array('f')
        self.rgb = array('f')
        self.mat = array('i')

    def quad(self, a, b, c, d, color, material=MATTE, uv=NO_UV):
        self.xyz.extend(a + b + c + d)
        self.rgb.extend(color)
        self.uv.extend(uv)
        self.mat.append(material)

    def deck(self, x, y, z, w, d, color, material=MATTE, uv=NO_UV):
        a, b = w*.5, d*.5
        self.quad((x-a, y-b, z), (x+a, y-b, z), (x+a, y+b, z), (x-a, y+b, z),
                  color, material, uv)

    def panel(self, p, q, z, top, color, material=MATTE, uv=NO_UV):
        self.quad((*p, z), (*q, z), (*q, top), (*p, top), color, material, uv)

    def closed(self, poly, z, color, material=MATTE):
        if len(poly) == 4:
            self.quad(*(p+(z,) for p in poly), color, material)
        else:
            # A fan of convex quads, without a central stack of duplicate points.
            for i in range(1, len(poly)-2, 2):
                self.quad(poly[0]+(z,), poly[i]+(z,), poly[i+1]+(z,), poly[i+2]+(z,),
                          color, material)

    def perimeter(self, poly, z, top, color, material=MATTE):
        for i, p in enumerate(poly):
            self.panel(poly[i-1], p, z, top, color, material)

    def block(self, x, y, z, w, d, h, color, material=MATTE):
        edge = rectangle(x, y, w, d)
        self.perimeter(edge, z, z+h, color, material)
        self.closed(edge, z+h, color, material)

    def band(self, x, y, z, w, d, h, t, color, material=MATTE):
        """Parapet, cornice or continuous illuminated handrail."""
        outer = rectangle(x, y, w, d)
        inner = rectangle(x, y, w-t*2, d-t*2)
        self.perimeter(outer, z, z+h, color, material)
        for i in range(4):
            self.quad(outer[i-1]+(z+h,), outer[i]+(z+h,),
                      inner[i]+(z+h,), inner[i-1]+(z+h,), color, material)

    def headlight(self, x, y, z, size, color, tall=True):
        """Low-cost, two-axis luminous point with a real projected size."""
        self.deck(x, y, z, size, size, color, LIGHT)
        if tall:
            self.panel((x-size*.47, y-size*.21), (x+size*.47, y+size*.21),
                       z-size*.38, z+size*.38, color, LIGHT)

    def facade(self, x, y, z, w, d, h, style, tint, top_color=TILES, bay=3.2,
               floor=3.65, bevel=0.):
        """Texture coordinates follow room widths, not the object's bounds."""
        poly = corners(x, y, w, d, bevel) if bevel else rectangle(x, y, w, d)
        material = GLASS if style == 2 else WALL
        floors = max(1, round(h/floor))
        v = self.rng.randrange(96)
        for i, p in enumerate(poly):
            q = poly[i-1]
            count = min(32, max(1, round(hypot(p[0]-q[0], p[1]-q[1])/bay)))
            u = 32*style + self.rng.randrange(33-count)
            uv = quad_uv(u/96, v/96, (u+count)/96, (v+floors)/96)
            self.panel(q, p, z, z+h, tint, material, uv)
        if bevel:
            self.closed(poly, z+h, top_color, MATTE)
        else:
            u, v = self.rng.random(), self.rng.random()
            self.deck(x, y, z+h, w, d, top_color, ROOF, quad_uv(u, v, u+w/134, v+d/134))

    def finish(self, name, collection, mats, warp=False):
        if not self.mat:
            return
        n = len(self.mat)
        mesh = bpy.data.meshes.new(name)
        mesh.vertices.add(n*4)
        xyz = np.frombuffer(self.xyz, np.float32).reshape(-1, 3)
        if warp:
            xyz[:, 0], xyz[:, 1] = _warp(xyz[:, 0], xyz[:, 1])
        mesh.vertices.foreach_set('co', xyz.ravel())
        mesh.loops.add(n*4)
        mesh.loops.foreach_set('vertex_index', np.arange(n*4, dtype=np.int32))
        mesh.polygons.add(n)
        mesh.polygons.foreach_set('loop_start', np.arange(0, n*4, 4, dtype=np.int32))
        for material in mats:
            mesh.materials.append(material)
        mesh.polygons.foreach_set('material_index', self.mat)
        mesh.uv_layers.new(name='Room grid').data.foreach_set('uv', self.uv)
        # A second mapping keeps lamp falloff metric across different towers.
        surface = np.frombuffer(self.mat, np.int32)
        mask = (surface == WALL) | (surface == GLASS)
        if mask.any():
            array2 = np.zeros((n, 4, 2), np.float32)
            pts = xyz.reshape(n, 4, 3)[mask]
            height = np.clip(pts[:, :, 2]/41., 0., 1.)
            length = np.linalg.norm(pts[:, 1, :2]-pts[:, 0, :2], axis=1)
            ratio = np.minimum(1., length/68.)
            rng = np.random.default_rng(840)
            start = (1.-ratio)*rng.random(len(ratio))
            array2[mask, :, 0] = np.stack((start, start+ratio, start+ratio, start), axis=1)
            array2[mask, :, 1] = np.maximum(height, (rng.random(len(start))**2)[:, None])
            mesh.uv_layers.new(name='Facade extent', do_init=False).data.foreach_set('uv', array2.ravel())
            mesh.uv_layers[0].active_render = True
        attr = mesh.attributes.new('district_tint', 'FLOAT_VECTOR', 'FACE')
        attr.data.foreach_set('vector', self.rgb)
        mesh.update(calc_edges=True)
        obj = bpy.data.objects.new(name, mesh)
        collection.objects.link(obj)
        return obj


def tree(b, x, y, radius):
    r = b.rng
    poly = ring(x, y, radius*2, radius*r.uniform(1.45, 2.2), 6)
    z = radius*r.uniform(1.4, 2.4)
    upper = ring(x+.7, y, radius, radius, 6)
    color = scale((.039, .061, .035), r.uniform(.5, 1.35))
    top = z+radius*r.uniform(.6, 1.15)
    jr = Random(int(x*73+y*96))
    toe = ring(x, y, radius*.86, radius*.82, 6)
    rim = [(px+jr.uniform(-.22, .22)*radius, py+jr.uniform(-.23, .23)*radius,
            z+jr.uniform(-.37, .36)*radius) for px, py in poly]
    for i, p in enumerate(poly):
        b.quad(rim[i-1], rim[i], upper[i]+(top,), upper[i-1]+(top,),
               scale(color, jr.uniform(.67, 1.76)))
        b.quad(toe[i-1]+(z-radius*.78,), toe[i]+(z-radius*.78,), rim[i], rim[i-1],
               scale(color, jr.uniform(.71, 1.31)))
    b.closed(upper, top, color)
    b.panel((x-.23, y-.19), (x+.23, y+.19), 0., z-.47*radius, NIGHT)
    # Large street trees split into several offset crowns. Seed these locally
    # so changing the tessellation doesn't move other trees and streetlamps.
    if radius > 3.6 and hypot(x, y) < 720.:
        for _ in range(jr.randint(2, 4)):
            a = jr.uniform(-pi, pi)
            u, v = x+.71*radius*cos(a), y+.71*radius*sin(a)
            size = radius*jr.uniform(.7, 1.52)
            level = z+jr.uniform(-.48, .66)*radius
            outline = ring(u, v, size, size*1.21, 6)
            cap = ring(u, v, size*.46, size*.58, 6)
            tint = scale(color, jr.uniform(.51, 1.6))
            for i, p in enumerate(outline):
                b.quad(outline[i-1]+(level,), p+(level,), cap[i]+(level+size*.45,),
                       cap[i-1]+(level+size*.45,), scale(tint, jr.uniform(.6, 1.54)))
            b.closed(cap, level+size*.45, tint)
    if jr.random() < .098:
        # Some shopping streets have small bulbs in the branches.
        tint = jr.choice([AMBER, WARM, WARM, IVORY, ICE])
        for _ in range(jr.randint(4, 16)):
            angle = jr.random()*2.*pi
            v = jr.uniform(.58, 1.12)
            b.headlight(x+radius*v*cos(angle), y+radius*v*sin(angle),
                        z+radius*jr.uniform(-.32, 1.), jr.uniform(.26, .64),
                        scale(tint, jr.uniform(1.4, 5.8)), False)
