from pathlib import Path
import sys, os, hashlib, json

def process(root,name,write=True):
    meta=json.loads((root/'versions'/(Path(name).name+'.json')).read_text(encoding='utf-8'))
    dest=root/'restored'/Path(meta['file']).name
    tmp=dest.with_suffix('.partial')
    if write:
        dest.parent.mkdir(exist_ok=True)
        if dest.exists():raise FileExistsError(dest)
    h=hashlib.sha256()
    total=0
    with (tmp.open('xb') if write else open(os.devnull,'wb')) as f:
        for piece in meta['pieces']:
            buf=(root/'objects'/Path(piece).name).read_bytes()
            if hashlib.sha256(buf).hexdigest()!=piece:raise ValueError(piece)
            h.update(buf)
            f.write(buf)
            total+=len(buf)
    if total!=meta['bytes'] or h.hexdigest()!=meta['sha256']:raise ValueError(name)
    if write:
        tmp.rename(dest)
        print(dest)
    return meta

if __name__=='__main__':
    root=Path(__file__).resolve().parent
    names=sorted(p.stem for p in (root/'versions').glob('*.json'))
    default='klukai-hk416-v3' if 'klukai-hk416-v3' in names else 'klukai-hk416-organized-animated-parts-v2'
    args=sys.argv[1:] or [default]
    if args==['--list']:print(*names,sep='\n')
    else:
        for name in names if args==['--all'] else args:
            process(root,Path(name).stem)
