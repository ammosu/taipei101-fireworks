"""The central block, retail frontage, civic square and neighbours."""
from math import cos, hypot, pi, sin
from random import Random

from city_buildings import tower_block, utilities
from city_geometry import (
    AMBER, CONCRETE, COPPER, CURTAIN, ICE, IVORY, LIGHT, MATTE, NIGHT, RED, ROOF,
    STEEL, TILES, WARM, corners, quad_uv, rectangle, ring, rounded_tower, scale,
    tree,
)


def shopping_mall(b):
    """Low podium against the north side of 101 with a ribbed barrel roof."""
    x, y, w, d = -11., 93., 143., 124.
    b.facade(x, y, 0., w, d, 35., 2, scale(IVORY, .39), STEEL, 2., 5.5)
    b.block(0, 32, 0, 49, 10, 26, STEEL)
    b.band(x, y, 33, w+2, d+2, 4., 1.5, CONCRETE)
    for level in (5., 8.5, 15., 22., 28.):
        b.band(x, y, level, w+1., d+1., .85, .6, STEEL)
    for px, py in rectangle(x, y, w-9., d-8.):
        b.block(px, py, .05, 11., 11., 38., STEEL)
    # Diagonal barrel-vaulted skylight. The eaves shorten at both sides.
    def profile(i, j, rise=0.):
        a, c = i*3.3, j*(3.19-.088*abs(i))
        return (x+.7071*(a-c), y+.7071*(a+c), 36.5+12.5*cos(pi*i/28)+rise)
    for i in range(-14, 14):
        n = i % 4
        # Light through the barrel roof falls off at the ends of the nave.
        # Each panel gets a mildly different transmission.
        for cell in range(-16,16,2):
            strength = [.032,.105,.133,.114][n]*(.9+.21*cos((cell+1)*.225))
            strength *= 1.+.17*sin(i*7.51+(cell+1)*.93)
            tone = scale((1.,.683,.48),strength)
            b.quad(profile(i,cell), profile(i+1,cell), profile(i+1,cell+2),
                   profile(i,cell+2),tone,LIGHT)
        if n == 0:
            b.quad(profile(i, -16, .47), profile(i+.28, -16, .47),
                   profile(i+.28, 16, .47), profile(i, 16, .47), CONCRETE)
        for sign in (-16, 16):
            a, c = profile(i, sign), profile(i+1, sign)
            b.quad(a, a[:2]+(35.,), c[:2]+(35.,), c, STEEL)
        for j in (-16, -11, -6, -1, 4, 9, 14):
            b.quad(profile(i, j, .23), profile(i+1, j, .23), profile(i+1, j+.17, .23),
                   profile(i, j+.17, .23), CONCRETE)
    for sx in (-1, 1):
        for sy in (-1, 1):
            utilities(b, x+sx*53, y+sy*42, 24., 22., 35., 7)
    for index in range(22):
        px = x-62+index*6
        b.panel((px+4, y+d*.5+.24), (px, y+d*.5+.24), 3, 9,
                scale(WARM, b.rng.uniform(.034, .78)), LIGHT)
    for index in range(8):
        px = x-48+index*14.
        b.panel((px+4.4, y+d*.5+1.04), (px, y+d*.5+1.04), 9., 16.,
                scale(IVORY, b.rng.uniform(.28, 1.83)), LIGHT)
    for sign in (-1, 1):
        for index in range(10):
            py = y-54+index*11.
            b.panel((x+sign*(w*.5+1.), py), (x+sign*(w*.5+1.), py+3.7),
                    7.4, 15., scale(IVORY, b.rng.uniform(.08, 1.6)), LIGHT)
    b.panel((x+46., y+d*.5+1.09), (x+63., y+d*.5+1.09),
            8., 26., scale((.74, .82, .97), 1.17), LIGHT)
    b.band(x, y, 33.74, w+2.3, d+2.3, .62, .38, scale(IVORY, .15), LIGHT)


def nan_shan(b):
    """Two folded, tapering blades enclosing recessed north/south balconies."""
    x, y = 216., 86.
    b.facade(x+10, y, 0, 110, 92, 34, 2, scale(ICE, 1.4), STEEL)
    b.band(x+10, y, 33, 111, 93, 1.5, 1., STEEL)
    for side in (-1, 1):
        utilities(b, x+10+side*46, y, 16, 74, 34., 7)
    for side in (-1, 1):
        def edge(t):
            # Cant each blade inward towards the summit.
            center = x+side*(25.-12.*t)
            return rectangle(center, y, 19.-3.*t, 62.-6.*t)
        lo, hi = edge(0.), edge(1.)
        for k in range(4):
            uv = quad_uv(64/96, k*.25, (90 if k%2==0 else 73)/96, k*.25+.54)
            b.quad(lo[k-1]+(33.,), lo[k]+(33.,), hi[k]+(271.5,), hi[k-1]+(271.5,),
                   scale(ICE, .143), CURTAIN, uv)
            for j in range(4 if k % 2 else 23):
                a = j/(4 if k % 2 else 23)
                def rib(t, fraction):
                    v = edge(t)
                    p, q = v[k-1], v[k]
                    return (p[0]*(1-fraction)+q[0]*fraction+[-.16, 0., .16, 0.][k],
                            p[1]*(1-fraction)+q[1]*fraction+[0., -.16, 0., .16][k], 33+238.5*t)
                if j == 0:
                    width = .053 if k % 2 else .017
                    b.quad(rib(.01, a), rib(.01, a+width), rib(1, a+width), rib(1, a),
                           (.173, .168, .156), LIGHT)
                else:
                    b.quad(rib(0, a), rib(0, a+.005), rib(1, a+.005), rib(1, a), STEEL)
            if k % 2 == 0:
                for t in (.763, .79, .813, .849, .865, .89, .911, .992):
                    b.quad(rib(t, .02), rib(t, .98), rib(t+.004, .98), rib(t+.004, .02),
                           scale(WARM, .063 if t < .85 else .15), LIGHT)
        b.closed(hi, 271.5, (.059, .056, .054), LIGHT)
        cx = x+side*13.
        for j in range(9):
            b.deck(cx, y-22.+5.55*j, 271.57, 11., 4.2, TILES)
            b.deck(cx, y-22.+5.55*j, 271.6, 9.7, 3.3, STEEL)
        for p in (hi[0], hi[2]):
            b.headlight(*p, 271.8, .83, scale(RED, 3))
    # Central core stepped in from the blades.
    for i in range(50):
        w = 34.-23.*i/50
        z = 34+4.5*i
        b.block(x, y, z, w, 48., 4.39, NIGHT)
        if i < 47:
            b.perimeter(rectangle(x, y, w+.2, 49.), z+.7, z+3.5,
                        scale(ICE, .066 if i % 8 else .018), LIGHT)
        if b.rng.random() < .48:
            for k in range(b.rng.randint(1, 4)):
                xi = x+b.rng.uniform(-.35, .35)*w
                b.panel((xi+1.6, y+24.55), (xi, y+24.55), z+2, z+3.25,
                        scale(IVORY, b.rng.uniform(.26, 1.34)), LIGHT)
    for px in (-12., 12.):
        for i in range(12):
            b.block(x+px, y-26.+i*4.7, 249., .47, .4, 22.6, STEEL)
    for i in range(6):
        b.block(x-6.5+i*2.6, y+24., 244., .54, .64, 25., CONCRETE)
    for i in range(3):
        b.panel((x-5., y+24.8), (x+5., y+24.8), 250.+i*4., 251.6+i*4.,
                (.29, .287, .221), LIGHT)
    # Text-free, warm top-floor windows and inclined anodised mullions.
    rng = Random(145)
    for side in (-1., 1.):
        cx = x+side*13.8
        for j in range(7):
            a = cx-7.3+2.11*j
            for floor in range(3):
                h = 253.+4.8*floor
                tint = rng.choice([WARM, WARM, IVORY, ICE])
                b.panel((a, y+29.3), (a+1.83, y+29.3), h, h+3.47,
                        scale(tint, rng.uniform(.039, .38)), LIGHT)
                if rng.random() < .33:
                    b.headlight(a+.7, y+29.4, h+2.9, .77, scale(tint, rng.uniform(.57, 1.4)))
    for sign in (-1, 1):
        for i in range(36):
            # Recessed, narrow glazed seams between the core and outer fins.
            z = 45.+i*5.3
            p = x+sign*(20.-12.*(z-33.)/238.)
            b.panel((p, y+31.), (p+sign*1.5, y+31.), z, z+3.4,
                    scale(IVORY, b.rng.uniform(.04, .31)), LIGHT)
        for i in range(6):
            px = x+sign*12.+i-3.
            b.headlight(px, y+25., 271.93, 1.19, scale(IVORY, b.rng.uniform(.4, 2.4)))
    for j in range(25):
        # White wall-wash and architectural highlights at the building's feet.
        pc = x-43.+3.76*j
        b.panel((pc, y+46.67), (pc+2.7, y+46.67), 8., 17.1,
                scale(ICE, b.rng.uniform(.35, 1.83)), LIGHT)
        b.headlight(pc, y+47.2, 16.7, 1.8, scale(ICE, b.rng.uniform(1.1, 4.5)))


def sky_tower(b):
    """Dark rounded shaft with a diagonally clipped open crown."""
    x, y = 126., 326.
    tower_block(b, x, y, 78., 77., 30., 2, 1.2, scale(WARM, .87))
    outline = rounded_tower(x, y, 45., 51., 11., 6)
    for i, p in enumerate(outline):
        q = outline[i-1]
        length = hypot(p[0]-q[0], p[1]-q[1])
        top_p, top_q = 264.8+.675*(p[0]-x), 264.8+.675*(q[0]-x)
        u = 64 + i % 16
        b.panel(q, p, 30, 241, scale((.72, .85, .92), .167), CURTAIN,
                quad_uv(u/96, .25, (u+max(1, round(length/2.6)))/96, .78))
        # The sloped open frame rises above lit service levels.
        b.quad(q+(top_q-.76,), p+(top_p-.76,), p+(top_p,), q+(top_q,), STEEL)
        n = max(2, round(length/1.85))
        for j in range(n):
            alpha = j/n
            px = q[0]+(p[0]-q[0])*alpha
            py = q[1]+(p[1]-q[1])*alpha
            high = top_q+(top_p-top_q)*alpha
            b.block(px, py, 32, .43, .43, high-32, NIGHT)
            b.block(px, py, 238, .68, .68, high-238, TILES)
        if i % 3 == 0:
            b.headlight(*p, top_p+.26, .54, scale(RED, 1.4))
    b.closed(outline, 240.95, TILES)
    outer = rounded_tower(x, y, 45.77, 51.77, 11., 6)
    for z in range(50, 241, 22):
        b.perimeter(outer, z, z+1.45, NIGHT)
    r = Random(482)
    for z in (239., 243., 247., 251.):
        main = rounded_tower(x, y, 42., 48., 10., 6)
        b.perimeter(main, z, z+.87, STEEL)
        b.closed(main, z+.87, (.091, .099, .098), LIGHT)
        for _ in range(14):
            b.headlight(x+r.uniform(-17., 17.), y+r.uniform(-20., 20.),
                        z+2.3, r.uniform(.9, 2.3), scale(IVORY, r.uniform(.6, 2.5)))
        b.facade(x, y, z+.87, 27., 37., 3., 2, scale(IVORY, 1.84), NIGHT, 2., 3.)
    # Exposed mechanical floor visible through the sloping crown.
    plant = Random(812)
    for j in range(5):
        a = x-5.+j*3.8
        b.block(a, y-4., 254.86, 3.4, 15., 2.8, STEEL)
        for i in range(4):
            b.closed(ring(a, y-9.8+3.7*i, 2.87, 2.87, 8), 257.71, NIGHT)
    for j in range(19):
        px, py = x+plant.uniform(-11., 11.), y+plant.uniform(-14., 14.)
        if j % 3 == 0:
            b.block(px, py, 254.87, 1.46, 1.28, 3., TILES)
        else:
            b.headlight(px, py, 256., plant.uniform(.78, 1.37),
                        scale(IVORY, plant.uniform(.25, 2.28)))
    for sign in (-1., 1.):
        for i in range(8):
            px = x+12.8*sign
            py = y-17.+4.28*i
            b.panel((px, py), (px, py+3.9), 254.93, 255.94,
                    scale(ICE, plant.uniform(.083, .28)), LIGHT)
    for j in range(42):
        z = 36.6+j*4.6
        if j in (1, 5, 7, 10, 15, 22, 23, 24, 30, 36):
            continue
        value = r.uniform(.021, .073) * (.59 if j < 25 else 1.)
        for i, q in enumerate(outer):
            p = outer[i-1]
            b.panel(p, q, z, z+2.65, scale((.83, .89, .98), value*r.uniform(.57, 1.28)), LIGHT)
            if i % 6:
                continue
            count = int(hypot(q[0]-p[0], q[1]-p[1])/2.9)
            for k in range(count):
                t = (k+.5)/count
                px = q[0]*t+p[0]*(1.-t)
                py = q[1]*t+p[1]*(1.-t)
                cx, cy = x+1.01*(px-x), y+1.01*(py-y)
                tint = plant.choice([WARM, IVORY, ICE, ICE])
                power = plant.uniform(.066, .38) if plant.random() < .28 else plant.uniform(.002, .041)
                b.block(cx, cy, z+.2, 1.63 if i % 12 else .69,
                        1.63 if i % 12 == 0 else .69, 1.77, scale(tint, power), LIGHT)
    for i, p in enumerate(outer):
        if i % 6:
            continue
        for j in range(48):
            z = 33.+4.38*j
            b.block(*p, z, .49, .51, 4.18, scale(ICE, r.uniform(.032, .117)), LIGHT)


def trade_center(b):
    """Exhibition hall, convention block, red crown and hotel."""
    x, y = -201., 14.
    b.block(x, y, 0, 145., 135., 35., COPPER)
    b.deck(x, y, 35.12, 131, 118, NIGHT, ROOF, quad_uv(0, 0, .92, .92))
    for j in range(4):
        for i in range(6):
            for side in (-1., 1.):
                b.block(x-58+23*i+(j%2)*6, y+side*68, 5+j*7.1, 13., 11., 5., COPPER)
                b.block(x+side*72., y-56+21*i+(j%2)*6, 5+j*7.1, 11., 13., 5., CONCRETE)
    for i in range(8):
        b.block(x, y-52+i*14.7, 35., 120, 1.2, 1., TILES)
    _hall_roof(b,x,y)
    tower_block(b, -346, -21, 82, 86, 39, 0, .38)
    x, y = -335., 87.
    b.facade(x, y, 0., 52., 50., 134.7, 0, scale(WARM, .061), STEEL, 3.2, 3.94)
    b.block(x, y, 134.7, 24., 17., 8.2, TILES)
    utilities(b, x, y, 46., 44., 134.7, 6)
    for i in range(11):
        for side in (-1, 1):
            b.block(x+side*25.83, y-23+i*4.6, 6., .87, 1.05, 132., CONCRETE)
            b.block(x-23+i*4.6, y+side*25.2, 6., 1.05, .87, 132., CONCRETE)
            b.panel((x-23+i*4.6, y+side*25.84), (x-22.2+i*4.6, y+side*25.84),
                    128., 137., scale((1., .006, .084), 1.49), LIGHT)
            b.panel((x+side*26.33, y-23+i*4.6), (x+side*26.33, y-22.2+i*4.6),
                    128., 137., scale((1., .006, .084), 1.49), LIGHT)
    b.band(x, y, 137, 52.3, 52.6, .85, .32, scale((1., .006, .084), 1.34), LIGHT)
    # The adjacent hotel has stepped wings and a pale gold roof outline.
    x, y = -211., 224.
    b.facade(x, y, 0., 115., 65., 17., 2, scale(IVORY, .65), STEEL, bevel=12.)
    b.facade(x, y, 17., 38., 33., 76., 1, scale(WARM, 1.75), TILES, bevel=7.)
    b.perimeter(corners(x, y, 38.4, 33.4, 7.), 92., 93.1, scale(IVORY, 1.2), LIGHT)
    b.perimeter(ring(x, y, 23., 21., 14), 93., 95.4, TILES)
    b.closed(ring(x, y, 23., 21., 14), 95.4, (.094, .034, .019), LIGHT)
    for dx in (-1., 1.):
        for dy in (-1., 1.):
            for j in range(3):
                px, py = x+dx*(16.+j*12.4), y+dy*(9.5+j*6.9)
                h = 91.5-2.2*j
                outline = corners(px, py, 17.5, 17.6, 2.3)
                b.facade(px, py, 17., 17.5, 17.6, h-17., 1, scale(WARM, 1.77), STEEL, 3.1, 3.8, 2.3)
                for k, q in enumerate(outline):
                    p = outline[k-1]
                    if (p[0]+q[0]-2.*px)*dx+(p[1]+q[1]-2.*py)*dy > -14.:
                        b.panel(p, q, h, h+.73, scale(IVORY, 1.94), LIGHT)
                for k in range(16):
                    level = 20.+k*4.09
                    if b.rng.random() < .17:
                        continue
                    a = px+dx*8.86
                    b.panel((a, py+2.), (a, py+5.5), level, level+1.85,
                            scale(AMBER, b.rng.uniform(.44, 1.71)), LIGHT)
                    if j % 2:
                        b.block(px-2., py+dy*8.89, level, 3., .26, 1.54,
                                scale(WARM, b.rng.uniform(.44, 1.43)), LIGHT)
            b.block(x+dx*46., y+dy*23., 17., 2.1, 2.2, 73., CONCRETE)


def _hall_roof(b,x,y):
    """Service walks, low ventilators and plant along the edges of the hall."""
    r = Random(52978)
    for j in range(7):
        dy = y-44.6+14.7*j
        for i in range(7):
            dx = x-51.+i*17.
            color = scale((.104,.116,.108),r.uniform(.49,1.24))
            b.deck(dx,dy,35.24,16.51,13.,color,ROOF,quad_uv(.23,.33,.68,.99))
            if (j+i)%4 == 0:
                b.block(dx,dy-2.7,35.31,9.,2.72,.73,TILES)
                b.deck(dx,dy-2.7,36.06,8.51,2.18,STEEL)
        for k in (-1,1):
            for m in range(3):
                dx = x+63.*k
                c = dy-4.1+m*4.12
                b.block(dx,c,35.17,6.3,3.79,1.63,CONCRETE)
                b.closed(ring(dx,c,3.24,3.22,10),36.84,NIGHT)
            if j in (1,5):
                b.headlight(x+66.2*k,dy,38.9,.95,scale(WARM,.83))
    for sign in (-1,1):
        b.block(x,y+60.*sign,35.13,124.,1.32,.77,STEEL)
        b.block(x,y+64.*sign,35.05,140.,.61,.92,TILES)
        for i in range(9):
            dx = x-61.+i*15.3
            b.block(dx,y+57.*sign,35.,7.1,4.23,2.32,COPPER)
            if i in (1,4,6):
                b.deck(dx,y+57.*sign,37.39,6.5,3.2,STEEL)
                b.headlight(dx+3.,y+57.*sign,37.54,.75,scale(ICE,1.51))
    for sign in (-1,1):
        for i in range(6):
            dx,dy = x-58.+23.*i,y+sign*73.83
            b.panel((dx-5.5,dy),(dx+5.5,dy),1.35,4.8,scale(WARM,r.uniform(.043,.53)),LIGHT)
            b.deck(dx,dy+sign*2.1,4.89,11.46,4.3,STEEL)
            for j in range(-1,2):
                b.headlight(dx+j*4.,dy+sign*4.3,4.58,.48,scale(IVORY,r.uniform(.75,3.9)))


def _retail_arcade(b, x, y, length, outward, height, accent):
    """Shop windows and a lit, cantilevered arcade wrapping a corner.

    x,y locate the centre of the run. The outward vector points away from the
    face, and the length axis follows it anticlockwise.
    """
    rng = Random(int(x*562+y*859))
    a, c = outward

    def point(s, t, h):
        return (x-s*c+t*a, y+s*a+t*c, h)

    def sign(i, j, depth, z1, z2, light, mat=LIGHT):
        b.quad(point(i, depth, z1), point(j, depth, z1),
               point(j, depth, z2), point(i, depth, z2), light, mat)

    longest = length*.5
    sign(-longest, longest, -.15, 0, height, STEEL, MATTE)
    count = int(length/4.8)
    for i in range(count):
        s = length*(i/count-.5)
        end = s+length/count-.21
        hue = rng.choice([IVORY, WARM, accent, IVORY])
        strength = rng.uniform(.18, 1.31)
        if 92 < x < 178 and y < 275:
            strength *= 2.82
            hue = tuple(.52*a+.48*c for a,c in zip(hue,ICE))
        if rng.random() < .16:
            strength *= .049
        sign(s, end, .13, .7, 6.9, scale(hue, strength))
        sign(s, end, .15, 9.4, height-.7, scale(hue, strength*.117))
        sign(s, s+.29, .26, .05, height, CONCRETE, MATTE)
        b.quad(point(s, .35, 7.7), point(end, .35, 7.7),
               point(end, 4.8, 7.7), point(s, 4.8, 7.7), scale(hue, strength*.53), LIGHT)
        b.quad(point(s, .36, .33), point(end, .36, .33),
               point(end, 7.7, .33), point(s, 7.7, .33), scale(hue, strength*.51), LIGHT)
        b.headlight(*point(s, 4.65, 7.9), rng.uniform(.67, 1.31), scale(hue, strength*6.9))
        if i % 3 == 0:
            for j in range(7):
                b.headlight(*point(s, 5.26, .63+.75*j), .28, scale(hue, 1.34))
    sign(-longest, longest, 4.82, 6.8, 7.5, scale(accent, 2.79))
    sign(-longest+.3, longest-.3, .37, height-1.38, height, scale(accent, 1.76))
    # A few bright architectural light boxes, always text-free.
    start = -longest+1.8
    for j in range(rng.randint(1, 3)):
        w = min(length*.28, rng.uniform(11., 19.))
        sign(start, start+w, .45, 9.1, height-2., scale(accent, rng.uniform(.5, 1.58)))
        for i in range(4):
            offset = start+1.+i*(w-2.)*.25
            sign(offset, offset+w*.19, .46, 10.4, height-3.,
                 scale(rng.choice([accent, WARM, IVORY]), rng.uniform(.73, 2.55)))
        start += w+6.
        if start > longest-w-6:
            break


def _plazas(b):
    # Broad, bright canopies opposite the 101 mall.
    _retail_arcade(b, 105., 24., 85., (-1., 0.), 21., (.35, .79, 1.))
    _retail_arcade(b, 108., 118., 45., (-1., 0.), 27., (.75, .83, 1.))
    _retail_arcade(b, 135., 149., 53., (0., 1.), 22., WARM)
    _retail_arcade(b, 107., 220., 58., (-1., 0.), 31., (.93, .59, .93))
    _retail_arcade(b, 154., 251., 86., (0., 1.), 25., IVORY)
    _retail_arcade(b, 248., 258., 70., (0., 1.), 29., (1., .54, .46))
    _retail_arcade(b, 219., 365., 83., (0., 1.), 23., (.53, .74, 1.))
    _retail_arcade(b, 169., 326., 65., (-1., 0.), 24., IVORY)
    _retail_arcade(b, -337., 260., 77., (0., 1.), 21., (.65, .8, 1.))
    _retail_arcade(b, 394., 363., 101., (0., 1.), 24., (.91, .67, .36))
    _retail_arcade(b, 322., 318., 72., (-1., 0.), 18., WARM)
    _retail_arcade(b, 280., 315., 67., (1., 0.), 39., (.92, .78, .87))
    _retail_arcade(b, 265., 257., 25., (0., 1.), 19., (1., .67, .47))
    # Terrace lighting on low retail roofs.
    for x, y, w, d, z, hue in (
        (133, 28, 61, 110, 21, (.32, .65, 1.)),
        (155, 219, 95, 64, 29, IVORY),
        (251, 225, 69, 65, 34, (1., .028, .182)),
        (227, 328, 96, 76, 34, WARM),
        (232, 432, 84, 74, 53, IVORY),
    ):
        b.facade(x, y, 12., w-1.8, d-2.4, z-8., 1, scale(hue, .46), STEEL, 3.1, 4.2)
        if y < 260:
            b.band(x, y, z, w, d, 1.8, 1.25, scale(hue, .48), LIGHT)
            b.band(x, y, z+3.7, w-.4, d-.4, .76, .62, scale(hue, 1.31), LIGHT)
        else:
            # Recessed terraces, intermittent vertical light boxes.
            b.band(x, y, z, w, d, 1.8, 1.25, STEEL)
            b.band(x, y, z+3.7, w-.4, d-.4, .76, .62, CONCRETE)
            glint = Random(x*121+y*324)
            for j in range(14):
                px = x-w*.455+j*w*.065
                if glint.random() < .26:
                    continue
                color = glint.choice([WARM, IVORY, IVORY, ICE])
                b.panel((px, y+d*.5), (px+w*.053, y+d*.5), z-5.1, z-.7,
                        scale(color, glint.uniform(.12, .92)), LIGHT)
                b.headlight(px, y+d*.5, z+1.96, 1.2, scale(color, glint.uniform(.39, 1.96)))
    # Entry ramps and pockets of trees around the food court.
    for px in (-92., 68.):
        for j in range(18):
            py = -68+j*12.
            if j % 6:
                tree(b, px, py, b.rng.uniform(2.1, 5.7))
            b.headlight(px, py, 5.2, .92, scale(WARM, b.rng.uniform(1.17, 6.3)))
    b.block(-156., 347., 1.1, 72., 18., 11.4, NIGHT)
    b.panel((-189., 356.2), (-123., 356.2), 4.6, 12.,
            scale((.386, .17, 1.), 3.41), LIGHT)
    for i in range(22):
        a = -189.+i*3.
        b.headlight(a, 355.4, 13.5, 1.52, scale((.67, .49, 1.), 11.))
        b.panel((a, 337.8), (a+2.57, 337.8), 2., 11.,
                scale((.47, .25, 1.), b.rng.uniform(.42, 4.7)), LIGHT)
    # Spectators on the closed streets. A phone screen subtends much less
    # than a pixel, so represent it with a dimmer, slightly oversized point.
    for x, y, px, py, n, tint in (
        (-148., 318., 45., 24., 1430, (.51, .32, 1.)),
        (83., 139., 6., 90., 1780, ICE),
        (4., -89., 108., 11., 1580, (1., .57, .73)),
        (-184., -89., 64., 12., 1260, (1., .59, .83)),
        (-101., -3., 6., 56., 680, WARM),
        (22., 170., 78., 7., 620, IVORY),
    ):
        for _ in range(n):
            cx, cy = b.rng.gauss(x, px), b.rng.gauss(y, py)
            level = b.rng.uniform(1.64, 2.35)
            c = b.rng.choice([IVORY, tint, tint, ICE])
            b.headlight(cx, cy, level, b.rng.uniform(.19, .58),
                        scale(c, min(8., b.rng.expovariate(.52))), False)
    for i in range(117):
        px, py = b.rng.uniform(-90., 69.), b.rng.uniform(181., 320.)
        if b.rng.random() < .31:
            b.block(px, py, .12, 1.76, 3.7, .86, b.rng.choice([STEEL, NIGHT, TILES]))
        if min(abs(px+90.), abs(px-69.), abs(py-181.), abs(py-320.)) < 18.:
            b.headlight(px, py, 2.83, 1.17, scale(WARM, b.rng.uniform(.46, 3.89)))
    # A softly illuminated ring of access ways and clustered festive lights.
    for left, right, y, hue in ((-90., 61., 179., IVORY), (-89., 68., 319., WARM),
                                (-244., -62., 330., (.57, .42, 1.)),
                                (-191., 66., -74., WARM), (-278., -147., 132., ICE)):
        b.deck((left+right)*.5, y, .32, right-left, 4., scale(hue, .079), LIGHT)
        count = int((right-left)/4.)
        for j in range(count):
            px = left+(j+.4)*4.
            if b.rng.random() < .78:
                b.headlight(px, y+.86, 5.89, 1.12, scale(hue, b.rng.uniform(.62, 4.17)))
            if j % 4 == 0:
                b.block(px, y+.37, .1, 3.5, 3.7, 2.5, STEEL)
                b.deck(px, y+.37, 2.63, 4.3, 3.8, scale(hue, b.rng.uniform(.06, .46)), LIGHT)
    for x, y in [(-173, 143), (-234, 148), (-353, 155), (-384, 187),
                 (-128, 225), (-124, 128), (-375, 331), (29, 334), (292, 53), (337, 130),
                 (11, -59), (68, -7), (188, -65), (83, 284), (114, 161)]:
        for j in range(7):
            px, py = b.rng.gauss(x, 12.), b.rng.gauss(y, 10.)
            tree(b, px, py, b.rng.uniform(3., 6.1))
            b.headlight(px, py+3.8, 5.1, 1.03, scale(IVORY, b.rng.uniform(1.5, 5.9)))
    for x, y, radius, tint in ((-367., 213., 34., ICE), (28., 336., 35., IVORY),
                                (186., -7., 28., WARM), (-117., -39., 24., WARM)):
        for i in range(3):
            b.closed(ring(x, y, 2.*radius-i*11., radius-i*5., 18), .235+.012*i,
                     scale(tint, (.023, .042, .066)[i]), LIGHT)
        for px, py in ring(x, y, 1.88*radius, radius, 19):
            b.headlight(px, py, 3.8, 1.07, scale(tint, b.rng.uniform(.8, 2.48)))


def _roof_terraces(b):
    """Individual parapets, service bays and skylights along the retail axis."""
    r = Random(476)
    # A vaulted food court with a shallow warm fan of interior light.
    for px, py, z, w, d, color in (
        (219., 326., 62.7, 34., 21., WARM),
        (-23., 424., 71.8, 59., 22., (.39, .97, .88)),
        (-216., 408., 54.3, 41., 20., IVORY),
    ):
        b.block(px, py, z, w, d, 2.3, STEEL)
        bays = int(w/3.3)
        for j in range(bays):
            a = px-w*.5+w*j/bays
            c = px-w*.5+w*(j+1)/bays
            power = r.uniform(.026, .115)
            for sign in (-1, 1):
                p = py+sign*d*.5
                b.quad((a, py, z+6.1), (a, p, z+2.36), (c, p, z+2.36), (c, py, z+6.1),
                       scale(color, power*(1. if sign == 1 else .58)), LIGHT)
                b.quad((a, py, z+6.19), (a, p, z+2.45), (a+.37, p, z+2.45),
                       (a+.37, py, z+6.19), CONCRETE)
        b.block(px, py, z+6.16, w+.5, 1.04, .47, STEEL)
        for sign in (-1., 1.):
            a = px+w*.5*sign
            b.quad((a, py-d*.5, z+2.3), (a, py, z+6.1),
                   (a, py+d*.5, z+2.3), (a, py, z+2.27), STEEL)
            b.headlight(a, py, z+6.67, 1.14, scale(color, .93))
    # An open-top department store terrace with staggered luminous canopies.
    b.deck(227., 429., 67.21, 52., 43., STEEL)
    for i in range(4):
        a, c = 203.+i*11.6, 423.+(i % 2)*16.
        z = 70.7+i%3
        b.block(a, c, 67.29, 9.48, 23., z-67.29, TILES)
        for j in range(6):
            b.deck(a, c-9.+j*3.6, z+.19, 8.6, 2.7, scale(IVORY, r.uniform(.023, .16)), LIGHT)
            b.panel((a-4., c+11.74), (a+4., c+11.74), z-2.5, z-.27,
                    scale(WARM, r.uniform(.21, .81)), LIGHT)
    # Recessed water tanks and pipe racks on the western civic blocks.
    for i in range(2):
        a = -231.+62.*i
        b.block(a, 511., 53., 32., 44., 2.4, TILES)
        b.band(a, 511., 55.39, 32.1, 44.2, 2.5, .8, CONCRETE)
        for j in range(6):
            y = 495.+6.7*j
            for k in range(4):
                x = a-10.5+7.*k
                b.block(x, y, 55.37, 6.8, 6.3, 1.08, STEEL)
                b.closed(ring(x, y, 5.8, 5.8, 10), 56.52, NIGHT)
                b.deck(x, y, 56.58, 5.3, .51, CONCRETE)
                if r.random() < .16:
                    b.headlight(x, y, 57., .88, scale(WARM, r.uniform(.66, 2.59)))
    # A narrower stepped mechanical top on the tall block behind the stores.
    for i in range(3):
        a = 381.+i*2.2
        w = 26.-6.*i
        d = 24.-5.*i
        z = 173.+4.4*i
        b.block(a, 506., z, w, d, 4.4, STEEL)
        for j in range(3):
            b.panel((a-w*.43, 506.2+d*.5), (a+w*.43, 506.2+d*.5), z+j+.32, z+j+1.,
                    scale(ICE, r.uniform(.08, .3)), LIGHT)
        b.deck(a-2., 506.+d*.5, z+4.6, w*.7, .62, scale(ICE, .51), LIGHT)
    for i in range(3):
        px, py = 381.+i*4., 504.
        h = 189.+i*2.4
        b.block(px, py, 186.2, .54, .52, h-186.2, STEEL)
        b.headlight(px, py, h+.24, .84, scale(RED, 2.11))
    # A few lift housings and channels close to the wide-angle camera.
    for x, y, z, w in ((131., 546., 84.1, 23.), (-56., 546., 130., 26.),
                       (232., 535., 115., 40.), (24., 539., 103.14, 19.)):
        b.block(x, y, z, w, 10.7, 4.3, CONCRETE)
        b.deck(x, y, z+4.36, w-1., 9.9, NIGHT)
        for j in range(int(w/2.38)):
            a = x-w*.46+j*2.37
            b.block(a, y-.34, z+4.37, 1.37, 8.23, .57, STEEL)
            if r.random() < .63:
                b.panel((a, y+5.5), (a+1.79, y+5.5), z+1., z+3.5,
                        scale(r.choice([WARM, IVORY, ICE]), r.uniform(.08, .78)), LIGHT)


def _golden_hotel(b, x, y, w, d):
    """A domed stepped neighbour against the eastern shopping streets."""
    for i, (z, height, setback) in enumerate(((0., 19., 0.), (19., 17., 4.5),
                                               (36., 74., 12.), (110., 7., 16.))):
        width, depth = w-2.*setback, d-2.*setback
        b.facade(x, y, z, width, depth, height, 1, scale(WARM, 1.41), STEEL, 2.6, 3.91, 4.)
        trim = corners(x, y, width+.3, depth+.3, 4.)
        b.perimeter(trim, z+height-1.43, z+height-.85, scale(AMBER, 2.83), LIGHT)
        if i == 2:
            for k, p in enumerate(trim):
                b.block(*p, z, 1.58, 1.62, height, STEEL)
                for level in range(18):
                    dz = z+3.9*level
                    b.perimeter(rectangle(*p, 1.69, 1.72), dz, dz+1.63,
                                scale(AMBER, b.rng.uniform(.51, 1.85)), LIGHT)
    r = min(w, d)*.35
    for i in range(8):
        t, s = pi*.5*i/8., pi*.5*(i+1)/8.
        outer, inner = ring(x, y, r*cos(t), r*cos(t), 24), ring(x, y, max(.7, r*cos(s)), max(.7, r*cos(s)), 24)
        for j, q in enumerate(outer):
            b.quad(outer[j-1]+(117.+7.8*sin(t),), q+(117.+7.8*sin(t),),
                   inner[j]+(117.+7.8*sin(s),), inner[j-1]+(117.+7.8*sin(s),),
                   scale(AMBER, b.rng.uniform(.47, .89)), LIGHT)


def _east_market(b):
    """Setback roofs, awnings and pedestrian strips on the mall side."""
    _golden_hotel(b, 410., 224., 58., 70.)
    b.facade(383., 325., 0., 122., 74., 31., 1, scale(IVORY, 1.81), STEEL, 4., 5., 7.)
    b.facade(397., 320., 31., 78., 56., 11., 2, scale(ICE, .61), TILES)
    b.band(397., 320., 40.8, 78.2, 56.3, 1.23, .64, scale(WARM, 1.62), LIGHT)
    for j in range(6):
        b.block(363.+11.*j, 321., 42., 8., 29., 1.8, CONCRETE)
        b.deck(363.+11.*j, 321., 43.82, 5.3, 26., scale(WARM, .043), LIGHT)
    utilities(b, 387., 320., 66., 48., 42., 6)
    for y in (15., 205., 310., 453., 564.):
        px, py = 302., y
        for i in range(14):
            py += b.rng.uniform(5.9, 8.4)
            b.headlight(px+b.rng.uniform(-3., 3.), py, 4.92, 1.19,
                        scale(WARM, b.rng.uniform(.77, 5.4)))


def _west_civic(b):
    """Municipal offices and a small outdoor event space by the park."""
    tower_block(b, -352., 222., 92., 67., 53., 1, 1.41, scale(ICE, .51))
    tower_block(b, -390., 334., 34., 68., 36., 0, .81)
    tower_block(b, -343., 419., 79., 59., 47., 2, 1.22, IVORY)
    b.facade(-167., 134., 0., 82., 36., 9., 2, scale(IVORY, .93), STEEL)
    b.facade(-48., 350., .2, 84., 30., 14., 1, WARM, STEEL)
    for i in range(9):
        b.panel((-86.+i*9., 365.33), (-80.+i*9., 365.33), 3.4, 11.7,
                scale(WARM, b.rng.uniform(.086, .82)), LIGHT)
    for i in range(18):
        b.block(-49.+2.3*i, 343., 14.28, 1.5, 14., 2.9, CONCRETE)
    for j in range(6):
        b.deck(-31., 339.+5.3*j, 17.21, 78., 1.54, scale(IVORY, .041), LIGHT)


def _courtyards(b):
    """Service lane, covered drop-offs and a line of temporary market stalls."""
    r = b.rng
    for x, y, w, d in [(386., -38., 126., 67.), (152., -49., 102., 44.),
                       (12., -54., 104., 31.), (388., 69., 124., 23.)]:
        b.deck(x, y, .12, w, d, scale(CONCRETE, .73), ROOF, quad_uv(0, 0, w/86., d/86.))
        for edge in (-1, 1):
            v = y+edge*d*.36
            b.deck(x, v, .18, w, 4.3, scale(WARM, .052), LIGHT)
            for i in range(int(w/8.)):
                u = x-w*.47+i*8.
                if r.random() < .67:
                    tree(b, u, v+edge*2.6, r.uniform(2.23, 4.9))
                if r.random() < .87:
                    b.headlight(u, v-edge*1.8, 4.1, .87, scale(WARM, r.uniform(.7, 5.4)))
        for _ in range(round(w*d/21)):
            u = x+r.uniform(-.46, .46)*w
            v = y+r.gauss(0., d*.14)
            b.headlight(u, v, r.uniform(1.6, 2.3), r.uniform(.2, .53),
                        scale(r.choice([IVORY, WARM, ICE]), r.uniform(.36, 3.8)), False)
    for x, y, w, d, hue in ((359., -11., 44., 11., WARM), (414., -24., 39., 36., ICE),
                            (136., -33., 38., 10., IVORY), (432., 68., 24., 10., AMBER)):
        h = d*.41+2.8
        b.facade(x, y, .2, w, d, h, 1, scale(hue, 1.41), STEEL, 3., 4.)
        b.deck(x, y-1., h+.25, w+1.7, d+3., TILES)
        b.band(x, y-1., h+.26, w+1.7, d+3., .84, .47, CONCRETE)
        b.panel((x-w*.49, y-d*.5-.1), (x+w*.49, y-d*.5-.1), h-1.2, h-.8, hue, LIGHT)
        for j in range(round(w/4.5)):
            b.deck(x-w*.4+j*4.5, y+.4, h+.39, 3.9, d*.76, scale(hue, r.uniform(.03, .15)), LIGHT)
    for x, y, n in ((333., -35., 10), (348., -53., 7), (114., -56., 6), (3., -41., 5)):
        for i in range(n):
            u = x+i*5.4
            tint = r.choice([WARM, IVORY, (.97, .28, .14), ICE])
            b.block(u, y, .15, 4.93, 4.28, 3.4, TILES)
            b.panel((u-2.21, y-2.18), (u+2.21, y-2.18), 1., 3., scale(tint, r.uniform(.55, 2.6)), LIGHT)
            b.deck(u, y-.2, 3.61, 5., 5.5, scale(tint, r.uniform(.08, .44)), LIGHT)
            b.headlight(u, y-3., 2.7, .78, scale(WARM, r.uniform(.93, 4.8)))


def landmarks(b):
    _east_market(b)
    _west_civic(b)
    # Retail frontage and terraces opposite the plazas.
    for x, y, w, d, h, trim in (
        (133, 28, 60, 108, 35, scale(ICE, .9)),
        (137, 122, 55, 49, 48, scale(WARM, 1.2)),
        (250, -21, 77, 74, 53, None),
        (155, 219, 93, 62, 48, scale(IVORY, 1.3)),
        (251, 225, 68, 65, 45, scale((1, .032, .26), 2.)),
        (227, 328, 96, 73, 54, scale(IVORY, .92)),
        (-20, 435, 125, 70, 65, None),
        (-196, 410, 131, 63, 49, None),
        (-197, 508, 116, 94, 53, None),
        (133, 430, 64, 79, 102, scale(AMBER, 1.2)),
        (231, 433, 82, 73, 67, scale(WARM, .64)),
        (132, 536, 76, 70, 76, scale(WARM, .81)),
        (231, 530, 67, 67, 104, None),
        (-53, 538, 53, 85, 130, None),
        (22, 535, 49, 62, 94, scale(IVORY, .91)),
        (-326, 505, 68, 70, 84, scale(ICE, 1.33)),
        (-333, 330, 42, 65, 83, None),
        (407, 421, 81, 61, 113, AMBER),
        (385, 504, 63, 67, 162, None),
        (350, 224, 39, 61, 102, scale(AMBER, 1.58)),
        (411, 26, 39, 49, 119, scale(WARM, .91)),
        (365, 31, 34, 53, 113, scale(AMBER, .79)),
        (381, 121, 71, 48, 67, None)):
        tower_block(b, x, y, w, d, h, trim=trim)
    # Pedestrian overpasses and an open forecourt.
    for x, y, w, d in ((36, 185, 6, 83), (86, 110, 65, 7), (133, 172, 6, 62),
                       (-120, 212, 137, 6), (156, 377, 7, 66)):
        b.block(x, y, 7.6, w, d, 2.5, STEEL)
        b.perimeter(rectangle(x, y, w+.24, d+.24), 8., 8.45, scale(IVORY, .63), LIGHT)
    b.deck(-11, 242, .076, 149, 123, scale(CONCRETE, .69), ROOF, quad_uv(0, 0, 1, 1))
    _plazas(b)
    _roof_terraces(b)
    _courtyards(b)

def celebration(b):
    """Pockets of spectators, phone screens and two ranks of vendor tents.

    Each silhouette is less than a pixel in the aerials. The narrow top
    carries a highlight, the sloped coat casts a real shadow on the paving.
    """
    rng = b.rng
    night_blue = (.34, .58, 1.)
    lilac = (.67, .42, 1.)
    for x in (-77., 54.):
        side = 1 if x < 0 else -1
        for j in range(11):
            if j in (4, 9):
                continue
            y = 191.+j*6.8
            tint = rng.choice((WARM, WARM, IVORY, ICE, lilac))
            b.block(x, y, .2, 4.7, 5.3, 2.6, STEEL)
            b.panel((x+side*2.38,y-2.45), (x+side*2.38,y+2.45),
                    1.3, 2.77, scale(tint, rng.uniform(.51, 2.2)), LIGHT)
            for s in (-1, 1):
                b.quad((x, y-2.86, 4.), (x, y+2.86, 4.),
                       (x+s*2.71, y+2.86, 2.82), (x+s*2.71, y-2.86, 2.82),
                       scale(tint, rng.uniform(.073, .36)), LIGHT)
            b.headlight(x+3.2*side, y-1.9, 2.76, .82, scale(tint, 3.11))
    for _ in range(19800):
        x, y = rng.uniform(-70.,49.), rng.uniform(185.,268.)
        # Irregular clusters separated by clear crossing paths and a central aisle.
        if min(abs(x+10.+.13*(y-210.)), abs(y-234.), abs(x-36.)) < 2.4:
            continue
        density = .68 + .18*sin(.29*x+.22*y) + .15*cos(.48*y-.12*x)
        if rng.random() > density*(1.-.005*(y-185.)):
            continue
        h = rng.uniform(1.41,1.93)
        rx, ry = rng.uniform(.19,.33), rng.uniform(.13,.24)
        tint = scale(rng.choice((STEEL, NIGHT, NIGHT, CONCRETE, COPPER)), rng.uniform(.3,1.16))
        b.quad((x-.16,y, .16), (x+.16,y,.16), (x+rx,y+ry,h-.2), (x-rx,y+ry,h-.2), tint)
        b.deck(x,y,h-.19,rx*2,ry*2,tint)
        b.deck(x,y,h,.24,.24,scale(rng.choice((NIGHT, NIGHT, TILES, COPPER)), .92))
        if rng.random() < .29:
            color = rng.choice((IVORY, ICE, ICE, night_blue, lilac, WARM))
            size = rng.uniform(.14,.33)
            energy = min(9., rng.lognormvariate(.12,1.17))
            b.headlight(x+.23, y-.14, h+rng.uniform(-.17,.48), size,
                        scale(color,energy))

