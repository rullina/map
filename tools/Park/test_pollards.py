"""Check the packed Park tree batches without calling the cut-placement helpers."""
from collections import Counter

import numpy as np

import trees


def components(faces):
    """Propagate the lowest vertex index through each connected set of faces."""
    labels = np.arange(faces.max()+1)
    while True:
        group = labels[faces]
        lowest = group.min(axis=1)
        if np.all(group == lowest[:, None]):
            break
        np.minimum.at(labels, faces, lowest[:, None])
    order = np.argsort(lowest)
    return np.split(order, np.flatnonzero(np.diff(lowest[order]))+1)


def winding(points, triangles):
    """Signed solid angle in turns of 4 pi. An outward shell gives +1 inside."""
    a, b, c = (triangles[None] - points[:, None, None]).transpose(2, 0, 1, 3)

    def dot(x, y):
        return (x*y).sum(-1)

    la, lb, lc = (np.linalg.norm(x, axis=-1) for x in (a, b, c))
    den = la*lb*lc + dot(a, b)*lc + dot(b, c)*la + dot(c, a)*lb
    return np.arctan2(dot(a, np.cross(b, c)), den).sum(-1) / (2*np.pi)


def check_shell(label, vertices, faces):
    edges = Counter(zip(faces.ravel(), np.roll(faces, -1, axis=1).ravel()))
    assert all(n == edges[b, a] == 1 for (a, b), n in edges.items()), label+' open cut'
    a, b, c = vertices['pos'][faces].astype(float).transpose(1, 0, 2)
    normal = np.cross(b-a, c-a)
    assert ((a-a.mean(0))*normal).sum() > 0, label+' inverted shell'
    assert ((normal[:, None]*vertices['normal'][faces]).sum(-1) > 0).all(), label+' winding'


def check_tree(label, vertices, batches, totals):
    bark, shoots, _ = batches
    xyz = vertices['pos'].astype(float)
    # Branch tubes split the cap indices from their walls. The old cuts are
    # indexed closed spheres, with five rings and two final fan centres.
    cuts = []
    for indices in components(shoots):
        ids = np.unique(shoots[indices])
        if len(indices) == 2*len(ids)-4:
            cuts.append((indices, ids))
    if label[0] not in 'WE':
        assert not cuts, label+' unexpected cut'
        totals['uncut'] += 1
        return

    # Each bark cap is an independent 16-sided fan. Only the top faces up.
    tops = []
    for indices in components(bark):
        if len(indices) == 16:
            cap = bark[indices]
            a, b, c = xyz[cap].transpose(1, 0, 2)
            if np.cross(b-a, c-a)[:, 1].sum() > 0:
                tops.append(xyz[np.unique(cap)])
    assert len(tops) == (2 if label in ('E1', 'E2') else 1), label+' leader count'
    covered = np.zeros(len(tops), dtype=int)
    stem = xyz[bark]
    for indices, ids in cuts:
        faces = shoots[indices]
        check_shell(label, vertices, faces)
        butt, pith = ids[-2:]
        root = xyz[np.unique(faces[(faces == butt).any(1)])]
        rim = xyz[np.unique(faces[(faces == pith).any(1)])]
        assert len(root) == len(rim) and len(rim) in (7, 12), label+' cut fans'
        axis = xyz[pith] - xyz[butt]
        probes = np.vstack((root, root+.02*axis/np.linalg.norm(axis)))
        assert np.allclose(winding(probes, stem), 1), label+' loose joint'
        assert np.allclose(winding(rim, stem), 0), label+' buried scar'
        if len(rim) == 12:
            hits = winding(np.vstack(tops), xyz[faces]).reshape(len(tops), 17)
            contained = np.isclose(hits, 1).all(1)
            assert contained.sum() == 1, label+' exposed stem cap'
            covered += contained
            # Regrowth can touch the outer callus. Keep the pith clear.
            rim = .65*xyz[pith] + .35*rim
            totals.update(heads=1, inner=len(rim))
        else:
            totals.update(stubs=1, side=len(rim))
        others = xyz[np.delete(shoots, indices, axis=0)]
        assert np.allclose(winding(rim, others), 0), label+' obstructed cut'
        totals.update(embedded=len(root), triangles=len(faces))
    assert (covered == 1).all(), label+' missing or duplicate head'
    totals['covered'] += sum(map(len, tops))


def test_pollards():
    totals = Counter()
    for row, base in trees.records():
        check_tree(row[0], *trees.specimen(row, base), totals)
    assert totals == dict(heads=13, stubs=21, covered=221, embedded=303,
                          inner=156, side=147, triangles=2690, uncut=7), totals
    print(dict(totals))


if __name__ == '__main__':
    test_pollards()
