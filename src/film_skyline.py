"""Three foreground silhouettes for the film's distant tripod view.

These are invented, lit by the same show and city as the rest of the shot.
The sloped screen, sparse lit shafts and traces of red parapet lighting draw
on the mood of the distant broadcasts. No graphic or lettering is used.
"""
from math import cos, hypot, radians, sin
from random import Random

import numpy as np

import city
import film_grid
from city_buildings import utilities
from city_geometry import (
    AMBER, CURTAIN, ICE, IVORY, LIGHT, NIGHT, RED, ROOF, STEEL, WARM, corners, quad_uv,
    rounded_tower, scale,
)


def _sloped_screen(b, radius):
    """An open metal wind screen rises higher along the back of the roof."""
    path = rounded_tower(0., 0., 37.7, 38.1, radius, 7)
    metal = (.053, .063, .071)

    def top(x, y):
        return 262.4+.53*y-.146*x

    for i, v in enumerate(path):
        u = path[i-1]
        a, c = top(*u), top(*v)
        # An inner cladding skin hides the mechanical floors through the
        # bottom third of the wind screen. The roof structure remains open.
        up = (u[0]*.985, u[1]*.985)
        vp = (v[0]*.985, v[1]*.985)
        b.quad((*up, 225.), (*vp, 225.), (*vp, c-10.), (*up, a-10.), NIGHT)
        for offset, thickness in ((0., .46), (2.83, .17), (5.66, .24),
                                  (8.49, .17), (11.32, .3)):
            b.quad((*u, a-offset-thickness), (*v, c-offset-thickness),
                   (*v, c-offset), (*u, a-offset), metal)
        count = max(1, round(hypot(v[0]-u[0], v[1]-u[1])/3.1))
        for k in range(count):
            t = k/count
            x, y = (1.-t)*u[0]+t*v[0], (1.-t)*u[1]+t*v[1]
            b.block(x, y, 241., .25, .25, top(x, y)-241., metal)
    # Structural ribs over the perforated crown. Narrow gaps show the sky.
    for x in range(-15, 16, 6):
        b.quad((x, -18.43, top(x, -18.43)), (x+.32, -18.43, top(x, -18.43)),
               (x+.32, 18.43, top(x, 18.43)), (x, 18.43, top(x, 18.43)), metal)
    b.perimeter(rounded_tower(0., 0., 37.2, 37.6, radius, 7), 225., 242., NIGHT)
    b.closed(rounded_tower(0., 0., 37.2, 37.6, radius, 7), 242., NIGHT)
    b.block(-2.6, 2., 242., 20., 23., 4.8, NIGHT)
    b.block(-2.6, 4., 246.8, 16., 10., 3.2, NIGHT)
    b.headlight(7.4, -19.25, 238.1, .73, scale(IVORY, 3.7))


def _glass_shaft(b):
    """Near-black glazed shaft with a narrow, brighter return and a roof cage."""
    r = Random(1381)
    b.facade(0., 0., 0., 46., 45., 19., 2, scale(WARM, .43))
    path = rounded_tower(0., 0., 37.2, 37.6, 4.3, 6)
    for j, q in enumerate(path):
        p = path[j-1]
        bays = max(1, round(hypot(q[0]-p[0], q[1]-p[1])/1.76))
        uv = quad_uv(64./96, 0., (64.+bays)/96., 52./96.)
        b.panel(p, q, 19., 225., scale(IVORY, .035), CURTAIN, uv)
    b.closed(path, 225., NIGHT)
    # Shorter recessed stack with a dark projecting structural cap.
    b.block(-19.88, 1.91, 19., 4.6, 13., 196., NIGHT)
    for x in (-21.72, -18.94):
        b.block(x, -4.81, 19., .59, .55, 204., STEEL)
        for z in (88., 102., 112., 159., 196.):
            b.panel((x+.35, -5.), (x+.82, -5.), z, z+1.1,
                    scale(WARM, r.uniform(.028, .16)), LIGHT)
    # Recessed stack between outer steel fins. Most offices are dark.
    rim = rounded_tower(0., 0., 37.54, 37.94, 4.3, 6)
    for z in (72., 136., 213., 224.):
        b.perimeter(rim, z, z+1., NIGHT)
    for i in range(17):
        x = (i-8)*1.78
        b.block(x, -18.88, 19., .164, .32, 223., NIGHT)
        for z in (75., 137., 212., 225.2):
            b.panel((x+.08, -19.06), (x+.53, -19.06), z, z+.47,
                    scale(ICE, r.uniform(.008, .097)), LIGHT)
        if i % 4 == 1:
            z0 = r.uniform(31., 161.)
            for k in range(r.randint(2, 11)):
                if r.random() < .28:
                    continue
                z = z0+2.28*k
                b.panel((x+.42, -19.), (x+.89, -19.), z, z+.65,
                        scale(IVORY, r.uniform(.65, 4.75)), LIGHT)
    for row in range(50):
        z = 22.1+3.92*row
        col = r.uniform(-13., 8.)
        if r.random() < .14:
            for i in range(r.randint(1, 4)):
                x = col+1.59*i
                b.panel((x, -18.87), (x+1.27, -18.87), z, z+.87,
                        scale(r.choice((ICE, IVORY)), r.uniform(.014, .41)), LIGHT)
    # Separate bands of maintenance lighting, inset one bay from the fins.
    for x, z, count in ((-5.26, 165., 8), (8.64, 204., 3), (11.84, 97., 4)):
        for j in range(count):
            level = z+2.09*j+(j//4)*.39
            gain = r.uniform(1.87, 8.7)*(.09 if j==4 else 1.)
            b.panel((x-.23, -19.14), (x+.26, -19.14), level, level+.68,
                    scale(IVORY, gain), LIGHT)
            if r.random() < .64:
                b.panel((x+.38, -19.14), (x+.92, -19.14), level, level+.28,
                        scale(ICE, .18*gain), LIGHT)
    for row in (2, 4, 5, 6, 15, 16, 21):
        for col in range(8):
            if r.random() < .43:
                x, z = -11.3+2.32*col, 94.+2.08*row
                b.panel((x, -19.14), (x+.49, -19.14), z, z+.59,
                        scale(IVORY, r.uniform(.91, 5.1)), LIGHT)
    for i in range(19):
        y = (i-9)*1.57
        b.block(18.73, y, 19., .34, .145, 222., STEEL)
        for start, end in ((65., 112.), (114., 152.), (158., 212.), (216., 241.)):
            b.panel((18.922, y-.11), (18.922, y+.24), start, end,
                    scale(IVORY, r.uniform(.20, .76)), LIGHT)
        for floor in range(1, 51):
            if r.random() < .066:
                z = 21.+3.93*floor
                b.panel((18.85, y+.27), (18.85, y+1.29), z, z+r.uniform(.41, 1.15),
                        scale(IVORY, r.uniform(.65, 3.73)), LIGHT)
    # Pin lights pick out the exposed corner of a few mechanical floors.
    for z in (136.58, 137.43, 196.2, 212.46, 225.91, 231.14, 238.22):
        for y in (-13.8, -11.8, -8.5, -7.3, -2.57, 8.34):
            if r.random() < .48:
                b.panel((18.93, y), (18.93, y+1.22), z, z+.43,
                        scale(ICE, r.uniform(.49, 4.94)), LIGHT)
    # Broken silver glints from the services inside the glass return.
    # Their intensity follows the mechanical floors, with staggered
    # individual panes and narrow interruptions for the vertical fins.
    strip = Random(6026)
    for row in range(26):
        z = 133.3+3.84*row
        band = .07+.83*max(0., 1-abs(z-199.)/38.)**1.1
        for col in range(18):
            y = (col-8.85)*1.57
            if strip.random() < .46:
                continue
            level = z+strip.uniform(-.26,.26)
            tint = strip.choice((ICE, IVORY, IVORY))
            gain = band*strip.uniform(.23, 2.25)*(.04 if row%7==0 else 1.)
            b.panel((18.96, y+.14), (18.96, y+1.33), level, level+1.06,
                    scale(tint,gain), LIGHT)
            if strip.random()<.33:
                b.panel((18.96, y+.22), (18.96, y+.85), level+.22, level+.55,
                        scale(IVORY,gain*4.4), LIGHT)
    for left, height in ((14.19, 163.), (14.68, 188.), (15.31, 210.)):
        b.panel((left, -19.05), (left+.17, -19.05), height-19., height,
                scale(IVORY,.29), LIGHT)
    _sloped_screen(b, 4.3)


def _red_parapet(b):
    """Dark commercial block with intermittent red pendants below its cornice."""
    r = Random(933)
    b.facade(0., 0., 0., 37., 32., 147., 2, scale(WARM, .11), STEEL, 3.15, 4., 1.4)
    b.block(0., 0., 147., 37.6, 32.3, 5.7, NIGHT)
    b.block(-1., 0., 152.7, 21., 19., 2.43, STEEL)
    for x in (-17.3, 17.3):
        b.block(x, 0., 0., 2.5, 33., 152.8, STEEL)
        b.headlight(x, -15., 153.1, .63, scale(RED, 3.17))
    b.block(-2., 2., 155.13, .41, .41, 2.38, NIGHT)
    b.headlight(-2., 2., 157.51, .89, scale(RED, 8.22))
    for j in range(10):
        x = 3.44*(j-4.5)
        b.block(x, -16.34, 0., .62, .83, 148.6, NIGHT)
        # Short steps of decreasing brightness under the red perimeter.
        red = scale((1., .021, .046), r.uniform(.78, 1.76))
        for k in range(7):
            z = 146.6-k
            b.panel((x-.27, -16.8), (x+.27, -16.8), z, z+1.,
                    scale(red, 1.34*.71**k), LIGHT)
        if j != 9:
            b.panel((x, -16.8), (x+3.41, -16.8), 147.6, 148.09, red, LIGHT)
        for floor in (2, 3, 7, 12, 15, 18):
            if r.random() < .32:
                z = 76.87+3.99*floor
                b.panel((x+.49, -16.13), (x+r.uniform(.89, 2.76), -16.13),
                        z, z+r.uniform(.48, .92),
                        scale(r.choice((WARM, ICE)), r.uniform(.12, .97)), LIGHT)
    utilities(b, -1., 0., 18., 17., 155.13, 2, False)


def _hotel(b):
    """Strips of warm rooms below the stepped roof of a third, lower building."""
    r = Random(940)
    roof = Random(16383)
    b.facade(0., 0., 0., 47., 36., 111., 0, scale(WARM, .26), NIGHT, 2.49, 3.5, 3.)
    for i in range(4):
        w, d, z = 48.-8.7*i, 37.-4.1*i, 111.+2.1*i
        x0 = -.91*i
        form = corners(x0, 0., w, d, 3.)
        b.perimeter(form, z, z+2.1, NIGHT)
        b.closed(form, z+2.1, STEEL)
        led = IVORY if i in (0, 3) else AMBER
        # The parapet lighting comes in sections of slightly different
        # brightness, interrupted by stair towers and air intake grilles.
        rim = corners(x0, 0., w+.18, d+.18, 3.)
        for j, q in enumerate(rim):
            p = rim[j-1]
            n = max(1, round(hypot(q[0]-p[0], q[1]-p[1])/4.1))
            dx, dy = (q[0]-p[0])/n, (q[1]-p[1])/n
            for k in range(n):
                x, y = p[0]+k*dx, p[1]+k*dy
                gain = roof.uniform(1.05, 3.46) if i in (0, 3) else roof.uniform(.08, .52)
                if roof.random() < .11:
                    gain *= .13
                b.panel((x, y), (x+.984*dx, y+.984*dy), z+1.69, z+2.02,
                        scale(led, gain), LIGHT)
    b.block(-4.17, .94, 119.4, 12.62, 13., 2.68, NIGHT)
    b.block(12.82, -14.79, 111., 5.6, 8.6, 4.3, NIGHT)
    b.block(12.82, -13.98, 115.3, 3.18, 5.42, 1.47, STEEL)
    b.panel((11.43, -19.12), (14.4, -19.12), 113.9, 114.45,
            scale(AMBER, 1.36), LIGHT)
    for x in (-17.2, -8.4, 2.1, 13.4):
        b.block(x, -18.28, 14., .94, 1.09, 96.6, STEEL)
    b.block(-3.1, -18.54, 14., 5.6, 2.08, 99., NIGHT)
    b.block(-3.1, -18.8, 114.5, 6.2, 3.1, 4.72, NIGHT)
    b.headlight(-1.9, -17.5, 119.92, .82, scale(RED, 4.1))
    for j in range(12):
        z = 69.+3.5*j
        b.block(0., -18.08, z-.09, 41., .83, .51, NIGHT)
        if r.random() < .71:
            b.panel((-4.61, -19.64), (-1.8, -19.64), z, z+.68,
                    scale((.14, .29, 1.), r.uniform(.07, .48)), LIGHT)
        for i in range(15):
            x = -19.7+2.64*i
            if r.random() > (.33 if j < 9 else .75):
                continue
            tint = r.choice((AMBER, AMBER, AMBER, WARM, IVORY))
            gain = r.uniform(.041, .59)*(2.06 if j>8 else .66)
            bottom = z+r.uniform(.31, .61)
            width = r.uniform(.56, 1.78)
            top = bottom+r.uniform(.32, 1.54)
            b.panel((x, -18.13), (x+width, -18.13), bottom, top,
                    scale(tint, gain), LIGHT)
            # Recessed lamp behind the blind. Some rooms only show a strip.
            if r.random() < .63:
                b.panel((x+.07, -18.16), (x+.86*width, -18.16), top-.17, top,
                        scale(tint, 3.41*gain), LIGHT)
            if r.random() < .43:
                b.block(x+width*.38, -18.2, bottom, .143, .19, top-bottom, NIGHT)
    for x, z, size in ((-18.93, 109.3, 1.16), (-16.1, 105.22, .82), (-10.68, 109.89, .99),
                       (-5.28, 105.41, .87), (3.16, 105.22, 1.07), (7.14, 95.22, .73),
                       (16.78, 109.46, 1.16)):
        b.headlight(x, -18.69, z, size, scale(AMBER, r.uniform(3.9, 9.3)))


# Bearings and offsets are layout choices in the procedural city. The first
# pair is an address in the lot grid, the second is the final world position.
TOWERS = (
    ((-977., -1010.), (-890., -947.), -45., _glass_shaft),
    ((-345., -814.), (-303., -815.), -37., _red_parapet),
    ((-770., -1089.), (-662., -1080.), -28., _hotel),
)


def _reserved(lot):
    (xa, _), (ya, _), (xb, _), (yb, _) = lot
    return any(xa < x < xb and ya < y < yb for (x, y), *_ in TOWERS)


def _terrace_lights(b):
    """A handful of lit terraces and upper shops along the southern avenues."""
    r = Random(10573)
    kinds = np.frombuffer(b.mat, 'i') == ROOF
    roofs = np.frombuffer(b.xyz, 'f').reshape(-1, 4, 3)[kinds]
    if not len(roofs):
        return
    centers = roofs.mean(axis=1)
    # Use world addresses to find actual roof edges, including setbacks.
    for a, c, lamp in ((-798, -585, WARM), (-752, -587, IVORY), (-671, -514, AMBER),
                       (-371, -239, AMBER), (-350, -294, IVORY), (-337, -215, RED),
                       (-345, -352, WARM), (-351, -418, RED), (-235, -346, WARM),
                       (-283, -516, AMBER), (-319, -607, ICE), (-467, -775, WARM),
                       (334, -330, ICE), (219, -477, IVORY), (407, -242, RED)):
        d2 = (centers[:, 0]-a)**2+(centers[:, 1]-c)**2
        i = d2.argmin()
        if d2[i] > 64.:
            continue
        x, y, z = map(float, roofs[i, 0])
        span = float(roofs[i, 1, 0]-x)
        group = min(span*.68, r.uniform(4., 12.))
        x += r.uniform(.11, .76)*(span-group)
        b.block(x+.5*group, y-.13, z-.26, group+.66, .43, .94, NIGHT)
        b.panel((x, y-.38), (x+group, y-.38), z-.06, z+.53,
                scale(lamp, r.uniform(.067, .39)), LIGHT)
        # A few shop fronts are still open on the eastern avenue.
        if a > 0:
            west = float(roofs[i, 0, 0])-.22
            tint = (.07, .61, 1.) if a==334 else (.96, .09, .24)
            if a==407:
                b.panel((west, y+6.56), (west, y+8.1), z-23.21, z-16.13,
                        scale(RED, 2.27), LIGHT)
            else:
                height = z-(12.11 if a==219 else 8.92)
                b.panel((west, y+10.57), (west, y+15.3), height-1.86, height,
                        scale(tint, 3.23), LIGHT)
                b.panel((west, y+11.19), (west, y+14.76), height-5.43, height-4.23,
                        scale(IVORY, 4.39), LIGHT)
            b.panel((x+.11, y-.19), (x+.46*group, y-.19), z-3.16, z-1.89,
                    scale(tint, 1.84), LIGHT)
        count = max(2, round(group/1.69))
        for j in range(count):
            if j and r.random() < .31:
                continue
            px = x+(j+.5)*group/count
            glow = lamp if j < 2 else r.choice((lamp, IVORY, WARM))
            b.headlight(px, y-.49, z+.39, r.uniform(.77, 1.26),
                        scale(glow, r.uniform(.98, 5.37)*(2.13 if a > 0 else 1.)))
            b.panel((px-.57, y-.06), (px+.48, y-.06), z-1.16, z-.28,
                    scale(glow, r.uniform(.067, .56)), LIGHT)


def _apartments(b):
    """Set back two taller apartment stacks above existing western podiums."""
    r = Random(9013)
    for x, y, base, w, d, count in ((-797.5, -584.6, 92.4, 25.8, 17.8, 20),
                                   (-751.7, -587.3, 82.5, 15.6, 17.7, 13)):
        h = 3.3*count
        z = base+h
        b.facade(x, y, base, w, d, h, 1, scale(WARM, .16), NIGHT, 3.02, 3.3)
        b.block(x-.82, y+.31, z, w-.93, d-.82, 1.94, STEEL)
        b.block(x-2.73, y+1.56, z+1.94, .49*w, .57*d, 3.1, NIGHT)
        b.block(x+.39*w, y, base, 1.81, d+.96, h+1.15, STEEL)
        edge = y-.5*d
        b.block(x-.27*w, edge-.22, base, .79, 1.13, h+1.15, STEEL)
        for j in range(count):
            level = base+3.3*j
            b.block(x+.16*w, edge-.32, level, .41*w, .86, .45, NIGHT)
            for bay in (-.44, -.21, .14, .27):
                if r.random() < .34:
                    left = x+bay*w
                    b.panel((left, edge-.12), (left+1.24, edge-.12),
                            level+.81, level+r.uniform(1.34, 2.56),
                            scale(AMBER, r.uniform(.12, .97)), LIGHT)
            if r.random() < .64:
                p = x-.5*w-.11
                b.panel((p, edge+3.57), (p, edge+5.14), level+.64, level+1.43,
                        scale(WARM, r.uniform(.15, .91)), LIGHT)
        b.headlight(x-.28*w, y+2.14, z+5.35, .53, scale(RED, 2.9))


def _warm_rooms(b):
    """Groups of occupied suites on two faces below the western roof."""
    r = Random(6714)
    for j in range(24):
        z = 31.+3.95*j
        for i in (0, 1, 4, 7, 8, 9):
            if r.random() < .64:
                continue
            x = -356.+4.6*i
            y = 66.+4.6*i
            tint = r.choice((AMBER, WARM, WARM, IVORY))
            light = r.uniform(.08, 1.11)
            h = r.uniform(.4, 1.71)
            b.panel((x, 61.71), (x+1.9, 61.71), z, z+h,
                    scale(tint, light), LIGHT)
            if r.random() < .66:
                b.panel((-361.3, y), (-361.3, y+2.2), z, z+.63,
                        scale(tint, light*.62), LIGHT)


def install():
    """Reserve three lots in the film grid and place the rotated buildings."""
    if getattr(city.landmarks, '_skyline', False):
        return
    old_plan, old_landmarks = film_grid._plan, city.landmarks
    old_trade_center, old_blocks = city.trade_center, city._blocks

    def plan(*args):
        lots, changes = old_plan(*args)
        return [lot for lot in lots if not _reserved(lot)], changes

    def landmarks(b):
        old_landmarks(b)
        for _, (x, y), yaw, build in TOWERS:
            start = len(b.xyz)
            build(b)
            pts = np.frombuffer(b.xyz, np.float32, offset=start*4).reshape(-1, 3)
            a = radians(yaw)
            rot = np.array(((cos(a), sin(a)), (-sin(a), cos(a))), 'f')
            pts[:, :2] = pts[:, :2] @ rot + (x, y)
            del pts  # release the buffer before appending more quads

    def trade_center(b):
        old_trade_center(b)
        # Leave the more distant western cornice dim during the show.
        # The nearer eastern building now supplies the brighter red accent.
        xyz = np.frombuffer(b.xyz, 'f').reshape(-1, 4, 3)
        rgb = np.frombuffer(b.rgb, 'f').reshape(-1, 3)
        mask = (np.frombuffer(b.mat, 'i') == LIGHT) & (xyz[:, :, 2].min(1) >= 128.)
        rgb[mask] *= (.12, .23, .19)
        del xyz, rgb
        _warm_rooms(b)

    def blocks(b, grid):
        old_blocks(b, grid)
        _terrace_lights(b)
        _apartments(b)

    landmarks._skyline = True
    film_grid._plan = plan
    city.landmarks = landmarks
    city.trade_center = trade_center
    city._blocks = blocks
