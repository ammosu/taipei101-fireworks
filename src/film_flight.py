"""Continuous camera and independent show clock. Units are seconds and metres.

Coordinates are the same as the Blender tower. Azimuth is measured CCW
from +X. Film frames are zero based. Focal lengths use a 36 mm sensor.
"""
from math import radians, sin, cos, exp, log, atan2, hypot
import numpy as np

FPS = 24
PEAK = 10.625
# The choreography below (rails, show_time, pose) is written on a 15 s score.
# The film shows more of the live opening and holds the pause for longer.
# Change only OPENING and PAUSE: every move after the pause keeps its timing.
SCORE_LOCK, SCORE_MOVE, SCORE_CREEP, SCORE_END = 4., 4.5, 12.5, 15.
OPENING, PAUSE = 7., 1.5
LOCK, MOVE = OPENING, OPENING+PAUSE
CREEP = MOVE+SCORE_CREEP-SCORE_MOVE
COUNT = round((MOVE+SCORE_END-SCORE_MOVE)*FPS)
HOLD_FIRST, HOLD_LAST = round(LOCK*FPS), round(MOVE*FPS)


def ease(x):
    x = max(0., min(1., x))
    return x*x*(3.-2.*x)


def integral(x, width):
    """Integral of a cubic smoothstep with unit plateau."""
    if x <= 0:
        return 0.
    if x >= width:
        return x-width*.5
    y = x/width
    return width*y*y*y*(1.-.5*y)


def show_time(t):
    if t < SCORE_LOCK:
        return PEAK-integral(SCORE_LOCK-t, 2/FPS)
    # The arithmetic remains exactly zero throughout the arrested interval.
    return (PEAK+.00165*integral(t-SCORE_CREEP,.34)
            +.01035*integral(t-13.43,.245)+.988*integral(t-13.78,.5))


class Rail:
    """Monotone piecewise cubic Hermite interpolation with resting endpoints."""
    def __init__(self, keys, logarithmic=False):
        self.logarithmic = logarithmic
        self.x = [k[0] for k in keys]
        self.y = [log(y) if logarithmic else y for _,y in keys]
        dx = np.diff(self.x)
        d = np.diff(self.y)/dx
        self.m = [0.]
        for a,b,i,j in zip(d[:-1], d[1:], dx[:-1], dx[1:]):
            m = 3*(i+j)/((i+2*j)/a+(2*i+j)/b) if a*b>0 else 0.
            self.m.append(float(m))
        self.m.append(0.)

    def __call__(self,t):
        from bisect import bisect_right
        i = max(0,min(len(self.x)-2,bisect_right(self.x,t)-1))
        w = self.x[i+1]-self.x[i]
        a = max(0.,min(1., (t-self.x[i])/w))
        b = 1.-a
        y = self.y[i] + ease(a)*(self.y[i+1]-self.y[i])
        y += w*a*b*(b*self.m[i]-a*self.m[i+1])
        return exp(y) if self.logarithmic else y


radius = Rail([(SCORE_MOVE,2450),(5.08,1760),(5.78,569),(6.38,154),(6.98,62),
               (7.46,46),(7.94,44.8),(8.35,51),(8.9,76),(9.3,81)], True)
azimuth = Rail([(SCORE_MOVE,-128),(5.5,-126.2),(6.26,-119),(6.8,-104),
                (7.46,-81),(8.04,-57),(8.64,-30),(9.32,-7)])
height = Rail([(SCORE_MOVE,155),(5.9,205),(6.83,236),(7.3,249.8),(7.87,272.1),
               (8.25,286),(8.78,307),(9.22,323),(9.8,330)])
bank = Rail([(5.,0),(6.32,-4),(7.4,-15),(8.2,-10),(9.25,3),
             (10.48,5),(11.66,1),(13.47,-6),(14.9,-14)])
lead = Rail([(5.,0),(6.4,-3),(7.26,-7),(7.96,-17),(8.74,1),(9.19,0)])
elevation = Rail([(SCORE_MOVE,3.035),(5.46,2.82),(6.16,1.6),(6.85,-4.),(7.4,-8.),
                  (7.87,2.),(8.25,-2.8),(8.67,4.),(9.15,15.)])
lens = Rail([(SCORE_MOVE,88.3),(5.03,93.),(5.75,54),(6.37,24.5),(7.18,16.2),
             (8.08,15.3),(9.16,21.6),(10.65,32.),(11.48,36.),(13.55,36.),(14.98,18.)],True)
# Near the fan, reparameterise the last few metres about the moving star.
separation = Rail([(8.52,50),(8.96,32),(9.28,20),(9.75,5.28),(10.45,.56),
                   (10.93,.162),(11.27,.128),(12.56,.123),(13.73,.144)],True)
star_az = Rail([(8.4,-48),(8.96,-8),(9.45,6.9),(10.08,16.4),(11.,17.8),
                (12.35,24.9),(13.7,34),(14.96,8)])
star_el = Rail([(8.4,-34),(9.19,-20),(9.81,-26.7),(10.22,-24.1),(11.22,-18),(12.56,-8),
                (13.64,4),(14.96,15)])
# Frame slightly to the left, with space for the tail over the right shoulder.
offset = Rail([(8.91,0),(9.6,.055),(10.7,.103),(11.8,.09),(12.65,.064),(13.64,.021),(14.6,0)])


def unit(a,b):
    return np.array([cos(b)*cos(a),cos(b)*sin(a),sin(b)])


def pose(t,width,height_px):
    from film_sparks import target
    a = radians(azimuth(t))
    eye = radius(t)*unit(a,0.)
    eye[2] = height(t)
    f = -unit(a+radians(lead(t)), -radians(elevation(t)))
    handoff = ease((t-8.51)/.75)
    focus = max(1.,radius(t)-23.)
    focal = width*lens(t)/36.
    if handoff:
        # During the creep the camera travels with the star for just 5 cm.
        # It then falls behind as real time returns.
        follow = max(0.,show_time(t)-PEAK)
        follow = min(.0022, follow)
        p,_ = target(PEAK+follow-integral(follow-.0014,.0008))
        near = p+separation(t)*unit(radians(star_az(t)),radians(star_el(t)))
        depart = ease((t-13.87)/1.25)
        eye += handoff*(near-eye)
        sight = p-eye
        distance = np.linalg.norm(sight)
        sight /= distance
        side = np.cross(sight,(0,0,1))
        side /= np.linalg.norm(side)
        sight += side*offset(t)*width/focal
        sight /= np.linalg.norm(sight)
        # Let the star leave the lens. Return focus to the neighbouring fan.
        eye += np.array([6.,-13.,7.])*depart
        exit_weight = ease((t-13.66)/.54)
        release = -unit(radians(star_az(t)),radians(4.+11.*depart))
        sight += exit_weight*(release-sight)
        f += handoff*(sight-f)
        rack = ease((t-13.79)/.47)
        focus += handoff*(exp((1.-rack)*log(distance)+rack*log(27.))-focus)
    f /= np.linalg.norm(f)
    r = np.cross(f,(0.,0.,1.))
    r /= np.linalg.norm(r)
    tilt = radians(bank(t))
    r = cos(tilt)*r+sin(tilt)*np.cross(r,f)
    coc = focal*.009/np.hypot(focus,.024)
    return dict(eye=eye.tolist(),forward=f.tolist(),right=r.tolist(),up=np.cross(r,f).tolist(),
                lens=lens(t), focal=focal, ortho=None, focus=float(focus),coc=float(coc),
                width=width,height=height_px)


def score(frame):
    """Score seconds for a film frame. Integer frame offsets keep it exact."""
    if frame <= HOLD_FIRST:
        return (frame-HOLD_FIRST+round(SCORE_LOCK*FPS))/FPS
    if frame >= HOLD_LAST:
        return (frame-HOLD_LAST+round(SCORE_MOVE*FPS))/FPS
    return SCORE_LOCK


def camera(frame,width):
    import variant
    if variant.V['camera']:
        return variant.fixed_camera(width,frame)
    film = frame/FPS
    t = score(frame)
    size = width,width*9//16
    cam = pose(t,*size)
    # A shorter angle in the fast arc preserves the shape of the ledges.
    shutter = (.42-.302*ease((t-4.52)/2.1)+.242*ease((t-9.62)/2.15))/FPS
    cam['shutter'] = FPS*shutter
    start,end = t-shutter*.5,t+shutter*.5
    if SCORE_LOCK <= t <= SCORE_CREEP:
        start,end = max(SCORE_LOCK,start),min(SCORE_CREEP,end)
    if SCORE_LOCK <= t <= SCORE_MOVE:
        start = end = t
    cam['open'],cam['close'] = pose(start,*size),pose(end,*size)
    cam['exposure_duration'] = show_time(end)-show_time(start)
    cam['time'] = show_time(t)
    cam['film'] = film
    return cam
