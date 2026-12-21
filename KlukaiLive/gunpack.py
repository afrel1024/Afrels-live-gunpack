"""Generate a self-contained TaCZ gun definition with vanilla dependency references."""
import json
import re
from rig import (VERSION, NS, ID, ADS_TIME, ADS, IDLE, EYE, LENS, ZOOM, FOV, ZOOM_FOV, to_geo)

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
    # Only sockets and bones are needed. All actual surfaces use the v4 mesh.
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
    tracks={a["name"]:a for a in v["animations"]}
    for name, fields in animations["animations"].items():
        if not name.startswith(("inspect","reload")):
            continue
        key="reload" if name.startswith("reload") else "inspect_empty" if "empty" in name else "inspect_special"
        clip=tracks[key]
        if key!="reload":
            length=round(clip["length"],5)
            fields.clear()
            fields.update(animation_length=length,bones={"root":{"position":{"0.0":[0,0,0],str(length):[0,0,0]}}})
        else:
            length=fields["animation_length"]
            # v4 already animates the weapon, arms and drum as a single rig.
            # Leave TaCZ timing and sound events active without a second root rotation.
            fields["bones"]={"root":{"position":{"0.0":[0,0,0],str(length):[0,0,0]}}}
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
    gun=data("data/guns/hk416d_data.json")
    # A second scope must not redirect the sight path away from the fixed optic.
    for field in ("builtin_attachments","allow_attachment_types","exclusive_attachments",
                  "extended_mag_ammo_amount","script","script_param"):
        gun.pop(field,None)
    gun["aim_time"]=ADS_TIME
    recipe=data("recipes/gun/hk416d.json")
    recipe["result"]={"type":"gun","id":ID}
    files={"gunpack.meta.json":{"namespace":NS},
           f"data/{NS}/index/guns/h416_steel.json":index,
           f"data/{NS}/data/guns/h416_steel_data.json":gun,
           f"data/{NS}/recipes/gun/h416_steel.json":recipe}
    root=f"assets/{NS}/"
    for name,obj in {
        "gunpack_info.json":{"version":VERSION,"name":"klukailive.pack.name","desc":"klukailive.pack.desc",
            "authors":["Klukai Live"],"license":"Local use only. Source artwork belongs to its respective authors.",
            "logo":NS+":textures/gun/slot/h416_steel.png"},
        "display/guns/h416_steel_display.json":display,
        "ads_presets/h416_steel.json":ADS,
        "geo_models/gun/h416_steel_geo.json":geo,
        "animations/h416_steel.animation.json":animations,
        "lang/zh_cn.json":{"klukailive.pack.name":"钢铁泪滴","klukailive.pack.desc":"可露凯 · H416",
            "klukailive.gun.steel.name":"钢铁泪滴 · H416","klukailive.gun.steel.desc":"可露凯联动外观 · 固定 2.5 倍瞄具"},
        "lang/en_us.json":{"klukailive.pack.name":"Steel Teardrop","klukailive.pack.desc":"Klukai · H416",
            "klukailive.gun.steel.name":"Steel Teardrop · H416","klukailive.gun.steel.desc":"Klukai · Fixed 2.5× optic"}
    }.items():
        files[root+name]=obj
    files={path:json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False).encode('utf8') for path,payload in files.items()}
    for key,blob in icons.items():
        files[root+"textures/gun/"+key+"/h416_steel.png"]=blob
    files["icon.png"]=icons["slot"]
    return files
