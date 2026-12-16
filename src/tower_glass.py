"""Curtain wall, including the shallow sets visible behind the vision panels."""
import math
from random import Random
import bpy

from tower_geometry import plan, square


def glazing(night):
    """A reflective low-E coating over a thin green-tinted transparent pane.

    Treat the two parallel planes of glass as a single optical interface.
    This retains the parallax of the rooms without tracing four refractions
    for every window. The IOR is an effective coating parameter.
    """
    material = bpy.data.materials.new("101 · Insulated glass")
    material.diffuse_color = (.032, .13, .146, 1)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    nodes.clear()
    def node(kind, x, y):
        n = nodes.new('ShaderNode'+kind)
        n.location = (x, y)
        return n
    through = node('BsdfTransparent', -450, 40)
    through.inputs['Color'].default_value = (.60, .78, .72, 1) if night else (.42, .63, .60, 1)
    coating = node('BsdfAnisotropic', -450, -130)
    coating.inputs['Color'].default_value = (.73, .98, 1., 1.) if night else (.55, .966, .84, 1)
    coating.inputs['Roughness'].default_value = .033 if night else .084
    fresnel = node('Fresnel', -450, 220)
    fresnel.inputs['IOR'].default_value = 2.77 if night else 2.58
    # Slight pressure distortion in the panes, on top of the per-bay tilt.
    pos = node('NewGeometry', -1190, -230)
    noise = node('TexNoise', -970, -230)
    noise.inputs['Scale'].default_value = .76
    noise.inputs['Detail'].default_value = 1.1
    bump = node('Bump', -723, -230)
    bump.inputs['Strength'].default_value = .8
    bump.inputs['Distance'].default_value = .0068 if night else .019
    link(pos.outputs[0], noise.inputs['Vector'])
    link(noise.outputs['Fac'], bump.inputs['Height'])
    link(bump.outputs[0], coating.inputs['Normal'])
    mix = node('MixShader', -168, 60)
    link(fresnel.outputs[0], mix.inputs[0])
    link(through.outputs[0], mix.inputs[1])
    link(coating.outputs[0], mix.inputs[2])
    link(mix.outputs[0], node('OutputMaterial', 60, 60).inputs[0])
    return material


def office_falloff(material):
    """Break up the brightest interior planes at the scale of desk lamps.
    World coordinates keep the pools of light attached to the rooms when
    the camera moves. Interior materials never enter the Cycles light tree.
    """
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    pos = nodes.new('ShaderNodeNewGeometry')
    pos.location = (-1040, 0)
    noise = nodes.new('ShaderNodeTexNoise')
    noise.location = (-851, 0)
    noise.inputs['Scale'].default_value = .62
    noise.inputs['Detail'].default_value = 2.
    link(pos.outputs['Position'], noise.inputs['Vector'])
    adjust = nodes.new('ShaderNodeMapRange')
    adjust.location = (-642, -35)
    for i, x in enumerate((.23, .77, .11, 1.68), 1):
        adjust.inputs[i].default_value = x
    link(noise.outputs['Fac'], adjust.inputs[0])
    link(adjust.outputs[0], nodes['Principled BSDF'].inputs['Emission Strength'])


def interior(b, p, rng, point, count, bot, top, activity, run):
    """An office spans adjacent windows. Plans share lights and partitions,
    but local changes in blinds, monitors and ceiling light break symmetry.
    """
    tint = rng.randrange(4)
    furnishing = Random(round(bot*100)+round(point(bot, 0)[0]*10))
    left = 0
    depth = -2.82
    floor, ceiling = bot-.41, top+.18
    def at(z, t, out):
        # Mitre the set at the corner. A square end here would intersect
        # the adjacent glazed face, especially on the tapered lower floors.
        return point(z, t+(2*t-1)*out/run, out)
    while left < count:
        right = min(left+rng.choice((2, 3, 4, 5, 5, 6, 7, 9)), count)
        l, r = left/count, right/count
        bank = p.office[tint if rng.random() < .69 else rng.randrange(4)]
        on = rng.random() < activity
        level = rng.choice((1, 2, 2, 3, 3, 3, 4))
        wall = bank[level] if on else p.dark
        shade = bank[max(0, level-1)] if on else p.dark
        overhead = bank[min(4, level+1)] if on else p.dark
        # Rear wall, floor, ceiling and two returns. The floor slab in this
        # shallow set is horizontal, even where the exterior flares out.
        def panel(mat, z1, z2, t1, t2, y):
            b.quad(mat, at(z1, t1, y), at(z1, t2, y), at(z2, t2, y), at(z2, t1, y))
        def horizontal(mat, z, x0, x1, y0, y1):
            b.quad(mat, at(z, x0, y0), at(z, x1, y0), at(z, x1, y1), at(z, x0, y1))

        panel(shade, floor, bot+.69, l, r, depth)
        panel(wall, bot+.69, ceiling, l, r, depth)
        horizontal(shade, floor, l, r, -.06, depth)
        horizontal(overhead, ceiling, l, r, depth, -.06)
        for t in ((l, r) if right == count else (l,)):
            b.quad(shade, at(floor, t, depth), at(floor, t, -.09),
                   at(ceiling, t, -.09), at(ceiling, t, depth))
        if on:
            has_blinds = rng.random() < .69
            screen = rng.uniform(.12, 1.62)
            for i in range(left, right):
                if has_blinds and rng.random() < .73:
                    drop = min(top-bot, screen*rng.uniform(.68, 1.27))
                    cloth = bank[max(0, level-furnishing.choice((1, 1, 2)))]
                    panel(cloth, top-drop, top+.01, i/count, (i+1)/count, -.16)
                    panel(p.grate, top-drop, top-drop+.028, i/count, (i+1)/count, -.145)
                    if furnishing.random() < .35:
                        for k in range(1, int(drop/.119)+1):
                            h = top-drop+k*.119
                            panel(p.dark, h-.028, h, i/count, (i+1)/count, -.145)
                if rng.random() < .61:
                    horizontal(bank[5], top+.079, (i+.11)/count, (i+.87)/count, -1.61, -1.29)
                if rng.random() < .67:
                    desk = bot+rng.uniform(.26, .67)
                    panel(p.dark, floor, desk, (i+.03)/count, (i+.95)/count, -1.29)
                    horizontal(shade, desk, (i+.03)/count, (i+.95)/count, -1.35, -1.97)
                    if rng.random() < .62:
                        center = i+furnishing.uniform(.26, .67)
                        panel(p.shadow, desk, desk+.21, (center-.035)/count,
                              (center+.035)/count, -1.58)
                        screen_top = max(desk+.41, bot+rng.uniform(.79, 1.17))
                        monitor = bank[3] if furnishing.random() < .11 else p.shadow
                        panel(monitor, desk+.11, screen_top,
                              (center-.2)/count, (center+.2)/count, -1.58)
                # A ceiling light farther inside, partly obscured by the
                # bulkhead and sunshades in a steep top-down view.
                if furnishing.random() < .28:
                    panel(bank[5], top-.13, top-.053, (i+.11)/count, (i+.83)/count, -2.75)
        left = right


def corner_track(b, p, at, normal_x, normal_y, start, end):
    """Split pressure covers on the exposed leading edges of the notch."""
    def ring(z, s):
        x, y, _ = at(z, 0)
        x += normal_x*.122
        y += normal_y*.122
        d = s*.73
        return [(x+u, y+v, z) for u, v in
                ((-d, -s), (d, -s), (s, -d), (s, d), (d, s), (-d, s), (-s, d), (-s, -d))]
    b.prism(p.shadow, ring(start, .108), ring(end, .108))
    z = start
    while z < end-.16:
        b.prism(p.frame, ring(z+.033, .156), ring(min(z+1.21, end), .156))
        b.prism(p.rail, ring(z+.033, .16), ring(z+.087, .16))
        z += 1.4


def curtain(b, p, rng, zs, radii, bays, notch=0., base=False):
    """Sweep a stepped plan between slabs. Each return of each double notch
    is glazed separately. The mullions follow the outward slope of the wall.
    """
    b.side = 0
    glazing_rng = Random(round(101*zs[0])+2541)
    first = plan(radii[0], notch, zs[0])
    last = plan(radii[-1], notch, zs[-1])
    end = zs[-1]-.91
    if not base:
        b.prism(p.grate, plan(radii[0]-.091, notch, zs[0]-.91), first)
    n = len(first)
    for k in range(n):
        k1 = (k+1)%n
        a, c = first[k], first[k1]
        u, v = last[k], last[k1]
        run = math.hypot(c[0]-a[0], c[1]-a[1])
        dx, dy = (c[0]-a[0])/run, (c[1]-a[1])/run
        nx, ny = dy, -dx
        major = run > 5
        count = bays if major else 2

        def at(z, t, out=0):
            f = (z-zs[0])/(zs[-1]-zs[0])
            x = (a[0]+(c[0]-a[0])*t)*(1-f)+(u[0]+(v[0]-u[0])*t)*f
            y = (a[1]+(c[1]-a[1])*t)*(1-f)+(u[1]+(v[1]-u[1])*t)*f
            return (x+nx*out, y+ny*out, z)

        if base or k%5 in (0, 1, 3):
            before = first[k-1]
            vx, vy = a[0]-before[0], a[1]-before[1]
            length = math.hypot(vx, vy)
            corner_track(b, p, at, nx+vy/length, ny-vx/length, zs[0], end)

        for i in range(count+1):
            def jamb(z, width, depth, out):
                x, y, _ = at(z, i/count, out)
                return square(width if dx else depth, width if dy else depth, z, x, y)
            w = .086 if i in (0, count) else .034
            b.prism(p.shadow, jamb(zs[0], w+.012, .077, -.019), jamb(end, w+.012, .077, -.019))
            def crown(z):
                x, y, _ = at(z, i/count)
                profile = [(-w, .123), (w, .123), (w+.009, .102), (w+.009, .056),
                           (-w-.009, .056), (-w-.009, .102)]
                return [(x+dx*t+nx*out, y+dy*t+ny*out, z) for t, out in profile]
            b.prism(p.rail if i in (0, count) else p.frame, crown(zs[0]), crown(end))

        for f, (lo, hi) in enumerate(zip(zs, zs[1:])):
            height = hi-lo
            bot, top = lo+height*.254, hi-height*.244
            activity = rng.choice((.075, .12, .16, .23, .32, .4, .54, .66, .92))
            special = (f+1 in (7, 8, 17, 18, 25)) if base else (f == 0)
            if major and not special:
                interior(b, p, rng, at, count, bot, top, activity, run)
            for i in range(count):
                pane = p.window
                if special:
                    pane = p.glass
                elif not major:
                    pane = p.glass
                    if rng.random() < activity*.39:
                        tint = p.office[rng.randrange(4)][rng.randrange(3)]
                        if p.night:
                            pane = tint
                l, r = i/count, (i+1)/count
                # Millimetres of tilt per bay subtly break up reflections.
                da, db = rng.uniform(-.004, .004), rng.uniform(-.004, .004)
                b.quad(pane, at(bot, l, da), at(bot, r, -db), at(top, r, -da), at(top, l, db))
            cap_height = min(hi, end)
            for i in range(count):
                l, r = i/count,(i+1)/count
                for h0,h1 in ((lo,bot),(top,cap_height)):
                    lot = glazing_rng.choice((0,1,1,2,2,2,2,2,3,3,4))
                    delta = glazing_rng.uniform(-.0038,.0038)
                    b.quad(p.panels[lot],at(h0,l),at(h0,r,delta),at(h1,r),at(h1,l,delta))
            for z, h, mat in ((lo, .065, p.frame), (bot, .067, p.frame), (top, .078, p.rail)):
                def cap(z):
                    return [at(z, 0, .103), at(z, 1, .103), at(z, 1, -.019), at(z, 0, -.019)]
                b.prism(mat, cap(max(0., z-h*.5)), cap(z+h*.5))
            if major and not base:
                # Projecting lip just under the vision panel and narrow
                # joint strip at each storey, visible in grazing light.
                b.beam(p.shadow, at(bot-.064, 0, .044), at(bot-.064, 1, .044), .078, .046)
                b.beam(p.frame, at(lo+.073, 0, .056), at(lo+.073, 1, .056), .089, .028)
            if major and special and not base:
                for h in (top+.24, top+.43):
                    b.beam(p.rail, at(h, .26, .145), at(h, .74, .145), .143, .093)
