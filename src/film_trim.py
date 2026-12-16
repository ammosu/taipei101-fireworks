"""Film set-dressing for the long take. All measurements are estimates.

Thin folded aluminium blades stand proud of the horizontal spandrel bands
in the Tower_02 reference. The necklace has turned edges in the same metal.
These parts are built once, on all four faces, even during the opening.
"""
from math import cos, sin, tau

import tower
import tower_ornament


def hood(b,p,z,r,end,sign):
    """Glare-control louvres. The knife edges follow the curved roof line."""
    # Stay inside the short vertical return at either end. The small gap
    # between pairs of blades follows the folded panels of the main fascia.
    for j in range(12):
        t0,t1 = (j+.025)/12,(j+.976)/12
        if j==0:
            t0 = .0046
        heights = [z-.72 + 2.76*u - 2.33*u*u for u in (t0,t1)]
        x0,x1 = (sign*(3.46+(end-3.46)*u) for u in (t0,t1))
        for k in range(6):
            a,c = [z-1.72+(h-z+1.46)*k/5 for h in heights]
            y = -r-.151
            # The narrow folded edge and wide outward sloping blade catch
            # different parts of the reflected sky.
            b.quad(p.rail,(x0,y,a+.113),(x0,y-.112,a+.024),
                   (x1,y-.112,c+.024),(x1,y,c+.113))
            b.quad(p.silver,(x0,y-.112,a+.024),(x0,y-.112,a-.013),
                   (x1,y-.112,c-.013),(x1,y-.112,c+.024))


def bead(b,mat,z,y,radius,w):
    """Shallow annular moulding around the machined face of a pendant."""
    ring = [(cos(i*tau/48),sin(i*tau/48)) for i in range(48)]
    vertices,faces = [],[]
    for k,(width,front) in enumerate(((-1.,0.),(-.54,.77),(.18,1.),(.77,.64),(1.,0.))):
        r = radius+w*width
        for i,(x,h) in enumerate(ring):
            vertices.append((x*r,y-front*w,z+h*r))
            if k:
                j = k*len(ring)+i
                a = k*len(ring)+(i+1)%len(ring)
                faces.append((j-48,j,a,a-48))
    b.add(vertices,faces,mat)


def dress(b,p,z):
    tower_ornament.ornaments(b,p,z)
    for side in range(4):
        b.side = side
        for sign in (-1,1):
            hood(b,p,z,tower.DECK_RADIUS,tower.DECK_RADIUS-2*tower.NOTCH,sign)
        with b.local(0,-27.51,z-.67):
            bead(b,p.silver,-5.17,-.096,.756,.065)
            bead(b,p.silver,-5.17,-.444,.349,.048)
            bead(b,p.silver,-.96,-.436,.314,.04)
            # Split shaft and its small fasteners.
            b.box(p.silver,0,-.061,-2.91,.044,.018,3.04)
            for z1 in (-1.78,-2.98,-4.18):
                b.disc(p.silver,0,-.072,z1,.056,.039,n=10)


def practicals(group):
    """Aim a small bank at the metal relief and lower the green deck wash."""
    for obj in group:
        if obj.type!='LIGHT':
            continue
        if obj.name.startswith('Deck wash'):
            obj.data.energy *= .53
            obj.data.color = (1.,.804,.586)
        if obj.name.startswith('Ruyi uplight'):
            x,y,z = obj.location
            obj.location = (x*1.065-y*.058,y*1.065+x*.058,z-.4)
            obj.data.energy = 684.
            obj.data.color = (.98,.923,.813)
            obj.data.shadow_soft_size = .77
            # Recessed floodlights are baffled on the glass side.
            obj.visible_glossy = False
