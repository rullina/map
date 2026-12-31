"""Validate a connected set of cells and combine exterior geometry in one world-space OBJ."""
import argparse
import csv
from decimal import Decimal, DecimalException
import json
import math
from pathlib import Path
import re
import struct
from check_border_profile import (load_bounds, shared_sides, reference_curves,
                                  compare_curves, height_mismatches)

ROOT=Path(__file__).resolve().parents[1]
QUARTERS=ROOT/'Assets/StreamingAssets/quarters'


def need(ok,reason):
    if not ok: raise ValueError(reason)


def check_pair(q,a,other,b):
    first,second=shared_sides(a['bounds'],b['bounds'])
    _,error=compare_curves(a['curves'][first],b['curves'][second])
    need(not height_mismatches(error),f'{q}/{other}: height discrepancy {error:.5f} m')
    exits=[r for r in a['seams'] if r[0]==first]
    remaining=[r for r in b['seams'] if r[0]==second]
    for row in exits:
        need(row[1]==other,'Wrong neighbor ID')
        for i,candidate in enumerate(remaining):
            if candidate[1]!=q or row[2]!=candidate[2] or row[12]!=candidate[12]:continue
            # Compare the CSV decimals at the inclusive limits without adding slack.
            try:
                if not all(abs(Decimal(row[k])-Decimal(candidate[k])) <= Decimal(".001")
                           for k in (4,5,8,9,11)):continue
                separation = abs(Decimal(row[10])-Decimal(candidate[10])) % 360
                if abs(separation-180) > Decimal(".1"):continue
            except DecimalException:
                continue
            remaining.pop(i)
            break
        else:raise ValueError(f'{q}/{other}: unmatched exit {row[2]}')
    need(not remaining,f'{q}/{other}: unmatched exits')


def validate(ids):
    grid=load_bounds(ROOT/'map/cells.csv')
    tiles={};owners=set()
    for q in ids:
        need(q in grid and q not in tiles,'Invalid or duplicate cell '+q)
        path=QUARTERS/(q.lower()+'_override.json')
        m=json.loads(path.read_text(encoding='utf8'))
        box=grid[q]
        need(m['quarter_id']==q and m['mesh_version']==1 and m['modules'],q+' manifest')
        need(m['bounds']==dict(min_x=box.xmin,min_z=box.zmin,max_x=box.xmax,max_z=box.zmax),q+' bounds')
        houses=m['house_ids']
        need(len(set(houses))==len(houses) and owners.isdisjoint(houses),q+' duplicate building')
        owners.update(houses)
        folder=ROOT/'docs'/q
        curves=reference_curves(folder/'border_heights.csv',box)
        with (folder/'seams.csv').open(encoding='utf-8-sig',newline='') as f:
            seams=list(csv.reader(f))[1:]
        need(all(len(r)==13 and r[0] in ('N','E','S','W') for r in seams),q+' exit format')
        tiles[q]=dict(bounds=box,curves=curves,seams=seams,manifest=m)
    connected={ids[0]}
    edges=[]
    for i,q in enumerate(ids):
        for other in ids[i+1:]:
            try:shared_sides(grid[q],grid[other])
            except ValueError:continue
            check_pair(q,tiles[q],other,tiles[other])
            edges.append((q,other))
    for _ in ids:
        for q,other in edges:
            if q in connected or other in connected:connected.update([q,other])
    need(connected==set(ids),'Disconnected cells')
    return tiles


def write_obj(tiles,obj,mtl):
    colors={};seen=set();offset=0;count=0
    obj.write('mtllib district.mtl\n')
    for q,tile in tiles.items():
        for spec in tile['manifest']['modules']:
            name=spec['cache']
            need(re.fullmatch(q.lower()+r'_[a-z0-9_]+\.bytes',name) and name not in seen,'Invalid module')
            seen.add(name)
            if '_floor_' in name: continue
            x,y,z=spec['origin_world']
            with (QUARTERS/name).open('rb') as f:
                tag,rev,n,k=struct.unpack('<4siii',f.read(16))
                need(tag==b'Q01M' and rev==1 and n==spec['vertices'] and 3<=n<=1000000 and 1<=k<=512,name)
                obj.write('o '+Path(name).stem+'\n')
                for _ in range(n):
                    a,b,c,*_=struct.unpack('<6f',f.read(24))
                    need(all(map(math.isfinite,(a+x,b+y,c+z))),name)
                    obj.write(f'v {-x-a:.6f} {b+y:.6f} {c+z:.6f}\n')
                faces=0
                for _ in range(k):
                    key=f.read(f.read(1)[0]).decode('ascii')
                    rgb=f.read(3)
                    need(re.fullmatch(r'[A-Za-z0-9_]+',key) and colors.setdefault(key,rgb)==rgb,'Material conflict '+key)
                    obj.write('usemtl '+key+'\n')
                    size=struct.unpack('<i',f.read(4))[0]
                    need(0<size<=3000000 and size%3==0,name)
                    for _ in range(size//3):
                        a,b,c=struct.unpack('<3I',f.read(12))
                        need(max(a,b,c)<n,name)
                        obj.write(f'f {offset+a+1} {offset+c+1} {offset+b+1}\n')
                        faces+=1
                need(not f.read() and faces==spec['triangles'],name)
                offset+=n;count+=faces
    for key,rgb in sorted(colors.items()):
        mtl.write('newmtl '+key+'\nKd '+' '.join(f'{c/255:.6f}' for c in rgb)+'\n')
    return count


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cells',nargs='+')
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    tiles=validate(args.cells)
    from tempfile import TemporaryDirectory
    need(not args.out.exists(),'Use an unused output path')
    with TemporaryDirectory(dir=args.out.parent) as tmp:
        folder=Path(tmp)
        with (folder/'district.obj').open('w') as obj,(folder/'district.mtl').open('w') as mtl:
            count=write_obj(tiles,obj,mtl)
        folder.rename(args.out)
    print(*tiles,count,'exterior triangles')
