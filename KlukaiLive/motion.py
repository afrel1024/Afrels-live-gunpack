"""Camera-relative blocking for the supplied 60 Hz reload and 30 Hz inspection.
Coordinates are Blockbench units, with +Z forward and +X screen left.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation as R
from rig import IDLE, EYE, LENS, FOV, ZOOM_FOV, uid
from camera_rig import make_v4, track, ads_position

FPS = 60
INSPECT_SEC = 16.70
RELOAD_SEC = 2.40
START = [-x for x in IDLE]+[0.,0.,0.]
ORIGIN = np.zeros(3)
LEFT = np.array([.29308445,.60249209,4.28331835])
RIGHT = np.array([-.63329304,-.02364214,-.72708892])
MAG = np.array([.01014704,.45310961,2.23960758])
TAB = np.array([-.00002477,.00027009,-.00007670])
ARROW = np.array([LENS[0],LENS[1],-.1186])
HOLD = [59.03,-37.98,20.71]
TRIGGER = [123.,12.,108.]
# In-camera landmark fits, with timing measured from first movement.
# Video 2.90s -> 0, old drum off 3.25s, new drum approach 4.25s, seat ~4.72s.
LIFT = [
 (0,*START),(.04,*START),
 (.14,-2.32,-3.49,4.42,-5.5,7.5,14),
 (.25,-2.35,-3.60,4.48,-3.0,9,15.5),
 (.34,-2.15,-3.58,4.50,-2.3,8.5,13.0),
 (.41,-2.38,-3.39,4.65,-5,9,15),
 (.53,-3.08,-2.82,5.25,-24,14,22),
 (.67,-3.31,-2.91,5.65,-29.5,13.5,22.8),
 (.83,-3.40,-2.89,5.71,-30.8,13.1,22.8),
 (.94,-3.37,-2.80,5.71,-30.5,13.3,22.4),
 (1.11,-3.15,-2.93,5.36,-20,10.3,23.3),
 (1.30,-2.82,-2.83,5.15,-9.4,7,31),
 (1.48,-2.43,-2.76,4.97,-7.9,7,37.7),
 (1.62,-2.18,-2.69,4.88,-8.6,7.5,40.4),
 (1.75,-2.12,-2.68,4.82,-10,7.9,40.0),
 (1.82,-2.17,-2.62,4.69,-11,8,39),
 (1.88,-2.2,-2.77,4.81,-10.4,9,36),
 (1.96,-2.40,-2.96,4.73,-11.5,10,21),
 (2.13,-1.67,-3.63,4.98,-1.5,2.1,-3.5),
 (2.23,-1.88,-3.7,4.53,.55,1,-1.2),
 (2.36,*START),(RELOAD_SEC,*START)]
# The old and fresh drum share one mesh. Its reset happens below the viewport.
DRUM = [
 (0,0,0,0,0,0,0),(.195,0,0,0,0,0,0),
 (.26,.02,-.48,.11,-1,0,0),(.34,.09,-1.71,.27,-4,1,-4),
 (.44,.48,-3.1,.24,-10,10,-10),(.59,1.25,-5.85,.07,-17,16,-16),
 (.85,1.04,-8.7,-1.7,-15,20,-15),
 (1.09,1.21,-8.8,-1.6,-17,19,-17),
 (1.29,1.18,-6.78,-.86,-13,13,-16),
 (1.45,.67,-4.04,.02,-8,11,-10),(1.57,.35,-2.67,.30,-6,6,-6),
 (1.66,.14,-1.73,.30,-5,3,-4),(1.74,.03,-.96,.17,-2.5,1,-1.2),
 (1.82,0,0,0,0,0,0),(RELOAD_SEC,0,0,0,0,0,0)]
# Video 0.45s -> 0. Roll to show the receiver, trace the strip, then carry
# the gun right to leave the left half of the screen open for the tablet.
INSPECT = [
 (0,*START),(.035,*START),
 (.14,-1.96,-3.23,4.64,-10,11,11),
 (.30,-.80,-2.51,5.64,-33,33,37.8),
 (.43,-.63,-2.59,5.90,-35.3,33.5,36.7),
 (.71,-.92,-3.12,5.87,-32.8,32.4,33.5),
 (1.06,-.85,-3.03,5.88,-33.3,31.9,33.8),
 (1.46,-.88,-2.90,5.83,-33.4,31.8,34.1),
 (1.89,-.98,-2.39,5.80,-32.7,31.8,34.8),
 (2.24,-1.05,-2.27,5.67,-32.5,32.1,36.5),
 (2.68,-1.22,-2.37,5.60,-33,32,36.8),
 (2.93,-1.38,-2.46,5.77,-34,31.3,36),
 (3.19,-2.33,-1.89,5.48,-42.8,28,33.5),
 (3.49,-3.38,-1.69,5.33,-53.4,18.4,28.2),
 (3.85,-3.45,-1.76,5.34,-53.1,18.3,28.6),
 (4.30,-3.20,-1.94,5.57,-52.9,18.9,29.6),
 (5.35,-3.17,-1.96,5.62,-53.1,18.7,29.1),
 (8.25,-3.19,-1.95,5.61,-53.4,18.4,29.2),
 (11.6,-3.14,-1.98,5.64,-53,18.8,29.3),
 (14.8,-3.2,-1.95,5.61,-53.2,18.7,29.5),
 (15.37,-3.24,-1.93,5.56,-53.1,18.8,29.1),
 (15.65,-3.45,-1.88,5.39,-53.5,18.4,28.8),
 (15.79,-3.48,-1.88,5.16,-52.5,17,27),
 (15.94,-2.49,-2.21,4.34,-28,9,15.5),
 (16.12,-1.38,-3.12,4.40,-11,5.9,4.4),
 (16.26,-1.17,-3.92,4.91,-5.5,4,-7.5),
 (16.40,-1.53,-3.78,4.75,.6,3.4,-3.2),
 (16.57,*START),(INSPECT_SEC,*START)]
# Palm target in weapon space. Pause on the drum, withdraw, make a second
# pass from the front of the receiver towards its rear display.
TOUCH = [
 (0,*LEFT),(.08,*LEFT),(.23,1.23,.72,3.16),(.37,1.92,-.70,2.06),
 (.51,2.28,-1.38,1.80),(.78,3.84,-4.24,-1.84),
 (1.04,3.66,-4.05,-2.1),(1.30,2.43,-1.8,.31),
 (1.51,1.73,.67,1.69),(1.81,1.46,1.12,1.92),
 (2.06,1.33,1.49,1.56),(2.36,1.31,1.66,.82),
 (2.64,1.35,1.42,.10),(2.85,1.74,.79,-.52),
 (3.11,3.26,-1.34,-1.69),(3.40,4.02,-3.80,-3.14)]
# Tablet centre in camera space, then pitch, yaw, roll. The display faces +Z
# locally. The two half turns face it towards the viewer without mirroring text.
TABLET = [
 (3.40,3.65,-7.50,5.05,173,-8,198),
 (3.83,3.00,-5.51,5.09,173,-10,199),
 (3.98,2.49,-4.14,5.29,174,-8,196),
 (4.09,1.93,-2.48,5.47,178,-9,187),
 (4.26,1.13,-.89,5.90,179,-10,172),
 (4.44,1.04,-.85,5.98,179,-9,174.2),
 (4.88,1.30,-.92,5.95,179.2,-8,174.6),
 (5.72,1.48,-.97,5.94,179.4,-8.5,174.2),
 (7.24,1.54,-.92,5.96,179.7,-8.2,174.1),
 (9.9,1.47,-.98,5.97,179.6,-8.6,174.7),
 (12.9,1.55,-.95,5.96,179.4,-8.3,174.1),
 (14.8,1.48,-.90,5.97,179.4,-8.4,174.4),
 (15.25,1.39,-.89,5.91,179.7,-8.4,174.7),
 (15.36,1.37,-.92,5.84,179,-8.6,174),
 (15.49,1.88,-2.03,5.46,176,-7.3,175),
 (15.60,2.76,-4.23,5.19,171,-6,182),
 (15.76,3.39,-6.63,4.95,166,-3,188)]

def interpolate(rows, t):
    a=np.asarray(rows)
    return PchipInterpolator(a[:,0],a[:,1:])(t.clip(a[0,0],a[-1,0]))


def ease(t, start, end):
    q=np.clip((t-start)/(end-start),0,1)
    return q*q*(3-2*q)


def rot(x):
    return R.from_euler('xyz',x,degrees=True)


def angles(r):
    # Pick a continuous equivalent Euler triplet through each near-gimbal pose.
    a=r.as_euler('xyz',degrees=True)
    for i in range(1,len(a)):
        x,y,z=a[i]
        choices=np.array([[x,y,z],[x+180,180-y,z+180]])
        delta=(choices-a[i-1]+180)%360-180
        a[i]=a[i-1]+delta[np.argmin(np.sum(delta*delta,axis=1))]
    return a


def mix(a,b,f):
    return a+(b-a)*f[:,None]


def forearm(r,palm,elbow,neutral,alpha):
    # Parallel transport the cuff to the new elbow direction, with no wrist flip.
    bind=rot(neutral)
    old=bind.apply([0,1,0])
    vec=r.inv().apply(palm-elbow)
    vec/=np.linalg.norm(vec,axis=1)[:,None]
    q=np.column_stack((np.cross(old,vec),1+vec@old))
    return angles(R.from_rotvec(R.from_quat(q).as_rotvec()*alpha[:,None])*bind)


def motion(reload):
    length=RELOAD_SEC if reload else INSPECT_SEC
    t=np.linspace(0,length,round(length*FPS)+1)
    gun=interpolate(LIFT if reload else INSPECT,t)
    hold=ease(t,.04,.31)*ease(t,length-.05,length-.48)
    if not reload:
        f=ease(t,4.32,5.3)*ease(t,15.45,14.63)
        gun[:,1]+=.022*f*np.sin(t*2.38)
        gun[:,3]+=.13*f*np.sin(t*2.38+.6)
    root=gun[:,:3]
    r=rot(gun[:,3:])
    # Subtle authored head tilt. Eliminate the translation of the original
    # v4 inspection camera because these poses are already view-relative.
    if reload:
        cam=interpolate([(0,0,0,0),(.19,.18,.12,.23),(.35,-.15,.08,-.15),
            (.62,.53,-.25,.42),(1.1,.13,-.1,.16),(1.59,-.18,-.19,.32),
            (1.82,.19,.07,-.23),(2.16,-.21,.08,.13),(length,0,0,0)],t)
    else:
        cam=interpolate([(0,0,0,0),(.34,.45,-.32,.40),(.94,.10,-.22,.20),
            (1.9,.32,.17,-.2),(2.85,.15,.1,-.05),(3.6,-.36,-.22,.28),
            (4.38,-.26,.06,-.11),(5.4,0,0,0),(10.7,-.07,.06,.08),(14.8,0,0,0),
            (15.71,-.34,.1,.27),(16.22,.37,-.14,-.24),(length,0,0,0)],t)
    rows={'root':(root+IDLE,gun[:,3:]),'camera':(None,cam)}
    if reload:
        drum=interpolate(DRUM,t)
        rows['magazine']=(drum[:,:3],drum[:,3:])
        follow=ease(t,.03,.17)*ease(t,2.17,1.865)
        palm=mix(LEFT,MAG+drum[:,:3]+rot(drum[:,3:]).apply([1.06,-1.42,.02]),follow)
        world=root+r.apply(palm)
    else:
        tab=interpolate(TABLET,t)
        tr=rot(tab[:,3:])
        wtab=tab[:,:3]
        rows['tablet']=(r.inv().apply(wtab-root)-TAB,angles(r.inv()*tr))
        world=root+r.apply(interpolate(TOUCH,t))
        world=mix(world,wtab+tr.apply([-2.68,-.14,-.18]),ease(t,3.04,3.57))
        world=mix(world,root+r.apply([1.34,-1.05,3.75]),ease(t,15.77,16.07))
        world=mix(world,root+r.apply(LEFT),ease(t,16.02,16.25))
    rows['lefthand_pos']=(r.inv().apply(world-root)-LEFT,
        forearm(r,world,[4.35,-4.62,1.16],HOLD,hold))
    grip=root+r.apply(RIGHT)
    rows['righthand_pos']=(None,forearm(r,grip,[-4.96,-4.75,1.72],TRIGGER,hold))
    return t,rows


def tablet_frame(sec):
    return 336 if sec<4.16 or sec>=14.16 else min(328,88+int((sec-4.16)*24.1))


def fire(t, aimed):
    kick=ease(t,0,.021)*ease(t,.113,.021)
    origin=ARROW if aimed else np.array([0.,1.52,-1.02])
    xyz=np.zeros((len(t),3))
    xyz[:,0]=kick*(-.068 if aimed else -.48)
    pos=origin-rot(xyz).apply(origin)
    pos[:,2]-=kick*(0 if aimed else .135)
    return pos,xyz


# Empty inspect, source recording 1.20 to 6.40. Align the optic ends, magazine
# and receiver screen in camera space. Keep the magazine fixed in the well.
EMPTY_SEC = 5.20
EMPTY_POSES = [
    (0,*START),(.035,*START),(.11,-2.03,-3.65,4.13,.12,-.25,2.2),
    (.24,-2.08,-3.66,4.09,4.5,1.8,2.5),
    (.33,-2.05,-3.74,4.81,12.4,19.6,6.1),
    (.42,-1.30,-3.52,5.52,16.18,40.4,12.53),
    (.51,-1.19,-3.27,6.57,8.4,63.4,9.3),
    (.60,-1.22,-3.12,7.06,-1.4,72.5,1.7),
    (.74,-1.22,-3.05,7.10,-1.05,72.8,2.25),
    (.95,-1.24,-3.03,7.08,-.6,72.7,2.95),
    (1.09,-1.25,-3.04,7.04,1.1,72.2,5.4),
    (1.26,-1.12,-3.21,7.14,13.1,68.5,26.7),
    (1.46,-1.04,-3.28,7.16,17.55,65.65,34.8),
    (1.76,-1.09,-3.24,7.08,17.25,65.35,35),
    (1.92,-1.08,-3.23,7.10,16.6,65.2,35.1),
    (2.08,-1.01,-2.98,6.32,10.2,68.6,31.8),
    (2.26,-.95,-2.61,5.27,5.4,71.5,28.6),
    (2.40,-.86,-2.53,5.02,5.48,72.7,29.01),
    (2.69,-.83,-2.55,5.04,5.7,72.7,29.36),
    (2.94,-.82,-2.53,5.05,5.9,72.5,29.9),
    (3.00,-.78,-2.82,5.59,-4.3,61.3,16.9),
    (3.07,-.66,-3.20,6.54,-22.77,37.52,-6.04),
    (3.17,-1.475,-2.89,6.40,-28.22,.71,-36.18),
    (3.25,-2.12,-2.41,7.31,-19.8,-23.7,-62.3),
    (3.36,-2.13,-2.39,7.39,-18.95,-24.1,-63.6),
    (3.46,-2.16,-2.41,7.36,-18.6,-24,-63.7),
    (3.57,-2.18,-2.52,7.29,-18.12,-23.88,-63.2),
    (3.74,-2.16,-2.47,7.38,-18.06,-23.9,-63.7),
    (4.04,-2.15,-2.46,7.36,-18.10,-23.97,-63.9),
    (4.30,-2.14,-2.44,7.35,-18.28,-24.0,-63.95),
    (4.41,-2.12,-2.46,7.31,-17.35,-22.4,-62.1),
    (4.53,-2.18,-2.57,7.05,-17.45,-17,-52.9),
    (4.61,-2.16,-2.71,6.64,-19.22,-11.74,-47.6),
    (4.76,-2.04,-3.85,5.93,-12.5,3.16,-20.29),
    (4.90,-1.92,-3.78,4.42,.93,.56,-.3),
    (5.03,-1.95,-3.65,4.46,-.23,.1,-.12),
    (5.16,*START),(EMPTY_SEC,*START)]
# Palm paths are in weapon space. The left hand slides from the foregrip to
# the front of the magwell, then around the stock to the charging handle.
EMPTY_LEFT = [
    (0,*LEFT),(.12,*LEFT),(.26,.69,.65,3.76),(.41,.89,.83,2.92),
    (.58,.96,.88,2.74),(1.08,.98,.90,2.75),(1.48,1.01,.92,2.71),
    (1.95,1.03,.89,2.72),(2.40,1,.97,2.77),(2.97,1.01,.96,2.78),
    (3.07,1.18,.94,2.47),(3.145,1.38,1.46,1.53),
    (3.22,1.23,1.93,.21),(3.31,.95,2.37,-.47),
    (3.39,.78,2.40,-.49),(3.52,.69,2.42,-.43),(4.25,.68,2.42,-.43),
    (4.42,.78,2.38,-.49),(4.53,1.21,2.05,-.55),
    (4.615,1.72,1.51,-.15),(4.71,1.61,.94,2.08),
    (4.82,.56,.64,4.05),(4.93,*LEFT),(EMPTY_SEC,*LEFT)]
EMPTY_RIGHT = [
    (0,*RIGHT),(.29,*RIGHT),(.57,-.58,.05,-.74),(1.17,-.55,.08,-.74),
    (1.46,-.38,.33,-.68),(1.85,-.35,.37,-.67),(2.47,-.35,.36,-.67),
    (2.94,-.36,.36,-.68),(3.07,-.72,.20,.14),(3.24,-.70,.14,.17),
    (3.54,-.72,.05,.33),(4.42,-.71,.07,.35),(4.64,-.71,.13,.27),
    (4.76,-.73,.01,-.48),(4.89,*RIGHT),(EMPTY_SEC,*RIGHT)]


def empty_motion():
    t=np.linspace(0,EMPTY_SEC,round(EMPTY_SEC*FPS)+1)
    block=interpolate(EMPTY_POSES,t)
    root=block[:,:3]
    r=rot(block[:,3:])
    cam=interpolate([(0,0,0,0),(.25,.05,-.08,.05),(.49,.32,-.52,.42),
        (.77,.13,-.26,.25),(1.62,.02,.14,-.07),(2.3,-.2,.3,-.39),
        (2.9,-.16,.26,-.24),(3.13,.47,-.3,.74),(3.32,.2,-.24,-.11),
        (3.55,-.09,.14,.17),(3.8,-.04,.1,.08),(4.35,.02,.07,.1),
        (4.47,.21,.05,-.13),(4.7,.17,-.19,-.28),(4.92,-.12,.04,.09),
        (EMPTY_SEC,0,0,0)],t)
    pull=ease(t,3.415,3.595)*ease(t,4.45,4.31)
    handle=np.zeros_like(root)
    handle[:,2]=-1.55*pull
    bolt=np.zeros_like(root)
    bolt[:,2]=-1.43+np.minimum(0,handle[:,2]+1.43)
    left=interpolate(EMPTY_LEFT,t)+handle
    right=interpolate(EMPTY_RIGHT,t)
    weight=ease(t,.06,.41)*ease(t,5.09,4.72)
    la=forearm(r,root+r.apply(left),[4.54,-4.70,1.17],HOLD,weight)
    ra=forearm(r,root+r.apply(right),[-4.90,-4.41,1.38],TRIGGER,weight)
    return t,{'root':(root+IDLE,block[:,3:]),'camera':(None,cam),
              'lefthand_pos':(left-LEFT,la),'righthand_pos':(right-RIGHT,ra),
              'bolt':(bolt,None),'charging_handle':(handle,None)}


def separate_handle(model):
    # Split by the supplied charging handle material, preserving original
    # face ids, UV seams and pivot-relative vertex positions.
    from rig import new_mesh, attach, group
    idx,=[i for i,t in enumerate(model['textures']) if 'wp_charginghandle_' in t['name']]
    body=next(e for e in model['elements'] if e['name']=='body_hd_mesh')
    handle=new_mesh(model,'charging_handle_mesh')
    handle['origin']=list(body['origin'])
    handle['faces']={k:f for k,f in body['faces'].items() if f['texture']==idx}
    if not handle['faces']:
        raise ValueError('Missing charging handle triangles')
    body['faces']={k:f for k,f in body['faces'].items() if f['texture']!=idx}
    for mesh in [handle,body]:
        used={v for face in mesh['faces'].values() for v in face['vertices']}
        mesh['vertices']={k:v for k,v in body['vertices'].items() if k in used}
        assert len(used)==len(mesh['vertices'])
    root=(model['groups'][0],model['outliner'][0])
    attach(model,group(model,'charging_handle',[0,2.155,-.62],root),handle)


def make_v6(source):
    model=make_v4(source)
    model['name']='klukai-hk416-v6'
    separate_handle(model)
    ids={o['name']:o['uuid'] for o in model['groups']+model['elements']}
    bank={a['name']:a for a in model['animations']}

    def new(name,length):
        a=dict(bank['reload'],name=name,length=length,uuid=uid('motion5/'+name),
               snapping=60,loop='once',animators={},selected=False)
        bank[name]=a
        return a

    def keys(a,bone,channel,values,step=False):
        # v3 group UUIDs differ from the stable v5 generator UUID. Keep
        # position, rotation and scale together when appending each channel.
        if ids[bone]!=uid(bone) and ids[bone] in a['animators']:
            a['animators'][uid(bone)]=a['animators'].pop(ids[bone])
        track(a,bone,channel,values,camera=bone=='H416_POV',step=step)
        if ids[bone]!=uid(bone):
            a['animators'][ids[bone]]=a['animators'].pop(uid(bone))

    def add_motion(a,rows,t):
        for name,(pos,orient) in rows.items():
            for channel,values in [('position',pos),('rotation',orient)]:
                if values is not None:
                    # 60 Hz motion data. Drop only the interior of flat holds.
                    keep=np.r_[True,np.any(np.abs(np.diff(values,axis=0))>1e-8,axis=1)]
                    keep[:-1]|=keep[1:].copy()
                    keep[-1]=True
                    keys(a,name,channel,zip(t[keep],values[keep]))

    def defaults(a,aimed=False,screen=False):
        fov=ZOOM_FOV if aimed else FOV
        keys(a,'H416_POV','fov',[(0,[fov]),(a['length'],[fov])])
        for group,show in [('reticle',aimed),('optic_fill',not aimed)]:
            keys(a,group,'scale',[(0,[1 if show else .0001]*3)])
        hiding=[.0001]*3
        steps=[(0,hiding)]
        if screen:
            steps.extend([(3.66,[1]*3),(15.81,hiding)])
        keys(a,'tablet','scale',steps,True)

    t,rows=empty_motion()
    empty=new('inspect_empty',EMPTY_SEC)
    add_motion(empty,rows,t)
    defaults(empty)

    for reload,names in [(False,['inspect_special']),(True,['reload','reload_empty'])]:
        t,rows=motion(reload)
        for name in names:
            a=new(name,float(t[-1]))
            add_motion(a,rows,t)
            defaults(a,screen=not reload)
            if name=='reload_empty':
                bolt=np.zeros((len(t),3))
                bolt[:,2]=-1.43*(1-ease(t,1.88,2.01))
                keys(a,'bolt','position',zip(t,bolt))
    for aimed in [False,True]:
        a=new('shoot_ads' if aimed else 'shoot',.16)
        t=np.linspace(0,.16,41)
        add_motion(a,{'root':fire(t,aimed)},t)
        keys(a,'camera','position',[(0,ads_position(1 if aimed else 0))])
        keys(a,'bolt','position',[(s,[0,0,-1.43*np.sin(np.pi*s/.095) if s<.095 else 0]) for s in t])
        for name,orient in [('lefthand_pos',HOLD),('righthand_pos',TRIGGER)]:
            keys(a,name,'rotation',[(0,orient)])
        defaults(a,aimed=aimed)
    model['animations']=list(bank.values())
    return model
