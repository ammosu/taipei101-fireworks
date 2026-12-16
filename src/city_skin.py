"""Small, packed, procedural texture atlases for the Xinyi district.

Each facade is a crop from a larger grid of independent rooms. Columns share
window detailing, groups of apartments share lamps and neighbouring offices
often go dark together. There are no file or network dependencies.
"""
import bpy
import numpy as np


def _packed(name, rgb):
    h, w = rgb.shape[:2]
    rgba = np.ones((h, w, 4), np.float32)
    rgba[:, :, :3] = rgb
    tex = bpy.data.images.new('Xinyi | ' + name, w, h, alpha=True, float_buffer=True)
    tex.colorspace_settings.name = 'Non-Color'
    tex.pixels.foreach_set(rgba.ravel())
    tex.update()
    tex.pack()
    return tex


def _expand(grid, cell):
    return grid.repeat(cell, axis=0).repeat(cell, axis=1)


def _windows():
    """Columns of girders, commercial strip glazing and punched windows."""
    rng = np.random.default_rng(3244)
    # A 96 by 96 window matrix with lens-scale details.
    n, cell = 96, 12
    y, x = np.indices((n*cell, n*cell))
    fy, fx = y % cell, x % cell
    palette = np.array([(1., .54, .29), (1., .72, .44), (1., .86, .74),
                        (.69, .86, 1.), (.57, .91, .96), (.92, .94, 1.),
                        (1., .68, .44), (.67, .76, 1.)], np.float32)
    # Three stripes include short terraces, a corridor wall and tower glass.
    occupied = np.zeros((n, n), np.float32)
    occupied[:, :32] = rng.random((n, 32)) < .134
    occupied[:, 32:64] = rng.random((n, 16)).repeat(2, 1) < .225
    occupied[:, 64:] = rng.random((n, 8)).repeat(4, 1) < .152
    occupied[rng.random(n) < .15, 32:64] *= .12
    occupied[rng.random(n) < .08, 64:] = 1.
    inhabited = occupied * np.clip(rng.lognormal(-.64, 1.12, (n, n)), .017, 3.5)
    # Variation in light leaking from dark offices.
    lum = _expand(inhabited + .0015 * rng.random((n, n)), cell)
    lit = palette[rng.integers(0, len(palette), (n, n//2)).repeat(2, 1)]
    lit[:, 64:] = palette[rng.integers(1, 6, (n, 8)).repeat(4, 1)]
    body = (fy >= 3) & (fy < 10) & (fx >= 2) & (fx <= 9)
    body[x >= 32*cell] = ((fy >= 3) & (fy < 10) & (fx != 0))[x >= 32*cell]
    # Recessed reveals on every second bay.
    body[(x >= 32*cell) & (x < 64*cell) & ((x // cell) % 3 == 0)] = False
    lum *= np.where(body, .42 + .62*fy / cell, .014)
    lum *= np.where(fx == 6, .62, 1.)
    lum *= np.where((fx < 5) & (_expand(rng.random((n, n)), cell) < .27), .19, 1.)
    # Uneven blind heights, warm desk lamps and strips of ceiling lighting.
    desk = (rng.random((n, n)) < .41)*occupied
    ceiling = (rng.random((n, n)) < .36)*occupied
    blind = _expand(rng.integers(2, 12, (n, n)), cell)
    lum *= np.where((fy > blind) & body, .38, 1.)
    lum += (fy == 9)*(fx > 1)*(fx < 9)*_expand(ceiling, cell)*.73
    lum += (fy == 4)*(fx >= 6)*(fx <= 8)*_expand(desk, cell)*1.69
    lum += .00043 * (fy == 1)
    lum *= rng.uniform(.72, 1.23, lum.shape)
    return _packed('Rooms and blinds', _expand(lit, cell) * lum[:, :, None])


def _road():
    """Asphalt with overlapping, asymmetric light from lamps and shopfronts."""
    rng = np.random.default_rng(43)
    y, x = np.indices((2048, 128), np.float32)
    x /= 128
    y /= 128
    base = np.full(y.shape + (3,), (.029, .022, .014), np.float32)
    # Keep a warm, low continuous level along lanes. Each side of the road
    # has its own lamp spacing, colour and distance from the carriageway.
    for edge in (0., 1.):
        for i in range(rng.integers(12, 21)):
            u = abs(edge-rng.uniform(.04, .43))
            v = rng.uniform(0, 16)
            tint = ((1., .55, .19), (1., .74, .5), (.63, .84, 1.))[rng.choice(3, p=(.58, .31, .11))]
            across = rng.uniform(1.3, 6.)
            along = rng.uniform(.68, 2.8)
            dist = (x-u)**2*across + (np.minimum(abs(y-v), 16-abs(y-v)))**2*along
            base += np.exp(-dist*1.8)[:, :, None] * rng.uniform(.023, .091) * np.array(tint)
    # Uneven illumination and long streaks along tyre tracks.
    base *= _expand(rng.uniform(.79, 1.14, (128, 8)), 16)[:, :, None]
    base *= (.87+.15*np.sin(x*76.)+.064*np.sin(x*161.))[:, :, None]
    # Reflective lane markings, borders and central gold dashes.
    stripes = ((abs(x-.5) % .17) < .016) & (x > .117) & (x < .883)
    base += .117 * (stripes & ((y*2.7) % 1 < .46))[:, :, None]
    base += np.array([.117, .071, .019]) * (abs(x-.5) < .009)[:, :, None]
    base += np.array([.18, .05, .026]) * (abs(abs(x-.5)-.39) < .009)[:, :, None]
    base *= rng.uniform(.7, 1.25, x.shape)[:, :, None]
    return _packed('Sodium spill and lanes', base)


def _roof():
    """Equipment pads and sun-faded sheets on low Taiwanese walk-ups."""
    rng = np.random.default_rng(913)
    y, x = np.indices((512, 512))
    clay = np.array([(.7, .78, .83), (1., .93, .86), (.68, .91, .92), (.54, .56, .6),
                     (1., .63, .47), (.6, .82, 1.), (1., .99, .91)])
    tiles = _expand(clay[rng.integers(0, 7, (8, 8))], 64)
    tiles *= _expand(rng.uniform(.68, 1.18, (16, 16)), 32)[:, :, None]
    tiles *= rng.uniform(.74, 1.3, x.shape)[:, :, None]
    tiles *= np.where((x % 64 == 2) | (y % 64 == 2), 1.3, 1.)[:, :, None]
    for _ in range(670):
        x0, y0 = rng.integers(0, 512, 2)
        w, h = rng.integers(3, 24, 2)
        tiles[y0:y0+h, x0:x0+w] *= rng.uniform(.11, 1.6)
        tiles[y0:y0+h, x0:x0+1] *= 1.32
    return _packed('Utility enclosures and weathering', tiles)


def _spill():
    """Footlights, mock up-lighting and light wells along a single facade."""
    rng = np.random.default_rng(811)
    y, x = np.indices((256, 256), np.float32) / 256.
    # Broad reflected city light and several much narrower pools.
    energy = .019*np.exp(-y*2.4)
    for j in range(8):
        u = (j+.5)/8
        radius = .036+.091*y
        energy += rng.uniform(.015, .145) * np.exp(-((x-u)/radius)**2 - y*rng.uniform(4., 15.))
    energy *= .84 + .16 * rng.random(x.shape)
    return _packed('Vertical wall uplights', energy[:, :, None])


def _material(name, kind, tex=None, uplights=None):
    mat = bpy.data.materials.new('Xinyi | ' + name)
    mat.use_nodes = True
    mat.cycles.emission_sampling = 'NONE'
    mat.diffuse_color = ((.8, .5, .2, 1) if kind == 'light' else (.13, .18, .23, 1))
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    nodes.clear()

    def add(node, x, y):
        nd = nodes.new('ShaderNode' + node)
        nd.location = (x, y)
        return nd

    paint = add('Attribute', -760, 270)
    paint.attribute_name = 'district_tint'
    rgb = paint.outputs['Vector']
    result = add('OutputMaterial', 380, 110)
    if kind == 'light':
        bulb = add('Emission', 0, 0)
        link(rgb, bulb.inputs['Color'])
        link(bulb.outputs[0], result.inputs['Surface'])
        return mat

    shader = add('BsdfPrincipled', -30, 210)
    shader.inputs['Roughness'].default_value = .76
    shader.inputs['Specular IOR Level'].default_value = .18
    shader.inputs['Emission Strength'].default_value = .008
    if tex is not None:
        atlas = add('TexImage', -760, -10)
        atlas.image = tex
        apply = add('VectorMath', -375, -10)
        apply.operation = 'MULTIPLY'
        link(atlas.outputs['Color'], apply.inputs[0])
        link(rgb, apply.inputs[1])
        textured = apply.outputs['Vector']
        if kind == 'roof':
            rgb = textured
        else:
            shader.inputs['Emission Strength'].default_value = 1.
            if uplights is not None:
                uv = add('UVMap', -1040, -380)
                uv.uv_map = 'Facade extent'
                gradient = add('TexImage', -760, -380)
                gradient.image, gradient.extension = uplights, 'EXTEND'
                link(uv.outputs['UV'], gradient.inputs[0])
                color = add('VectorMath', -460, -380)
                color.operation = 'MULTIPLY'
                color.inputs[1].default_value = (1., .59, .31)
                link(gradient.outputs[0], color.inputs[0])
                corner = add('VectorMath', -252, -275)
                corner.operation = 'ADD'
                link(color.outputs[0], corner.inputs[0])
                link(textured, corner.inputs[1])
                textured = corner.outputs[0]
            link(textured, shader.inputs['Emission Color'])
            shader.inputs['Base Color'].default_value = {
                'street': (.055, .05, .046, 1.), 'residential': (.115, .105, .095, 1.),
                'office': (.043, .073, .093, 1.), 'curtain': (.075, .121, .141, 1.)}[kind]
            if kind in ('office', 'curtain'):
                shader.inputs['Roughness'].default_value = .23
                shader.inputs['Metallic'].default_value = .31
                shader.inputs['Specular IOR Level'].default_value = .44
            if kind == 'curtain':
                shader.inputs['Roughness'].default_value = .157
                shader.inputs['Metallic'].default_value = .57
                shader.inputs['Specular IOR Level'].default_value = .57
    if kind in {'roof', 'masonry'}:
        link(rgb, shader.inputs['Base Color'])
        link(rgb, shader.inputs['Emission Color'])
    link(shader.outputs[0], result.inputs['Surface'])
    return mat


def materials():
    windows = _windows()
    uplights = _spill()
    return [
        _material('Concrete and metal', 'masonry'),
        _material('Glazed walls', 'office', windows, uplights),
        _material('Old neighbourhoods', 'residential', windows, uplights),
        _material('Roof decks', 'roof', _roof()),
        _material('Principal roads', 'street', _road()),
        _material('Lanterns and LEDs', 'light'),
        _material('Folded reflective glass', 'curtain', windows),
        _material('Foothills', 'masonry'),
    ]
