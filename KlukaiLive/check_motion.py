"""Check the serialized tracks, rendered reticle, and original default pack references."""
import json
import base64
import hashlib
from zipfile import ZipFile
from pathlib import Path
import numpy as np
from build import PARTS, OUT, DESKTOP, TARGET, make_curve
from movies import DIST, load_model
from render import Preview, rotation
from io import BytesIO
from PIL import Image
import motion
import rig
import prune


def check_x300(model):
    # The optic cut splits the lamp across two batches. Check their assembled
    # rest pose against the rail in the actual packed geometry, including LOD.
    def vertices(texture):
        return np.vstack([p[:,:3]+model.pivot[part] for part,tex,_,p in model.mesh if tex==texture])
    lamp,guard=vertices(7),vertices(10)
    rail=guard[(guard[:,2]>5.5)&(guard[:,2]<7.06)&(guard[:,0]>.38)]
    seat=rail[:,0].max()
    def contact(points):
        y=points[np.isclose(points[:,0],seat,rtol=0,atol=1.e-5),1]
        assert y.size, 'Missing X300 contact with the side rail'
        return y.min(),y.max()
    np.testing.assert_allclose(contact(lamp),contact(rail),rtol=0,atol=.001)
    np.testing.assert_allclose([lamp[:,2].min(),lamp[:,2].max()],[5.4833,7.06747],rtol=0,atol=.001)
    assert lamp[:,0].max()>seat+.61, 'X300 must face outward from the rail'


def check():
    import os
    game=Path(os.environ.get('TACZ_INSTANCE', DESKTOP/'我的世界'/'.minecraft'/'versions'/'鱼潮暗涌-new'))
    with ZipFile(DIST/OUT) as jar, ZipFile(game/'mods'/TARGET) as stock:
        assert not jar.testzip()
        labels=[json.loads(jar.read('assets/klukailive/lang/'+lang+'.json')) for lang in ('en_us','zh_cn')]
        assert labels[0].keys()==labels[1].keys()
        assert 'key.klukailive.textures' in labels[1]
        assert b'dynamicTextures' in jar.read('live/klukai/TextureOptions.class')
        assert 'live/klukai/TextureOptions$Settings.class' in jar.namelist()
        frames={i:jar.read(f'assets/klukailive/textures/still_{i}.png') for i in range(1,5)}
        shader_root='assets/klukailive/shaders/core/'
        program=json.loads(jar.read(shader_root+'live.json'))
        assert program['vertex']=='klukailive:live'
        assert program['attributes']==['Position','Color','UV0','UV1','UV2','Normal']
        uniforms={u['name']:u['count'] for u in program['uniforms']}
        vertex=jar.read(shader_root+'live.vsh').decode()
        gpu=jar.read('live/klukai/GpuMesh.class')
        for key,count in [('PartPose',16),('PartNormal',9),('FrameUV',2),('PartColor',4),('LightOverlay',4)]:
            assert uniforms[key]==count and key in vertex and key.encode() in gpu, key
        assert 'UV0 + FrameUV' in vertex
        # The Oculus path is optional. Keep all third-party AR types in its
        # bridge so that clients without the mod can load the base renderer.
        ar=b'com/github/argon4w/acceleratedrendering/'
        assert ar in jar.read('live/klukai/ShaderMeshes.class')
        for name in jar.namelist():
            if name.endswith('.class') and name!='live/klukai/ShaderMeshes.class':
                assert ar not in jar.read(name),name
        assert not any(n.startswith(ar.decode()) for n in jar.namelist())
        assert jar.getinfo(rig.GUNPACK).is_dir()
        assert ('/'+rig.GUNPACK.rstrip('/')).encode() in jar.read('live/klukai/KlukaiLive.class')
        assert not any(n.removeprefix(rig.GUNPACK).startswith(('assets/tacz/','data/tacz/')) for n in jar.namelist())
        def read_pack(path):
            return json.loads(jar.read(rig.GUNPACK+path))
        assert read_pack('gunpack.meta.json')['namespace']=='klukailive'
        assert read_pack('assets/klukailive/gunpack_info.json')['version']==rig.VERSION
        assert read_pack('data/klukailive/recipes/gun/h416_steel.json')['result']['id']=='klukailive:h416_steel'
        clips=read_pack('assets/klukailive/animations/h416_steel.animation.json')['animations']
        stats=read_pack('data/klukailive/data/guns/h416_steel_data.json')
        assert stats==json.loads((Path(__file__).resolve().parent/'config/h416_steel_data.json').read_text('utf-8-sig'))
        assert set(clips['shoot']['bones'])=={'416d_bolt'}
        assert clips['inspect']['animation_length']==motion.INSPECT_SEC
        sounds=read_pack('assets/klukailive/display/guns/h416_steel_display.json')['sounds']
        sound_dir='assets/klukailive/tacz_sounds/h416_steel/'
        for cue in ('shoot','aim_in','aim_out','mag_out','mag_lower','mag_raise','mag_in'):
            data=jar.read(rig.GUNPACK+sound_dir+cue+'.ogg')
            assert data.startswith(b'OggS') and b'vorbis' in data[:80]
        assert sounds['shoot']==sounds['silence']=='klukailive:h416_steel/shoot'
        assert all(sounds[k].startswith('tacz:') for k in ('shoot_3p','silence_3p'))
        assert b'AimSound' in jar.read('live/klukai/KlukaiLive$Client.class')
        for name,clip in clips.items():
            if name.startswith('inspect_empty'):
                assert clip['animation_length']==motion.EMPTY_SEC
            if name.startswith('reload'):
                assert clip['animation_length']==motion.RELOAD_SEC
                for sec,sound in clip['sound_effects'].items():
                    assert float(sec)<motion.RELOAD_SEC
                    namespace,path=sound['effect'].split(':')
                    if namespace=='klukailive':
                        assert rig.GUNPACK+'assets/klukailive/tacz_sounds/'+path+'.ogg' in jar.namelist()
                    else:
                        assert namespace=='tacz' and 'empty' in name and float(sec)==1.82
                        assert 'assets/tacz/custom/tacz_default_gun/assets/tacz/tacz_sounds/'+path+'.ogg' in stock.namelist(),path
                assert len(clip['sound_effects'])==(5 if 'empty' in name else 4)
        assert b"Afrel's-live-gunpack perf" in jar.read('live/klukai/FrameStats$Window.class')
        light=Preview(jar.read('assets/klukailive/v7_shader.bin'),{'textures':[]})
        for tex,height in [('part_2',768),('tablet',4352)]:
            with Image.open(BytesIO(jar.read('assets/klukailive/textures/'+tex+'.png'))) as page:
                assert page.size==(8192,height)
    p=load_model()
    for model in (p,light):
        check_x300(model)
    print('X300 rail fit OK on both meshes',flush=True)
    assert np.array_equal(p.pivot,light.pivot)
    assert all(np.array_equal(a,b) for a,b in zip(p.clips,light.clips,strict=True))
    for (part,tex,role,full),(p2,t2,r2,small) in zip(p.mesh,light.mesh,strict=True):
        assert (part,tex,role)==(p2,t2,r2)
        assert 0<len(small)<=len(full) and np.isfinite(small).all()
        if role or tex in (1,3,16) or part in (5,6,8):
            assert np.array_equal(full,small)
        if role in (1,4):
            v=full[:,4]*32-(0 if role==1 else 4)
            assert v.min()>=0 and v.max()<1
            for frame in (range(36) if role==1 else [*range(88,329),336]):
                first,rows=(0,3) if role==1 else (5,17)
                page_y=(v+frame//16-first)/rows
                assert page_y.min()>=0 and page_y.max()<1
                assert np.allclose((first+page_y*rows)*256,(frame//16+v)*256)
    full_count,light_count=[sum(len(m[-1])//3 for m in model.mesh) for model in (p,light)]
    assert 0<light_count<full_count*.4
    print('Shader LOD, screen pages and preserved batches OK',full_count,light_count,flush=True)
    for i in [0,1,2]:
        t,tracks=motion.empty_motion() if i==1 else motion.motion(i==2)
        actual=p.clips[i]
        for name,(pos,turn) in tracks.items():
            data=actual[:,PARTS.index(name)]
            if pos is not None:
                assert np.max(np.abs(pos-data[:,:3]))<.0001,(i,name,'position')
            if turn is None:
                continue
            assert np.max(np.abs((turn-np.rad2deg(data[:,3:6])+180)%360-180))<.002,(i,name,'angle')
        assert np.max(np.abs(actual[0,:3,:6]-actual[-1,:3,:6]))<.001
        assert np.isfinite(actual).all()
    empty=p.clips[1]
    handle=PARTS.index('charging_handle')
    mask=json.loads(prune.MASK.read_bytes())
    for name,total,n in [('v7',168727,full_count),('v7_shader',55405,light_count)]:
        assert n+sum(map(len,mask[name]['drops'].values()))==total
    assert sum(len(v)//3 for part,tex,role,v in p.mesh if part==handle)==4336
    assert all((part==handle)==(tex==6) for part,tex,role,v in p.mesh)
    assert np.allclose(empty[:,2,:6],0) and empty[:,4,6].max()<.001
    assert np.allclose(empty[[0,-1],3,2],-1.43)
    assert np.allclose(empty[[0,-1],handle,2],0)
    assert np.isclose(empty[235,handle,2],-1.55)
    assert np.isclose(empty[235,3,2],-1.55)
    assert not p.clips[0][:,handle,:6].any() and not p.clips[2][:,handle,:6].any()
    assert min(p.clips[0][240:925,4,6])==1
    assert p.clips[2][:,2,1].min()<-8
    assert p.clips[0][500,4,6]==1 and p.clips[0][980,4,6]<.001
    assert motion.tablet_frame(4.05)==motion.tablet_frame(14.3)==336
    print('Pack and 60 Hz pose comparison OK',flush=True)

    model=json.loads((DIST/prune.MODEL).read_bytes())
    for channel,tex,box in [(1,2,(0,0,512,256)),(4,2,(0,1024,512,1280)),
                            (2,25,(0,0,342,86)),(3,24,(0,0,344,344))]:
        raw=base64.b64decode(model['textures'][tex]['source'].split(',',1)[1])
        with Image.open(BytesIO(raw)) as page,Image.open(BytesIO(frames[channel])) as still:
            orig=page.crop(box)
            assert orig.size==still.size and orig.convert('RGBA').tobytes()==still.convert('RGBA').tobytes()
    print('Four static images and toggle resources OK',flush=True)
    for mesh in model['elements']:
        if mesh['type']!='mesh':
            continue
        assert mesh['vertices'].keys()=={k for f in mesh['faces'].values() for k in f['vertices']}
        assert all(set(f['vertices'])==set(f['uv']) for f in mesh['faces'].values())
    ids={g['uuid']:g['name'] for g in model['groups']+model['elements']}
    animations={a['name']:a for a in model['animations']}
    for a in model['animations']:
        for key,track in a['animators'].items():
            assert ids[key]==track['name']
            assert all(0<=k['time']<=a['length']+.000001 for k in track['keyframes'])
    assert {'aim','aim_out','aim_hold','reload','reload_empty','inspect_special','inspect_empty','shoot','shoot_ads'}<=set(animations)
    print('BB tracks OK',len(animations))
    frames=next(a['keyframes'] for a in animations['shoot_ads']['animators'].values() if a['name']=='root')
    pos=make_curve(frames,'position')
    turn=make_curve(frames,'rotation')
    # Numerically test interpolation between authored keys, including full-auto resets.
    cross_height=2*rig.CROSS_HALF*rig.SLOPE*(motion.CROSS[2]-rig.EYE[2])/rig.SIGHT_RADIUS
    drift=[]
    for s in np.linspace(0,1,4001):
        t=s%(60/943) if s<.8 else s-.8
        delta=rotation(turn(t))@motion.CROSS+pos(t)-motion.CROSS
        drift.append(np.linalg.norm(delta[:2])/cross_height)
    assert max(drift)<1/3
    print('BB ratio of cross displacement to cross height',max(drift))
    # Check the actual projected colours, including at the default client size.
    for w,h in [(854,480),(1280,720),(1920,1080),(2560,1440)]:
        positions=[]
        radius=rig.SLOPE*h*.5/np.tan(np.deg2rad(rig.ZOOM_FOV/2))
        scale=radius/rig.SIGHT_RADIUS
        for sec in np.linspace(0,.16,25 if h==1080 else 5):
            f=p.frame(ads=1,shot=sec,dimensions=(w,h))[:,:,:3]
            cx,cy=w//2,h//2
            center=f[cy-30:cy+30,cx-30:cx+30]
            y,x=np.where(np.all(center==rig.SIGHT_COLORS[1],axis=2))
            assert len(x)>0 and np.ptp(x)==np.ptp(y)
            assert abs(np.ptp(y)+1-22*scale)<1.1
            assert np.all(center[29:31,29:31]==rig.SIGHT_COLORS[1])
            positions.append([x.mean()-29.5,y.mean()-29.5,np.ptp(y)+1])
            if sec==0:
                line=np.all(f[cy,cx:cx+int(radius)]==rig.SIGHT_COLORS[0],axis=1)
                assert line[round(12*scale):round(204*scale)].all()
                assert abs((np.where(line)[0][-1]+1)/radius-205/290)<.01
                assert np.all(f[cy-round(.85*radius):cy-round(.1*radius),cx]==rig.SIGHT_COLORS[0])
                assert np.all(f[cy+round(.1*radius):cy+round(.85*radius),cx]==rig.SIGHT_COLORS[0])
                if h>=1080:
                    for yref in [22.5,50]:
                        digits=f[cy+round((yref-4)*scale):cy+round((yref+4)*scale),
                                 cx+round(7*scale):cx+round(14*scale)]
                        assert np.all(digits==rig.SIGHT_COLORS[0],axis=2).sum()>10
        px=np.array(positions)
        jump=np.ptp(px[:,:2],axis=0)
        print(w,h,'cross height',px[0,2],'px, peak-to-peak center drift',jump,'px')
        assert np.abs(px[:,:2]).max()<=.5
        assert np.linalg.norm(jump)<=px[:,2].min()/3
    for f in [DIST/OUT,DIST/prune.MODEL]:
        with f.open('rb') as src:
            print(f.name,hashlib.file_digest(src,'sha256').hexdigest())


if __name__=='__main__':
    check()
