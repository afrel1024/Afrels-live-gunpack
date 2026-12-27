"""Build a TaCZ 1.20.1 addon with an embedded gun pack from the v3 or v7 project.
Compile-time dependencies are verified and kept in a temporary directory.
"""
import argparse
import base64
import bisect
import collections
import hashlib
import io
import json
import math
import os
from pathlib import Path
import rig
import prune
from motion import make_v7
from gunpack import build_pack
from render import Preview
import struct
import subprocess
import tarfile
import tempfile
import urllib.request
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile
from PIL import Image

HERE = Path(__file__).resolve().parent
DESKTOP = Path.home() / "Desktop"
TARGET = "tacz-forge-1.20.1-1.2.0-hotfix.jar"
FORGE = "1.20.1-47.4.29"
PACK = "assets/tacz/custom/tacz_default_gun/assets/tacz/"
OUT = f"Afrels-live-gunpack-{rig.VERSION}-mc1.20.1-tacz1.2.0-hotfix.jar"
PARTS = ("root", "body_hd", "magazine", "bolt", "tablet", "lefthand_pos", "righthand_pos", "optic_fill", "reticle", "camera", "charging_handle")
MESHES = ("", "body_hd_mesh", "magazine_mesh", "bolt_mesh", "tablet_mesh",
          "left_arm_preview", "right_arm_preview", "optic_fill_mesh", "reticle_mesh", "", "charging_handle_mesh")
CLIPS = ("inspect_special", "inspect_empty", "reload")
FPS = 60
LIVE = {"abi_r10_tablet.png": 1, "abi_r10_body_small.png": 2, "abi_r10_action.png": 3}


def compile_java(libs, tacz, work, ar=None):
    # Compile-only. The shader-pack bridge is never loaded without this mod.
    ar = ar or tacz.with_name("acceleratedrendering-1.0.17-1.20.1-alpha.jar")
    if not ar.is_file():
        raise SystemExit("Pass --ar with the path to Accelerated Rendering 1.0.17 for Forge 1.20.1")
    deps = [
        f"forge-{FORGE}-client.jar", "client-1.20.1-20230612.114412-srg.jar",
        f"forge-{FORGE}-universal.jar", f"javafmllanguage-{FORGE}.jar",
        f"fmlloader-{FORGE}.jar", f"fmlcore-{FORGE}.jar", "mergetool-1.1.5-api.jar",
        "mixin-0.8.5.jar", "eventbus-6.2.33.jar", "forgespi-7.0.1.jar", "joml-1.10.5.jar",
        "datafixerupper-6.0.8.jar", "brigadier-1.1.8.jar", "guava-31.1-jre.jar",
        "gson-2.10.1.jar", "fastutil-8.5.9.jar", "slf4j-api-2.0.1.jar",
        "log4j-api-2.19.0.jar", "commons-lang3-3.12.0.jar",
        "lwjgl-3.3.1.jar", "lwjgl-opengl-3.3.1.jar",
        "lwjgl-glfw-3.3.1.jar", "core-3.6.7.jar",
    ]
    files = {f.name: f for f in libs.rglob("*.jar") if f.name in deps}
    missing = set(deps) - files.keys()
    if missing:
        raise SystemExit("Missing game libraries: " + ", ".join(sorted(missing)))
    ann = work/"annotations-24.1.0.jar"
    with urllib.request.urlopen("https://repo.maven.apache.org/maven2/org/jetbrains/annotations/24.1.0/"+ann.name, timeout=20) as response:
        content = response.read()
    if hashlib.sha256(content).hexdigest() != "27a770dc7ce50500918bb8c3c0660c98290630ec796b5e3cf6b90f403b3033c6":
        raise RuntimeError("Unexpected JetBrains annotations download")
    ann.write_bytes(content)
    cp = os.pathsep.join(str(s) for s in [tacz,ann,ar] + [files[n] for n in deps])
    java = sorted((HERE / "src").rglob("*.java"))
    subprocess.run(["javac", "-J-Duser.language=en", "-proc:none", "--release", "17", "-encoding", "UTF-8",
                    "-classpath", cp, "-d", str(work), *map(str, java)], check=True)


def make_curve(frames, name):
    rows = []
    for k in sorted(frames, key=lambda k: k["time"]):
        if k["channel"] != name:
            continue
        values = [float(k["data_points"][0][axis]) for axis in "xyz"]
        if name == "rotation":
            values = [math.radians(v) for v in values]
            if rows:
                values = [prev + math.remainder(v-prev, math.tau)
                          for v, prev in zip(values, rows[-1][1])]
        rows.append((k["time"], values, k.get("interpolation")))
    times = [row[0] for row in rows]

    def sample(t):
        if not rows:
            return [1.0 if name == "scale" else 0.0] * 3
        i = bisect.bisect_right(times, t)
        if i <= 0:
            return rows[0][1]
        if i == len(rows) or rows[i-1][2] == "step":
            return rows[i-1][1]
        a = (t-times[i-1]) / (times[i]-times[i-1])
        return [u+(v-u)*a for u, v in zip(rows[i-1][1], rows[i][1])]
    return sample


def geometry(v, references=None):
    groups = {g["name"]: g for g in v["groups"]}
    meshes = {m["name"]: m for m in v["elements"]}
    animations = {a["name"]: a for a in v["animations"]}
    textures = v["textures"]
    dst = io.BytesIO()

    def write(fmt, *args):
        dst.write(struct.pack(">" + fmt, *args))

    write("3i", 0x4b4c5637, len(PARTS), FPS)
    for name in PARTS:
        write("3f", *groups[name]["origin"])
    for name in CLIPS:
        anim = animations[name]
        tracks = {a["name"]: a.get("keyframes", []) for a in anim["animators"].values()}
        count = math.ceil(anim["length"] * FPS) + 1
        write("fi", anim["length"], count)
        curves = [make_curve(tracks.get(part, []), attr) for part in PARTS
                  for attr in ("position", "rotation", "scale")]
        for i in range(count):
            t = min(i/FPS, anim["length"])
            write(f"{len(curves)*3}f", *(x for curve in curves for x in curve(t)))

    batches = collections.defaultdict(bytearray)
    # Each triangle shares one normal. Per-vertex UVs keep seams intact.
    tri = struct.Struct(">18f")
    counts = collections.Counter()
    for idx in range(1, len(MESHES)):
        if not MESHES[idx]:
            continue
        mesh = meshes[MESHES[idx]]
        pivot = groups[PARTS[idx]]["origin"]
        offset = [a-b for a, b in zip(mesh["origin"], pivot)]
        vertices = {k: [v+d for v, d in zip(pt, offset)] for k, pt in mesh["vertices"].items()}
        for face_id,face in mesh["faces"].items():
            keys = face["vertices"]
            tex = face["texture"]
            img = textures[tex]
            role = LIVE.get(img["name"], 0)
            if idx == 4 and role == 1:
                role = 4
            if len(keys) < 3:
                continue
            if len(keys) > 4:
                raise ValueError("Unexpected polygon")
            if role:
                counts[role] += 1
            points = [vertices[k] + [face["uv"][k][0]/img["uv_width"],
                                     face["uv"][k][1]/img["uv_height"]] for k in keys]
            for k in range(1, len(keys)-1):
                a, b, c = points[0], points[k], points[k+1]
                x, y, z = (b[i]-a[i] for i in range(3))
                X, Y, Z = (c[i]-a[i] for i in range(3))
                n = (y*Z-z*Y, z*X-x*Z, x*Y-y*X)
                l = math.hypot(*n)
                if l < 1e-12:
                    continue
                if references is not None:
                    references[(idx,tex,role)].append((mesh,face_id))
                batches[(idx,tex,role)].extend(tri.pack(*(q/l for q in n), *a, *b, *c))
    if counts != {1:85, 2:28, 3:48, 4:40}:
        raise ValueError(f"Expected v3 live surfaces, found {counts}")
    print("Dynamic faces", dict(counts), "triangles", sum(len(b)//tri.size for b in batches.values()))
    write("i", len(batches))
    for (idx,tex,role), data in sorted(batches.items(), key=lambda b: (b[0][1] in (1,3), b[0][1])):
        write("4i", idx, tex, role, len(data)//tri.size)
        dst.write(data)
    return dst.getvalue(), sorted({k[1] for k in batches})


def shader_lod(data, tmp):
    url = "https://registry.npmjs.org/meshoptimizer/-/meshoptimizer-0.25.0.tgz"
    with urllib.request.urlopen(url, timeout=30) as res:
        raw = res.read()
    digest = "ewwuAo3ujPZ7T3Y2oTkEoLlXvNOqnr0cjyAxfv5djXJqwD9QlxDDO0qGtsqB4Z9QUVvhruKXg9q/xfK9I5S1xQ=="
    if base64.b64encode(hashlib.sha512(raw).digest()).decode() != digest:
        raise RuntimeError("Unexpected meshoptimizer download")
    module = tmp/"simplifier.mjs"
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tg:
        module.write_bytes(tg.extractfile("package/meshopt_simplifier.module.js").read())
    (tmp/"full.bin").write_bytes(data)
    subprocess.run(["node", HERE/"shader_lod.mjs", module, tmp/"full.bin", tmp/"lod.bin"], check=True)
    return (tmp/"lod.bin").read_bytes()


def store_stills(jar, tex, image):
    # Lossless frame extraction from the original v7 pixels. The tablet uses
    # the first cell of row five, outside the two animated pages in the jar.
    cells = {2: [(1,0,0,512,256),(4,0,1024,512,1280)],
             24: [(3,0,0,344,344)], 25: [(2,0,0,342,86)]}
    if tex not in cells:
        return
    with Image.open(io.BytesIO(image)) as sheet:
        for channel,x,y,right,bottom in cells[tex]:
            raw = io.BytesIO()
            sheet.crop((x,y,right,bottom)).save(raw,format="PNG")
            jar.writestr(f"assets/klukailive/textures/still_{channel}.png",raw.getvalue(),ZIP_STORED)


def store_screen_pages(jar, image):
    # Keep raw pixels, including alpha. Only rows used at runtime are packaged.
    # Receiver 0..35, tablet 88..328 and its final standby frame 336.
    with Image.open(io.BytesIO(image)) as sheet:
        if sheet.size != (8192,8192):
            raise ValueError("Unexpected v7 screen atlas")
        for name, start, end in (("part_2",0,3), ("tablet",5,22)):
            raw = io.BytesIO()
            sheet.crop((0,start*256,8192,end*256)).save(raw,format="PNG",compress_level=3)
            jar.writestr(f"assets/klukailive/textures/{name}.png", raw.getvalue(), ZIP_STORED)


def json_data(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--mc", type=Path, default=DESKTOP/"我的世界"/".minecraft")
    args.add_argument("--instance", default="鱼潮暗涌-new")
    args.add_argument("--model", type=Path, default=DESKTOP/"klukai-hk416-v3.bbmodel")
    args.add_argument("--tacz", type=Path)
    args.add_argument("--ar", type=Path, help="Compile-only Accelerated Rendering JAR")
    args.add_argument("--reuse-v7",action="store_true")
    cfg = args.parse_args()
    tacz = cfg.tacz or cfg.mc/"versions"/cfg.instance/"mods"/TARGET
    dist = HERE/"dist"
    dist.mkdir(exist_ok=True)
    with ZipFile(tacz) as src, tempfile.TemporaryDirectory(dir=dist) as stage:
        if "Implementation-Version: 1.2.0-hotfix" not in src.read("META-INF/MANIFEST.MF").decode().splitlines():
            raise ValueError("TaCZ 1.2.0-hotfix is required")
        tmp = Path(stage)
        print("Compiling Java 17 against", tacz.name, "and Forge", FORGE, flush=True)
        compile_java(cfg.mc/"libraries", tacz, tmp, cfg.ar)
        print("Reading", rig.MODEL if cfg.reuse_v7 else cfg.model.name, flush=True)
        if cfg.reuse_v7:
            v = json.loads((dist/rig.MODEL).read_bytes())
        else:
            v = make_v7(json.loads(cfg.model.read_bytes()))
            (tmp/rig.MODEL).write_bytes(json_data(v))
        references = collections.defaultdict(list)
        data, used = geometry(v, references)
        lod = shader_lod(data,tmp)
        selections = json.loads(prune.MASK.read_bytes())
        # The LOD has different connectivity and occluders. Prune independently
        # after simplification, never resimplify a mesh with faces removed.
        data = prune.apply(data,selections["v7"],v,references)
        lod = prune.apply(lod,selections["v7_shader"])
        del references
        if geometry(v)[0]!=data:
            raise ValueError("Cleaned Blockbench mesh and game geometry differ")
        (tmp/prune.MODEL).write_bytes(json_data(v))
        metadata = json_data({"pack":{"pack_format":15,"description":"Afrel's-live-gunpack | Steel Teardrop H416 | 1.2.0-hotfix"}})
        preview = Preview(data,v)
        files = build_pack(src,v,preview.icons())
        preview.sheets(tmp)
        preview.player(tmp)
        with ZipFile(tmp/OUT, "w", ZIP_DEFLATED, compresslevel=4) as jar:
            jar.writestr("META-INF/MANIFEST.MF", f"Manifest-Version: 1.0\r\nMixinConfigs: klukailive.mixins.json\r\nImplementation-Version: {rig.VERSION}\r\n\r\n")
            jar.writestr("pack.mcmeta", metadata)
            jar.write(HERE/"src/META-INF/mods.toml", "META-INF/mods.toml")
            for asset in sorted((HERE/"src/assets").rglob("*")):
                if asset.is_file():
                    jar.write(asset, asset.relative_to(HERE/"src").as_posix())
            jar.write(HERE/"src/klukailive.mixins.json", "klukailive.mixins.json")
            jar.write(HERE/"LICENSE", "LICENSE")
            # TaCZ looks up the pack directory itself with Class.getResource().
            files["license.txt"] = (HERE/"LICENSE").read_bytes()
            folders = {parent for path in files for parent in Path(rig.GUNPACK+path).parents
                       if parent != Path(".")}
            for folder in sorted(folders):
                jar.writestr(folder.as_posix()+"/", b"")
            for path,payload in files.items():
                jar.writestr(rig.GUNPACK+path, payload)
            for path in tmp.rglob("*.class"):
                jar.write(path, path.relative_to(tmp).as_posix())
            jar.writestr("assets/klukailive/v7.bin", data)
            jar.writestr("assets/klukailive/v7_shader.bin", lod)
            for tex in used:
                image = base64.b64decode(v["textures"][tex]["source"].split(",",1)[1], validate=True)
                if image[:8] != b"\x89PNG\r\n\x1a\n":
                    raise ValueError("Texture is not an embedded PNG")
                store_stills(jar,tex,image)
                if tex == 2:
                    store_screen_pages(jar,image)
                else:
                    jar.writestr(f"assets/klukailive/textures/part_{tex}.png", image, ZIP_STORED)
        for name in [OUT, prune.MODEL, "H416-ADS.html", *([] if cfg.reuse_v7 else [rig.MODEL])]:
            (tmp/name).replace(dist/name)
            print(name, (dist/name).stat().st_size, "bytes")
        preview_dir = dist/"preview"
        preview_dir.mkdir(exist_ok=True)
        for path in tmp.glob("*.png"):
            path.replace(preview_dir/path.name)


if __name__ == "__main__":
    main()
