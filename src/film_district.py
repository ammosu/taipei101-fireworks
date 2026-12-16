"""Night film variants of the city, podium glazing and reflected show.

Call install() inside the film's Blender worker before building the scene.
The original stills keep their own street grid and material palette.
"""
from copy import copy

import numpy as np

import city
import city_geometry as geometry
from film_grid import bend, blocks, streets


class District(geometry.Batch):
    """Keep neighbourhood lighting attached to buildings across the flight."""

    def expose(self):
        # Vary connected groups of rooms and streetlights rather than drawing
        # another random number at each window. Bright shops stay as accents.
        material = np.frombuffer(self.mat, np.int32)
        rgb = np.frombuffer(self.rgb, np.float32).reshape(-1, 3)
        points = np.frombuffer(self.xyz, np.float32).reshape(-1, 4, 3)
        mask = np.isin(material, (geometry.GLASS, geometry.WALL, geometry.CURTAIN,
                                  geometry.LIGHT, geometry.STREET))
        x, y, z = points[mask].mean(axis=1).T
        energy = (.74 + .17*np.sin(x/149.+y/238.) + .15*np.cos(y/128.-x/91.)
                  + .095*np.sin(x/37.+y/63.))
        light = material[mask] == geometry.LIGHT
        color = rgb[mask]
        # Ease down the brightest lamps so isolated subpixel points in the
        # city cannot swamp a whole pixel as the shutter traverses a roof.
        peak = color.max(axis=1)
        energy[light] /= 1.+.084*np.maximum(0., peak[light]-2.)
        energy[(material[mask] == geometry.CURTAIN) & (z > 64.)] *= .65
        rgb[mask] = color*energy[:, None]*np.array((1., .94, .84), 'f')

    def finish(self, name, collection, mats, warp=False):
        self.expose()
        return super().finish(name, collection, mats, warp)


def _podium(palette):
    """A warmer interior through the inward-sloping lobby glass.

    The lower panes look up at the cool sky, not down onto the streets.
    Preserve the green coating but temper the blue reflection and darken
    the offices, as in the street-level night photographs.
    """
    p = copy(palette)
    p.window = palette.window.copy()
    p.window.name = '101 · Lobby insulated glass'
    for node in p.window.node_tree.nodes:
        if node.bl_idname == 'ShaderNodeBsdfTransparent':
            node.inputs['Color'].default_value = (.40, .38, .31, 1.)
        elif node.bl_idname == 'ShaderNodeBsdfAnisotropic':
            node.inputs['Color'].default_value = (.82, .88, .74, 1.)

    def warm_panel(source):
        material = source.copy()
        material.name = source.name+' · Podium'
        shader = material.node_tree.nodes['Principled BSDF']
        base = shader.inputs['Base Color']
        r, g, b, a = base.default_value
        base.default_value = (r*1.33, g*.96, b*.74, a)
        shader.inputs['Coat Tint'].default_value = (.99, .945, .83, 1.)
        material.diffuse_color = base.default_value
        return material

    p.panels = [warm_panel(m) for m in palette.panels]
    p.glass = warm_panel(palette.glass)
    return p


def _curtain(batch, palette, rng, zs, radii, bays, notch=0., base=False):
    from tower_glass import curtain
    if base and palette.night:
        palette = _podium(palette)
    curtain(batch, palette, rng, zs, radii, bays, notch, base)


def _coins(batch, palette, level):
    """The bright upper show leaves only a subdued outline on the coin drums."""
    from tower_ornament import medallions
    if palette.night:
        palette = copy(palette)
        for slot, strength in (('inlay', .19), ('cove', .36)):
            material = getattr(palette, slot).copy()
            material.name += ' · Coin'
            bsdf = material.node_tree.nodes['Principled BSDF']
            bsdf.inputs['Emission Strength'].default_value = strength
            setattr(palette, slot, material)
    medallions(batch, palette, level)


def install():
    """Select the film builders even if the modules are already imported."""
    import tower
    tower.curtain = _curtain
    tower.medallions = _coins
    city.Batch = District
    city._streets = streets
    city._blocks = blocks
    geometry._warp = bend
