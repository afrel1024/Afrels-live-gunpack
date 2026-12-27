"""Generate a self-contained TaCZ gun definition with vanilla dependency references."""
import json
import re
from pathlib import Path
from rig import (VERSION, NS, ID, GUN_DEFAULTS, ADS, IDLE, EYE, LENS, ZOOM, FOV, ZOOM_FOV, to_geo)

BASE="assets/tacz/custom/tacz_default_gun/"


def build_pack(src, v, icons):
    def read(path):
        text=src.read(BASE+path).decode("utf8").replace("\r","")
        return json.loads(re.sub(r'//[^\n]*','',text))
    def asset(path):
        return read("assets/tacz/"+path)
    def data(path):
        return read("data/tacz/"+path)
    display=asset("display/guns/hk416d_display.json")
    if display["model"]!="tacz:gun/hk416a5_geo" or display["animation"]!="tacz:hk416a5":
        raise ValueError("Unsupported reference gun")
    display.update(model_type="klukai_live",model=NS+":gun/h416_steel_geo",animation=ID,
                   ads_preset=NS+":h416_steel",model_fov=FOV,zoom_model_fov=ZOOM_FOV,iron_zoom=ZOOM,
                   slot=NS+":gun/slot/h416_steel",hud=NS+":gun/hud/h416_steel")
    display.pop("lod",None)
    # The recordings are close player sounds. Preserve TaCZ's distance-mixed 3P sounds.
    audio_id = NS + ":h416_steel/"
    display["sounds"].update(shoot=audio_id+"shoot", silence=audio_id+"shoot")
    # Only sockets and bones are needed. All actual surfaces use the v5 mesh.
    geo=asset("geo_models/gun/hk416a5_geo.json")
    geo0=geo["minecraft:geometry"][0]
    geo0["description"]["identifier"]="geometry.klukailive.h416_steel"
    bones={bone["name"]:bone for bone in geo0["bones"]}
    for bone in bones.values():
        bone.pop("cubes",None)
    for key,pos in {"iron_view":EYE, "idle_view":IDLE, "camera":IDLE,
                    "muzzle_flash":(0,1.73,15.485)}.items():
        bones[key]["pivot"]=to_geo(pos)
        bones[key].pop("rotation",None)
    animations=asset("animations/hk416a5.animation.json")
    # Let the renderer own all visual kick. TaCZ still supplies the fire clock,
    # gameplay recoil, and the gun's bolt channel, without an additive root kick.
    shot=animations["animations"]["shoot"]
    shot["bones"]={"416d_bolt":shot["bones"]["416d_bolt"]}
    shot["animation_length"]=.16
    tracks={a["name"]:a for a in v["animations"]}
    for name, fields in animations["animations"].items():
        if not name.startswith(("inspect","reload")):
            continue
        key="reload" if name.startswith("reload") else "inspect_empty" if "empty" in name else "inspect_special"
        clip=tracks[key]
        length=round(clip["length"],5)
        fields.clear()
        fields.update(animation_length=length,bones={"root":{"position":{"0.0":[0,0,0],str(length):[0,0,0]}}})
        if key=="reload":
            # The first release click is 57 ms into mag_out. The latch is
            # 168 ms into mag_in. Trigger them against DRUM in motion.py.
            fx=[(.143,"mag_out"),(.545,"mag_lower"),(.987,"mag_raise"),(1.652,"mag_in")]
            sounds={str(t):{"effect":audio_id+s} for t,s in fx}
            if "empty" in name:
                # Only the empty reload has a distinct bolt return at 1.88-2.01s.
                sounds["1.82"]={"effect":"tacz:hk416d/hk416d_reload_empty_fast_chamber"}
            fields["sound_effects"]=sounds
        camera=next(n for n in clip['animators'].values() if n['name']=='camera')
        keys={}
        for k in camera["keyframes"]:
            if k['channel']!='rotation':
                continue
            x,y,z=(float(k['data_points'][0][axis]) for axis in 'xyz')
            keys[str(round(length*k['time']/clip['length'],5))]={"post":[x,-y,-z],"lerp_mode":"catmullrom"}
        fields["bones"]["camera"]={"rotation":keys}
    index=data("index/guns/hk416d.json")
    index.update(display=ID+"_display",data=ID+"_data",name="klukailive.gun.steel.name",
                 tooltip="klukailive.gun.steel.desc",sort=10)
    gun_text=GUN_DEFAULTS.read_text("utf-8-sig")
    if not isinstance(json.loads(gun_text),dict):
        raise ValueError("Expected a gun data object in "+str(GUN_DEFAULTS))
    recipe=data("recipes/gun/hk416d.json")
    recipe["result"]={"type":"gun","id":ID}
    files={"gunpack.meta.json":{"namespace":NS},
           f"data/{NS}/index/guns/h416_steel.json":index,
           f"data/{NS}/recipes/gun/h416_steel.json":recipe}
    root=f"assets/{NS}/"
    for name,obj in {
        "gunpack_info.json":{"version":VERSION,"name":"klukailive.pack.name","desc":"klukailive.pack.desc",
            "authors":["afrel1024"],"license":"MITNC-1.0 for original code and documentation. Third-party assets retain their respective terms.",
            "logo":NS+":textures/gun/slot/h416_steel.png"},
        "display/guns/h416_steel_display.json":display,
        "ads_presets/h416_steel.json":ADS,
        "geo_models/gun/h416_steel_geo.json":geo,
        "animations/h416_steel.animation.json":animations,
        "lang/zh_cn.json":{"klukailive.pack.name":"Afrel's-live-gunpack","klukailive.pack.desc":"可露凯 · H416",
            "klukailive.gun.steel.name":"钢铁泪滴 · H416","klukailive.gun.steel.desc":"可露凯联动外观 · 固定 2.5 倍瞄具"},
        "lang/en_us.json":{"klukailive.pack.name":"Afrel's-live-gunpack","klukailive.pack.desc":"Klukai · H416",
            "klukailive.gun.steel.name":"Steel Teardrop · H416","klukailive.gun.steel.desc":"Klukai · Fixed 2.5× optic"}
    }.items():
        files[root+name]=obj
    files={path:json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False).encode('utf8') for path,payload in files.items()}
    for key,blob in icons.items():
        files[root+"textures/gun/"+key+"/h416_steel.png"]=blob
    files[f"data/{NS}/data/guns/h416_steel_data.json"]=gun_text.encode("utf-8")
    audio_dir=Path(__file__).resolve().parent/"audio"/"h416_steel"
    for cue in ("shoot","aim_in","aim_out","mag_out","mag_lower","mag_raise","mag_in"):
        blob=(audio_dir/(cue+".ogg")).read_bytes()
        if not blob.startswith(b"OggS") or b"vorbis" not in blob[:80]:
            raise ValueError("Invalid Vorbis clip "+cue)
        files[root+"tacz_sounds/h416_steel/"+cue+".ogg"]=blob
    files["icon.png"]=icons["slot"]
    return files
