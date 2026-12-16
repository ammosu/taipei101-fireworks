"""Procedural Taipei 101, metres, Z up. Origin at the centre of the lobby.

Tower divisions use floor heights and wind notches in Poon et al. (CTBUH,
2004) and base setback from 《臺北101大樓結構工程規劃設計記錄》 §3.2.3.5.
Widths, curtain-wall details and the ornamental metalwork are photo estimates.
"""
import math
import random

import bpy
import variant
from tower_geometry import Part
from tower_crown import crown as build_crown
from tower_glass import curtain, glazing, office_falloff
from tower_deck import ledge, light_ribbons
from tower_ornament import ornaments, medallions
from tower_base import lower_details, radius as base_radius


OFFICE = 4.2
MODULE = OFFICE * 8
COIN_LEVEL = 113.4
DECKS = [117.6 + MODULE * i for i in range(variant.LEVELS)]
DECK_RADIUS = 26.8
NOTCH = 2.5

# The apparent slope of the CORNER in the long-lens photos is 7 degrees,
# or about 4.9 on each Cartesian face. A 7 degree slope on both faces
# makes the tower much too pinched. As a second check, 28F and 33F floor
# areas in the project report are 2212.61 and 2566.96 m². Approximate the
# double notch by three missing squares per corner and extend one storey
# above 33F. These dimensions are estimates of the outer glazing plane.
RIM = math.sqrt(2566.96 + 12 * NOTCH**2) / 2 + .36
FOOT = RIM - MODULE * math.tan(math.radians(7.0)) / math.sqrt(2.)


def material(name, rgb, metal=0., rough=.35, light=None):
    m = bpy.data.materials.new("101 · " + name)
    m.diffuse_color = (*rgb, 1.)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs['Base Color'].default_value = (*rgb, 1.)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if metal >= .62:
        brushed_finish(m.node_tree, bsdf, rough)
    if light:
        bsdf.inputs['Emission Color'].default_value = (*light, 1.)
        bsdf.inputs['Emission Strength'].default_value = 1.
        m.cycles.emission_sampling = 'NONE'
    return m


def brushed_finish(tree, bsdf, rough):
    """Fine horizontal finishing marks and the uneven polish of exterior trim."""
    pos = tree.nodes.new('ShaderNodeNewGeometry')
    pos.location = (-1090,180)
    scale = tree.nodes.new('ShaderNodeVectorMath')
    scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = (1.71,1.71,38.)
    scale.location = (-859,180)
    grain = tree.nodes.new('ShaderNodeTexNoise')
    grain.location = (-610,180)
    grain.inputs['Scale'].default_value = 1.
    grain.inputs['Detail'].default_value = 2.
    variation = tree.nodes.new('ShaderNodeMapRange')
    variation.location = (-354,180)
    for i,value in enumerate((.23,.77,rough*.77,rough*1.4),1):
        variation.inputs[i].default_value = value
    tree.links.new(pos.outputs[0],scale.inputs[0])
    tree.links.new(scale.outputs[0],grain.inputs[0])
    tree.links.new(grain.outputs[0],variation.inputs[0])
    tree.links.new(variation.outputs[0],bsdf.inputs['Roughness'])


def coated_panel(mat):
    """A common outer coating continues across the opaque slab covers."""
    tree = mat.node_tree
    bsdf = tree.nodes.get('Principled BSDF')
    bsdf.inputs['Coat Weight'].default_value = .74
    bsdf.inputs['Coat IOR'].default_value = 2.07
    bsdf.inputs['Coat Roughness'].default_value = .039


class Palette:
    def __init__(self, night):
        self.night = night
        self.window = glazing(night)
        self.dark = material("Interior in shadow", (.036, .063, .071), .05, .76)
        self.grate = material("Dark steel", (.045, .056, .065), .56, .49)
        self.glass = material("Sea glass", (.036, .135, .138), .53, .117)
        panel = (.046, .127, .134) if night else (.066, .17, .172)
        self.spandrel = material("Back-painted glass", panel, .54, .153)
        # Small batch-to-batch variations in the low-E curtain panels.
        self.panels = [material(f"Glazing lot {i+1}",
                      tuple(a*b for a,b in zip(panel,tint)), .54, rough)
                       for i,(tint,rough) in enumerate((
                       ((.854,.876,.899),.178), ((.942,.944,.957),.159),
                       ((1.01,.988,.98),.134), ((1.042,1.08,1.055),.166),
                       ((1.18,1.13,1.12),.148)))]
        if night:
            for m in self.panels+[self.spandrel]:
                coated_panel(m)
        self.inlay = material("Translucent inner panel", (.075, .178, .179), .51, .154,
                              (1.54, 1.73, 1.56) if night else None)
        if not night:
            # The central three-by-three jewel and the outer glazed disc
            # have nearly equal value in the overcast street photographs.
            for m in (self.spandrel,self.inlay):
                coated_panel(m)
                bsdf = m.node_tree.nodes.get('Principled BSDF')
                bsdf.inputs['Coat Weight'].default_value = .42
                bsdf.inputs['Coat Roughness'].default_value = .094
        self.frame = material("Anodised frames", (.18, .209, .213), .74, .28)
        self.shadow = material("Reveal", (.023, .034, .038), .38, .42)
        self.rail = material("Aluminium", (.48, .53, .55) if night else (.36, .414, .437), .62, .29)
        self.silver = material("Polished silver", (.64, .68, .69), .76, .19)
        self.roof = material("Terrace", (.085, .094, .092), .14, .52)
        def light(name, rgb):
            return material(name, (.32, .38, .39), .26, .23, rgb if night else None)
        self.red = light("Obstruction red", (12, .033, .014))
        self.accent = light("Jade rim", (.85, 1.85, 1.54))
        self.pearl = light("Pearl", (2.2, 2.56, 2.75))
        self.amber = light("Butterfly lantern", (3.1, 1.02, .166))
        self.tip = light("Beacon", (12, 13, 15))
        self.border = light("Copper eaves", (1.4, .39, .142))
        self.cove = light("Penthouse cove", (1.03, 1.14, 1.09))
        self.pixels = [light(f"LED row {i+1}", rgb) for i, rgb in enumerate(
            ((.87, 1.24, 2.76), (.94, 1.97, 2.62), (.96, 2.63, 2.31), (1.2, 2.92, 2.39)))]
        self.lantern = []
        for i, rgb in enumerate(((1.68, .74, .233), (1.15, .67, .32), (.92, .56, .28),
                                (1.48, .83, .42), (.69, .85, .94))):
            self.lantern.append(material(f"Lantern glazing {i+1}", (.037, .12, .117), .52, .143,
                                         rgb if night else None))
        self.mast = []
        for i in range(9):
            intensity = .084+1.62*math.exp(-.62*i)
            if night:
                self.mast.append(light(f"Mast flood {i+1}", (.84*intensity, .97*intensity, intensity)))
            else:
                self.mast.append(material(f"Mast cladding {i+1}", (.135,.146,.142), .48, .359))
        self.office = []
        for i, tint in enumerate(((1., .78, .49), (.93, 1., .72), (.63, 1., .94), (.55, .83, 1.))):
            bank = []
            for j, strength in enumerate((.027, .119, .29, .58, .94, 2.47)):
                rgb = tuple(c*strength for c in tint) if night else None
                m = material(f"Office {i+1:02}.{j+1}", (.14, .18, .217), .03, .62, rgb)
                if night:
                    office_falloff(m)
                bank.append(m)
            self.office.append(bank)


def build(night=True):
    """Add a self-contained collection to the active scene."""
    p = Palette(night)
    rng = random.Random(508)
    coll = bpy.data.collections.new("101 · Tower")
    bpy.context.scene.collection.children.link(coll)
    base = Part("01 · Lobby and tapered podium", coll)
    levels = [6.3*i for i in range(7)]+[37.8+OFFICE*i for i in range(1, 20)]
    curtain(base, p, rng, levels, [base_radius(z) for z in levels], 33, base=True)
    lower_details(base, p)
    ledge(base, p, DECKS[0], 24.66, 0)
    base.commit()
    coins = Part("02 · Coin medallions", coll)
    medallions(coins, p, COIN_LEVEL)
    coins.commit()
    for idx, z in enumerate(DECKS[:-1]):
        module = Part(f"{idx+3:02} · Bamboo {idx+1:02}   /   {26+idx*8}F", coll)
        curtain(module, p, rng, [z+OFFICE*f for f in range(9)],
                [FOOT+(RIM-FOOT)*f/8 for f in range(9)], 28, NOTCH)
        ledge(module, p, z+MODULE, DECK_RADIUS, NOTCH)
        ornaments(module, p, z+MODULE)
        if idx == len(DECKS)-2:
            light_ribbons(module, p, z, FOOT, RIM, MODULE)
        module.commit()
    crown = Part("11 · Lantern and pinnacle", coll)
    build_crown(crown, p)
    crown.verts = [(x,y,z+variant.RISE) for x,y,z in crown.verts]
    crown.commit()
