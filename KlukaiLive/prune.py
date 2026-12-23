"""Bake per-element hidden-face selections. No geometry tests run in Minecraft."""
from collections import defaultdict
import hashlib
import io
import json
from pathlib import Path
import os
import struct
import subprocess
import tempfile
from zipfile import ZipFile
import numpy as np

ROOT = Path(__file__).resolve().parent
MASK = ROOT/"visibility.json"
MODEL = "klukai-hk416-v8.bbmodel"
PROTECTED = {1, 3, 16, 27}
# The first-person near clip plane cuts into the rear sight during ADS.
# It can block exterior rays, but its inside surfaces must also be kept.
NEAR_EYE = {11,17}
PARTS = {1, 2, 3, 4, 7, 10}


def parse(data):
    stream = io.BytesIO(data)
    magic, n, fps = struct.unpack(">3i", stream.read(12))
    assert (magic,n,fps)==(0x4b4c5637,11,60)
    stream.seek(n*12,1)
    for _ in range(3):
        stream.seek(struct.unpack(">fi",stream.read(8))[1]*n*36,1)
    total, = struct.unpack(">i",stream.read(4))
    prefix = data[:stream.tell()]
    batches = []
    for _ in range(total):
        part,tex,role,count = struct.unpack(">4i",stream.read(16))
        tri = np.frombuffer(stream.read(count*72),dtype=">f4").reshape(count,18)
        batches.append(((part,tex,role),tri))
    assert not stream.read(1)
    return prefix,batches


def fingerprint(batches):
    # Include position, UV, ordering and ownership but allow new motion tracks.
    h = hashlib.sha256()
    for key,tri in batches:
        h.update(struct.pack(">4i",*key,len(tri)))
        h.update(tri.tobytes())
    return h.hexdigest()


def scan(data, tool, tmp):
    _,batches = parse(data)
    parts = defaultdict(list)
    for i,((part,tex,role),tri) in enumerate(batches):
        if part in PARTS and not role and tex not in PROTECTED:
            parts[part].append(i)
    drops = {}
    for part,indices in parts.items():
        points = np.vstack([batches[i][1][:,3:].reshape(-1,5)[:,:3] for i in indices])
        # This lookup is solely for the spatial test. Never weld authoring IDs.
        vertices,k = np.unique(points.astype("<f8"),axis=0,return_inverse=True)
        faces = np.full((len(points)//3,4),2,dtype="<i4")
        faces[:,:3] = k.reshape(-1,3)
        inputs = struct.pack("<ii",len(vertices),len(faces))+vertices.tobytes()+faces.tobytes()
        (tmp/"triangles").write_bytes(inputs)
        subprocess.run([tool,tmp/"triangles",tmp/"mask"],check=True,
                       env=dict(os.environ,OMP_NUM_THREADS=str(min(16,os.cpu_count() or 2))))
        mask = np.frombuffer((tmp/"mask").read_bytes(),dtype=np.uint8)
        assert len(mask)==len(faces)
        cursor = 0
        for i in indices:
            size = len(batches[i][1])
            delete = np.flatnonzero(mask[cursor:cursor+size])
            if batches[i][0][1] not in NEAR_EYE and 0<len(delete)<size:
                drops[str(i)] = delete.tolist()
            cursor += size
        print("part",part,"hidden",int(mask.sum()),"of",len(mask),flush=True)
    return {"mesh":fingerprint(batches),"drops":drops}


def protect_views(data,selection):
    from render import Preview
    preview=Preview(data,{'textures':[]})
    size=1+sum(len(v)//3 for *_,v in preview.mesh)
    preview.ids=(np.arange(size,dtype='<u4')|0xff000000).view('u1').reshape(1,size,4)
    visits=np.zeros(size,dtype=bool)
    poses=[{'kind':'slot'},{'kind':'hud'}]+[{'ads':v/48} for v in range(49)]
    for kind,n,seconds in [('idle',67,16.7),('empty',22,5.19),('reload',17,2.4)]:
        poses.extend(dict(kind=kind,t=float(t)) for t in np.linspace(0,seconds,n))
    poses.extend(dict(shot=t,ads=a) for t in (.01,.05,.09) for a in (0,1))
    for w,h in [(720,450),(1280,800)]:
        for pose in poses:
            img=preview.frame(dimensions=(w,h),transparent=True,face_ids=True,**pose)
            visits[img.view('<u4').ravel()&0xffffff]=True
    start=1
    for i,(*_,xyzuv) in enumerate(preview.mesh):
        count=len(xyzuv)//3
        idx=selection['drops'].get(str(i))
        if idx:
            # Keep a full vertex ring around any first-person exposure.
            exposed=np.asarray(idx)[visits[start+np.asarray(idx)]]
            if len(exposed):
                tri=xyzuv[:,:3].reshape(-1,3,3)
                rim={tuple(p) for t in tri[exposed] for p in t}
                keep=[k for k in idx if all(tuple(p) not in rim for p in tri[k])]
                print("retaining",len(idx)-len(keep),"near visible faces in batch",i,flush=True)
                if keep:
                    selection['drops'][str(i)]=keep
                else:
                    del selection['drops'][str(i)]
        start+=count


def apply(data, selection, project=None, references=None):
    prefix,batches = parse(data)
    if selection["mesh"]!=fingerprint(batches):
        raise ValueError("Visibility mask is for a different mesh. Regenerate it with prune.py.")
    output = io.BytesIO(prefix)
    output.seek(0,2)
    for i,(key,tri) in enumerate(batches):
        part,tex,role = key
        indices = selection["drops"].get(str(i),[])
        if indices:
            assert part in PARTS and not role and tex not in PROTECTED | NEAR_EYE
            assert 0<=min(indices)<=max(indices)<len(tri) and len(indices)<len(tri)
            if project is not None:
                assert len(references[key])==len(tri)
                for n in indices:
                    mesh,name = references[key][n]
                    assert len(mesh['faces'][name]['vertices'])==3
                    del mesh['faces'][name]
            tri = np.delete(tri,indices,axis=0)
        output.write(struct.pack(">4i",*key,len(tri)))
        output.write(tri.tobytes())
    if project is not None:
        for mesh in project["elements"]:
            if mesh["type"]!="mesh":
                continue
            used = {k for f in mesh["faces"].values() for k in f["vertices"]}
            assert used<=mesh["vertices"].keys()
            mesh["vertices"] = {k:v for k,v in mesh["vertices"].items() if k in used}
    return output.getvalue()


if __name__=="__main__":
    import sys
    with tempfile.TemporaryDirectory() as td, ZipFile(sys.argv[1]) as jar:
        tmp = Path(td)
        tool = tmp/"visibility.exe"
        subprocess.run(["g++","-std=c++17","-O3","-ffp-contract=off","-fopenmp",
                        *(["-static"] if os.name=="nt" else []),ROOT/"hidden_faces.cpp","-o",tool],check=True)
        masks = {}
        for name in ["v7","v7_shader"]:
            print(name,flush=True)
            data = jar.read("assets/klukailive/"+name+".bin")
            masks[name] = scan(data,tool,tmp)
            protect_views(data,masks[name])
            print("total removed",sum(map(len,masks[name]["drops"].values())),flush=True)
        MASK.write_text(json.dumps(masks,separators=(",",":"))+"\n",encoding="utf-8")
