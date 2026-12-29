"""E4 twig joints in specimen and the actual Park shoots TVD1 batch. Metres."""
from collections import Counter

import numpy as np

import trees
from test_clearance import cross, inventory, packed, pierce
from test_pollards import winding


def rings(mesh, sides, key):
    """Weld coincident cap copies for the closure check only."""
    _, ids = np.unique(mesh.reshape(-1, 3), axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3)
    edges = Counter(zip(ids.ravel(), np.roll(ids, -1, axis=1).ravel()))
    assert all(a != b and n == edges[b, a] == 1 for (a, b), n in edges.items()), key+" open tube"
    # First triangle of each wall quad holds the lower and upper meridian.
    wall = mesh[:-2*(sides-2):2].reshape(-1, sides, 3, 3)
    return np.concatenate((wall[:, :, 0], wall[-1:, :, 2]))


def joint(parent, axis, twig, j, key):
    wall = rings(twig, 3, key)
    path = wall.mean(1)
    p, q = path[:2]
    # A twig grows out through its own parent's wall. Its flat cut stays buried.
    probes = np.vstack((p, wall[0], q, wall[1]))
    turns = winding(probes, parent)
    assert np.allclose(turns[:4], 1), key+" exposed base"
    assert np.allclose(turns[4:], 0), key+" buried second ring"
    _, pairs = cross(twig, parent)
    assert pairs and all(t < 6 and f < 60 for t, f in pairs), key+" contact outside first strip"

    # Check the expected finite centreline span independently of surface contact.
    i = 2+j//2
    a, b = axis[i:i+2]
    d = b-a
    u = (p-a) @ d / (d @ d)
    offset = np.linalg.norm(p-(a+u*d))
    # The E4 local float32 coordinates have a maximum spacing of 3.82 micrometres.
    assert .02 <= u <= .98 and offset < 5e-6, key+" wrong parent span"
    assert (np.diff(np.linalg.norm(wall-path[:, None], axis=-1), axis=0) < 0).all(), key+" taper"

    # An oblique shoot can emerge on the next span (E4 k5 j1).
    hit, t = pierce(np.broadcast_to(p, (68, 3)), np.broadcast_to(q, (68, 3)), parent)
    assert hit.sum() == 1 and hit[:60].any(), key+" expected one side exit"
    return offset, t[hit].item()*np.linalg.norm(q-p)


def negative_controls(parent, axis, xyz, faces):
    """Change only k13 j5, including the separate cap vertices."""
    key = "E4 k13 j5"
    ids, local = np.unique(faces, return_inverse=True)
    local = local.reshape(20, 3)
    v = xyz[ids]
    p, tip = v[local[-2:]].mean(1)

    def rounded(positions):
        return positions.astype("<f4").astype(float)

    def reject(changed, reason):
        with np.testing.assert_raises_regex(AssertionError, key+" "+reason):
            joint(parent, axis, changed[local], 5, key)

    # A fully detached terminal twig, then one touching only by its distal strip.
    loose = v.copy()
    loose[:, 0] += parent[:, :, 0].max()-v[:, 0].min()+.01
    loose = rounded(loose)
    assert not cross(loose[local], parent)[1]
    reject(loose, "exposed base")
    reverse = rounded(v+(p-tip))
    pairs = cross(reverse[local], parent)[1]
    assert pairs and all(12 <= t < 18 for t, _ in pairs)
    reject(reverse, "exposed base")

    # The original centre and the first-strip intersection can both survive
    # an oversized cap. Move all three root corners and their wall copies.
    wide = v.copy()
    rim = np.r_[local[:6:2, 0], local[-2]]
    wide[rim] = p+2*(v[rim]-p)
    wide = rounded(wide)
    assert np.linalg.norm(wide[local[-2]].mean(0)-p) < 5e-6
    assert cross(wide[local[:6]], parent)[1]
    reject(wide, "exposed base")

    # A sound joint on the preceding span still violates its authored origin.
    misplaced = v+((axis[3]+axis[4])*.5-p)
    reject(rounded(misplaced), "wrong parent span")

    gap = v.copy()
    gap[local[-1]] += .01*trees.unit(tip-p)
    reject(rounded(gap), "open tube")


def check(stage, xyz, limbs, twigs):
    assert limbs.shape == (17, 68, 3) and twigs.shape == (17, 6, 20, 3)
    results = []
    for k, limb in enumerate(limbs):
        parent = xyz[limb]
        axis = rings(parent, 6, f"E4 k{k}").mean(1)
        for j, faces in enumerate(twigs[k]):
            results.append(joint(parent, axis, xyz[faces], j, f"E4 k{k} j{j}"))
        if k == 13:
            negative_controls(parent, axis, xyz, twigs[k, 5])
    offset, distance = np.asarray(results).T*1000
    print(f"E4 {stage}: {len(results)} buried bases, 5 rejected mutations, "
          f"max axis error {offset.max():.6f} mm, exits {distance.min():.3f}..{distance.max():.3f} mm")
    return results


def test_e4_twigs():
    row, base = next((r, b) for r, b in trees.records() if r[0] == "E4")
    vertices, (_, wood, _) = trees.specimen(row, base)
    limbs = wood[:17*68].reshape(17, 68, 3)
    twigs = wood[17*68:17*188].reshape(17, 6, 20, 3)
    before = check("specimen", vertices["pos"].astype(float), limbs, twigs)

    # inventory verifies source bytes and rebased indices against the decoded batches.
    vertices, groups = packed()
    data = next(data for label, data in inventory(vertices, groups) if label == "E4")
    after = check("TVD1", vertices["pos"].astype(float), data[2], data[3])
    np.testing.assert_array_equal(before, after)


if __name__ == "__main__":
    test_e4_twigs()
