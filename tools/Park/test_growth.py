"""Replay the authored shapes against the actual park cache and route widths."""
import json
import numpy as np
from shapely.geometry import LineString, MultiPoint

from growth import HABIT, FORKS
from root_collars import PROFILES, collars
from trees import DATA, LAYOUT, NAME, ORIGIN, PLAN, grass_tufts, height, records, specimen


def test_park():
    raw = (DATA/(NAME+".bytes")).read_bytes()
    info = json.loads((DATA/(NAME+".json")).read_bytes())
    packed = np.frombuffer(raw, LAYOUT, info["vertices"], 16)
    routes = [LineString(w["xz"]).buffer(w["width"]/2)
              for cell in ("Q16","Q17") for w in PLAN[cell] if "width" in w]
    assert set(PROFILES) == set(HABIT) and len(set(HABIT.values())) == 18
    cursor = stems = roots = 0
    root_batches = []
    for row, base in records():
        name, _, _, _, h = row[:5]
        v, batches = specimen(row, base)
        assert np.array_equal(v, packed[cursor:cursor+len(v)]), name
        cursor += len(v)
        axes = len(FORKS.get(name, ()))+1
        stems += axes
        bark = v[:axes*(11*17+34)].reshape(axes,-1)
        assert max(batches[0].ravel()) == bark.size-1
        for axis in bark:
            rings = axis[:11*17].reshape(-1,17)
            assert np.allclose(rings["pos"][:,0],rings["pos"][:,-1],atol=1.e-5)
            assert np.array_equal(rings["normal"][:,0],rings["normal"][:,-1])
            assert np.all(np.diff(rings["uv"][:,0,1])>0) and rings["uv"][:,:,1].max()<1
        assert .90*h < v["pos"][:,1].max()-base[1] < 1.06*h
        for lobe in collars(row,base,v,ORIGIN,height):
            batch = np.array(list(lobe.vertices),dtype=LAYOUT)
            root_batches.append(batch)
            world = batch["pos"][:20]+ORIGIN
            y = [height(x,z,"Q17" if z < -806 else "Q16") for x,_,z in world]
            rise = (world[:,1]-y).reshape(4,5)
            assert np.max(rise[3]) < -.008 and rise[1,2] > .03
            assert np.max(rise[:,[0,-1]]) < -.021
            outline = MultiPoint(world[:,::2]).convex_hull
            assert min(outline.distance(r) for r in routes) > .36
            roots += 1
    r = np.concatenate(root_batches)
    assert np.array_equal(r,packed[cursor:cursor+len(r)])
    cursor += len(r)
    assert len(grass_tufts(ORIGIN,LAYOUT)[0]) == 0
    blades, ix = grass_tufts(ORIGIN,LAYOUT,model_preview=True)
    assert np.array_equal(blades,packed[cursor:cursor+len(blades)])
    fringe = packed[cursor+len(blades):]
    assert len(fringe) == 485*24
    facing = blades[ix].reshape(-1,2,3)
    assert np.array_equal(facing["pos"][:,0],facing["pos"][:,1,::-1])
    assert np.array_equal(facing["normal"][:,0],-facing["normal"][:,1,::-1])
    assert (stems,roots,len(blades)//24) == (24,70,218)
    print("PASS 18 distinct habits, 24 bark seams, 70 graded roots, 218 path tufts, 485 by roots")


if __name__ == "__main__":
    test_park()
