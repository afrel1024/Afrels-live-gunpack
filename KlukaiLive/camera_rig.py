"""Animated Blockbench camera, hand poses, and the equivalent TaCZ view tracks."""
import copy
import math
from rig import (uid, group, attach, optics, curve, smooth, IDLE, EYE, FOV, ZOOM_FOV,
                 ADS_TIME, ADS_OPEN, LENS, ID)


def track(anim, bone, channel, samples, camera=False, step=False):
    key=uid(bone)
    node=anim['animators'].setdefault(key,dict(name=bone,type='camera' if camera else 'bone',keyframes=[]))
    for time, values in samples:
        label=f"{anim['name']}/{bone}/{channel}/{time:.7f}"
        node['keyframes'].append(dict(uuid=uid(label),channel=channel,time=round(time,7),
            color=-1,interpolation='step' if step else 'linear',
            data_points=[{k:f'{x:.8g}' for k,x in zip('xyz', values)}]))


def clip(v, name, duration, loop='hold'):
    a=dict(v['animations'][0],uuid=uid('anim/'+name),name=name,length=duration,
           animators={},loop=loop,selected=False,snapping=60)
    for ident,src in v['animations'][0]['animators'].items():
        if src['name'] in ('lefthand_pos','righthand_pos'):
            item=copy.deepcopy(src)
            item['keyframes']=[k for k in item['keyframes'] if k['time']==0]
            for k in item['keyframes']:
                k['uuid']=uid(name+k['uuid'])
            a['animators'][ident]=item
    track(a,'tablet','scale',[(0,[.0001]*3)])
    # v3 groups keep their existing UUIDs.
    a['animators'][next(g['uuid'] for g in v['groups'] if g['name']=='tablet')]=a['animators'].pop(uid('tablet'))
    v['animations'].append(a)
    return a


def ads_position(p):
    return [(end-start)*curve('ads_path',axis,p)
            for axis,start,end in zip('xyz',IDLE,EYE)]


def ads_fov(p):
    return FOV+(ZOOM_FOV-FOV)*curve('ads_fov','model',p)


def make_ads(v,name,reverse=False,hold=False):
    length=1 if hold else ADS_TIME
    a=clip(v,name,length,'loop' if hold else 'hold')
    times=[(0,1),(1,1)] if hold else [(length*i/30,(30-i if reverse else i)/30) for i in range(31)]
    track(a,'camera','position',[(t,ads_position(p))for t,p in times])
    track(a,'camera','rotation',[(t,[0,0,1.6*math.sin(math.pi*p)**2]) for t,p in times])
    track(a,'H416_POV','fov',[(t,[ads_fov(p)])for t,p in times],camera=True)
    for bone in ('optic_fill','reticle'):
        def size(opened):
            return [1 if (bone=='reticle')==opened else .0001]*3
        values=[(0,size(hold or reverse))]
        if not hold:
            values.append((length*(1-ADS_OPEN if reverse else ADS_OPEN),size(not reverse)))
        track(a,bone,'scale',values,step=True)


def camera_track(anim,root):
    name=anim['name']
    length=anim['length']
    # Pose displacement is camera-local in the authoring model. The runtime
    # takes its inverse so the environment never teleports with the tablet.
    if name=='inspect_special':
        keys=[(0,0,0,0),(.25,.3,-.12,.22),(.69,1.7,-.48,.92),
              (1.37,2.45,-.65,.72),(2.16,1.25,.37,-.64),(2.84,.36,.48,-.4),
              (3.32,-.9,.28,.25),(3.88,-1.5,-.38,-.48),(4.4,-.3,-.12,-.14),
              (5.3,0,0,0),(8.9,.23,.14,.12),(12.5,-.16,.08,-.16),
              (14.9,.12,-.1,.15),(15.6,-1.2,.38,.57),(16.2,.78,-.4,-.5),(length,0,0,0)]
        def shift(t):
            f=smooth((t-3.02)/1.16)*smooth((16.33-t)/1.13)
            return [0,-7.40*f,1.45*f]
    elif name=='inspect_empty':
        keys=[(0,0,0,0),(.35,.62,-.25,.17),(.84,2.2,-.8,1.16),
              (1.48,1.8,-.5,.6),(2.5,1.16,.4,.48),(3.3,-.75,.48,-.58),
              (3.93,-1.9,.12,-1.24),(4.52,-.67,-.25,-.36),(5.1,.35,0,.15),(length,0,0,0)]
        def shift(t):
            f=smooth((t-.36)/.8)*smooth((3.44-t)/.74)
            g=smooth((t-3.05)/.84)*smooth((5.18-t)/.59)
            return [-5.25*f,-.65*f-7.68*g,.3*f+.4*g]
    else:
        keys=[(0,0,0,0),(.18,.35,.14,.2),(.52,1.16,.42,.68),(.82,1.64,.47,.73),
              (1.08,.98,-.28,-.36),(1.3,-.56,-.18,-.42),(1.62,.59,.23,.19),
              (2.07,-.16,.1,-.15),(length,0,0,0)]
        def shift(t):
            f=smooth(t/.51)*smooth((2.21-t)/.83)
            return [-.45*f,-2.65*f,-.2*f]
        turns=[]
        travel=[]
        for i in range(75):
            t=i*length/74
            f=smooth(t/.51)*smooth((2.21-t)/.83)
            turns.append((t,[-8*f,31*f,-7*f]))
            travel.append((t,[.35*f,.95*f,.15*f]))
        track(anim,'root','rotation',turns)
        track(anim,'root','position',travel)
        anim['animators'][root]=anim['animators'].pop(uid('root'))
    samples=math.ceil(length*30)
    track(anim,'camera','position',[(i*length/samples,shift(i*length/samples)) for i in range(samples+1)])
    track(anim,'camera','rotation',[(t,[x,y,z]) for t,x,y,z in keys])
    track(anim,'H416_POV','fov',[(0,[FOV]),(length,[FOV])],camera=True)
    track(anim,'reticle','scale',[(0,[.0001]*3)])


def make_v4(v):
    if v['name']!='klukai-hk416-v3':
        raise ValueError('Expected the original klukai-hk416-v3 project')
    v.update(name='klukai-hk416-v4',model_identifier=ID)
    optics(v)
    for elem in v['elements']:
        if elem['name'] in ('left_arm_preview','right_arm_preview'):
            for xyz in elem['vertices'].values():
                if xyz[1]<-4:
                    xyz[1]-=6
    rig=group(v,'camera',IDLE)
    attach(v,rig,dict(uuid=uid('H416_POV'),name='H416_POV',type='camera',position=list(IDLE),
          rotation=[0,180,0],visibility=False,fov=FOV,aspect_ratio=[16,9],camera_linked=False,
          linked_preview='',export=False))
    view=group(v,'view',[0,0,0])
    group(v,'idle_view',IDLE,view)
    group(v,'iron_view',EYE,view)
    group(v,'ocular_center',LENS,view)
    for a in v['animations']:
        camera_track(a,v['groups'][0]['uuid'])
    make_ads(v,'aim')
    make_ads(v,'aim_hold',hold=True)
    make_ads(v,'aim_out',reverse=True)
    return v
