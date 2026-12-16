"""Time-dependent, camera-independent emitter choreography.

The same world-space events feed the smoke, facade lighting, viewport guide,
and the floating-point spark pass. Units are seconds and metres. Nothing in
the source schedule depends on a frame count or on a render resolution.
"""
from __future__ import annotations

from math import cos, sin, pi, exp, expm1
from random import Random
from typing import NamedTuple

import numpy as np


GOLD = (1., .54, .177)
STRAW = (1., .71, .43)
PEARL = (1., .84, .69)
RUBY = (1., .035, .015)
FIRE = (1., .17, .027)


class Event(NamedTuple):
    origin: tuple
    velocity: tuple
    age: float
    tint: tuple
    power: float
    level: int
    style: str
    seed: int


def lip_flash(e):
    """Shared short pulse illuminating the sill, glass and nearby smoke."""
    variation = Random(e.seed+3423).random()
    rise = -expm1(-68*e.age)
    fall = exp(-3.8*e.age)
    strength = (.23+2.31*variation**2)*e.power**.54
    return rise * fall * strength


def events(time):
    """All cues ignited by this instant, including the older drifting plumes.

    A site is a cluster. The alternating inclinations across the flat wall
    draw pairs of overlapping fans. The outer, slower bouquets have a longer
    fall. The vertical stagger is different for each cue.
    """
    cues = (
        # id, start, level delay, set of ledges, pattern
        (0, .34, .426, range(9), 'rise'),
        (1, 2.85, .175, range(9), 'willow'),
        (2, 4.38, .146, range(9), 'cross'),
        (3, 5.92, .146, range(1, 10), 'rise'),
        (4, 6.55, .118, (0, 2, 4, 6, 8, 9), 'cascade'),
        (5, 8.62, .095, range(8, -1, -2), 'ember'),
        (6, 9.43, .076, range(10), 'final'),
        (7, 10.83, .029, range(9, -1, -1), 'cross'),
    )
    result = []
    for cue, start, delay, levels, style in cues:
        for order, level in enumerate(levels):
            beat = time - start - delay * order
            if level == 9 and style == 'final':
                beat += .217
            if beat < -.1:
                continue
            crown = level == 9
            outer = 8. / 2**.5 if crown else 26.8
            height = 457.25 if crown else 117.6 + 33.6 * level
            for side in range(4):
                a = .5 * pi * side
                x, y = cos(a), sin(a)
                if crown or style in ('willow', 'ember', 'cascade'):
                    sites = (1.,)
                elif not level:
                    sites = (-.612, .612, 1.)
                elif style == 'cross' and level:
                    sites = (-.67, -.405, -.14, .14, .405, .67, 1.)
                else:
                    sites = (-.612, -.207, .207, .612, 1.)
                for slot, fraction in enumerate(sites):
                    key = 113033 + cue * 10000 + level * 100 + side * 10 + slot
                    r = Random(key)
                    age = beat + r.uniform(-.055, .055)
                    if age < 0:
                        continue
                    corner = fraction == 1.
                    if corner:
                        u = v = outer - (0. if crown else 2.5)
                        turn = r.uniform(.69, .88)
                        lift = .39 + .018 * level
                        power = r.uniform(1.6, 2.4)
                    else:
                        u, v = fraction * outer, outer - .15
                        if not level:
                            # Leave the projecting medallion clear.
                            u, v = 16.4 * np.sign(fraction), 24.45
                        turn = .89 * fraction
                        lift = .76 + .024 * level
                        power = r.uniform(.40, .65)
                    tint, speed = STRAW, 54.
                    if style == 'cross':
                        if not corner:
                            turn = (.91 if slot % 2 == 0 else -.91)
                            lift = .71
                            if level % 2:
                                turn, lift = fraction*1.12, .98 - .3*abs(fraction)
                            power *= .8
                        speed = 51.
                        tint = STRAW if corner or level % 2 else GOLD
                    elif style == 'willow':
                        lift, speed = r.uniform(.29, .55), 44.
                        tint = STRAW if level % 2 else GOLD
                    elif style == 'cascade':
                        lift, speed = r.uniform(.17, .37), r.uniform(41., 58.)
                        tint = STRAW if (level+side) % 2 else GOLD
                    elif style == 'final':
                        speed = 62. if corner else 48.
                        speed *= (1.16, .86, 1.11, .91, 1.08, 1.23, .75, 1.17, .96, .90)[level]
                        lift += .117 * cos(1.3*side + 1.84*level)
                        tint = RUBY if corner and level % 2 else STRAW
                        if not corner and slot in (0, 3):
                            tint = FIRE
                    elif style == 'ember':
                        tint, speed, lift = RUBY, 72., r.uniform(.5, .8)
                    if crown:
                        # Stagger the heights at the lantern. The falling
                        # veil hangs below a later, steep fan around the mast.
                        lift = .88
                        speed *= 1.13
                        if style == 'cascade':
                            lift = r.uniform(.16,.64)
                            speed *= r.uniform(.78,1.21)
                        if style == 'final':
                            lift = r.uniform(.71,1.38)
                            speed *= 1.27
                            tint = STRAW if side != 1 else FIRE
                    lift += r.uniform(-.047, .047)
                    speed *= r.uniform(.91, 1.07)
                    origin = (u*x + v*y, u*y - v*x, height + .4)
                    velocity = (speed * cos(lift) * sin(a + turn),
                                -speed * cos(lift) * cos(a + turn),
                                speed * sin(lift))
                    result.append(Event(origin, velocity, age, tint, power, level, style, key))
    return result


class Stars(NamedTuple):
    p: np.ndarray
    v: np.ndarray
    age: np.ndarray
    life: np.ndarray
    drag: np.ndarray
    color: np.ndarray
    energy: np.ndarray
    decay: np.ndarray
    key: np.ndarray
    fray: np.ndarray
    rain: np.ndarray

    def select(self, ids):
        return Stars(*(a[ids] for a in self))


def _stars(time):
    """Each star has a persistent key. The visible set changes continuously."""
    groups = []
    for e in events(time):
        if e.age > 7.5:
            continue
        corner = e.power > 1.
        if e.style == 'willow':
            n, life, drag, decay, flux, spread = 14, 3., .61, .48, .58, .47
        elif e.style == 'cascade':
            n, life, drag, decay, flux, spread = 4, 1.05, .59, .48, 2.1, .46
        elif e.style == 'ember':
            n, life, drag, decay, flux, spread = 7, 1.95, .49, .28, 1.14, .42
        elif e.style == 'cross':
            n, life, drag, decay, flux, spread = 18, 1.13, .67, .444, .61, .166
        elif e.style == 'final':
            n, life, drag, decay, flux, spread = 8, 1.68, .49, .78, 2.04, .29
        else:
            n, life, drag, decay, flux, spread = 6, 1.75, .58, .4, 3.1, .27
        if corner and e.style != 'cascade':
            n += 5
            spread *= 1.26
            flux *= 1.27
        g = np.random.default_rng(e.seed)
        n = max(2, n + int(g.integers(-2, 3)))
        spread *= g.uniform(.8, 1.15)
        # A pair of local axes in the tangent plane of the central ray.
        vel = np.asarray(e.velocity)
        front = vel / np.linalg.norm(vel)
        right = np.cross((0, 0, 1), front)
        right /= np.linalg.norm(right)
        up = np.cross(front, right)
        roll = g.uniform(-.58, .58)
        p = np.asarray(e.origin) + g.normal(0., .046, (n, 3))
        phase = np.linspace(-1, 1, n) + g.normal(0, .052, n)
        side = phase * spread
        tip = g.normal(0., .42 * spread, n)
        dirs = front + np.outer(side, right*cos(roll) + up*sin(roll))
        dirs += np.outer(tip, up*cos(roll) - right*sin(roll))
        vel = dirs * (np.linalg.norm(vel) / np.linalg.norm(dirs, axis=1))[:, None]
        vel *= g.normal(.97, .08, (n, 1))
        age = e.age - g.uniform(0., .048, n)
        life = life * np.clip(g.normal(1., .22, n), .45, 1.25)
        drag = drag * g.uniform(.80, 1.25, n)
        color = np.asarray(e.tint) * g.uniform(.87, 1.14, (n, 3))
        if e.style == 'cross':
            # The flame itself has a richer amber spectrum than the light
            # scattered through smoke. Keep the pale outer bouquets.
            color *= (1., .69, .326) if corner else (1., .44, .15)
        energy = flux * np.clip(g.lognormal(-.38, .88, n), .07, 3.1)
        decay = decay * g.uniform(.48, 1.31, n)
        if e.style == 'final':
            # The finale includes longer burning gold and red tracers.
            # Their continuous cores trail behind faster pale stars.
            if e.level == 9:
                vel *= g.uniform(.81,1.26,(n,1))
                vel[:,0] += g.normal(0,5.2,n)
                energy *= g.uniform(.33,.86,n)
            if e.tint in (RUBY,FIRE):
                decay *= 1.26
                energy *= 1.23
        key = 100 * e.seed + np.arange(n, dtype=np.uint32)
        # Sparse outriders from the older golden rain travel across the
        # adjacent face, leaving smaller, cooler flecks near the flight path.
        if e.style == 'willow':
            angle = np.arctan2(front[0], -front[1]) + g.choice([-.99, 1.01])
            vel[:3, :2] = g.normal(37., 3., (3, 1)) * [sin(angle), -cos(angle)]
            vel[:3, 2] = g.normal(25., 5., 3)
            energy[:3] *= .31
        fray = g.uniform(.63, 1., n) if e.style == 'willow' else .28 * g.random(n) ** 2
        group = Stars(p, vel, age, life, drag, color, energy, decay, key, fray, np.zeros(n))
        groups.append(group)
        if e.style == 'cascade':
            groups.append(_cascade(group, g))
        if e.style == 'final' and (corner or e.seed%3 == 0):
            groups.append(_frost(group, g))
    if not groups:
        return None
    stars = Stars(*(np.concatenate(attr, axis=0).astype(
        np.uint32 if name == 'key' else np.float32) for name, attr in zip(Stars._fields, zip(*groups))))
    return stars.select((stars.age > 0.) & (stars.age < stars.life + 3.45))


def _position(p, v, t, k):
    """Exact solution for linear drag and gravity, broadcast over samples."""
    distance = -np.expm1(-k*t) / k
    pt = p + distance[..., None] * v
    pt[..., 2] -= (9.81/k) * (t - distance)
    return pt


def _speed(v, t, k):
    vel = np.exp(-k*t)[..., None] * v
    vel[..., 2] += (9.81/k)*np.expm1(-k*t)
    return vel


def _frost(parent, rng):
    """A short spray at the outside of each fan.

    Uneven groups shed hot grains as they reach the top of their arc. The
    daughter motion is continuous at the split, with added transverse spread.
    """
    n = len(parent.p)
    count = rng.integers(4, 13, n) * (rng.random(n)<.48)
    idx = np.repeat(np.arange(n),count)
    m = len(idx)
    when = np.minimum(parent.life*.71,rng.uniform(.34,.84,n))[idx]
    p = _position(parent.p[idx],parent.v[idx],when,parent.drag[idx])
    v = _speed(parent.v[idx],when,parent.drag[idx])
    v *= rng.uniform(.38,.92,(m,1))
    v += rng.normal(0.,1.,(m,3))*rng.uniform(2.3,7.7,(n,1))[idx]
    v[:,0] += rng.uniform(.1,4.1,m)
    v[:,2] -= rng.uniform(.5,8.1,m)
    age = parent.age[idx]-when
    life = rng.uniform(.52,1.53,m)
    drag = rng.uniform(.96,1.74,m)
    color = parent.color[idx]*.55 + np.array(PEARL)*.45
    energy = rng.uniform(.038,.33,m)**1.4 * np.sqrt(parent.energy[idx])
    decay = rng.uniform(.27,.71,m)
    serial = np.arange(m)-(np.cumsum(count)-count)[idx]
    key = 2_000_000_000 + parent.key[idx]*16 + serial
    return Stars(p,v,age,life,drag,color,energy,decay,key,rng.uniform(.26,.89,m),np.zeros(m))


def _cascade(parent, g):
    """A few wide final trails split into streamers which rain down.

    The new stars inherit part of their parent's momentum at the breakup.
    Their low vertical impulse allows a hanging veil to form below the
    younger red and white fans during the finale.
    """
    count = int(g.integers(21, 38))
    idx = np.repeat(np.arange(len(parent.p)), count)
    n = len(idx)
    p = _position(parent.p, parent.v, parent.life, parent.drag)[idx]
    v = _speed(parent.v, parent.life, parent.drag)[idx]
    right = np.stack([-v[:, 1], v[:, 0]], axis=1)
    right /= np.linalg.norm(right, axis=1)[:, None]
    spread = g.uniform(7., 20., (len(parent.p), 1))[idx]
    skew = g.uniform(-.86, .68, (len(parent.p), 1))[idx]
    v *= g.uniform(.22, .76, (n, 1))
    v[:, :2] += right * spread * (skew + g.uniform(-1., 1., (n, 1)))
    v[:, 2] = g.uniform(-7., 6., len(parent.p))[idx] + g.normal(0., 3.6, n)
    # A lighter falling filament takes up part of the downwind velocity.
    v[:, 0] += g.uniform(2.,8.,(len(parent.p),))[idx]
    age = parent.age[idx] - parent.life[idx] - g.uniform(0., .052, n)
    life = g.uniform(2.87, 5.02, n)
    drag = g.uniform(.14, .35, n)
    color = np.asarray(PEARL) * .69 + parent.color[idx] * .31
    energy = g.uniform(.09, 1.0, n)**2 * g.uniform(.12, .64, len(parent.p))[idx]
    decay = g.uniform(2.87, 5.84, n)
    key = 300_000_000 + parent.key[idx] * 64 + (np.arange(n) % count)
    fray = g.uniform(.105, .43, n)
    return Stars(p, v, age, life, drag, color, energy, decay, key, fray, np.ones(n))


def _smooth(x):
    a = np.clip(x, 0., 1.)
    return a*a*(3. - 2.*a)


def proxy(time, detailed=False, preview=False):
    """World-space polylines for a lightweight guide inside Blender."""
    stars = _stars(time)
    if stars is None:
        return []
    s = stars.select((stars.age <= stars.life + .04) & (stars.energy > (.038 if detailed else .95)))
    span = np.minimum(s.age, s.decay * (1.86 if detailed else 1.5))
    if preview:
        # Dispersed stars are mostly an incandescent mist. Draw their heads
        # and let the separate 3-D dust mesh supply the disconnected tails.
        broken = _smooth((s.fray-.36)/.53) * (1.-s.rain)
        span *= 1.-.78*broken
    t = s.age[:, None] - span[:, None] * np.linspace(1., 0., 12)
    p = _position(s.p[:, None], s.v[:, None], t, s.drag[:, None])
    color = s.color
    if detailed:
        flux = (.45 + s.energy**.75) * _smooth((s.life+.04-s.age)/.22)
        flux *= 1. - .7*s.rain
        if preview:
            flux *= 1.-.61*broken
        color = color * flux[:, None]
    return list(zip(p, color))


class _View:
    """Projection onto the sensor at one instant within the shutter."""
    def __init__(self, cam):
        self.w, self.h = cam['width'], cam['height']
        self.f = cam['focal']
        self.eye = np.asarray(cam['eye'], dtype=np.float32)
        self.matrix = np.array([cam[k] for k in ('right', 'up', 'forward')],
                               dtype=np.float32)
        self.matrix[1] *= -1.

    def project(self, p):
        q = (p - self.eye) @ self.matrix.T
        scale = self.f / np.maximum(q[..., 2], .5)
        return (self.w*.5 + q[..., 0]*scale, self.h*.5 + q[..., 1]*scale, q[..., 2])


class _Film(_View):
    """Bilinear additive splats with distance and smoke transmittance."""
    def __init__(self, cam, visibility, shot, time):
        from optics import description, SHUTTER
        super().__init__(cam)
        self.visibility = visibility
        self.fine = np.zeros((self.h, self.w, 3), dtype=np.float32)
        self.broad = np.zeros_like(self.fine)
        self.shutter = (SHUTTER if shot == 'hero' else 1/60)
        def at(offset):
            return _View(description(shot, time+self.shutter*offset, self.w, self.h))
        self.open, self.close = at(-.5), at(.5)
        # Continuous traces get a short camera-motion integral. The tiny
        # detached sparks use the exact endpoints of their individual paths.
        self.views = [(self,1.)]
        if shot == 'hero':
            n = max(9, round(self.w / 79))
            # Luminous particles flicker within one exposure. Concentrate the
            # continuous core around mid-shutter and let the shed dust linger.
            q = (np.arange(n)+.5)/n-.5
            weight = np.exp(-q*q*23.)
            self.views = [(at(a),float(b)) for a,b in zip(q,weight/weight.sum())]

    def lines(self, a, b, rgb, broad=False):
        """Integrate shutter energy along clipped, short projected segments.

        Input energy per segment is measured at unit magnification. Splitting
        by screen length preserves a hairline even on a close fly-through.
        """
        x0, y0, z0 = (r.ravel() for r in a)
        x1, y1, z1 = (r.ravel() for r in b)
        good = ((z1 > .54) & (z0 > .54) &
                (np.minimum(x0, x1) < self.w) & (np.maximum(x0, x1) > 0.) &
                (np.minimum(y0, y1) < self.h) & (np.maximum(y0, y1) > 0.))
        if not good.any():
            return
        x, y, z = x0[good], y0[good], z0[good]
        dx, dy, dz = x1[good]-x, y1[good]-y, z1[good]-z
        steps = np.clip(np.ceil(np.hypot(dx, dy) * 1.3), 1., 2048.).astype(np.int32)
        ids = np.repeat(np.arange(len(steps)), steps)
        offsets = np.cumsum(steps) - steps
        f = (np.arange(len(ids)) - offsets[ids] + .5).astype(np.float32) / steps[ids]
        f = f.astype(np.float32)
        xx, yy, zz = x[ids]+dx[ids]*f, y[ids]+dy[ids]*f, z[ids]+dz[ids]*f
        weights = rgb.reshape(-1, 3)[good] / steps.astype(np.float32)[:, None]
        self.splat(xx, yy, zz, weights[ids], broad)

    def splat(self, x, y, z, rgb, broad=False, target=None):
        good = ((x > .5) & (x < self.w-.5) & (y > .5) & (y < self.h-.5) & (z > .5))
        if not good.any():
            return
        x, y, z = x[good], y[good], z[good]
        trans = self.visibility(x, y, z)
        # A point emitter subtends a solid angle inversely proportional to
        # squared distance. The minimum denominator simulates a finite core.
        factor = self.f**2 * trans / (z*z + 6.5**2)
        color = (rgb[good] * factor[:, None]).astype(np.float32)
        x = x - .5
        y = y - .5
        ix, iy = x.astype(np.int32), y.astype(np.int32)
        fx, fy = (x - ix).astype(np.float32), (y - iy).astype(np.float32)
        if target is None:
            target = self.broad if broad else self.fine
        dest = target.reshape(-1, 3)
        idx = iy*self.w + ix
        for offset, alpha in ((0, (1-fx)*(1-fy)), (1, fx*(1-fy)),
                              (self.w, (1-fx)*fy), (self.w+1, fx*fy)):
            np.add.at(dest, idx + offset, color * alpha[:, None])

    def finish(self):
        import cv2
        # These two filters model finite emitter width. Lens bloom comes later.
        soft = cv2.GaussianBlur(self.broad, (0, 0), max(.43, 1.32 * self.w / 1920))
        core = cv2.GaussianBlur(self.fine, (0, 0), max(.39, .5 * self.w / 1920))
        return core + soft


def _strips(film, stars):
    """The smooth core fades quickly. Its disconnected dust survives longer."""
    s = stars.select(stars.age < stars.life + .96)
    dt = np.minimum(s.age, s.decay * 2.35)
    end = np.minimum(s.age, s.life)
    dt = np.minimum(dt, end)
    times = end[:, None] - dt[:, None] * np.linspace(1., 0., 25, dtype=np.float32)
    xyz = _position(s.p[:, None], s.v[:, None], times, s.drag[:, None])
    t = .5 * (times[:, :-1] + times[:, 1:])
    cool = (s.age[:, None] - t) / s.decay[:, None]
    age = t/s.life[:, None]
    strength = _smooth((1.-age)/.22) * np.exp(-2.9*cool) * np.exp(-.74*age)
    strength *= 1. - _smooth(s.fray[:, None] * 1.35) * _smooth(.16 + cool*2.8)
    strength *= _smooth((s.life[:, None]+.96-s.age[:, None])/.62)
    strength *= 1. - .19*s.rain[:, None]
    phase = t * (58.+114.*_hash(s.key+807)[:,None]) + (s.key%113)[:,None]
    pulse = .53+.47*np.sin(phase)**2
    strength *= pulse * (1. - .26*_smooth(cool*.92))
    # The hot straw shifts towards orange and then a deep ember.
    temp = np.exp(-1.45*cool)
    rgb = s.color[:, None, :] * temp[..., None]
    rgb += np.array([.84, .088, .006], dtype=np.float32) * (1.-temp[..., None])
    energy = strength * (dt[:, None] / 24.) * s.energy[:, None] * 48.
    strip = rgb * energy[..., None]
    for view,weight in film.views:
        x, y, z = view.project(xyz)
        film.lines((x[:, :-1], y[:, :-1], z[:, :-1]),
                   (x[:, 1:], y[:, 1:], z[:, 1:]), strip*weight)

    # Integrate the shutter separately for the very bright burning tip.
    s = s.select(s.age < s.life)
    t0 = np.maximum(s.age - .5*film.shutter, 0.)
    t1 = np.minimum(s.age + .5*film.shutter, s.life)
    p0 = _position(s.p, s.v, t0, s.drag)
    p1 = _position(s.p, s.v, t1, s.drag)
    age = s.age/s.life
    pulse = _smooth((1.-age)/.2) * np.exp(-.9*age) * _smooth(s.age/.023)
    pulse *= (.85 + .15*np.cos(s.age*64.8 + (s.key % 101)*3.)) * (1.-.96*s.rain)
    hot = s.color * .79 + .21
    if film.shutter < .01:
        pulse *= .154 + 1.13*_hash(s.key+7179)**2.3
    else:
        pulse *= .112 + .54*_hash(s.key+7179)**2.
    light = hot * (s.energy * pulse * 2.05 * (1.-.48*_smooth((s.fray-.49)/.48)))[:, None]
    a, b = film.open.project(p0), film.close.project(p1)
    film.lines(a, b, light)
    film.lines(a, b, light * .205, broad=True)


def _hash(keys):
    """Reproducible random values attached to droplet IDs, not draw order."""
    a = keys.astype(np.uint32)
    a ^= a >> 16
    a *= np.uint32(0x7FEB352D)
    a ^= a >> 15
    a *= np.uint32(0x846CA68B)
    a ^= a >> 16
    return (a >> 8).astype(np.float32) * (1. / 16777216.)


def droplets(s, shutter):
    """Glitter peeled from the main curves, losing speed much faster.

    Emission instants and velocities are attached to a particular parent, so
    the same specks survive between frames even when that parent burns out.
    """
    count = np.ceil((191. + 694.*s.fray) * s.life).astype(np.int32)
    rate = count.astype(np.float32) / s.life
    # Generate only the interval where droplets might still be alive.
    first = np.maximum(0., np.floor((s.age-1.31) * rate)).astype(np.int32)
    last = np.minimum(count, np.ceil(s.age * rate).astype(np.int32))
    size = np.maximum(0, last - first)
    sid = np.repeat(np.arange(len(count)), size)
    serial = np.arange(len(sid)) - (np.cumsum(size) - size - first)[sid]
    key = np.uint32(4099) * s.key[sid] + serial.astype(np.uint32)
    t = (serial.astype(np.float32) + _hash(key)) / count[sid].astype(np.float32) * s.life[sid]
    age = s.age[sid] - t
    life = .16 + 1.15 * _hash(key + 711) ** 2
    mask = (age > 0.) & (age < life)
    if not mask.any():
        return
    t, age, life, key = t[mask], age[mask], life[mask], key[mask]
    sid = sid[mask]
    v = _speed(s.v[sid], t, s.drag[sid])
    p = _position(s.p[sid], s.v[sid], t, s.drag[sid])
    v *= (.045 + .36 * _hash(key+341))[:, None]
    scatter = np.column_stack([_hash(key+i) for i in (13, 1, 5)]) - .5
    v += scatter * (3. + 12.*_hash(key+789)**3)[:, None]
    drag = 2.2 + 4.2 * _hash(key + 915)
    p0 = _position(p, v, np.maximum(0., age - .5*shutter), drag)
    p1 = _position(p, v, age + .5*shutter, drag)
    cool = age / life
    strength = _smooth((1.-cool)/.35) * np.exp(-2.4*cool)
    strength *= .009 + .26 * _hash(key+412)**6
    strength *= .86 + 1.9 * s.fray[sid] + 4.1 * s.rain[sid]
    strength *= 1. - .15*_smooth((s.fray[sid]-.6)/.24)
    strength *= _smooth(age/.013)
    strength *= .67 + .33 * np.cos(age * 81. + _hash(key+43)*6.28)
    # A loose willow sheds many faint sparks. Its dust dies down faster
    # than the well-defined bands of the younger gold fans.
    strength *= 1. - .49*_smooth((s.fray[sid]-.4)/.46)*(1.-s.rain[sid])
    strength *= _smooth((1. - t/s.life[sid]) / .3)
    silver = _hash(key+1987) * s.fray[sid]
    c = s.color[sid] * (1.-silver[:, None]) + silver[:, None]
    temp = np.exp(-2.6*cool)
    color = c * temp[:, None] + np.array([.94, .115, .009], np.float32) * (1.-temp[:, None])
    energy = color * (strength * s.energy[sid])[:, None]
    return p0, p1, energy, key


def _dust(film, s):
    particles = droplets(s, film.shutter)
    if particles is None:
        return
    p0, p1, energy, key = particles
    a, b = film.open.project(p0), film.close.project(p1)
    if film.shutter < .01:
        # Most glints live for just a fraction of a shutter. An ember's
        # glint duration and phase remain attached to its ID as it falls.
        width = .09 + .91 * _hash(key+967)**2.5
        phase = (1.-width) * _hash(key+409)
        start = tuple(u+(v-u)*phase for u,v in zip(a,b))
        stop = tuple(u+(v-u)*(phase+width) for u,v in zip(a,b))
        film.lines(start, stop, energy)
    else:
        film.lines(a, b, energy)


def render(cam, depth, visibility, shot, time):
    """Return additive scene-linear HDR RGB. Visibility includes the Z test."""
    film = _Film(cam, visibility, shot, time)
    stars = _stars(time)
    if stars is None:
        return film.fine
    _strips(film, stars)
    active = np.flatnonzero(stars.age < stars.life + 1.32)
    for start in range(0, len(active), 512):
        _dust(film, stars.select(active[start:start+512]))
    return film.finish()
