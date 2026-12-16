"""Interruption and pause recovery in a NEW, isolated miniature render directory.

This never invokes the unbounded film command and never touches out/film. The
first process is our own Python worker. It has already waited for Blender to
finish before it announces the first atomic frame rename.
"""
from pathlib import Path
import shutil
import subprocess
import sys
from uuid import uuid4

from PIL import Image
import build
from film_flight import HOLD_FIRST as H0, HOLD_LAST as H1


def verify_auto_encode():
    """In the disposable copy only, run the no-gaps and publish steps.

    The copied source stays byte-identical. Limit the count before importing
    the driver so its default end frame matches this three-frame fixture.
    Refuse any new Blender work, even if a frame should fail validation.
    """
    if not (build.ROOT.name.startswith('recovery_') and build.ROOT.parent.name=='.work'):
        raise RuntimeError('This check requires a disposable recovery directory')
    import film_flight
    film_flight.COUNT = 3
    import film
    if film.COUNT != 3 or film.FILM.parent != build.ROOT/'out':
        raise RuntimeError('Unexpected test configuration')

    def no_render(*args,**kwargs):
        raise RuntimeError('A valid frame was scheduled for rendering')

    film.batch = no_render
    sys.argv = ['src/build.py','film']
    build.main()
    output = film.FILM/'taipei101_film.mp4'
    if not output.is_file() or output.with_suffix('.part.mp4').exists():
        raise RuntimeError('Movie was not published')
    output.replace(build.ROOT/'probe.mp4')


def exercise():
    build.environment()
    # mkdir with inherited permissions also works in a restricted Windows
    # workspace, where a private mode-0700 ACL can exclude the worker.
    root = build.WORK/('recovery_'+uuid4().hex[:12])
    root.mkdir()
    shutil.copytree(build.ROOT/'src',root/'src',ignore=shutil.ignore_patterns('__pycache__'))
    folder = root/'out/film/frames'
    cmd = [sys.executable,'-B','src/build.py','film','--pick','0-2']
    first = folder/'0000.png'
    second = folder/'0001.png'
    print('Probe folder',root,flush=True)
    with subprocess.Popen(cmd,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                          text=True,errors='replace',bufsize=1) as worker:
        for line in worker.stdout:
            print(line,flush=True,end='')
            if '0000 1/3 frame=' in line:
                worker.terminate()
                break
        code = worker.wait(timeout=30)
    if not code or not first.exists() or second.exists():
        raise RuntimeError('Worker was not interrupted at the expected boundary')
    before = first.stat().st_mtime_ns
    with Image.open(first) as image:
        assert image.size==(1920,1080)
        image.verify()
    # Neither a partial file nor a damaged file with a .png suffix should pass.
    second.write_bytes(first.read_bytes()[:218])
    (folder/'0002.part.png').write_bytes(b'incomplete')
    # An interrupted render might also leave one bad cached EXR. A check
    # based on length alone would trust a changed byte inside the frame.
    exr = next((root/'.work/film/plates').glob('*/0001.exr'))
    with exr.open('r+b') as stream:
        stream.seek(-100,2)
        value = stream.read(1)
        stream.seek(-1,1)
        stream.write(bytes([value[0]^1]))
    report = subprocess.check_output(cmd,cwd=root,timeout=600,text=True,errors='replace')
    print(report,flush=True)
    assert '0000 skip valid' in report and first.stat().st_mtime_ns==before
    assert 'Blender [1]' in report
    assert '0001 1/2 frame=' in report and '0002 2/2 frame=' in report
    for n in range(3):
        with Image.open(folder/f'{n:04}.png') as image:
            assert image.size==(1920,1080) and image.info['Frame']==str(n)
            image.verify()
    assert not list(folder.glob('*.part.png'))
    # Exercise automatic validation, skip, encode, duration check and rename.
    result = subprocess.check_output([sys.executable,'-B','src/film_recovery.py','--verify-three'],
                                     cwd=root,timeout=90,text=True,errors='replace')
    print(result,flush=True)
    assert result.count('skip valid')==3 and 'Finished 0 new frames' in result
    assert (root/'probe.mp4').stat().st_size>0 and first.stat().st_mtime_ns==before
    # Restart part-way through the hold with no matching plate available.
    # Even a restart that only asks for a subset must reuse the locked image.
    pause = cmd[:-1]+[str(H0)]
    subprocess.run(pause,cwd=root,timeout=300,check=True)
    plate = next((root/'.work/film/plates').glob(f'*/{H1:04}.exr'))
    plate.replace(plate.with_suffix('.saved'))
    result = subprocess.check_output(cmd[:-1]+[f'{H0+1},{H1}'],cwd=root,timeout=300,text=True)
    print(result,flush=True)
    assert f'Reusing pause RGB from {H0:04}' in result and 'Blender [' not in result
    pixels = []
    for n in (H0,H0+1,H1):
        with Image.open(folder/f'{n:04}.png') as im:
            assert im.info['Frame']==str(n)
            pixels.append(im.tobytes())
    assert pixels[0]==pixels[1]==pixels[2]
    print('PASS - interruption, original file preserved, corrupt file replaced, '
          'bad EXR rebuilt, good EXR reused, part file replaced, three-frame encode OK, '
          'pause identical after cache loss',flush=True)


if __name__=='__main__':
    if sys.argv[1:]==['--verify-three']:
        verify_auto_encode()
    else:
        exercise()
