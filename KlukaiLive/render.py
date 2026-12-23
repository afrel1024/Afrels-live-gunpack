"""CPU rasterization of the actual model buffers for the slot, HUD and alignment sheets."""
from io import BytesIO
from base64 import b64decode, b64encode
from pathlib import Path
import json
import math
import struct
import numpy as np
from numba import njit
from PIL import Image
import rig
from camera_rig import ads_position, ads_fov
from motion import tablet_frame, fire


def clip_near(pt, near=.595):
    # Clip camera-crossing triangles (particularly long sleeves) before
    # perspective division. Interpolate UVs in 3D and preserve winding.
    triangles=pt.reshape(-1,3,5)
    visible=triangles[:,:,2]>near
    inside=visible.all(axis=1)
    mixed=visible.any(axis=1)&~inside
    if not mixed.any():
        return triangles[inside].reshape(-1,5)
    extra=[]
    for tri in triangles[mixed]:
        last=tri[-1]
        poly=[]
        for point in tri:
            if (point[2]>near)!=(last[2]>near):
                poly.append(last+(point-last)*((near-last[2])/(point[2]-last[2])))
            if point[2]>near:
                poly.append(point)
            last=point
        for j in range(1,len(poly)-1):
            extra.extend((poly[0],poly[j],poly[j+1]))
    return np.concatenate((triangles[inside].reshape(-1,5),np.array(extra)),axis=0)


@njit
def raster(out,zbuf,pts,pix,lit):
    h,w=out.shape[:2]
    th,tw=pix.shape[:2]
    for tri in pts:
        a,b,c=tri
        if a[2]<=0 or b[2]<=0 or c[2]<=0:
            continue
        x0,y0=a[0],a[1]
        dx,dy=b[0]-x0,b[1]-y0
        ex,ey=c[0]-x0,c[1]-y0
        det=dx*ey-ex*dy
        if abs(det)<1e-8:
            continue
        for y in range(max(0,int(min(y0,b[1],c[1]))),min(h,1+int(max(y0,b[1],c[1])))):
            for x in range(max(0,int(min(x0,b[0],c[0]))),min(w,1+int(max(x0,b[0],c[0])))):
                u=((x+.5-x0)*ey-(y+.5-y0)*ex)/det
                v=(dx*(y+.5-y0)-dy*(x+.5-x0))/det
                r=1-u-v
                if min(u,v,r)<-1.e-6:
                    continue
                z=a[2]*r+b[2]*u+c[2]*v
                if z<=zbuf[y,x]:
                    continue
                tx=int((a[3]*r+b[3]*u+c[3]*v)/z*tw)%tw
                ty=int((a[4]*r+b[4]*u+c[4]*v)/z*th)%th
                if pix[ty,tx,3]<96:
                    continue
                light=1.0 if lit else (.86 if det<0 else 1.04)
                for j in range(3):
                    out[y,x,j]=min(255,int(pix[ty,tx,j]*light))
                out[y,x,3]=255
                zbuf[y,x]=z


def rotation(r):
    x,y,z=r
    cx,cy,cz=map(math.cos,r)
    sx,sy,sz=map(math.sin,r)
    return np.array([[cz*cy,cz*sy*sx-sz*cx,cz*sy*cx+sz*sx],
                     [sz*cy,sz*sy*sx+cz*cx,sz*sy*cx-cz*sx],[-sy,cy*sx,cy*cx]])


def encode(rgba):
    f=BytesIO()
    Image.fromarray(rgba).save(f,format="PNG")
    return f.getvalue()


class Preview:
    def __init__(self,data,v):
        f=BytesIO(data)
        def take(n):
            return np.frombuffer(f.read(4*n),dtype='>f4').astype(np.float64)
        _,n,self.fps=struct.unpack('>3i',f.read(12))
        self.pivot=take(n*3).reshape(n,3)
        self.clips=[]
        for _ in range(3):
            length,m=struct.unpack('>fi',f.read(8))
            self.clips.append(take(m*n*9).reshape(m,n,9))
        self.mesh=[]
        self.textures={}
        for _ in range(struct.unpack('>i',f.read(4))[0]):
            part,tex,role,count=struct.unpack('>4i',f.read(16))
            p=take(count*18).reshape(count,18)[:,3:].reshape(-1,5)
            self.mesh.append((part,tex,role,p))
        if f.read(1):
            raise ValueError("Trailing geometry bytes")
        self.source=v['textures']

    def texture(self,i):
        if i not in self.textures:
            png=b64decode(self.source[i]['source'].split(',')[1])
            self.textures[i]=np.asarray(Image.open(BytesIO(png)).convert("RGBA"))
        return self.textures[i]

    def frame(self,kind='idle',t=0,ads=0,dimensions=(864,486),transparent=False, shot=None,
              face_ids=False):
        h,w=dimensions[1],dimensions[0]
        out=np.zeros((h,w,4),np.uint8)
        depth=np.zeros((h,w))
        icon=kind in ('slot','hud')
        if not icon and not transparent:
            bg=(np.arange(h)[:,None] < .46*h).astype(np.uint8)
            out[:,:,:3]=np.array([58,72,84],np.uint8)+bg[:,:,None]*np.array([53,59,64],np.uint8)
            out[:,:,3]=255
        pose=self.clips[{'empty':1,'reload':2}.get(kind,0)][round(self.fps*t)].copy()
        if shot is not None:
            pos,turn=fire(np.array([shot]),ads>=rig.ADS_OPEN)
            pose[0,:3]=pos[0]
            pose[0,3:6]=np.radians(turn[0])
            if 0<shot<.095:
                pose[3,2]=-1.43*math.sin(math.pi*shot/.095)
        eye=rig.IDLE+pose[9,:3]+ads_position(ads)
        cam=rotation(pose[9,3:6]+[0,0,math.radians(1.6)*math.sin(math.pi*ads)**2])
        focal=h*.5/math.tan(math.radians(ads_fov(ads)/2))
        opened=ads>=rig.ADS_OPEN
        offset=1
        for part,tex,role,vertices in self.mesh:
            base=offset
            offset+=len(vertices)//3
            if (part==7 and opened) or (part==8 and not opened) or (part in (5,6) and icon):
                continue
            if face_ids and tex in (1,3):
                continue
            if part==4 and pose[4,6]<.01:
                continue
            pt=vertices.copy()
            if face_ids:
                # Each triangle samples one unique flat colour. Setting the
                # ID before clipping keeps both halves of split faces linked.
                pt[:,3]=np.repeat((np.arange(base,offset)+.5)/self.ids.shape[1],3)
                pt[:,4]=0
            xyz=pt[:,:3]
            xyz[:]=xyz @ rotation(pose[part,3:6]).T + self.pivot[part]+pose[part,:3]
            xyz[:]=xyz @ rotation(pose[0,3:6]).T + pose[0,:3]
            if icon:
                angle=.53 if kind=='slot' else 0
                side=5.4-xyz[:,2]
                up=xyz[:,1]-.86
                factor=w/(19.6 if kind=='slot' else 21.8)
                z=100-xyz[:,0]
                px=w*.5+(side*math.cos(angle)+up*math.sin(angle))*factor
                py=h*.5+(side*math.sin(angle)-up*math.cos(angle))*factor
            else:
                xyz[:]=(xyz-eye) @ cam
                if xyz[:,2].min()<=.595:
                    pt=clip_near(pt)
                    if not len(pt):
                        continue
                    xyz=pt[:,:3]
                z=xyz[:,2].copy()
                px=w*.5-xyz[:,0]*focal/z
                py=h*.5-xyz[:,1]*focal/z
            if not face_ids and role in (1,2,3):
                f=int(t*24)%36
                if role==3:
                    f+=72 if shot is not None else 36 if kind=='reload' else 0
                nx,ny,row={1:(16,32,0),2:(6,6,4),3:(16,8,0)}[role]
                pt[:,3:5]+=(f%nx/nx,(f//nx-row)/ny)
            if not face_ids and role==4:
                f=tablet_frame(t)
                pt[:,3:5]+=(f%16/16,(f//16-4)/32)
            pt[:,0],pt[:,1],pt[:,2]=px,py,1/z
            pt[:,3:5]/=z[:,None]
            raster(out,depth,pt.reshape(-1,3,5),self.ids if face_ids else self.texture(tex),
                   face_ids or role!=0 or part==8)
        return out

    def icons(self):
        icons={}
        for kind,width,height in [('slot',64,64),('hud',384,128)]:
            pixels=self.frame(kind,dimensions=(width*4,height*4))
            samples=pixels.reshape(height,4,width,4,4).astype(np.float32)
            coverage=samples[:,:,:,:,3].mean((1,3))
            color=samples.mean((1,3))
            color[:,:,:3]*=255/np.maximum(1,coverage[:,:,None])
            icons[kind]=encode(np.clip(color,0,255).astype('uint8'))
        return icons

    def sheets(self,folder):
        for name,opts in [('idle',{}),('aim',{'ads':1}),('tablet',{'kind':'special','t':8.3}),
                          ('empty',{'kind':'empty','t':2.47}),('bolt',{'kind':'empty','t':3.91}),
                          ('aim_mid',{'ads':.55}),('reload',{'kind':'reload','t':1.65})]:
            if name=='aim':
                opts['dimensions']=(1920,1080)
            (folder/(name+'.png')).write_bytes(encode(self.frame(**opts)))

    def player(self,folder):
        frames=[]
        for i in range(31):
            p=i/30
            frame=self.frame(ads=p,transparent=True,dimensions=(960,540))
            frames.append([round(ads_fov(p),3),round(1+(rig.ZOOM-1)*rig.curve('ads_fov','world',p),4),
                           b64encode(encode(frame)).decode('ascii')])
        html=Path(__file__).with_name("ads_template.html").read_text(encoding="utf8")
        (folder/'H416-ADS.html').write_text(html.replace("/*FRAMES*/[]",json.dumps(frames))
            .replace("/*TIME*/240",str(round(rig.ADS_TIME*1000))),encoding="utf8")
