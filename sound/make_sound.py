"""Soundtrack for the 19 s film: synthesis plus CC0 / public-domain recordings.

Run:  python -B sound/make_sound.py            -> out/film/sound.wav
Lives outside src/ on purpose: src/film.py fingerprints every src/*.py and
would discard finished frames if a file were added there during a render.

The live show is mixed on the SHOW clock from the same event table as the
picture. The film then reads that mix: a hard cut at the pause, and a
tape-style speed-up from zero when time starts again.
"""
from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
sys.dont_write_bytecode = True
import film_flight as flight
import film_sparks as sparks

SR = 48000
REC = ROOT/'reference/audio'
rng = np.random.default_rng(101)
START = flight.camera(0, 640)['time']
STOP = flight.camera(flight.COUNT, 640)['time']+.2
LENGTH = flight.COUNT/flight.FPS


def load(name, a=0., d=None):
    cmd = ['ffmpeg','-v','error','-ss',str(a)]+(['-t',str(d)] if d else [])
    raw = subprocess.run(cmd+['-i',str(REC/name),'-ac','2','-ar',str(SR),'-f','f32le','-'],
                         check=True,capture_output=True).stdout
    return np.frombuffer(raw,'f4').reshape(-1,2).astype('f8')


def band(x, lo=None, hi=None, order=2):
    if lo:
        x = sosfilt(butter(order,lo,'high',fs=SR,output='sos'),x,axis=0)
    if hi:
        x = sosfilt(butter(order,hi,'low',fs=SR,output='sos'),x,axis=0)
    return x


def db(v):
    return 10**(v/20)


def rms(x):
    return np.sqrt(np.mean(x**2))+1e-12


def level(x, target):
    return x*db(target)/rms(x)


def fade(x, a=.02, b=.02):
    x = x.copy()
    n, m = int(a*SR), int(b*SR)
    if n: x[:n] *= np.sin(np.linspace(0,np.pi/2,n))[:,None]**2
    if m: x[-m:] *= np.cos(np.linspace(0,np.pi/2,m))[:,None]**2
    return x


def put(dst, src, t, gain=1.):
    i = int(round(t*SR))
    if i < 0:
        src, i = src[-i:], 0
    n = min(len(src), len(dst)-i)
    if n > 0:
        dst[i:i+n] += src[:n]*gain


def stereo(x, pan):
    a = (pan+1)*np.pi/4
    return np.stack([x*np.cos(a), x*np.sin(a)],1)


def burst(power, kind):
    """One report: chest thump, broadband crack, and grains for break-ups."""
    n = int(.9*SR)
    t = np.arange(n)/SR
    f0 = rng.uniform(62,96)*power**-.1
    phase = 2*np.pi*np.cumsum(f0*(.45+.55*np.exp(-t*13)))/SR
    x = np.sin(phase)*np.exp(-t*rng.uniform(6,10))*(1-np.exp(-t*900))
    noise = rng.standard_normal(n)
    x += .85*band(noise,90,rng.uniform(500,950))*np.exp(-t*rng.uniform(11,19))*3
    x += .55*band(noise,900,5200)*np.exp(-t*rng.uniform(38,75))
    if kind == 'scatter':
        grains = np.zeros(n)
        for at in rng.gamma(2.2,.15,60):
            i = int(at*SR)
            if i < n-300:
                grains[i:i+300] += rng.uniform(.1,1)*rng.standard_normal(300)*np.exp(-np.arange(300)/45)
        x += .5*band(grains,1500,9000)
    return x*(1-np.exp(-t*2500))


def city_echo(near):
    """Facades answering back. The near version is drier and brighter."""
    n = int((1.6 if near else 3.1)*SR)
    t = np.arange(n)/SR
    ir = np.stack([band(rng.standard_normal(n),80,3200 if near else 1300)]*2,1)
    ir[:,1] = band(rng.standard_normal(n),80,3200 if near else 1300)
    ir *= (np.exp(-t*(5.2 if near else 2.7))*(1-np.exp(-t*30)))[:,None]
    ir /= np.sqrt((ir**2).sum(0))
    ir *= .40 if near else .60
    for at,g,p in ((.23,.30,-.6),(.41,.36,.7),(.74,.25,-.8),(1.18,.17,.5)):
        ir[int(at*SR)] += stereo(np.array([g*(.6 if near else 1.)]),p)[0]
    return ir


def show(near):
    """Everything audible on the show clock, from two listening positions."""
    n = int((STOP-START+1.)*SR)
    dry = np.zeros((n,2))
    events = {}
    for moment in np.arange(START,STOP+.01,.5).tolist()+[STOP]:
        for e in sparks.events(moment):
            events[e.seed] = (moment-e.age,e)
    # Clean single reports with genuine street reflections.
    single = [load('fs_843937.mp3',a,3.2) for a in (5.35,7.65,28.1,35.1,42.1,48.6,53.3)]
    single = [fade(x/np.abs(x).max(),.004,.6) for x in single]
    real = np.zeros((n,2))
    # Hundreds of fans fire together. As in a field recording, the ear keeps
    # the strongest report in each short interval and the rest merge behind it.
    lead, slot = {}, {}
    for seed,(when,e) in events.items():
        if e.style not in ('comet','field','flower','strobe'):
            key = int((when-START)/(.17+.07*np.sin(3.1*int(when*2))))
            weight = e.power*(4 if e.style=='scatter' else 1)
            if weight > slot.get(key,(0,))[0]:
                slot[key] = weight,seed
    for weight,seed in slot.values():
        lead[seed] = rng.lognormal(-.25,.62)
    for k,(when,e) in enumerate(sorted(events.values(),key=lambda v:v[0])):
        at = when-START
        if at < -.9 or e.style in ('comet','field','flower','strobe'):
            continue
        gain = (.085*min(e.power,5.)**1.25 if e.style!='scatter' else 1.15*e.power**.5)
        gain = 1.5*gain*lead[e.seed]+.25*lead[e.seed] if e.seed in lead else .16*gain
        pan = np.clip(e.origin[0]/60,-.55,.55)+rng.uniform(-.15,.15)
        put(dry,stereo(burst(max(e.power,.1),e.style),np.clip(pan,-.9,.9)),at,gain)
        if e.style == 'scatter' or e.seed in lead:
            x = single[k%len(single)]
            rate = rng.uniform(.82,1.16)
            idx = np.arange(0,len(x)-1,rate)
            x = np.stack([np.interp(idx,np.arange(len(x)),x[:,c]) for c in (0,1)],1)
            put(real,x,at-.01,.85*lead.get(e.seed,.25)*min(1.3,e.power**.5))
    wet = np.stack([fftconvolve(dry[:,c],city_echo(near)[:,c])[:n] for c in (0,1)],1)
    if near:
        return level(band(dry,32,11000)+.32*wet+.8*band(real,60,None),-16.5)
    return level(band(.85*dry+.30*wet,36,3600)+1.2*band(real,40,6500),-20.)


def crowd():
    """Auckland street party, Rhine fireworks audience, and cheering on cue."""
    n = int((STOP-START+1.)*SR)
    bed = np.zeros((n,2))
    put(bed,fade(level(load('fs_141253.mp3',80.,n/SR),-29),.02,.3),0)
    put(bed,fade(level(load('Fireworks_end_of_act_applause.ogg',.2,11.2),-28),.02,.4),0)
    cheers = [(23.8,4.6,.35,-31),(14.2,4.6,2.1,-31.5),(31.2,5.2,4.75,-27),(42.,5.,6.55,-28),(23.8,4.6,7.15,-25)]
    for a,d,at,g in cheers:
        x = band(load('fs_675102.mp3',a,d),220,5200)
        # Mono source: widen with two different short delays.
        wide = np.stack([np.roll(x[:,0],int(.011*SR)),np.roll(x[:,1],int(.019*SR))],1)
        put(bed,fade(level(.6*x+.6*wide,g),.28,.9),at)
    return bed


MUSIC, MUSIC_AT = 'mahler5_v.ogg', 623.86   # brass chorale; film 0 s lands here


def orchestra(seconds):
    """The show's symphony, as the broadcast mixes it: music first."""
    x = load(MUSIC,MUSIC_AT,seconds)
    return level(band(x,35,None),-15.)


def frozen(source, seconds, window=.34):
    """Extreme time stretch: the instant of the pause, sustained in the air."""
    n = int(window*SR)//2*2
    hop = n//4
    win = np.hanning(n)[:,None]
    out = np.zeros((int(seconds*SR)+2*n,2))
    span = len(source)-n
    count = int(seconds*SR)//hop
    for i in range(count):
        a = int(span*(i/count))
        spec = np.abs(np.fft.rfft(source[a:a+n]*win,axis=0))
        turn = np.exp(2j*np.pi*rng.random(spec.shape))
        out[i*hop:i*hop+n] += np.fft.irfft(spec*turn,n,axis=0)*win
    return out[:int(seconds*SR)]


def sweep_filter(x, cutoff):
    """Time-varying low-pass by crossfading a small filter bank."""
    centres = np.array([160,320,640,1280,2560,5120,10240.])
    bank = [band(x,None,c) for c in centres]
    pos = np.interp(np.log2(np.clip(cutoff,160,10240)),np.log2(centres),np.arange(len(centres)))
    out = np.zeros_like(x)
    for i,y in enumerate(bank):
        out += y*np.maximum(0,1-np.abs(pos-i))[:,None]
    return out


def main():
    total = int(LENGTH*SR)
    T = np.arange(total)/SR
    out = np.zeros((total,2))
    far, near, people = show(False), show(True), crowd()
    music = orchestra(STOP-START+3.)
    # Reports stay a distant texture under the orchestra.
    far = level(band(far,45,1500),-33.)
    near = level(band(near,45,4200),-27.)

    # 0 - 7 s. The broadcast, cut dead by the pause.
    cut = int(flight.LOCK*SR)
    live = music[:cut]+far[:cut]+.42*people[:cut]
    out[:cut] += fade(live,.12,.004)

    # 8.5 s onwards. Film-rate telemetry drives air, drone and closeness.
    frames = np.arange(flight.COUNT+1)
    cams = [flight.camera(int(f),640) for f in frames]
    tf = frames/flight.FPS
    eye = np.array([c['eye'] for c in cams])
    star = np.array([sparks.target(c['time'])[0] for c in cams])
    speed = np.r_[0,np.linalg.norm(np.diff(eye,axis=0),axis=1)]*flight.FPS
    gap = np.linalg.norm(eye-star,axis=1)
    tower = np.linalg.norm(eye[:,:2],axis=1)
    on = lambda a,b: np.clip((T-a)/(b-a),0,1)
    move, creep = flight.MOVE, flight.CREEP
    resume = np.interp(T,tf,np.gradient([c['time'] for c in cams],1/flight.FPS))

    # The held chord: the orchestra's last instant, hanging in the air.
    still = frozen(music[int((flight.LOCK-.55)*SR):cut],LENGTH-move)
    still = np.vstack([np.zeros((total-len(still),2)),level(still,-25)])
    closeness = np.interp(T,tf,np.clip(np.log(2500/np.maximum(tower,25))/np.log(60),0,1))
    still = sweep_filter(still,260*2**(4.1*closeness-2.2*on(13.4,15.)))
    still *= (on(move,move+1.2)*(.55+.95*closeness)*(1-.45*on(13.5,15.))*(1-on(creep+.9,creep+1.5)))[:,None]
    out += still

    air = np.stack([rng.standard_normal(total) for _ in (0,1)],1)
    rush = np.interp(T,tf,np.clip(np.log1p(speed)/np.log(2000),0,1))*(T>move)
    out += .11*sweep_filter(air,200+1500*rush**2)*(on(move,move+.9)*rush**2.4*(T<creep+.6))[:,None]
    # Smoke and sparks brushing past the lens, at the measured moments.
    for at,width,gain,pan in ((10.35,.30,.5,-.5),(11.17,.22,.55,.5),(11.70,.16,1.,-.3),(12.46,.22,.8,.45)):
        env = np.exp(-.5*((T-at)/width)**2)
        out += gain*.34*stereo(band(rng.standard_normal(total),280,3000),0)*env[:,None]*\
            np.stack([1-pan*(T-at)/width*.4,1+pan*(T-at)/width*.4],1).clip(0,2)
    drone = sum(g*np.sin(2*np.pi*f*T+p) for f,g,p in ((41.2,1.,0),(61.9,.5,1),(82.7,.28,2),(83.3,.28,.4)))
    out += .020*stereo(drone,0)*(on(move,move+2.5)*(1-on(creep+.7,creep+1.35)))[:,None]

    # One burning star. Grains and flame rise with proximity.
    close = np.interp(T,tf,np.clip(1-np.log(np.maximum(gap,.12)/.12)/np.log(40),0,1))
    close *= (T>13.)
    flame = band(rng.standard_normal(total),70,700)
    flicker = 1+.55*level(band(rng.standard_normal(total),None,9.)[:,None],-6.)[:,0]
    out += .30*stereo(flame*flicker.clip(.15,2.5),.05)*(close**2)[:,None]
    grain = np.zeros((total,2))
    for at in np.sort(rng.uniform(13.2,18.0,420)):
        i = int(at*SR)
        n = int(rng.uniform(.002,.016)*SR)
        if rng.random() > close[i]**1.5 or i+n >= total:
            continue
        g = rng.lognormal(-1.7,.75)
        grain[i:i+n] += stereo(g*rng.standard_normal(n)*np.exp(-np.arange(n)/(n/5)),rng.uniform(-.5,.6))
    out += .50*band(grain,500,8500)*np.interp(T,[0,13.2,15,19],[0,.5,1,1])[:,None]

    # Time restarts. Read the near mix at the show's own rate of time.
    clock = np.interp(T,tf,[c['time'] for c in cams])
    # The score picks up exactly where it stopped.
    n = min(len(near),len(people),len(music))
    mix = near[:n]+.8*people[:n]+music[:n]
    pos = (clock-START)*SR
    back = np.stack([np.interp(pos,np.arange(len(mix)),mix[:,c]) for c in (0,1)],1)
    back = sosfiltfilt(butter(2,28,'high',fs=SR,output='sos'),back,axis=0)
    back *= ((T>creep+.8)*np.clip(resume,0,1)**.35)[:,None]
    out += back

    # The star tears past: rising rush, pitch drop, centre to left.
    leave = 17.79
    u = T-leave
    body = np.exp(-np.maximum(-u,0)/.20)*np.exp(-np.maximum(u,0)/.16)
    tone = np.sin(2*np.pi*np.cumsum(170+190/(1+np.exp(u*22)))/SR)
    rip = band(rng.standard_normal(total),160,4200)
    pan = np.interp(T,[leave-.25,leave+.12],[.05,-.85])
    a = (pan+1)*np.pi/4
    out += ((.42*rip+.09*tone)*body)[:,None]*np.stack([np.cos(a),np.sin(a)],1)

    out[int(flight.LOCK*SR):int(move*SR)] = 0.       # the pause is silent
    out = fade(out,.03,.30)
    # Gentle saturation, then a look-ahead peak limiter.
    out = np.tanh(out*.5)/.5
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    out *= db(-1.6)/np.percentile(np.abs(out),99.985)
    need = np.minimum(1,db(-2.)/np.maximum(np.abs(out).max(1),1e-9))
    out *= uniform_filter1d(minimum_filter1d(need,481),241)[:,None]
    dest = ROOT/'out/film/sound.wav'
    subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-',
                    '-c:a','pcm_s24le',str(dest)],input=out.astype('f4').tobytes(),check=True)
    print(dest,len(out)/SR,'s')


if __name__ == '__main__':
    main()
