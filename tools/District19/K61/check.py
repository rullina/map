"""Read-only replay of the pinned K61 placement, indexed geometry and roof probes."""
import argparse
import sys
from pathlib import Path

import numpy as np

p = argparse.ArgumentParser()
p.add_argument("base", type=Path)
p.add_argument("source", type=Path)
p.add_argument("--check", required=True, type=Path)
args = p.parse_args()
if not __debug__:
    raise RuntimeError("Use normal Python with assertions")
sys.path[:0] = [str(args.base/"tools"/d) for d in ("District15","District16")]
from common import sha, read, QUARTERS
from geometry import GLB
from check_parcels import eye_height

r = read(args.check)
for key, digest in r["sha256"].items():
    file = args.source.parent/key[8:] if key.startswith("Model16/") else args.base/key
    assert sha(file)==digest, key
item, = read(args.source/"placement.json")["objects"]
view = r["inspection"]
assert item["replace"]==["274846215"] and item["yaw"]==0 and item["epoch"]=="2019-06"
assert item["world_xyz"]==view["world_xyz"] and view["frame"]==1 and view["replaces"]==274846215
assert abs(eye_height(read(QUARTERS/"district.json"),view["front_eye"])-1.72)<1e-8

def hit(tris, start, direction):
    a,b,c = tris.transpose(1,0,2)
    u,v = b-a,c-a
    p = np.cross(direction,v)
    q = np.cross(start-a,u)
    def dot(a,b):
        return (a*b).sum(1)
    det = dot(p,u)
    with np.errstate(divide="ignore", invalid="ignore"):
        x,y,t = dot(p,start-a)/det,dot(q,direction)/det,dot(q,v)/det
        valid = (det>1e-12)&(x>=0)&(y>=0)&(x+y<=1)&(t>=0)
    return start + direction*t[valid].min()


roof = r["downward_probes"]["61_2019-06"]
for key,label in [("glb","visual"),("collision","solid")]:
    parts = []
    for _,v,i in GLB(args.source/item[key]).meshes(collision_only=True):
        t = v["pos"][i].astype(float)
        n = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        assert (np.einsum("ij,ikj->ik",n,v["norm"][i])>0).all()
        parts.append(t+item["world_xyz"])
    tri = np.concatenate(parts)
    assert len(tri)==r[key]["triangles"]
    xyz = hit(tri,np.array(roof["start"]),np.array([0.,-1.,0.]))
    np.testing.assert_allclose(xyz,roof[label]["xyz"],atol=1e-8,rtol=0)
for ray in r["closed_probes"].values():
    a = np.array(ray["start"])
    np.testing.assert_allclose(hit(tri,a,np.array(ray["end"])-a),ray["hit"],atol=1e-8,rtol=0)
print("PASS K61 pins, pose, normals, roof and closed contacts")
