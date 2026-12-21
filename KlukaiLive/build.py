"""Generate the private, client-only 1.20.1 TaCZ addon from the user's v3 project.
Only the compile-time annotations library is fetched, in a temporary directory.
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
import re
import struct
import subprocess
import tempfile
import urllib.request
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

HERE = Path(__file__).resolve().parent
DESKTOP = Path.home() / "Desktop"
TARGET = "tacz-forge-1.20.1-1.2.0-hotfix.jar"
FORGE = "1.20.1-47.4.29"
PACK = "assets/tacz/custom/tacz_default_gun/assets/tacz/"
OUT = "klukai-live-1.0.0-mc1.20.1-tacz1.2.0-hotfix.jar"
PARTS = ("root", "body_hd", "magazine", "bolt", "tablet", "lefthand_pos", "righthand_pos")
MESHES = ("", "body_hd_mesh", "magazine_mesh", "bolt_mesh", "tablet_mesh",
          "left_arm_preview", "right_arm_preview")
CLIPS = ("inspect_special", "inspect_empty", "reload")
FPS = 60
LIVE = {"abi_r10_tablet.png": 1, "abi_r10_body_small.png": 2, "abi_r10_action.png": 3}


def compile_java(libs, tacz, work):
    deps = [
        f"forge-{FORGE}-client.jar", "client-1.20.1-20230612.114412-srg.jar",
        f"forge-{FORGE}-universal.jar", f"javafmllanguage-{FORGE}.jar",
        f"fmlloader-{FORGE}.jar", f"fmlcore-{FORGE}.jar", "mergetool-1.1.5-api.jar",
        "eventbus-6.2.33.jar", "forgespi-7.0.1.jar", "joml-1.10.5.jar",
        "datafixerupper-6.0.8.jar", "brigadier-1.1.8.jar", "guava-31.1-jre.jar",
        "gson-2.10.1.jar", "fastutil-8.5.9.jar", "slf4j-api-2.0.1.jar",
        "log4j-api-2.19.0.jar", "commons-lang3-3.12.0.jar",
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
    cp = os.pathsep.join(str(s) for s in [tacz,ann] + [files[n] for n in deps])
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


def geometry(v):
    groups = {g["name"]: g for g in v["groups"]}
    meshes = {m["name"]: m for m in v["elements"]}
    animations = {a["name"]: a for a in v["animations"]}
    textures = v["textures"]
    dst = io.BytesIO()

    def write(fmt, *args):
        dst.write(struct.pack(">" + fmt, *args))

    write("3i", 0x4b4c5633, len(PARTS), FPS)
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
    for idx in range(1, len(PARTS)):
        mesh = meshes[MESHES[idx]]
        pivot = groups[PARTS[idx]]["origin"]
        offset = [a-b for a, b in zip(mesh["origin"], pivot)]
        vertices = {k: [v+d for v, d in zip(pt, offset)] for k, pt in mesh["vertices"].items()}
        for face in mesh["faces"].values():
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
                batches[(idx,tex,role)].extend(tri.pack(*(q/l for q in n), *a, *b, *c))
    if counts != {1:85, 2:28, 3:48, 4:40}:
        raise ValueError(f"Expected v3 live surfaces, found {counts}")
    print("Dynamic faces", dict(counts), "triangles", sum(len(b)//tri.size for b in batches.values()))
    write("i", len(batches))
    for (idx,tex,role), data in sorted(batches.items(), key=lambda b: (b[0][1] in (1,3), b[0][1])):
        write("4i", idx, tex, role, len(data)//tri.size)
        dst.write(data)
    return dst.getvalue(), sorted({k[1] for k in batches})


def json_data(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def overrides(src, v):
    # Only the display is overridden. The weapon index, stats, Lua script and network data
    # are resolved from the installed TaCZ release. Keep its draw, reload and shot timing.
    def read(key):
        return json.loads(re.sub(r"//[^\n]*", "", src.read(PACK + key).decode("utf-8-sig")))
    display_path = "display/guns/hk416d_display.json"
    display = read(display_path)
    if display["model"] != "tacz:gun/hk416a5_geo" or display["animation"] != "tacz:hk416a5":
        raise ValueError("Unexpected HK416D display")
    display.update(model_type="klukai_live", animation="klukailive:hk416")
    display.pop("lod", None)
    data = read("animations/hk416a5.animation.json")
    lengths = {a["name"]: a["length"] for a in v["animations"]}
    for name in data["animations"]:
        if name.startswith("inspect"):
            length = round(lengths["inspect_empty" if "empty" in name else "inspect_special"], 5)
            # A non-empty track with an explicit last time keeps the TaCZ runner alive
            # while the renderer applies the v3 group transforms, without double rotating.
            data["animations"][name] = {"animation_length":length, "bones":{
                "root":{"position":{"0.0":[0,0,0], str(length):[0,0,0]}}}}
    return {"assets/tacz/"+display_path: json_data(display),
            "assets/klukailive/animations/hk416.animation.json": json_data(data)}


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--mc", type=Path, default=DESKTOP/"我的世界"/".minecraft")
    args.add_argument("--instance", default="鱼潮暗涌")
    args.add_argument("--model", type=Path, default=DESKTOP/"klukai-hk416-v3.bbmodel")
    args.add_argument("--tacz", type=Path)
    cfg = args.parse_args()
    tacz = cfg.tacz or cfg.mc/"versions"/cfg.instance/"mods"/TARGET
    dist = HERE/"dist"
    dist.mkdir(exist_ok=True)
    with ZipFile(tacz) as src, tempfile.TemporaryDirectory(dir=dist) as stage:
        if "Implementation-Version: 1.2.0-hotfix" not in src.read("META-INF/MANIFEST.MF").decode().splitlines():
            raise ValueError("TaCZ 1.2.0-hotfix is required")
        tmp = Path(stage)
        print("Compiling Java 17 against", tacz.name, "and Forge", FORGE, flush=True)
        compile_java(cfg.mc/"libraries", tacz, tmp)
        print("Reading", cfg.model.name, flush=True)
        v = json.loads(cfg.model.read_bytes())
        data, used = geometry(v)
        metadata = json_data({"pack":{"pack_format":15,"description":"Klukai Live | HK416D | 1.2.0-hotfix"}})
        files = overrides(src,v)
        with ZipFile(tmp/OUT, "w", ZIP_DEFLATED, compresslevel=4) as jar:
            jar.writestr("pack.mcmeta", metadata)
            jar.write(HERE/"src/META-INF/mods.toml", "META-INF/mods.toml")
            for path in tmp.rglob("*.class"):
                jar.write(path, path.relative_to(tmp).as_posix())
            for path, payload in files.items():
                jar.writestr(path, payload)
            jar.writestr("assets/klukailive/v3.bin", data)
            for tex in used:
                image = base64.b64decode(v["textures"][tex]["source"].split(",",1)[1], validate=True)
                if image[:8] != b"\x89PNG\r\n\x1a\n":
                    raise ValueError("Texture is not an embedded PNG")
                jar.writestr(f"assets/klukailive/textures/part_{tex}.png", image, ZIP_STORED)
        # Only needed when another resource pack has higher priority than mod resources.
        fallback = "Klukai-HK416D-priority.zip"
        with ZipFile(tmp/fallback, "w", ZIP_DEFLATED) as pack:
            pack.writestr("pack.mcmeta", metadata)
            for path, payload in files.items():
                pack.writestr(path, payload)
        for name in [OUT, fallback]:
            (tmp/name).replace(dist/name)
            print(name, (dist/name).stat().st_size, "bytes")


if __name__ == "__main__":
    main()
