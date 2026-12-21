"""Rebuild a generic Blockbench project directly from the v2 asset."""
import sys, pathlib, json, math, copy, uuid
import numpy as np
from scipy.spatial.transform import Rotation
from pathlib import Path
from build_hk416_final import load_animation,relative_hand_pose,keyframe

D=Path(sys.argv[1]) if len(sys.argv)>1 else Path.home()/'Desktop'
src=D/'weapon_rif_m4a1_silencer'
project='klukai-hk416-v3'
inp=D/'klukai-hk416-organized-animated-parts-v2.bbmodel'
out=D/(project+'.bbmodel')
model=json.loads(inp.read_bytes())
model['name']=project
groups={g['name']:g for g in model['groups']}
elements={e['name']:e for e in model['elements']}
anims={a['name']:a for a in model['animations']}
root=groups['root']
tx=model['textures']
idx={t['name']:i for i,t in enumerate(tx)}
tablet,big,small,action=[idx['abi_r10_'+k+'.png'] for k in ['tablet','body_big','body_small','action']]
for t in tx:
 if t.get('source','').startswith('data:image/'):
  t.pop('path',None)
  t.pop('relative_path',None)
  t['internal']=True
# Use the complete original UV island. The source has 16 columns of 512 by 256
# cells. Use a centred 3:2 window of the fifth cell down for the physical tablet.
def map_screens(e):
 faces=e['faces'].values()
 screen=[f for f in faces if f['texture']==tablet]
 if screen:
  uv=np.array([p for f in screen for p in f['uv'].values()])
  low=uv.min(0)
  scale=uv.max(0)-low
  # Separate the display slightly from the backing that sits just behind it.
  keys={k for f in screen for k in f['vertices']}
  for key in keys:e['vertices'][key][2]+=0.004
 for f in faces:
  tid=f['texture']
  if tid not in (tablet,big,small,action):continue
  for key,(u,v) in f['uv'].items():
   if tid==tablet:
    x,y=(np.array([u,v])-low)/scale
    # Keep a one-pixel guard against sampling adjacent rows.
    a,b=(65+382*x)/512, (1025+254*y)/512
   elif tid==big:
    a,b=u/16,v/32
    f['texture']=tablet
   elif tid==small:
    a,b=u/6,(64+v)/6
   else:
    a,b=u/16,v/8
   f['uv'][key]=[round(float(a),9),round(float(b),9)]
for k in ['tablet_mesh','body_legacy_mesh','body_hd_mesh']:map_screens(elements[k])
for o in [groups['body_legacy'],elements['body_legacy_mesh']]:
 o.update(visibility=False,export=False)
print('Static screens and alternate body ready',flush=True)

def uid():return str(uuid.uuid4())
def unit(v):
 return v/max(1e-9,np.linalg.norm(v))
def frame(aim,across):
 y=-unit(aim)
 z=unit(np.cross(across,y))
 x=unit(np.cross(y,z))
 return Rotation.from_matrix(np.array([x,y,z]).T)
def smooth(x):
 x=np.clip(x,0.,1.)
 return x*x*(3.-2*x)
def sample(anim,bone,ch,t):
 keys=[k for k in anims[anim]['animators'][groups[bone]['uuid']]['keyframes'] if k['channel']==ch]
 return np.array([np.interp(t,[k['time'] for k in keys],[float(k['data_points'][0][a]) for k in keys]) for a in 'xyz'])
def bone_transform(anim,bone,t):
 return np.array(groups[bone]['origin'])+sample(anim,bone,'position',t),Rotation.from_euler('xyz',sample(anim,bone,'rotation',t),degrees=True)
def new_arm(side,base):
 name=side+'hand_pos'
 bone=copy.deepcopy(groups['bolt'])
 bone.update(name=name,uuid=uid(),origin=base.tolist(),children=[],rotation=[0,0,0],color=5 if side=='left' else 6,isOpen=False)
 groups[name]=bone
 model['groups'].append(bone)
 root['children'].append(bone['uuid'])
 # A single squared arm, made of rings so a cuff and glove can be read in the viewport.
 e=copy.deepcopy({k:v for k,v in elements['bolt_mesh'].items() if k not in ('vertices','faces')})
 e.update(name=side+'_arm_preview',uuid=uid(),origin=base.tolist(),vertices={},faces={},export=False,visibility=True,shading='flat')
 e['shading']=elements['bolt_mesh']['shading']
 vs=e['vertices']
 colors=[(14.16796875,.09765625),(.23828125,10.61328125),(2.06640625,14.83203125),(2.91796875,5.05859375),(3.19140625,5.04296875)]
 def quad(indices,c):
  u,v=colors[c]
  verts=['v%03d'%i for i in indices]
  uv={k:[u+dx*.0008,v+dy*.0008] for k,(dx,dy) in zip(verts,[(0,0),(0,1),(1,1),(1,0)])}
  e['faces']['f%07d'%len(e['faces'])]={'texture':22,'uv':uv,'vertices':verts}
 rings=[(.48,.60),(.38,.70),(-.84,.70),(-.91,.74),(-1.12,.74),(-1.17,.73),(-1.30,.73),(-1.33,.71),(-4.84,.71),(-4.94,.65)]
 for i,(y,r) in enumerate(rings):
  for j,(x,z) in enumerate([(-1,-1),(-1,1),(1,1),(1,-1)]):
   vs['v%03d'%(4*i+j)]=[x*r,y,z*r]
  if i:
   for j in range(4):
    a=(i-1)*4+j
    b=(i-1)*4+(j+1)%4
    quad([a,a+4,b+4,b],[4,0,4,2,3,4,1,1,0][i-1])
 quad([0,1,2,3],0)
 quad([len(vs)-1,len(vs)-2,len(vs)-3,len(vs)-4],4)
 model['elements'].append(e)
 bone['children'].append(e['uuid'])
 model['outliner'][0]['children'].append(dict(uuid=bone['uuid'],isOpen=False,children=[e['uuid']]))
 return bone
def samples(length):
 n=round(length*30)
 return np.linspace(0,length,n+1)
def store_motion(anim,bone,rows):
 keys=[]
 prev=np.zeros(3)
 for t,pos,r in rows:
  e=r.as_euler('xyz',degrees=True)
  other=np.array([e[0]+180,180-e[1],e[2]+180])
  opts=[a+360*np.round((prev-a)/360) for a in (e,other)]
  e=min(opts,key=lambda a:np.linalg.norm(a-prev))
  prev=e
  keys.extend([keyframe('position',t,pos-bone['origin']),keyframe('rotation',t,e)])
 anims[anim]['animators'][bone['uuid']]=dict(name=bone['name'],type='bone',quaternion_interpolation=True,keyframes=keys)

# GLB hand nodes share root_motion with wpn. Include the bind translation from
# the model's weapon node after cancelling the moving viewmodel transform.
gun,_=load_animation(src/'weapon_rif_m4a1_silencer.glb','reload')
offset=16*np.array(next(n['translation'] for n in gun['nodes'] if n['name']=='weapon'))
anchors={}
rest={}
for anim in ['inspect_special','inspect_empty']:
 doc,tracks=load_animation(src/(anim+'.glb'))
 names={n['name']:i for i,n in enumerate(doc['nodes'])}
 for side in ['left','right']:
  tag='L' if side=='left' else 'R'
  chain=[names[x+'_'+tag] for x in ('armUpperShoulder','arm_lower','hand')]
  rows=[]
  for t in samples(anims[anim]['length']):
   def pos(c):
    return np.array(relative_hand_pose(doc,tracks,t,c)[0])+offset
   wrist=pos(chain)
   elbow=pos(chain[:-1])
   knuckles=[pos(chain+[names['finger_'+f+'_meta_'+tag],names['finger_'+f+'_0_'+tag]]) for f in ('index','middle','ring','pinky')]
   palm=.16*wrist+.84*np.mean(knuckles,axis=0)
   if anim=='inspect_special' and side=='left' and 3.35<t<16.05:
    space,rot=bone_transform(anim,'tablet',t)
    weight=smooth((t-3.35)/.18)*smooth((16.05-t)/.18)
    contact=space+rot.apply([-2.52,.02,-.49])
    palm+=weight*(contact-palm)
   r=frame(elbow-palm,knuckles[0]-knuckles[-1])
   if side not in anchors:
    anchors[side]=new_arm(side,palm)
    rest[side]=(palm.copy(),r)
   rows.append((t,palm,r))
  store_motion(anim,anchors[side],rows)
 print('Retargeted',anim,flush=True)
# Only the drum was animated in the source reload. Animate the support arm
# relative to that moving bone and keep the firing hand seated on the grip.
length=anims['reload']['length']
for side in ['left','right']:
 palm0,r0=rest[side]
 rows=[]
 if side=='right':
  rows=[(0,palm0,r0),(length,palm0,r0)]
 else:
  for t in samples(length):
   mag,r=bone_transform('reload','magazine',t)
   weight=smooth((t-.025)/.305)*smooth((1.91-t)/.49)
   contact=mag+r.apply([1.07,-1.18,-.06])
   palm=palm0+weight*(contact-palm0)+4*weight*(1-weight)*np.array([.66,-.32,.05])
   grip=frame(np.array([3.55,-2.5,-3.7])-.24*(palm-palm0),r.apply([0.,1.,.05]))
   relative=(r0.inv()*grip).as_rotvec()
   rows.append((t,palm,r0*Rotation.from_rotvec(weight*relative)))
 store_motion('reload',anchors[side],rows)
# The prop is stowed while reloading. Keep the tablet track from v2 on both inspects.
tb=groups['tablet']
anims['reload']['animators'][tb['uuid']]=dict(name='tablet',type='bone',keyframes=[keyframe('scale',0,[0,0,0])])
tmp=out.with_suffix('.bbmodel.partial')
tmp.write_bytes(json.dumps(model,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode())
tmp.replace(out)
print(out,out.stat().st_size,flush=True)
