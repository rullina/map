"""Cut only the west face of one F01 upright and cap to the retained Q01 post.
Run with BASE MODEL16/P31 [NEW_FOLDER]. Without NEW_FOLDER this is a dry run.
"""
from pathlib import Path
import sys, struct, json, hashlib
import numpy as np
import shapely as sh
from shapely.ops import nearest_points

if not __debug__:
    raise SystemExit("Use Python without -O")
root,pack = (Path(x).resolve() for x in sys.argv[1:3])
sys.path.insert(0,str(root/'tools/District15'))
from common import QUARTERS, checked, read, sha
from geometry import GLB
from probe import load_part

key = 'P31-274846129'
pins = {'.glb':'1eb4219ec6c03be109a27ff7239c00c4891845ff38e3e03976cc3813237cab20',
        '-solid.glb':'1e7b6a693627f19a7d71fbf891fcaedc68cd7480399099f5235aa0e285b26d3c'}
cache = checked(QUARTERS/'q01_static_details.bytes','a3234c146b875af37c3f23a5a8abd1145673b4a7227a9499f2a55392341b3c98')
part, = [m for m in read(QUARTERS/'q01_override.json')['modules'] if m['cache']==cache.name]
assert part['origin_world']==[-1219.,35.626,-356.]
v,groups = load_part(cache)
ix, = [idx for k,_,idx in groups if k=='metal_fence_dark']
post = (v[ix[5546:5556],:3]+part['origin_world']).reshape(-1,3)
angle = np.radians(15.5)
basis = np.array([[np.cos(angle),np.sin(angle)],[-np.sin(angle),np.cos(angle)]])
origin = np.array([-1138.,-288.63])
legacy = sh.MultiPoint(post[:,[0,2]]).convex_hull
# Fit a flat bearing face parallel to the P31 return, leaving 0.4 mm for float conversion.
edge = ((post[:,[0,2]]-origin)@basis.T)[:,0].max()+.0004
assert -4.707<edge< -4.706
def cut(suffix):
    path = checked(pack/(key+suffix),pins[suffix])
    glb = GLB(path)
    j = glb.j
    data = bytearray(glb.blob)
    mesh, = [j['meshes'][o['mesh']] for o in j['nodes'] if o['name'].startswith('F01 ')]
    changes = {}
    for pr in mesh['primitives']:
        mat = j['materials'][pr['material']]['name']
        if mat not in ('P31 Iron','P31 Flash','Collision'):continue
        cap = mat=='P31 Flash'
        k = pr['attributes']['POSITION']
        a = j['accessors'][k]
        view = j['bufferViews'][a['bufferView']]
        assert 'byteStride' not in view and a['componentType']==5126 and a['type']=='VEC3'
        xyz = np.ndarray((a['count'],3),'<f4',data,view['byteOffset']+a.get('byteOffset',0))
        site = xyz[:,[0,2]].astype(float)@basis.T
        west = -4.7235 if cap else -4.714
        ids = (abs(site[:,0]-west)<1e-5)&(abs(site[:,1]-6.553333333333333)<.055)
        assert ids.sum()==12 and len(np.unique(xyz[ids],axis=0))==4
        # Each end of each hard-edged box is represented by 12 split vertices.
        whole = (abs(abs(site[:,0]+4.67)-abs(west+4.67))<1e-5)&(abs(site[:,1]-6.553333333333333)<.055)
        assert whole.sum()==24
        def hull():
            return sh.MultiPoint(xyz[whole][:,[0,2]]+origin).convex_hull
        before = hull()
        assert before.intersection(legacy).area>0
        old = xyz.copy()
        xyz[ids,0] += ((edge-site[ids,0])*basis[0,0]).astype('f4')
        xyz[ids,2] += ((edge-site[ids,0])*basis[0,1]).astype('f4')
        assert np.array_equal(old[~ids],xyz[~ids]) and np.array_equal(old[:,1],xyz[:,1])
        after = hull()
        assert .0002 < after.distance(legacy) < .0006 and after.disjoint(legacy)
        a.update(min=xyz.min(0).tolist(),max=xyz.max(0).tolist())
        changes[mat] = dict(before_xz_m2=before.intersection(legacy).area,after_gap_m=after.distance(legacy),
                            cut_m=float(edge-west),nearest_world_xz=[list(p.coords[0]) for p in nearest_points(legacy,after)])
    assert len(changes)==(1 if 'solid' in suffix else 2)
    raw = json.dumps(j,separators=(',',':')).encode()
    raw += b' '*(-len(raw)%4)
    out = struct.pack('<4sIII4s',b'glTF',2,len(raw)+len(data)+28,len(raw),b'JSON')+raw+struct.pack('<I4s',len(data),b'BIN\0')+data
    return out,dict(sha256=hashlib.sha256(out).hexdigest(),changes=changes)

if __name__=='__main__':
    products = {key+s:cut(s) for s in pins}
    if len(sys.argv)==4:
        dst = Path(sys.argv[3])
        dst.mkdir(exist_ok=False)
        for name,(payload,_) in products.items():
            (dst/name).write_bytes(payload)
        (dst/'placement.json').write_bytes(checked(pack/'placement.json','c23bc8db392fa255070f7a100a327d4ece70ad81fefb2a3abdf826bbff86803d').read_bytes())
    print(json.dumps({k:r for k,(_,r) in products.items()},indent=2))
