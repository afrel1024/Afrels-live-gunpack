"""Build the v4 authoring file and the independent Steel Teardrop gun pack."""
import base64
import copy
import json
import math
import re
import struct
import uuid
import zlib

NS = "klukailive"
ID = NS + ":h416_steel"
VERSION = "2.0.0"
SCALE = 1.33
ORIGIN = (0., 7., 6.575-1.12)
LENS = (.00108, 3.03051, -.17898)
IDLE = (3.25 / SCALE, 6.40625 / SCALE, (ORIGIN[2]-15.8)/SCALE)
EYE = (LENS[0], LENS[1], -1.53)
SLOPE = .209/(LENS[2]-EYE[2])
FOV = 60.
ZOOM_FOV = 30.
ZOOM = 2.5
ADS_TIME = .24
ADS_OPEN = .925
MODEL = 'klukai-hk416-v4.bbmodel'
GUNPACK = 'Klukai-H416-Steel-2.0.0.zip'
ADS = {
    'ads_path': {
        'x': dict(start=0, end=.94, ease='ease_out_sine'),
        'y': dict(start=0, end=.82, ease='smoothstep'),
        'z': dict(start=.14, end=1, ease='ease_in_out_sine'),
        'rotation': dict(start=0, end=1, ease='ease_out_sine')
    },
    'ads_fov': {
        'model': dict(start=.17, end=1, ease='ease_in_out_cubic', smooth=False),
        'world': dict(start=.06, end=1, ease='ease_in_out_sine', smooth=False)
    }
}


def uid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'klukailive:v4/' + name))


def to_geo(position):
    return [round(base + d * SCALE * s, 6) for base, d, s in zip(ORIGIN, position, (1,1,-1))]


def smooth(x):
    x = max(0., min(x,1.))
    return x*x*(3-2*x)


def curve(group, name, p):
    c = ADS[group][name]
    x = max(0., min(1., (p-c['start'])/(c['end']-c['start'])))
    return {'smoothstep':smooth(x), 'ease_out_sine':math.sin(x*math.pi/2),
            'ease_in_out_sine':(1-math.cos(math.pi*x))/2,
            'ease_in_out_cubic':4*x**3 if x<.5 else 1-4*(1-x)**3}[c['ease']]


def group(v, name, pivot, parent=None, export=True):
    entry = dict(v['groups'][0], name=name, origin=list(pivot), uuid=uid(name),
                 children=[], export=export, isOpen=False)
    v['groups'].append(entry)
    node = {'uuid':entry['uuid'], 'isOpen':False, 'children':[]}
    if parent is None:
        v['outliner'].append(node)
    else:
        parent[0]['children'].append(entry['uuid'])
        parent[1]['children'].append(node)
    return entry,node


def attach(v, parent, element):
    v['elements'].append(element)
    for obj in parent:
        obj['children'].append(element['uuid'])


def new_mesh(v, name):
    template = v['elements'][1]
    mesh = {k:value for k,value in template.items() if k not in ('vertices','faces')}
    mesh.update(name=name, uuid=uid(name), vertices={}, faces={})
    return mesh


def add_tri(mesh, points, tex):
    vs, fs = mesh['vertices'], mesh['faces']
    ids = ['K'+format(len(vs)+i,'x') for i in range(3)]
    for key, pt in zip(ids, points):
        vs[key] = [round(x,8) for x in pt[:3]]
    fs['T'+format(len(fs),'x')] = dict(texture=tex, vertices=ids,
        uv={key:[round(x,7) for x in pt[3:]] for key,pt in zip(ids,points)})


def fan(mesh, poly, tex):
    for i in range(1,len(poly)-1):
        add_tri(mesh, (poly[0],poly[i],poly[i+1]), tex)


# Intersect in 3D with the view cone, interpolating UV at every new edge.
# Both sides survive so the idle silhouette and texture remain intact.
PLANES = [(0.,0.,1.,EYE[2]-LENS[2])] + [
    (math.cos(i*math.tau/56), math.sin(i*math.tau/56), SLOPE,0.) for i in range(56)]


def split_cone(poly):
    radius = SLOPE*(max(p[2] for p in poly)-EYE[2])
    if (radius < .208 or max(p[1] for p in poly) < EYE[1]-radius
            or min(p[1] for p in poly) > EYE[1]+radius
            or max(p[0] for p in poly) < EYE[0]-radius
            or min(p[0] for p in poly) > EYE[0]+radius):
        return None
    if all(p[2]>=LENS[2] and math.hypot(p[0]-EYE[0],p[1]-EYE[1])<=SLOPE*(p[2]-EYE[2]) for p in poly):
        return [],poly
    outside = []
    for a,b,c,d in PLANES:
        distances = [a*(x-EYE[0])+b*(y-EYE[1])+c*(z-EYE[2])+d for x,y,z,_,_ in poly]
        if max(distances)<=0:
            return None
        if min(distances)>=0:
            continue
        keep,other = [],[]
        for i,pt in enumerate(poly):
            prev = poly[i-1]
            h,k = distances[i-1],distances[i]
            if (h>=0)!=(k>=0):
                ratio = h/(h-k)
                q = [x+(y-x)*ratio for x,y in zip(prev,pt)]
                keep.append(q)
                other.append(q)
            (keep if k>=0 else other).append(pt)
        if len(other)>=3:
            outside.append(other)
        poly = keep
        if len(poly)<3:
            return None
    return outside,poly


def partition(body, shade):
    original=body['faces']
    body['faces']={}
    vs=body['vertices']
    for key,face in original.items():
        coords=[vs[k]+face['uv'][k] for k in face['vertices']]
        split=split_cone(coords)
        if split is None:
            body['faces'][key]=face
            continue
        outside,inside=split
        for piece in outside:
            fan(body,piece,face['texture'])
        fan(shade,inside,face['texture'])
    used={key for face in body['faces'].values() for key in face['vertices']}
    body['vertices']={k:v for k,v in vs.items() if k in used}


def palette():
    # Three constant colour swatches for the geometry of the reticle.
    def chunk(tag, body):
        return struct.pack('>I',len(body))+tag+body+struct.pack('>I',zlib.crc32(tag+body))
    row=b'\0'+bytes([17,13,26,255])*4+bytes([255,82,103,255])*4+bytes([246,213,250,255])*4
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',12,4,8,6,0,0,0))+
            chunk(b'IDAT',zlib.compress(row*4))+chunk(b'IEND',b''))


def reticle(v, mesh):
    idx=len(v['textures'])
    t=dict(v['textures'][3],name='klukai_reticle.png',id=str(idx),uuid=uid('reticle-palette'),
           width=12,height=4,uv_width=12,uv_height=4,
           source='data:image/png;base64,'+base64.b64encode(palette()).decode())
    v['textures'].append(t)
    def bar(x,y,u,w,width,color=0):
        length=math.hypot(u-x,w-y)
        dx,dy=-(w-y)*width/(2*length),(u-x)*width/(2*length)
        corners=[(x+dx,y+dy),(u+dx,w+dy),(u-dx,w-dy),(x-dx,y-dy)]
        poly=[[LENS[0]+a,LENS[1]+b,-.118-.0006*color,2+4*color,2] for a,b in corners]
        fan(mesh,poly,idx)
        fan(mesh,poly[::-1],idx)
    for s in (-1,1):
        bar(.057*s,0,.212*s,0,.0025)
        for x in (.083,.11,.137,.164):
            bar(s*x,-.005,s*x,.005,.0018)
        bar(0,0,s*.016,-.015,.0055)
        bar(0,0,s*.016,-.015,.003,1)
        for i in range(10):
            a=(i-5)*math.pi/32
            b=a+math.pi/32
            bar(s*.037*math.cos(a),.037*math.sin(a),s*.037*math.cos(b),.037*math.sin(b),.0025,1)
    bar(0,-.207,0,-.035,.002)
    for i in range(4):
        y=-.046-i*.018
        bar(-.014+i*.002,y,.014-i*.002,y,.0018)


def optics(v):
    root=(v['groups'][0],v['outliner'][0])
    # Keep the old hidden legacy mesh in v3 only. It would otherwise double both
    # parse time and memory and could obscure the active optic.
    old=next(g for g in v['groups'] if g['name']=='body_legacy')
    root[0]['children'].remove(old['uuid'])
    root[1]['children']=[n for n in root[1]['children'] if n['uuid']!=old['uuid']]
    v['groups'].remove(old)
    shade=new_mesh(v,'optic_fill_mesh')
    sight=new_mesh(v,'reticle_mesh')
    partition(next(e for e in v['elements'] if e['name']=='body_hd_mesh'),shade)
    reticle(v,sight)
    attach(v,group(v,'optic_fill',(.285,LENS[1],-.14),root),shade)
    attach(v,group(v,'reticle',LENS,root),sight)
    v['elements']=[e for e in v['elements'] if e['name']!='body_legacy_mesh']
    print('Optic fill triangles',len(shade['faces']),'reticle triangles',len(sight['faces']))
