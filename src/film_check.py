"""Film QC. Contact sheets and frame differences operate on rendered media only."""
import sys
from pathlib import Path
import argparse
import subprocess
import json
import csv

import cv2
import numpy as np
from PIL import Image, ImageDraw

from film import WORK, numbers
from film_flight import HOLD_FIRST, HOLD_LAST


def read_images(src, ids):
    if src.is_file():
        # Explicitly honour the limited-range BT.709 display matrix. Some
        # VideoCapture builds default to the SD matrix even on a tagged clip.
        info = subprocess.check_output(['ffprobe','-v','error','-of','json',
                                        '-select_streams','v:0','-show_streams',str(src)],
                                       timeout=60)
        stream = json.loads(info)['streams'][0]
        w,h = stream['width'],stream['height']
        cmd = ['ffmpeg','-v','error','-nostdin','-xerror','-i',str(src),
               '-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=full',
               '-pix_fmt','bgr24','-f','rawvideo','pipe:1']
        i = 0
        with subprocess.Popen(cmd,stdout=subprocess.PIPE) as worker:
            while data := worker.stdout.read(3*w*h):
                if len(data)!=3*w*h:
                    raise ValueError(f'Short decode at {src}, frame {i}')
                if ids is None or i in ids:
                    yield i,np.frombuffer(data,'u1').reshape(h,w,3)
                i += 1
            if worker.wait(timeout=60)!=0 or i!=int(stream['nb_frames']):
                raise OSError(f'Incomplete movie {src}')
    else:
        if ids is None:
            ids = sorted(int(p.stem) for p in src.glob('*.png') if p.stem.isdecimal())
        for i in ids:
            path = src/f'{i:04}.png'
            im = cv2.imread(str(path))
            if im is None:
                raise OSError(path)
            yield i, im


def sheet(iterator,path,cols,w):
    h = int(w*9/16)
    rows = [(n,cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA)) for n,im in iterator]
    num = len(rows)
    page = Image.new('RGB',(cols*w,((num+cols-1)//cols)*(h+18)),(17,17,19))
    draw = ImageDraw.Draw(page)
    for j,(n,bgr) in enumerate(rows):
        x,y = j%cols*w,j//cols*(h+18)
        page.paste(Image.fromarray(bgr[:,:,::-1]),(x,y))
        draw.text((x+4,y+h+2),f'{n:03}    {n/24:5.2f} s',fill=(211,211,212))
    page.save(path)


def star_sheet(folder,path):
    """Follow one fixed event through twelve equal 660 px crops at 1080p."""
    from PIL import ImageFont
    from film_flight import camera
    from film_sparks import target

    frames = [HOLD_FIRST]+[HOLD_LAST-108+n for n in
                           (115,222,224,231,238,247,253,258,264,286,301)]
    tile,gap = 340,13
    canvas = Image.new('RGB',(gap*5+tile*4,gap+(tile+38+gap)*3),(16,15,18))
    pen = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=16)
    warm = (248,179,102)
    for j,n in enumerate(frames):
        view = camera(n,1920)
        ray = target(view['time'])[0]-view['eye']
        px,py,_ = projected_star(view,ray)
        dx,dy = px-960,py-540
        # Invert the green channel radial mapping in lens.warp.
        scale = 1.
        for _ in range(4):
            scale = 1+.007*((dx*dx+dy*dy)*4/(1920*scale)**2-1.34)
        x,y = round(960+dx/scale),round(540+dy/scale)
        with Image.open(folder/f'{n:04}.png') as source:
            if source.size!=(1920,1080):
                raise ValueError('The star sheet needs 1080p originals')
            crop = source.crop((x-330,y-330,x+330,y+330))
        left = gap+(j%4)*(tile+gap)
        top = gap+(j//4)*(tile+38+gap)
        canvas.paste(crop.resize((tile,tile),Image.Resampling.LANCZOS),(left,top))
        cx,cy = left+tile//2,top+tile//2
        for sign in (-1,1):
            u,v = sign*(tile//2+2),sign*(tile//2+6)
            pen.line((cx,cy+u,cx,cy+v),fill=warm,width=2)
            pen.line((cx+u,cy,cx+v,cy),fill=warm,width=2)
        pen.text((left,top+tile+11),f'{n:03}       {view["film"]:.2f} s',
                 fill=(232,231,237),font=font)
        distance = np.linalg.norm(ray)
        label = f'{distance:.2f} m' if distance>=1 else f'{distance*100:.1f} cm'
        pen.text((left+tile,top+tile+11),label,fill=warm,anchor='ra',font=font)
    canvas.save(path)


def difference(iterator,path):
    """Luma and RGB differences plus high frequency changes after optical flow.

    Motion compensation reduces false positives from a sliding background.
    A cut, a lighting jump, or a shower unexpectedly vanishing typically
    raises more than one statistic at once. Inspect the reported frames.
    """
    previous = None
    results = []
    for n,bgr in iterator:
        h,w = bgr.shape[:2]
        lum = cv2.cvtColor(bgr,cv2.COLOR_BGR2GRAY)
        small = cv2.resize(lum,(w//3,h//3),interpolation=cv2.INTER_AREA)
        if previous is not None:
            y,x = np.indices((h,w),dtype=np.float32)
            flow = cv2.calcOpticalFlowFarneback(small,last_small,None,.5,4,17,3,5,1.2,0)
            flow = 3*cv2.resize(flow,(w,h),interpolation=cv2.INTER_LINEAR)
            moved = cv2.remap(last_lum,x+flow[...,0],y+flow[...,1],cv2.INTER_LINEAR,
                              borderMode=cv2.BORDER_REFLECT)
            err = cv2.absdiff(lum,moved)
            change = cv2.absdiff(bgr,previous)
            results.append(dict(frame=n, rgb_mae=change.mean(), luma=lum.mean(),
                                delta_luma=lum.mean()-last_lum.mean(),
                                motion_mae=err.mean(),p99=np.percentile(err,99),
                                over32=(err>32).mean()*100,
                                highlight=(bgr.max(axis=2)>249).mean()*100))
        previous,last_lum,last_small = bgr,lum,small
    with path.open('w',encoding='utf8',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=results[0])
        writer.writeheader()
        for row in results:
            writer.writerow({key:round(v,6) for key,v in row.items()})
    for key in ('rgb_mae','delta_luma','motion_mae','over32'):
        row = max(results,key=lambda r: abs(r[key]))
        print(key,'max',round(row[key],4),'at',row['frame'],
              'median',round(float(np.median([abs(r[key]) for r in results])),4))



def telemetry(path):
    """Save measured transforms, sub-frame exposure and hero distance in SI units."""
    from film_flight import camera, COUNT, FPS, PEAK, LOCK, MOVE, CREEP
    from film_sparks import target, HERO_LAUNCH

    fields = ('frame','film_s','show_s','show_delta_s','exposure_show_s',
              'camera_x_m','camera_y_m','camera_z_m','lens_mm','focus_m',
              'star_distance_m','star_x_m','star_y_m','star_z_m','coc_px',
              'view_x','view_y','view_z','up_x','up_y','up_z','shutter_frames',
              'star_screen_x','star_screen_y','star_diameter_px')
    prior = None
    with path.open('w',encoding='utf8',newline='') as stream:
        output = csv.writer(stream)
        output.writerow(fields)
        for n in range(COUNT):
            c = camera(n,1920)
            t,film = c['time'],c['film']
            if LOCK <= film <= CREEP:
                assert t==PEAK and c['exposure_duration']==0
            if LOCK <= film <= MOVE:
                assert c['open']==c['close']==camera(round(LOCK*FPS),1920)['open']
            if t >= HERO_LAUNCH:
                p,_ = target(t)
                v = p-c['eye']
                values = [np.linalg.norm(v),*p]
                screens = projected_star(c,v)
            else:
                values = [None]*4
                screens = [None]*3
            delta = 0. if prior is None else t-prior
            assert 0.<=delta<=1./FPS+1.e-9
            row = (film,t,delta,c['exposure_duration'],*c['eye'],c['lens'],
                   c['focus'],*values,c['coc'],*c['forward'],*c['up'],
                   c['shutter'],*screens)
            output.writerow([n]+['' if x is None else f'{x:.10f}' for x in row])
            prior = t


def projected_star(c,v):
    """Unwarped pinhole location and nominal 34 mm diameter, in pixels.

    Preserve off-screen coordinates. A point behind the eye has no projection.
    """
    z = v @ c['forward']
    if z <= 0.:
        return [None]*3
    scale = c['focal']/z
    return (c['width']/2+scale*(v @ c['right']),
            c['height']/2-scale*(v @ c['up']),.034*scale)


def delivery_check(folder, movie, start, end, writer):
    """Compare the actual decoded stream to each source, including the pause.

    RGB errors use code values on a 0..255 scale. The compressed stream
    can have tiny fluctuations even when source PNG pixels match exactly.
    """
    previous = None
    first = None
    data = []
    for local,decoded in read_images(movie,None):
        index = start+local
        source = cv2.imread(str(folder/f'{index:04}.png'))
        if source is None or source.shape != decoded.shape or index>=end:
            raise ValueError(f'Unexpected source or geometry at {movie} {index}')
        error = float(cv2.absdiff(source,decoded).mean())
        change = None if previous is None else float(cv2.absdiff(previous,decoded).mean())
        if index==HOLD_FIRST:
            first = decoded
        hold = None
        if HOLD_FIRST<=index<=HOLD_LAST and first is not None:
            hold = float(cv2.absdiff(first,decoded).mean())
        previous = decoded
        data.append((error,change,hold))
        writer.writerow([movie.name,index]+[round(x,6) if x is not None else ''
                                             for x in (error,change,hold)])
    if len(data)!=end-start:
        raise ValueError(f'Missing frames in {movie}')
    e,_,p = zip(*data)
    print(movie.name,'source/decode MAE, mean',round(float(np.mean(e)),4),
          'max',round(max(e),4),'at',start+int(np.argmax(e)),
          'pause vs first max',round(max((v for v in p if v is not None),default=0.),4)
          if first is not None else 'n/a',flush=True)


def fixed_camera(folder,first,last):
    """Compare foreground and background while the tripod stays locked."""
    areas = {
        'left tower':(.17,.41,.296,.90), 'west':(.01,.85,.255,.99),
        'east':(.749,.814,.991,.981), 'Taipei 101':(.454,.157,.558,.747)
    }
    hist = {name:np.zeros(256,np.int64) for name in areas}
    previous = None
    for n in range(first,last+1):
        current = cv2.imread(str(folder/f'{n:04}.png'),cv2.IMREAD_GRAYSCALE)
        h,w = current.shape
        if previous is not None:
            delta = cv2.absdiff(current,previous)
            for name,(x,y,u,v) in areas.items():
                region = delta[round(h*y):round(h*v),round(w*x):round(w*u)]
                hist[name] += np.bincount(region.ravel(),minlength=256)
        previous = current
    for name,counts in hist.items():
        pdf = counts/counts.sum()
        print(name,first,last,'MAE',round(pdf@np.arange(256),4),
              'p99',np.searchsorted(pdf.cumsum(),.99),
              '>16',round(100.*pdf[17:].sum(),5),'%')


def check_crust(folder,first,last):
    """Track texture on the front of the pellet in a stabilised macro crop.

    Remove known camera translation and scale, then run bidirectional
    Lucas-Kanade. The residual displacement includes the slow orbit.
    """
    from film_flight import camera
    from film_sparks import target
    y,x = np.mgrid[-230:230,-230:230].astype('f')

    def centre(n):
        raw = cv2.imread(str(folder/f'{n:04}.png'),cv2.IMREAD_GRAYSCALE)
        h,w = raw.shape
        c = camera(n,w)
        v = target(c['time'])[0]-c['eye']
        px,py,diameter = projected_star(c,v)
        # Approximate the inverse of lens.warp over this small region.
        dx = px-w*.5+diameter*x/346.
        dy = py-h*.5+diameter*y/346.
        radial = 1.+.007*((dx*dx+dy*dy)*4/(w*w)-1.34)
        return cv2.remap(raw,np.float32(w*.5+dx/radial),np.float32(h*.5+dy/radial),
                         cv2.INTER_LANCZOS4)

    previous = centre(first)
    mask = np.uint8(x*x+y*y<133**2)*255
    initial = points = cv2.goodFeaturesToTrack(previous,350,.008,5.5,mask=mask,blockSize=7)
    stable = np.ones(len(points),bool)
    for i in range(first+1,last+1):
        frame = centre(i)
        flow = cv2.calcOpticalFlowPyrLK
        moved,ok,_ = flow(previous,frame,points,None,winSize=(15,15),maxLevel=3)
        back,returned,_ = flow(frame,previous,moved,None,winSize=(15,15),maxLevel=3)
        error = np.linalg.norm(back[:,0]-points[:,0],axis=1)
        stable &= (ok[:,0]*returned[:,0]!=0)&(error<1.5)
        previous,points = frame,moved
    drift = np.linalg.norm(points[stable,0]-initial[stable,0],axis=1)
    print('crust',first,last,'tracks with roundtrip error <1.5 px throughout',
          stable.sum(),'/',len(stable),'median travel',round(np.median(drift),3),'px')


def compare_formats(path,ids):
    """Compare matching uncompressed images from the two production sizes.

    A preview has its own stochastic sampling and sensor grain. Also compare
    80 by 45 averages to separate a broad light change from single pixels.
    This uses only images that have actually been rendered at both sizes.
    """
    rows = []
    for n in sorted(set(ids)):
        samples = []
        version = None
        for tag,width,spp in [('preview',1280,32),('master',1920,42)]:
            name = WORK/tag/f'{n:04}.png'
            if not name.is_file():
                break
            with Image.open(name) as im:
                # Use the version on the negatives. A later change to the
                # MP4 encoder alone need not invalidate a comparison.
                if version is None:
                    version = im.info.get('Recipe','').partition('-')[0]
                if (not version or im.info.get('Recipe')!=f'{version}-{width}-{spp}-1' or
                        im.size!=(width,width*9//16) or im.info.get('Frame')!=str(n)):
                    break
            samples.append(cv2.imread(str(name)))
        if len(samples)!=2:
            continue
        small,large = samples
        down = cv2.resize(large,(1280,720),interpolation=cv2.INTER_AREA)
        patches = [cv2.resize(a,(80,45),interpolation=cv2.INTER_AREA) for a in samples]
        step = cv2.absdiff(*patches)
        rows.append((n,cv2.absdiff(small,down).mean(),step.mean(),
                     np.percentile(step,99),down.mean()-small.mean()))
    if not rows:
        return
    with path.open('w',encoding='utf8',newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['frame','rgb_mae_720','block_mae','block_p99','mean_rgb_hd_minus_preview'])
        for n,*sample in rows:
            writer.writerow([n,*(round(v,6) for v in sample)])
    data = np.asarray(rows)
    print('HD/preview',len(data),'frames in common')
    for i,label in [(1,'720p RGB'),(2,'block RGB'),(4,'change in mean RGB')]:
        v = np.abs(data[:,i])
        print(label,'median',round(np.median(v),4),'max',round(v.max(),4),
              'at',int(data[v.argmax(),0]))


def estimate(path):
    """Extrapolate the measured HD workload by section, excluding encoding.

    Some regions are represented by just a few keys, others by a complete
    test clip. Give each region its real duration, not its test coverage.
    Prefer a cold plate measurement, except on actual repeat frames.
    """
    import re
    from film import COUNT

    log = WORK/'master.log'
    peak = WORK/'master'/f'{HOLD_FIRST:04}.png'
    if not log.exists() or not peak.is_file():
        return
    with Image.open(peak) as im:
        version = im.info['Recipe']
    eligible = False
    readings = {}
    frame_cost = re.compile(r'  (\d{4}) \d+/\d+ frame=([\d.]+)s plate=([\d.]+)s post=([\d.]+)s')
    for line in log.read_text(encoding='utf8',errors='replace').splitlines():
        if 'requested, version ' in line:
            eligible = line.endswith(version)
        if eligible and (match := frame_cost.search(line)):
            n = int(match[1])
            if float(match[3])>0 or HOLD_FIRST<n<=HOLD_LAST:
                readings[n] = [float(match[i]) for i in (2,3,4)]
    if not readings:
        return
    with path.open('w',encoding='utf8',newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['frame','total_s','plate_s','post_s','recipe'])
        for n in sorted(readings):
            writer.writerow([n,*readings[n],version])
    edges = (0,HOLD_FIRST,HOLD_LAST+1,*(HOLD_LAST-108+n for n in (172,219,266,301,343)),COUNT)
    estimate_s = 0.
    for first,end in zip(edges,edges[1:]):
        data = [readings[i][0] for i in range(first,end) if i in readings]
        if not data or (first==HOLD_FIRST and len(data)<HOLD_LAST-HOLD_FIRST+1):
            print('Insufficient uncached timing data to estimate all sections')
            return
        estimate_s += np.mean(data)*(end-first)
        print(f'{first:03}-{end-1:03}: {len(data):2} samples, {np.mean(data):.3f} s/frame')
    print(f'{len(readings)} samples, estimated {estimate_s/COUNT:.3f} s/frame, '
          f'{estimate_s/60:.2f} min before encoding')


def broadcast():
    """Optional 2-second tripod test for judging the opening on its own."""
    from film import FILM, TESTS, render, encode, build
    build.environment()
    folder = WORK/'master'
    a,b = TESTS['broadcast']
    render(list(range(a,b)), folder, 1920, 42, 'master', production=True)
    encode(folder,FILM/'tests'/'broadcast.mp4',a,b)


def suite():
    """Measure the test PNGs before compression and the review movie after it."""
    from film import FILM, TESTS, KEYS, COUNT
    root = FILM/'tests'
    root.mkdir(exist_ok=True,parents=True)
    clips = TESTS
    telemetry(root/'flight.csv')
    estimate(root/'render_times.csv')
    for name,(a,b) in clips.items():
        print(name,a,'through',b-1,flush=True)
        difference(read_images(WORK/'master',range(a,b)),root/(name+'.csv'))
    fixed_camera(WORK/'master',0,clips['broadcast'][1]-1)
    # Keep this a direct pixel comparison, independent of optical flow.
    start = None
    for n,bgr in read_images(WORK/'master',range(HOLD_FIRST,HOLD_LAST+1)):
        if start is None:
            start = bgr
        if not np.array_equal(start,bgr):
            raise ValueError(f'Unexpected change at frame {n}')
    print(f'Pause {HOLD_FIRST} through {HOLD_LAST}: all source samples identical')
    fixed_camera(WORK/'master',TESTS['freeze'][0],HOLD_FIRST-1)
    check_crust(WORK/'master',TESTS['macro'][0],TESTS['macro'][1]-1)
    preview = FILM/'preview.mp4'
    if preview.is_file():
        print(preview.name)
        difference(read_images(preview,None),root/'preview.csv')
        compare_formats(root/'resolution.csv',list(KEYS.values())+
                        [n for a,b in clips.values() for n in range(a,b)])
    with (root/'delivery.csv').open('w',encoding='utf8',newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['file','film_frame','source_decode_mae','decoded_step_mae',
                         'decoded_pause_mae_vs_first'])
        for name,(a,b) in clips.items():
            delivery_check(WORK/'master',root/(name+'.mp4'),a,b,writer)
        if preview.is_file():
            delivery_check(WORK/'preview',preview,0,COUNT,writer)

if __name__=='__main__':
    if sys.argv[1:]==['--broadcast']:
        broadcast()
        sys.exit(0)
    if sys.argv[1:]==['--suite']:
        suite()
        sys.exit(0)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('name',type=Path)
    p.add_argument('--pick',type=numbers)
    p.add_argument('-w',type=int,default=360)
    p.add_argument('-c',type=int,default=4)
    p.add_argument('--diff',action='store_true')
    p.add_argument('--star',action='store_true',help='make a centred HD star comparison')
    a = p.parse_args()
    if a.star:
        star_sheet(a.source,a.name)
        sys.exit(0)
    itr = read_images(a.source,a.pick)
    if a.diff:
        difference(itr,a.name)
    else:
        sheet(itr,a.name,a.c,a.w)
