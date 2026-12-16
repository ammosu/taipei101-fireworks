"""Offline motion-picture renderer, called from build.py or on its own.

Every run builds only the missing frames. The numeric sequence and the movie
are published by rename after closing and checking the corresponding files.
"""
from pathlib import Path
from datetime import datetime
from time import perf_counter
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys

import build
from film_flight import COUNT, FPS, HOLD_FIRST, HOLD_LAST, camera

ROOT = build.ROOT
SRC = ROOT/'src'
FILM = build.OUT/'film'
WORK = build.WORK/'film'
A = HOLD_LAST-108  # offset of every frame after the pause from the 15 s score
KEYS = {'opening':0,'broadcast':HOLD_FIRST-72,'colour':HOLD_FIRST-48,'wave':HOLD_FIRST-24,
        'freeze':HOLD_FIRST,
        'veil':A+136,'approach':A+149,'curtain':A+159,'ruyi':A+173,'orbit':A+189,'ledge':A+201,
        'fan':A+222,'leader':A+238,'shell':A+247,'approach_star':A+255,'star':A+286,
        'closest':A+301,'embers':A+312,'creep':A+321,
        'resume':A+327,'crossfire':A+346,'final':A+357}
# 24 to 48 consecutive frames per test. Bounds are zero-based, end exclusive.
TESTS = {'broadcast':(0,48),'freeze':(HOLD_FIRST-12,HOLD_LAST+8),'orbit':(A+172,A+213),
         'handoff':(A+224,A+265),'macro':(A+265,A+313),'resume':(A+313,A+349)}


def numbers(description):
    """Inclusive ranges, with optional sampling interval, e.g. 12,18-32:2."""
    ids = []
    for field in description.split(','):
        bounds,_,step = field.partition(':')
        low,_,high = bounds.partition('-')
        ids.extend(range(int(low),int(high or low)+1,int(step or 1)))
    if not ids or min(ids)<0 or max(ids)>=COUNT:
        raise ValueError(f'Frame numbers must be in [0,{COUNT-1}]')
    return list(dict.fromkeys(ids))


def recipe(geometry=False):
    """Identify the rendering code, independent of filesystem timestamps."""
    depends = ('film_district','film_grid','film_skyline','film_plate','film_flight',
               'variant','studio','breakdown','film_sparks','film_trim','optics','city','scene','show','tower','skylight')
    digest = hashlib.sha256()
    import variant
    digest.update(json.dumps(variant.V,sort_keys=True).encode())
    for path in sorted(SRC.glob('*.py')):
        if path.stem in ('film_check','film_recovery','archive','packed_smoke'):
            continue
        if geometry and not path.stem.startswith(depends):
            continue
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()[:18]


def valid(path, width, frame, version):
    from PIL import Image
    if not path.is_file():
        return False
    try:
        with Image.open(path) as im:
            if (im.size != (width,width*9//16) or im.mode!='RGB' or
                im.format!='PNG' or im.info.get('Frame')!=str(frame) or
                im.info.get('Recipe')!=version):
                return False
            im.verify()
        with Image.open(path) as im:
            im.load()
        return True
    except Exception:
        return False


def publish(image,path,n,version):
    from PIL import Image, PngImagePlugin
    meta = PngImagePlugin.PngInfo()
    meta.add_text('Frame',str(n))
    meta.add_text('Recipe',version)
    tmp = path.with_suffix('.part.png')
    Image.fromarray(image).save(tmp,pnginfo=meta,compress_level=2)
    if not valid(tmp,image.shape[1],n,version):
        raise ValueError(f'PNG verification failed for {path}')
    tmp.replace(path)


def encode(folder, movie, start=0, end=COUNT, step=1):
    """Read a zero-based or partial sequence. The end is exclusive."""
    path = movie.with_suffix('.part.mp4')
    movie.parent.mkdir(exist_ok=True,parents=True)
    count = end-start
    # The image2 demuxer can read past -frames:v when there are gaps
    # between clips. Only offer it the requested range, in isolation.
    if (start,end)!=(0,COUNT):
        clip = WORK/f'clip_{start}_{end}'
        clip.mkdir(parents=True,exist_ok=True)
        for n in range(start,end):
            shutil.copyfile(folder/f'{n:04}.png',clip/f'{n:04}.png')
        folder = clip
    # Set both the matrix used for conversion and the frame properties
    # passed to x264. Some ffmpeg builds inherit unspecified PNG primaries.
    filters = ((f'fps={FPS},' if step>1 else '') +
               'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,'
               'setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv')
    subprocess.run(['ffmpeg','-loglevel','error','-xerror','-y','-framerate',f'{FPS}/{step}',
                    '-start_number',str(start),'-i',str(folder/'%04d.png'),'-frames:v',str(count),
                    '-vf',filters,'-c:v','libx264','-crf','15','-preset','slow','-colorspace','bt709',
                    '-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',
                    '-an',str(path)],check=True,timeout=900)
    report = subprocess.check_output(['ffprobe','-v','error','-of','json','-show_streams',str(path)],
                                     timeout=60)
    streams = json.loads(report)['streams']
    if (len(streams)!=1 or streams[0].get('codec_name')!='h264' or
        streams[0]['pix_fmt']!='yuv420p' or int(streams[0]['nb_frames'])!=count or
        streams[0]['avg_frame_rate']!=f'{FPS}/1' or
        streams[0].get('color_range')!='tv' or
        any(streams[0].get(k)!='bt709' for k in ('color_space','color_transfer','color_primaries'))):
        raise RuntimeError('Incomplete or unexpected video stream')
    path.replace(movie)
    if (start,end)!=(0,COUNT):
        for n in range(start,end):
            (clip/f'{n:04}.png').unlink()


def signature(path):
    """Checksum the whole multi-layer EXR, including offsets and depth."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def good_plate(path):
    try:
        expected = path.with_suffix('.sha256').read_text(encoding='ascii')
        return len(expected)==64 and signature(path)==expected
    except (OSError,UnicodeError):
        return False


def batch(plates,width,district,logfile):
    if not plates:
        return
    req = WORK/'plate.json'
    job = dict(size=[width,width*9//16],district=district,plates=plates,samples=plates[0][1])
    req.write_text(json.dumps(job,indent=2),encoding='utf8')
    cmd = [build.BLENDER,'-b','--factory-startup','--python-exit-code','7',
           '-P',str(SRC/'film_plate.py'),'--',str(req)]
    with logfile.open('a+b') as stream:
        stream.seek(0,2)
        start = stream.tell()
        subprocess.run(cmd,stdout=stream,stderr=subprocess.STDOUT,check=True,
                       cwd=ROOT,timeout=210+len(plates)*110)
        stream.seek(start)
        timings = re.findall(rb'Plate (\d+) \d+ spp ([0-9.e+-]+) s',stream.read())
    for _,_,dest in plates:
        path = Path(dest)
        tmp = path.with_suffix('.part.sha256')
        tmp.write_text(signature(path),encoding='ascii')
        tmp.replace(path.with_suffix('.sha256'))
    return {int(frame):float(seconds) for frame,seconds in timings}


def render(ids,folder,width,samples,tag,*,production=False,district=True,chunk=16,
           plates_only=False,logfile=None):
    from film_optics import expose
    folder.mkdir(exist_ok=True,parents=True)
    version = recipe()+f'-{width}-{samples}-{int(district)}'
    suffix = f'{recipe(True)}_{width}_{samples}_{int(district)}'
    cache = WORK/'plates'/f'{tag}_{suffix}'
    cache.mkdir(exist_ok=True,parents=True)
    logfile = logfile or folder.parent/(folder.name+'.log')
    start = perf_counter()
    def log(line):
        record = f'{datetime.now():%Y-%m-%d %H:%M:%S}  {line}'
        print(record,flush=True)
        with logfile.open('a',encoding='utf8') as f:
            print(record,file=f)

    log(f'{width} px, {samples} spp, {len(ids)} requested, version {version}')
    paths = {n:folder/f'{n:04}.png' for n in ids}
    todo = []
    for n in ids:
        if valid(paths[n],width,n,version):
            log(f'{n:04} skip valid')
        else:
            todo.append(n)
    # A single plate only while both clocks are still. The live opening
    # gets changing reflections and illumination despite its fixed camera.
    def index(n):
        return HOLD_LAST if HOLD_FIRST<=n<=HOLD_LAST else n
    def plate(n):
        return cache/f'{index(n):04}.exr'
    done = 0
    held = None
    # If a restart lands in the locked-off pause, keep the identical sensor
    # sample even after the EXR cache has been cleared. Tiny inter-run changes
    # in floating point accumulation should not introduce a one-code flicker.
    if not plates_only and any(HOLD_FIRST<=n<=HOLD_LAST for n in todo):
        from PIL import Image
        import numpy as np
        for previous in range(HOLD_FIRST,HOLD_LAST+1):
            prior = folder/f'{previous:04}.png'
            if valid(prior,width,previous,version):
                with Image.open(prior) as im:
                    held = np.array(im)
                log(f'Reusing pause RGB from {previous:04}')
                break
    for i in range(0,len(todo),chunk):
        group = todo[i:i+chunk]
        items = {}
        for n in group:
            key = index(n)
            if key==HOLD_LAST and held is not None:
                continue
            if key not in items and not good_plate(plate(n)):
                items[key] = (key,samples,str(plate(n)))
        t0 = perf_counter()
        timings = {}
        if items:
            log(f'Blender {[k for k in items]}')
            timings = batch(list(items.values()),width,district,WORK/'blender.log')
        # Each actual render duration plus an equal share of this batch's
        # process startup, world construction and cache validation costs.
        overhead = max(0.,perf_counter()-t0-sum(timings.values()))/max(1,len(items))
        if plates_only:
            continue
        for n in group:
            t1 = perf_counter()
            if HOLD_FIRST<=n<=HOLD_LAST and held is not None:
                image = held
            else:
                image = expose(camera(n,width),plate(n))
            if HOLD_FIRST<=n<=HOLD_LAST:
                held = image
            publish(image,paths[n],n,version)
            cost = perf_counter()-t1
            new_plate = items.pop(index(n),None)
            charge = overhead+timings.get(index(n),0.) if new_plate else 0.
            done += 1
            elapsed = perf_counter()-start
            log(f'{n:04} {done}/{len(todo)} frame={cost+charge:.3f}s plate={charge:.3f}s '
                f'post={cost:.3f}s total={elapsed:.1f}s ETA={elapsed*(len(todo)-done)/done:.1f}s')
            if production and index(n)!=HOLD_LAST:
                plate(n).unlink(missing_ok=True)
                plate(n).with_suffix('.sha256').unlink(missing_ok=True)
    log(f'Finished {done} new frames in {perf_counter()-start:.2f}s')
    return folder


def main(args=None):
    build.environment()
    for d in (FILM,WORK,FILM/'frames'):
        d.mkdir(exist_ok=True,parents=True)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['film','animatic','preview','keys','tests','study'])
    parser.add_argument('--pick')
    parser.add_argument('-w','--width',type=int)
    parser.add_argument('-s','--samples',type=int)
    parser.add_argument('--tag')
    parser.add_argument('--chunk',type=int,default=16)
    parser.add_argument('--original-city',action='store_true')
    parser.add_argument('--plates-only',action='store_true')
    parser.add_argument('--keep-plates',action='store_true',
                        help='retain EXR caches for look development on preview/tests')
    parser.add_argument('--step',type=int,default=1)
    a = parser.parse_args(args)
    mode = a.mode
    full = mode in ('film','keys','tests')
    width = a.width or (1920 if full else 1280 if mode=='preview' else 480)
    samples = a.samples or (42 if full else 32 if mode=='preview' else 6)
    tag = a.tag or ('master' if full else mode)
    if not re.fullmatch('[a-zA-Z0-9_-]+',tag):
        parser.error('Use only letters, numbers, underscores and hyphens in --tag')
    folder = FILM/'frames' if mode=='film' else WORK/tag
    if mode=='film' and (a.width or a.samples or a.original_city or a.tag):
        parser.error('Use study for custom output settings.')
    if width%32 or width<128 or samples<1 or a.chunk<1:
        parser.error('Check width (multiple of 32), samples and batch size.')
    ids = list(range(COUNT))
    if mode=='animatic':
        if COUNT%a.step or FPS%a.step:
            parser.error(f'step must divide {FPS} and {COUNT}')
        ids = ids[::a.step]
    if mode=='keys':
        ids = list(KEYS.values())
    if mode=='tests':
        ids = [n for first,last in TESTS.values() for n in range(first,last)]
    if a.pick:
        ids = numbers(a.pick)
    discard = mode=='film' or (mode in ('preview','tests') and not a.keep_plates)
    render(ids,folder,width,samples,tag,production=discard,chunk=a.chunk,
           plates_only=a.plates_only,district=not a.original_city,
           logfile=FILM/'film.log' if mode=='film' else None)
    if a.plates_only or a.pick:
        return
    if mode=='keys':
        (FILM/'keys').mkdir(exist_ok=True)
        for name,n in KEYS.items():
            shutil.copyfile(folder/f'{n:04}.png',FILM/'keys'/f'{n:04}_{name}.png')
    if mode=='tests':
        for name,(start,end) in TESTS.items():
            encode(folder,FILM/'tests'/f'{name}.mp4',start,end)
    if mode=='animatic':
        temp = WORK/'animatic_seq'
        temp.mkdir(exist_ok=True)
        for j,n in enumerate(ids):
            shutil.copyfile(folder/f'{n:04}.png',temp/f'{j:04}.png')
        # Preserve the historical first pass when re-running an animatic.
        movie = FILM/'animatic_v1.mp4'
        encode(temp,FILM/'animatic.mp4' if movie.exists() else movie,step=a.step)
    if mode in ('film','preview'):
        movie = FILM/('taipei101_film.mp4' if mode=='film' else 'preview.mp4')
        if mode=='film':
            version = recipe()+f'-{width}-{samples}-1'
            for n in ids:
                if not valid(folder/f'{n:04}.png',width,n,version):
                    raise RuntimeError(f'Invalid or out-of-date frame {n}. Run the command again.')
        start = perf_counter()
        encode(folder,movie)
        line = f'{datetime.now():%Y-%m-%d %H:%M:%S}  {movie.name} encoded in {perf_counter()-start:.1f}s'
        print(line,flush=True)
        if mode=='film':
            with (FILM/'film.log').open('a',encoding='utf8') as stream:
                print(line,file=stream)


if __name__ == '__main__':
    main()
