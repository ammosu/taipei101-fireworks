"""Shared flight and still cameras. Dimensions in metres and angles in degrees."""
import math
import numpy as np

TIMES = dict(open=1.625, hero=5.5, wide=10.625)
FILES = dict(open='open_shot1', hero='hero_shot2', wide='wide_shot3')
STUDIES = [f'tower_{material}_{view}' for material in ('clay', 'day') for view in ('front', 'corner', 'close')]
STUDIES += ['tower_day_street', 'tower_day_crown', 'tower_day_balcony']
SHUTTER = 1/236
ORBIT = (-32, 83, 303, 4, 19, -21, 16)


def spec(shot, t):
    """Return eye, look-at, bank, focal length on 36mm sensor, optional ortho span."""
    if shot == 'hero':
        u = t - 5.5
        # Spiral around the centre, with a small look-ahead on the turn.
        azimuth, radius, height, lead, drop, bank, focal = ORBIT
        theta = math.radians(azimuth + 28*u)
        x, y = math.sin(theta), -math.cos(theta)
        # Ease into the turn, then unwind the bank and lift the nose towards
        # the lantern. The central pose stays fixed at t=5.5 s.
        enter = min(1., max(0., -u/1.18))
        leave = min(1., max(0., u/1.65))
        enter = enter*enter*(3.-2.*enter)
        leave = leave*leave*(3.-2.*leave)
        bank += 10.*enter + 16.*leave
        drop += 14.*enter - 9.*leave
        r = radius + 6*u*u + 8.*enter
        z = height + 56*u
        eye = (x*r, y*r, z)
        aim = (x*25 - lead*y, y*25 + lead*x, z-drop)
        return eye, aim, bank, focal, None
    if shot == 'wide':
        return (-486, 972, 434), (0, 0, 239), 0, 30.7, None
    if shot == 'open':
        return (930, -623, 858), (4, 0, 180), 1.5, 29, None
    if shot.endswith('front'):
        return (0, -850, 254), (0, 0, 254), 0, 55, 573
    if shot.endswith('corner'):
        return (789, -769, 52), (0, 0, 241), 0, 109, None
    if shot.endswith('close'):
        return (71, -95, 86), (7, -11, 128), 0, 40, None
    if shot.endswith('crown'):
        return (574, -480, 216), (0, 0, 449.8), 0, 378.5, None
    if shot.endswith('street'):
        return (66.8,-66.8,1.65), (0,0,161.6), 0, 53.7, None
    if shot.endswith('balcony'):
        return (-43, -58, 297), (-6,-22,285.8), 0, 35, None
    raise ValueError(shot)


def description(shot, t, width, height):
    eye, aim, angle, lens, ortho = spec(shot, t)
    f = np.subtract(aim, eye, dtype=float)
    f /= np.linalg.norm(f)
    r = np.cross(f, (0,0,1))
    r /= np.linalg.norm(r)
    a = math.radians(angle)
    r = math.cos(a)*r + math.sin(a)*np.cross(r,f)
    return dict(eye=list(eye), forward=f.tolist(), right=r.tolist(), up=np.cross(r,f).tolist(),
                width=width, height=height, focal=width*lens/36., lens=lens, ortho=ortho)
