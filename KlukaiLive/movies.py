"""Render motion previews from the installed-format buffers, without Minecraft."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import sys
import shutil
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
import subprocess
import numpy as np
from PIL import Image
from render import Preview
from build import OUT, HERE
from motion import INSPECT_SEC, RELOAD_SEC, EMPTY_SEC

DIST=HERE/'dist'


def load_model(variant='v7'):
    with ZipFile(DIST/OUT) as jar:
        data=jar.read(f'assets/klukailive/{variant}.bin')
        p=Preview(data,{'textures':[]})
        for tex in {x[1] for x in p.mesh}:
            png=jar.read(f'assets/klukailive/textures/part_{tex}.png')
            p.textures[tex]=np.asarray(Image.open(BytesIO(png)).convert('RGBA'))
        # The authoring UVs use the original 32-row layout.
        if p.textures[2].shape[0]==768:
            screen=np.zeros((8192,8192,4),dtype=np.uint8)
            screen[:768]=p.textures[2]
            tablet=jar.read('assets/klukailive/textures/tablet.png')
            screen[5*256:22*256]=np.asarray(Image.open(BytesIO(tablet)).convert('RGBA'))
            p.textures[2]=screen
    return p


def movie(p, name, fps, seconds, dims, frames):
    ff=shutil.which('ffmpeg')
    if not ff:
        sys.path.insert(0,str(DIST/'media_tools'))
        from imageio_ffmpeg import get_ffmpeg_exe
        ff=get_ffmpeg_exe()
    target=DIST/('H416-'+name+'.mp4')
    w,h=dims
    # A central target and grid make drift and scale visible at full ADS.
    y,x=np.ogrid[-h/2:h/2,-w/2:w/2]
    r=np.hypot(x,y)
    bg=np.empty((h,w,3),np.uint8)
    bg[:]=np.clip(1.0+y[:,:,None]*.00035-r[:,:,None]*.0004,0,1)*[114,133,149]
    bg[(x%60==0)|(y%60==0)]+=6
    for a in (.042,.116,.192):
        bg[np.abs(r-h*a)<1.05]+=15
    with subprocess.Popen([ff,'-y','-hide_banner','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24',
            '-s',f'{w}x{h}','-r',str(fps),'-i','-','-an','-vcodec','libx264','-threads','3',
            '-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(target)],
            stdin=subprocess.PIPE) as enc:
        for i in range(round(seconds*fps)):
            kw=frames(i/fps)
            rgba=p.frame(dimensions=dims,transparent=True,**kw)
            canvas=np.where(rgba[:,:,3:4]>0,rgba[:,:,:3],bg)
            enc.stdin.write(canvas.tobytes())
        enc.stdin.close()
        if enc.wait()!=0:
            raise RuntimeError(name)
    print(name, target.stat().st_size,flush=True)


def shoot(t):
    # A hip-fire shot, then a single aimed shot and a 943 RPM burst.
    aimed=t>=1
    age=(t-2.25)%(60/943) if 2.25<=t<3.02 else t-2.25-12*60/943 if t>=3.02 else t-1.47 if aimed else t-.34
    return dict(ads=int(aimed),shot=age if 0<=age<=.16 else None)


if __name__=='__main__':
    p=load_model()
    for name in sys.argv[1:] or ['reload','fire','inspect','empty']:
        if name=='fire':
            movie(p,name,60,3.6,(1920,1080),shoot)
        elif name=='reload':
            movie(p,name,60,3.20,(1024,640),lambda t:dict(kind='reload',t=max(0,min(RELOAD_SEC,t-.40))))
        elif name=='empty':
            movie(p,name,60,6.0,(1024,576),lambda t:dict(kind='empty',t=max(0,min(EMPTY_SEC,t-.40))))
        elif name=='inspect':
            movie(p,name,30,17.5,(1024,576),lambda t:dict(kind='special',t=max(0,min(INSPECT_SEC,t-.40))))
