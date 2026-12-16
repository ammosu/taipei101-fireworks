"""Render and assemble the breakdown video.

Run:  python -B breakdown/make_video.py [WIDTH] [SAMPLES]   -> out/breakdown_WIDTH.mp4
The opening reuses out/film/frames, so run "python -B src/build.py film" first.
Every variation is the same scene rendered again with other parameters.
"""
import json,os,subprocess,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'src'));sys.dont_write_bytecode=True
import breakdown as B
W=int(sys.argv[1]) if len(sys.argv)>1 else 1920
S=int(sys.argv[2]) if len(sys.argv)>2 else 42
H=W*9//16
FILM=R/'out/film/frames'
if not (FILM/'0168.png').is_file():
    sys.exit('Run python -B src/build.py film first: the opening reuses its frames.')
NEAR=dict(camera='breakdown')
JOBS={'violet':(dict(tint=(.42,.10,1.)),[204]),'sphere':(dict(kind='sphere'),[204]),'dense':(dict(dense=3),[204])}
LOOKS=dict(full={},trails=dict(trails=False),smoke=dict(fireworks=False,smoke=False),
           clay=dict(fireworks=False,smoke=False,look='clay'),wire=dict(fireworks=False,smoke=False,look='wire'))
for k,steps in B.needed().items():
    JOBS[k]=(NEAR|LOOKS[k],[B.BASE+m for m in steps])
tag=lambda k:f'bd{W}_{k}'
for k,(v,ids) in JOBS.items():
    env=dict(os.environ,TAIPEI101_VARIANT=json.dumps(v))
    subprocess.run([sys.executable,'-B',str(R/'src/film.py'),'study','--tag',tag(k),'-w',str(W),'-s',str(S),
                    '--pick',','.join(map(str,ids))],env=env,check=True,stdout=subprocess.DEVNULL)
    print(k,len(ids),'done',flush=True)
cache={}
def load(k,n):
    if (k,n) not in cache:
        if len(cache)>12:cache.pop(next(iter(cache)))
        p=FILM/f'{n:04}.png' if k=='film' else R/f'.work/film/{tag(k)}/{n:04}.png'
        im=Image.open(p).convert('RGB')
        cache[k,n]=np.asarray(im if im.size==(W,H) else im.resize((W,H),Image.LANCZOS))
    return cache[k,n]
def wipe(a,b,u,up):
    """A moving edge, so both renders are visible in register."""
    u=u*u*(3-2*u);n=H if up else W;e=int(round(u*n));out=a.copy();t=max(2,W//640)
    if up:
        out[H-e:]=b[H-e:];out[max(0,H-e-t):max(0,H-e)]=255
    else:
        out[:,:e]=b[:,:e];out[:,e:min(W,e+t)]=255
    return out
F=W/1920
zh=ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc',round(46*F));code=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',round(40*F))
def caption(x,t1,t2,light,alpha):
    if not t1 or alpha<=0:return x
    im=Image.fromarray(x).convert('RGBA');o=Image.new('RGBA',im.size);d=ImageDraw.Draw(o)
    c,s,k=((25,32,40),(235,238,240),(15,80,130)) if light else ((245,245,245),(0,0,0),(125,218,255))
    al=round(255*alpha);w=max(1,round(3*F))
    wide=max(d.textlength(t1,font=zh),d.textlength(t2,font=code) if t2 else 0)
    d.rounded_rectangle((52*F,880*F,108*F+wide,(1024 if t2 else 966)*F),14*F,fill=((235,238,240) if light else (6,9,14))+(round(150*alpha),))
    d.text((80*F,895*F),t1,font=zh,fill=c+(al,),stroke_width=w,stroke_fill=s+(al,))
    if t2:d.text((80*F,962*F),t2,font=code,fill=k+(al,),stroke_width=w,stroke_fill=s+(al,))
    return np.asarray(Image.alpha_composite(im,o).convert('RGB'))
# part one: the film, the pause, three edits with a locked camera
from times import LIVE,HOLD,EACH
EDIT=[('violet','換顏色','tint = None → (0.42, 0.10, 1.00)'),('sphere','換形狀',"kind = 'bar' → 'sphere'"),('dense','加密',"dense = 1 → 3")]
TEXT=dict(full=('同一個場景，逐層拆開',''),trails=('關掉煙火，只剩煙','trails = False'),smoke=('再關掉煙','smoke = False'),
          clay=('拿掉材質',"look = 'clay'"),wire=('只剩線框',"look = 'wire'"))
def frames():
    for i in range(LIVE):yield load('film',168-LIVE+i)
    base=load('film',168)
    for i in range(HOLD):yield caption(base,'煙火暫停，只改參數','',False,min(1,(i-3)/6))
    prev=base
    for k,a,b in EDIT:
        new=load(k,204)
        for i in range(EACH):
            x=wipe(prev,new,(i+1)/B.WIPE,True) if i<B.WIPE-1 else new
            yield caption(x,a,b,False,1)
        prev=new
    for i in range(B.WIPE+4):
        yield caption(wipe(prev,base,(i+1)/B.WIPE,True) if i<B.WIPE-1 else base,'改回原本的參數','',False,1)
    for m in range(B.END):
        i=max(j for j,p in enumerate(B.PEEL) if p[1]<=m);k,st,w=B.PEEL[i];x=load(k,B.BASE+m)
        if m-st<w-1:x=wipe(load(B.PEEL[i-1][0],B.BASE+m),x,(m-st+1)/w,False)
        t=TEXT[k] if m<174 else ('全部裝回去','')
        al=1.
        if k=='full' and m<174:al=min(1,(m-26)/8)
        if m>=174:al=min(1,(B.RESUME+14-m)/8)
        x=caption(x,*t,k=='clay',al)
        if m>B.END-14:x=np.uint8(x*((B.END-1-m)/13))
        yield x
TOTAL=LIVE+HOLD+3*EACH+B.WIPE+4+B.END
if __name__=='__main__':
    out=R/f'out/breakdown_{W}.mp4'
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-',
      '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-crf','16','-preset','slow',
      '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
    n=0
    for x in frames():p.stdin.write(np.ascontiguousarray(x).tobytes());n+=1
    p.stdin.close();assert p.wait()==0 and n==TOTAL,(n,TOTAL)
    print(out,n,n/24)
