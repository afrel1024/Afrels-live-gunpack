import io,sys,base64,json,math
import numpy as np
from PIL import Image
from pathlib import Path
from scipy.spatial.transform import Rotation
from numba import njit
d=Path(sys.argv[1])
m=json.loads((d/'klukai-hk416-v3.bbmodel').read_bytes())
work=Path(__file__).parent
@njit
def paint(dst,depth,tri,uv,img,luminous):
 h,w=depth.shape
 for i in range(tri.shape[0]):
  a,b,c=tri[i,0],tri[i,1],tri[i,2]
  x0=max(0,int(np.ceil(min(a[0],b[0],c[0]))))
  x1=min(w-1,int(max(a[0],b[0],c[0])))
  y0=max(0,int(np.ceil(min(a[1],b[1],c[1]))))
  y1=min(h-1,int(max(a[1],b[1],c[1])))
  if x1<x0 or y1<y0:continue
  e=b-a
  f=c-a
  nx=e[1]*f[2]-f[1]*e[2]
  ny=e[2]*f[0]-e[0]*f[2]
  area=e[0]*f[1]-e[1]*f[0]
  if abs(area)<1e-7:continue
  light=(-.32*nx-.72*ny+.61*area)*np.sign(area)/np.sqrt(nx*nx+ny*ny+area*area)
  gain=1. if luminous else .60+.65*max(light,0)
  for y in range(y0,y1+1):
   for x in range(x0,x1+1):
    u=((x-a[0])*f[1]-(y-a[1])*f[0])/area
    v=((y-a[1])*e[0]-(x-a[0])*e[1])/area
    if u< -1e-7 or v< -1e-7 or u+v>1.0000001:continue
    z=a[2]+u*e[2]+v*f[2]
    if z<depth[y,x]:continue
    tx=(1-u-v)*uv[i,0,0]+u*uv[i,1,0]+v*uv[i,2,0]
    ty=(1-u-v)*uv[i,0,1]+u*uv[i,1,1]+v*uv[i,2,1]
    ix=min(img.shape[1]-1,max(0,int(tx*img.shape[1]/16)))
    iy=min(img.shape[0]-1,max(0,int(ty*img.shape[0]/16)))
    if img[iy,ix,3]<55:continue
    for k in range(3):
     dst[y,x,k]=min(255,int(img[iy,ix,k]*gain))
    depth[y,x]=z
meshes={}
textures={}
def texture(t):
 if t not in textures:
  im=Image.open(io.BytesIO(base64.b64decode(m['textures'][t]['source'].split(',',1)[1])))
  textures[t]=np.asarray(im.convert('RGBA'))
 return textures[t]
def data(name):
 if name not in meshes:
  g=next(g for g in m['groups'] if g['name']==name)
  e=next(e for e in m['elements'] if e['uuid']==g['children'][0])
  v=e['vertices']
  chunks={}
  for f in e['faces'].values():
   ks=f['vertices']
   for j in range(1,len(ks)-1):
    chunks.setdefault(f['texture'],[]).append([v[k]+f['uv'][k] for k in [ks[0],ks[j],ks[j+1]]])
  meshes[name]=[(t,np.array(a,dtype=float)) for t,a in chunks.items()]
 return meshes[name]
def camera(w,h,center,span,look,parts,anim=None,t=0):
 w,h=2*w,2*h
 z=np.array(look,dtype=float)
 z/=np.linalg.norm(z)
 x=np.cross([0,1.,0],z)
 x/=np.linalg.norm(x)
 y=np.cross(x,z)
 view=np.array([x,y,z]).T*w/span
 dst=np.empty((h,w,3),dtype=np.uint8)
 dst[:]=np.linspace([41,46,58],[17,19,25],h).astype('uint8')[:,None,:]
 depth=np.full((h,w),-1e6)
 for part in parts:
  g=next(g for g in m['groups'] if g['name']==part)
  elem=next(e for e in m['elements'] if e['uuid']==g['children'][0])
  origin=np.array(g['origin'])
  pos=np.zeros(3)
  rot=Rotation.identity()
  if anim:
   seq=next(a for a in m['animations'] if a['name']==anim)['animators'].get(g['uuid'],{}).get('keyframes',[])
   def sample(ch):
    a=[k for k in seq if k['channel']==ch]
    return np.array([np.interp(t,[k['time'] for k in a],[float(k['data_points'][0][i]) for k in a]) for i in 'xyz']) if a else np.zeros(3)
   pos=sample('position')
   rot=Rotation.from_euler('xyz',sample('rotation'),degrees=True)
  for tex,a in data(part):
   xyz=(a[:,:,:3]+elem['origin']-origin)@rot.as_matrix().T+origin+pos
   tri=(xyz-center)@view+[w/2,h/2,0]
   if np.min(tri[:,:,0])>w or np.max(tri[:,:,0])<0 or np.min(tri[:,:,1])>h or np.max(tri[:,:,1])<0:continue
   paint(dst,depth,tri,a[:,:,3:],texture(tex),tex in (2,23,24,25))
 return Image.fromarray(dst).resize((w//2,h//2),Image.Resampling.LANCZOS)

gun=['body_hd','magazine','bolt']
hands=['lefthand_pos','righthand_pos']
p1=camera(900,460,[.25,1.83,.78],3.55,[1,.31,-.08],gun)
p2=camera(680,460,[0,.2,-.3],5.02,[0,0,1],['tablet'])
panels=Image.new('RGB',(1590,460),(12,14,18))
panels.paste(p1,(0,0))
panels.paste(p2,(910,0))
panels.save(work/'screens.png')
play=Image.new('RGB',(1590,490),(12,14,18))
for i,(nm,tm,parts,center,span) in enumerate([
 ('inspect_empty',1.1,gun+hands,[0,-.65,2],10.7),
 ('reload',.7,gun+hands,[0,-2.,1.1],12.5),
 ('inspect_special',7.,gun+hands+['tablet'],[1,-1.7,.9],11.2)]):
 view=camera(524,490,center,span,[1,.15,-.53],parts,nm,tm)
 play.paste(view,(533*i,0))
play.save(work/'arms.png')
print('Rendered mesh views')
