"""Offline TVD1 tree/leader replay. Read only. Units: metres, zero-based IDs."""
from collections import Counter
import hashlib
import json
import struct

import numpy as np

import growth
import trees
from test_pollards import winding


def packed():
    raw = (trees.DATA / "Park-trees.bytes").read_bytes()
    info = json.loads((trees.DATA / "Park-trees.json").read_bytes())
    assert hashlib.sha256(raw).hexdigest() == info["sha256"]
    assert struct.unpack_from("<4sIII", raw) == (b"TVD1", 355709, 798162, 4)
    v = np.frombuffer(raw, trees.LAYOUT, 355709, 16)
    ix = np.frombuffer(raw, "<u4", offset=16+v.nbytes).reshape(-1, 3)
    sizes = np.array([m["indices"] for m in info["materials"]]) // 3
    assert len(ix) == sizes.sum() == 266054
    assert (sizes*3).tolist() == [15672,207114,558144,17232]
    return v, np.split(ix, sizes.cumsum()[:-1])


def inventory(v, groups):
    cursor, starts = 0, [0]*4
    for row, base in trees.records():
        name = row[0]
        src, batches = trees.specimen(row, base)
        assert src.tobytes() == v[cursor:cursor+len(src)].tobytes(), name
        actual = []
        for i, faces in enumerate(batches):
            part = np.empty_like(faces)
            # Independent reconstruction of each axis from the two render batches.
            mask = np.zeros(len(faces), dtype=bool)
            if i == 0 and name[0] in "WE":
                mask.reshape(-1,352)[:, :320] = True
            for slot, selected in ((i, ~mask), (3, mask)):
                end = starts[slot] + int(selected.sum())
                part[selected] = groups[slot][starts[slot]:end]
                starts[slot] = end
            assert np.array_equal(part, faces+cursor), name
            actual.append(part)
        n = len(growth.FORKS.get(name, ()))+1
        m = growth.HABIT[name][0]
        stems = actual[0].reshape(n, 352, 3)
        limbs = actual[1][:m*68].reshape(m, 68, 3)
        twigs = actual[1][m*68:m*188].reshape(m, 6, 20, 3)
        cuts = actual[1][m*188:]
        yield name, (base, stems, limbs, twigs, cuts, row, cursor, actual)
        cursor += len(src)


def dot(a, b):
    return np.einsum("...i,...i->...", a, b)


def pierce(p, q, tri):
    """Moller-Trumbore on paired segments and triangles, in float64."""
    a,b,c = tri.transpose(1,0,2)
    d, e, f = q-p, b-a, c-a
    h, s = np.cross(d, f), np.cross(p-a, e)
    det = dot(e, h)
    inv = np.divide(1., det, out=np.zeros_like(det), where=abs(det)>1e-15)
    u, v, t = dot(p-a,h)*inv, dot(d,s)*inv, dot(f,s)*inv
    ok = (u>=0)&(v>=0)&(u+v<=1)&(t>0)&(t<1)
    return ok, t


def broad(a, b, expand=0.):
    lo, hi = a.min(1), a.max(1)
    bl, bh = b.min(1), b.max(1)
    if (hi.max(0)+expand < bl.min(0)).any() or (bh.max(0)+expand < lo.min(0)).any():
        return [], []
    return np.where(((lo[:,None] <= bh+expand)&(hi[:,None]+expand >= bl)).all(-1))


def cross(a, b):
    i, j = broad(a,b)
    if not len(i):
        return np.empty((0,3)), []
    points, pairs = [], []
    for x,y in ((a[i],b[j]),(b[j],a[i])):
        for k in range(3):
            p,q = x[:,k], x[:,(k+1)%3]
            ok,t = pierce(p,q,y)
            points.append(p[ok]+t[ok,None]*(q[ok]-p[ok]))
            pairs.extend(zip(i[ok],j[ok]))
    if not pairs:
        return np.empty((0,3)), []
    assert set(Counter(pairs).values()) == {2}, "non-generic intersection"
    order = np.lexsort(np.asarray(pairs).T[::-1])
    return np.concatenate(points)[order], sorted(set(pairs))


def path_of(xyz, ix):
    start = int(ix.min())
    count,sides = (6,6) if len(ix)==68 else (4,3)
    return xyz[start:start+count*sides].reshape(count,sides,3).mean(1)


def heads(xyz,cuts):
    # E2 only: head (11 sides), one lateral stub (6 sides), second head.
    if len(cuts):
        assert len(cuts)==280
        return [xyz[cuts[:110]], xyz[cuts[170:]]]
    return []


def exposed_length(path, stem, masks):
    """Clip each centre segment at real face crossings, classify open spans."""
    length = 0.
    for p,q in zip(path,path[1:]):
        bounds = [0.,1.]
        for mesh in [stem,*masks]:
            ok,t = pierce(np.broadcast_to(p,(len(mesh),3)),np.broadcast_to(q,(len(mesh),3)),mesh)
            bounds.extend(t[ok])
        t = np.unique(bounds)
        mids = p+(q-p)*((t[1:]+t[:-1])/2)[:,None]
        inside = winding(mids,stem)>.5
        for mask in masks:
            inside &= winding(mids,mask)<.5
        length += np.linalg.norm(q-p)*np.diff(t)[inside].sum()
    return length


def free_pairs(points,masks):
    """Remove segments fully inside one joint or head."""
    segments = points.reshape(-1,2,3)
    keep = np.ones(len(segments),bool)
    for mask in masks:
        inside = (winding(points,mask)>.5).reshape(-1,2)
        i,j = broad(segments,mask)
        if len(i):
            # A segment crossing a shell is not wholly inside that shell.
            ok,t = pierce(segments[i,0],segments[i,1],mask[j])
            crossing = set(i[ok])
        else:
            crossing = set()
        contained = inside.all(axis=1)
        for h in crossing:
            contained[h] = False
        keep &= ~contained
    return int(keep.sum())


def inspect(xyz, data):
    hits = {}
    for name,(base,stems,limbs,twigs,cuts,*_) in data.items():
        for k,limb in enumerate(limbs):
            owner = k%len(stems)
            for s,stem in enumerate(stems):
                if s == owner:
                    continue
                b = xyz[stem]
                for j,ix in enumerate([limb,*twigs[k]], -1):
                    a = xyz[ix]
                    pts, pairs = cross(a,b)
                    if not pairs:
                        # Catch full nesting without a surface crossing.
                        for u,w in ((a,b),(b,a)):
                            if (u.min((0,1))>=w.min((0,1))).all() and (u.max((0,1))<=w.max((0,1))).all():
                                assert winding(u[0,:1],w)[0]<.5, (name,k,j,s,"contained")
                        continue
                    assert len(pts)==2*len(pairs), (name,k,j,s,"ambiguous contact")
                    path = path_of(xyz,ix)
                    key = (name,k,j,s)
                    ends = tuple((winding(path[[0,-1]],b)>.5).astype(int).tolist())
                    if j>=0:
                        hits[key] = (len(pairs), ends)
                        continue
                    masks = [xyz[stems[owner]],*heads(xyz,cuts)]
                    outside = free_pairs(pts,masks)
                    length = exposed_length(path,b,masks)
                    hits[key] = (len(pairs), ends, outside, length)
                    y = pts[:,1]-base[1]
                    print(f"{name} k{k} -> L{s} | {len(pairs)} face pairs | {ends} | "
                          f"raw Y {y.min():.3f}..{y.max():.3f} | exposed pairs "
                          f"{outside}/{len(pairs)} | buried {length*1000:.2f} mm")
    return hits


def test_clearance():
    v, groups = packed()
    records = dict(inventory(v, groups))
    xyz = v["pos"].astype(float)
    assert len(records) == 18
    assert sum((len(stems)-1)*len(limbs) for _, stems, limbs, *_ in records.values()) == 122
    hits = inspect(xyz, records)
    assert hits.keys() == {("E2", 0, -1, 1), ("E2", 1, -1, 0)}, hits
    for count, ends, exposed, depth in hits.values():
        assert count and ends == (1, 0) and exposed == 0 and depth < 1e-6

    attachments = 0
    for label, (_, stems, limbs, twigs, *_) in records.items():
        for k, limb in enumerate(limbs):
            assert cross(xyz[limb], xyz[stems[k % len(stems)]])[1], (label, k)
            for j, twig in enumerate(twigs[k]):
                assert cross(xyz[limb], xyz[twig])[1], (label, k, j)
                attachments += 1
    assert attachments == 1938
    # The two branches meet their stems inside the fork. The previously
    # visible limb-to-limb crossing must not return outside this contact.
    limbs = records["E2"][2]
    for k in (0, 1):
        for j, other in enumerate(limbs):
            if j != k:
                assert not cross(xyz[limbs[k]], xyz[other])[1], (k, j)
    print("PASS 122 secondary leader checks, 732 shoot checks, 1938 shoot attachments")


if __name__ == "__main__":
    test_clearance()
