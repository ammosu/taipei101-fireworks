"""Rebuild the stills, inspectable Blender project or 2.5-second flight test."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from time import perf_counter

sys.dont_write_bytecode = True
from optics import TIMES, FILES, STUDIES, description

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / '.work'
OUT = ROOT / 'out'
BLENDER = os.environ.get('BLENDER_EXE', r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe')
NIGHT_SAMPLES = dict(hero=112, wide=90, open=76)

# Frame 1 is t=0 in the .blend. The inspection camera uses these same 60 poses.
FIRST = 107
FRAMES = 60
FPS = 24


def environment():
    os.chdir(ROOT)
    for folder in (WORK, WORK/'temp', OUT, OUT/'timeline'):
        folder.mkdir(exist_ok=True)
    for var in ('TEMP', 'TMP', 'TMPDIR'):
        os.environ[var] = str(WORK/'temp')
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    os.environ['OPENBLAS_NUM_THREADS'] = '1'


def blender(settings):
    job = WORK / 'render.json'
    job.write_text(json.dumps(settings,indent=2),encoding='utf8')
    cmd = [BLENDER, '-b', '--factory-startup', '--python-exit-code', '7', '-P',
           str(ROOT/'src/scene.py'), '--', str(job)]
    subprocess.run(cmd, cwd=ROOT, check=True, timeout=240)


def make(shot, args):
    tic = perf_counter()
    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    if shot == 'motion':
        motion_test(args)
        print('Done motion',round(perf_counter()-tic,2),'sec')
        return
    if shot=='scene':
        from smoke import snapshot
        for label, moment in TIMES.items():
            cam = description(label,moment,1920,1080)
            snapshot(cam,moment,WORK/f'{label}_volume.npz',1.125 if label=='hero' else 2.)
        archive = str(Path(args.output or OUT/'taipei101.blend').resolve())
        # Only package images made by this invocation. A stand-alone scene
        # rebuild must never pick up stale, externally supplied or test PNGs.
        blender(dict(archive=archive, samples=args.samples or 24, size=(1920,1080),
                     gallery=args.gallery))
        blender(dict(verify=archive, gallery=args.gallery))
        print('Done scene',round(perf_counter()-tic,2),'sec')
        return
    night = shot in TIMES
    t = args.time if args.time is not None else TIMES.get(shot, 0)
    landscape = night or shot.endswith(('close','balcony'))
    width = args.width or (1920 if landscape else 1440)
    height = round(width*9/16) if landscape else round(width*1.6)
    if shot.endswith('street'):
        height = round(width*864/622)
    samples = args.samples or NIGHT_SAMPLES.get(shot, 56 if 'clay' in shot else 72)
    name = FILES.get(shot, shot)
    plate = WORK/(shot+'.exr' if night else shot+'.png')
    result = Path(args.output or OUT/(name+'.png'))
    settings = dict(shot=shot, time=t, size=(width,height), samples=samples,
                    city=not args.no_city, plate=str(plate))
    # Protect against mixing the Z pass of one camera with the smoke from another.
    signature = json.dumps([shot,t,settings['city'],description(shot,t,width,height)])
    tag = plate.with_suffix('.json')
    if args.reuse:
        cached = json.loads(tag.read_text(encoding='utf8')) if tag.exists() else {}
        if not plate.exists() or not isinstance(cached,dict) or cached.get('params') != signature:
            raise ValueError('No matching plate. Render once without --reuse.')
        samples = cached['samples']
    else:
        tag.unlink(missing_ok=True)
        blender(settings)
        tag.write_text(json.dumps(dict(params=signature,samples=samples)),encoding='utf8')
    if args.plate_only:
        return
    if night:
        from develop import finish
        cam = description(shot,t,width,height)
        finish(cam, shot, t, plate, result, args)
    else:
        shutil.copyfile(plate,result)
    print('Done', shot, width,height,'samples',samples,'time',t, 'total seconds', round(perf_counter()-tic,2),result,flush=True)


def motion_test(args):
    """Render each frame from the same clock, with one Blender process at a time."""
    from PIL import Image
    folder = WORK / 'motion'
    folder.mkdir(exist_ok=True)
    frame = argparse.Namespace(**vars(args))
    width = args.width or 832
    if width % 32:
        raise ValueError('Use a multiple of 32 for 16:9 4:2:0 video.')
    # Oversample thin, fast-moving lines before the 4:2:0 conversion.
    frame.width = 3*width//2
    frame.samples = args.samples or 26
    frame.output = WORK / 'flight_sample.png'
    for i in range(FRAMES):
        frame.time = (FIRST+i-1)/FPS
        print(f'Flight {i+1}/{FRAMES}  Blender frame {FIRST+i}',flush=True)
        make('hero', frame)
        with Image.open(frame.output) as image:
            final = image.resize((width,width*9//16),Image.Resampling.LANCZOS)
            final.save(folder / f'{i:04}.png',compress_level=2)
    clip = WORK/'motion_test.mp4'
    subprocess.run([
        'ffmpeg', '-loglevel', 'warning', '-y', '-framerate', str(FPS),
        '-start_number', '0', '-i', str(folder/'%04d.png'), '-frames:v', str(FRAMES),
        '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
        '-c:v', 'libx264', '-crf', '15', '-preset', 'slow', '-colorspace', 'bt709',
        '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart',
        '-an', str(clip)
    ], check=True, timeout=120)
    shutil.copyfile(clip, args.output or OUT/'motion_test.mp4')


def main():
    environment()
    if len(sys.argv)>1 and sys.argv[1] in ('film','preview','keys','tests','animatic'):
        from film import main as make_film
        make_film(sys.argv[1:])
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('shots', nargs='*', default=['all'],
                        help='all, hero, wide, open, scene, motion or ' + ', '.join(STUDIES))
    parser.add_argument('--time', type=float,help='night still time in seconds')
    parser.add_argument('--width', '-w', type=int,help='image or movie width in pixels')
    parser.add_argument('--samples', '-s', type=int,help='override Cycles samples per pixel')
    parser.add_argument('--output', '-o',help='override output path for a single target')
    parser.add_argument('--reuse', action='store_true', help='reuse the last matching plate after post-only edits')
    parser.add_argument('--no-city', action='store_true',help='omit the district from stills')
    parser.add_argument('--plate-only', action='store_true',help='write the Cycles plate to .work and stop')
    parser.add_argument('--no-smoke', action='store_true',help='omit smoke from the composite')
    parser.add_argument('--no-sparks', action='store_true',help='omit the fine streaks and aerial scatter')
    args = parser.parse_args()
    args.gallery = {}
    if args.shots in (['all'], ['all', 'motion']):
        args.shots = [*NIGHT_SAMPLES,*STUDIES,'scene',*args.shots[1:]]
        if not any((args.plate_only, args.no_sparks, args.no_smoke, args.no_city,
                    args.time is not None, args.width, args.reuse)):
            args.gallery = {name: str(OUT/(FILES.get(name, name)+'.png'))
                            for name in [*TIMES, *STUDIES]}
    for shot in args.shots:
        if shot not in (*TIMES,*STUDIES,'scene','motion'):
            parser.error(f'unknown shot {shot}')
    if args.samples is not None and args.samples < 1:
        parser.error('samples must be positive')
    if args.width is not None and args.width < 64:
        parser.error('width must be at least 64')
    if 'motion' in args.shots and (args.plate_only or args.reuse or args.time is not None):
        parser.error('motion uses fresh plates and a fixed time range')
    if args.output and len(args.shots)>1:
        parser.error('use --output with one shot only')
    for shot in args.shots:
        make(shot, args)


if __name__ == '__main__':
    main()
