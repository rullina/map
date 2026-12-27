"""Check the Gate plaque in Q01M and the parking study. No generation on import."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

import numpy as np
import shapely as sh

ROOT = Path(__file__).resolve().parents[3]
ASSET = Path(__file__).resolve().with_name("letters.obj")
ORIGIN = [-1219., 35., -356.]
ENTRANCE = np.array([-1225.38, -330.69])
GROUND = 35.999237048905165
U = np.array([.96267927, .27064483])
OUT = np.array([-U[1], U[0]])
EYE = np.array([-1228.13, 38.49, -329.11])
TARGET = np.array([-1227.30, 37.97, -331.01])
EPS = .00004


def require(condition, message):
    if not condition:
        raise ValueError(message)


def local(xyz):
    offset = xyz[..., ::2] - ENTRANCE
    return np.stack((offset @ U + 1.94, xyz[..., 1] - GROUND, offset @ OUT), axis=-1)


def project(xyz):
    # LookAt, then the horizontal URP reflection in TavdaMapView.
    forward = TARGET - EYE
    forward /= np.linalg.norm(forward)
    right = np.cross([0., 1., 0.], forward)
    right /= np.linalg.norm(right)
    up = np.cross(forward, right)
    delta = xyz - EYE
    scale = (450 / np.tan(np.deg2rad(18))) / (delta @ forward)
    return np.stack((800 - scale*(delta @ right), 450 - scale*(delta @ up)), axis=-1)


def obj_triangles():
    verts, faces = [], []
    for line in ASSET.read_text(encoding="ascii").splitlines():
        if line.startswith("v "):
            verts.append([float(v) for v in line.split()[1:]])
        if line.startswith("f "):
            faces.append([int(i)-1 for i in line.split()[1:]])
    return np.array(verts)[faces]


def check_body(panel):
    board = local(panel)
    require(np.allclose([board.min((0,1)), board.max((0,1))],
                        [[-.4,1.67,.065],[.4,2.28,.195]], rtol=0, atol=EPS), "Plaque body moved")
    xy = project(panel[np.abs(board[...,2]-.195) < EPS])
    # Front corners from the District 19 Gate pose, in reflected display pixels.
    for target in ((524,251),(1053,244),(543,642),(1036,617)):
        require(np.linalg.norm(xy-target, axis=1).min() < 1, "Gate corner registration")


def check_gold(world, normals):
    xyz = local(world)
    z = xyz[...,2]
    trim = np.all((z >= .199-EPS) & (z <= .205+EPS), axis=1)
    require(trim.sum() == 20, "Trim count")
    for base in (1.715, 2.235):
        bar = xyz[trim & (abs(xyz[:,:,1].mean(1)-base-.0055) < .006)]
        require(len(bar)==10 and np.allclose([bar.min((0,1)),bar.max((0,1))],
                [[-.385,base,.199],[.385,base+.011,.205]], rtol=0, atol=EPS), "Trim moved")
    front = np.all(abs(z-.208) < EPS, axis=1)
    sides = ~(front | trim)
    require(front.any() and sides.any() and np.all(abs(z[sides].min(1)-.1945) < EPS)
            and np.all(abs(z[sides].max(1)-.208) < EPS), "Missing return or wrong letter plane")
    a,b,c = world.transpose(1,0,2)
    cross = np.cross(b-a,c-a)
    length = np.linalg.norm(cross,axis=1)
    require(length.min() > 1e-6 and (np.sum(cross[:,None,:]*normals,axis=2) > .999*length[:,None]).all(),
            "Degenerate triangle or wrong stored normals")
    require(np.all(cross[front,::2] @ OUT > .999*length[front]), "Reversed print")
    # Every visible edge must have exactly one opposite, including inside counters.
    edges = Counter()
    for tri in xyz[~trim]:
        for p,q in zip(tri,tri[[1,2,0]]):
            if max(p[2],q[2]) > .195:
                edges[tuple(p),tuple(q)] += 1
    require(all(n==1 and edges[q,p]==1 for (p,q),n in edges.items()), "Open or overlapping stroke")
    faces = sh.polygons(xyz[front,:,:2])
    ink = sh.union_all(faces)
    require(abs(ink.area-sh.area(faces).sum()) < 1e-10, "Coplanar overlap")
    parts = list(sh.get_parts(ink))
    require(len(parts)==15 and sum(len(p.interiors) for p in parts)==4, "Counter or letter loss")
    screen = project(world[front])
    require(not sh.is_ccw(sh.linearrings(screen)).any(), "Gate reflection reversed")
    # Match the reviewed local geometry independently of the live outline generator.
    reference = obj_triangles()
    require(xyz[~trim].shape == reference.shape and np.allclose(xyz[~trim],reference,rtol=0,atol=EPS),
            "Unexpected label shape, order or mounting")
    gaps = []
    for bottom,width,height,text in ((1.997,.674,.147,"ШКОЛА 1"),(1.80,.686,.105,"ПУШКИНА 29")):
        line = sorted([p for p in parts if abs(p.bounds[1]-bottom)<EPS],key=lambda p:p.bounds[0])
        require(len(line)==len(text)-1, "Line count")
        last = None
        for index,char in enumerate(text):
            if char == " ":
                continue
            step = width/(len(text)*6-1)
            left = -width/2 + 6*index*step
            x0,x1 = (1,4) if char=="1" else (0,5)
            poly = line.pop(0)
            require(np.allclose(poly.bounds,[left+x0*step,bottom,left+x1*step,bottom+height],
                                rtol=0,atol=EPS), "Letter moved")
            require(len(poly.interiors)==int(char in "ОА9"), "Wrong counter")
            select = (abs(xyz[front,:,1].mean(1)-bottom-height/2)<height/2) & (
                      abs(xyz[front,:,0].mean(1)-left-2.5*step)<2.5*step)
            view = screen[select,:,0]
            if last is not None:
                gaps.append(view.min()-last)
            last = view.max()
    require(min(gaps)>2, "Gate letters overlap")
    print(f"PASS 15 glyphs, 4 counters, {front.sum()} fronts, {sides.sum()} sides, min Gate gap {min(gaps):.2f} px")


def check_parking(details, v, groups, load_part, write_part, sync):
    path = details/"parking-clear.bytes"
    index = details/"index.json"
    raw = index.read_bytes()
    item, = [p for p in json.loads(raw)["parts"] if p["file"] == path.name]
    require((item["target"],item["mode"],item["origin"],item["solid"]) ==
            ("Q01/q01_optional","parking",ORIGIN,True), "Unexpected parking study")
    keep = [(n,r,t) for n,r,t in groups if not n.startswith("car_")]
    old,rest = load_part(path)
    for (n,r,t),(k,c,f) in zip(keep,rest,strict=True):
        require((n,r)==(k,c), "Different parking materials")
        require((sync and n=="print_gold") or np.array_equal(v[t],old[f]), f"Parking differs at {n}")
    if sync:
        # Same compaction as tools/District15/masks.py. Preserve all other index bytes.
        used = np.unique(np.concatenate([t.ravel() for _,_,t in keep]))
        dense = [(n,r,np.searchsorted(used,t)) for n,r,t in keep]
        block, = re.findall(rb'\{[^{}]*"file"\s*:\s*"parking-clear\.bytes"[^{}]*\}',raw)
        updated = block
        for key,value in (("vertices",len(used)),("triangles",sum(len(t) for _,_,t in dense))):
            updated,count = re.subn(rb'("'+key.encode()+rb'"\s*:\s*)\d+',lambda m:m[1]+str(value).encode(),updated)
            require(count==1, "Parking index format")
        write_part(path,v[used],dense)
        index.write_bytes(raw.replace(block,updated))
        return check_parking(details,v,groups,load_part,write_part,False)
    require(item["vertices"]==len(old) and item["triangles"]==sum(len(t) for _,_,t in rest), "Parking totals")
    print(f"PASS parking {len(old)} vertices, {item['triangles']} triangles, all retained faces match")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--sync-parking",action="store_true",help="HQ only. Refresh the parking residual and its two counts.")
    args = parser.parse_args()
    root = args.root.resolve()
    sys.path.insert(0,str(root/"tools/District15"))
    from probe import load_part,write_part
    q = root/"Assets/StreamingAssets/quarters"
    modules = json.loads((q/"q01_override.json").read_bytes())["modules"]
    for cache,key in (("q01_g1_school1.bytes","sign_bordeaux"),("q01_optional.bytes","print_gold")):
        meta, = [m for m in modules if m["cache"]==cache]
        v,groups = load_part(q/cache)
        require(len(v)==meta["vertices"] and sum(len(t) for _,_,t in groups)==meta["triangles"],cache)
        ids, = [t for n,r,t in groups if n==key]
        world = v[ids,:3].astype(float) + meta["origin_world"]
        if key=="sign_bordeaux":
            check_body(world)
        else:
            require(meta["origin_world"]==ORIGIN, "Optional origin")
            check_gold(world,v[ids,3:])
            check_parking(q.parent/"Details",v,groups,load_part,write_part,args.sync_parking)


if __name__ == "__main__":
    main()
