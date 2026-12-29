"""W6 side cuts in the packed Park mesh. Run directly with Python, in metres."""
import unittest

import numpy as np

from test_clearance import broad, inventory, packed
from test_pollards import check_shell, components
from trees import ORIGIN


def side_cuts(vertices, groups):
    _, _, _, _, cuts, _, start, _ = next(
        data for label, data in inventory(vertices, groups) if label == "W6")
    # Measure against the leaning stem, excluding the duplicate bark meridian.
    stem = vertices["pos"][start:start+187].astype(float).reshape(11, 17, 3)[:, :16].mean(1)
    span = np.diff(stem, axis=0)
    parts = [cuts[i] for i in components(cuts - cuts.min())]
    assert sorted(len(f) for f in parts) == [60, 60, 110], "W6 cut inventory"
    stubs = []
    for faces in parts:
        if len(faces) == 110:  # The top head carries live regrowth.
            continue
        ids = np.unique(faces)
        assert len(ids) == 32, "W6 side shell"
        pith = vertices["pos"][ids[-1]].astype(float)
        delta = pith - stem[:-1]
        t = np.clip((span*delta).sum(1)/(span*span).sum(1), 0, 1)
        reach = np.linalg.norm(delta - t[:, None]*span, axis=1).min()
        stubs.append((reach, ids, np.searchsorted(ids, faces)))
    return sorted(stubs, key=lambda stub: stub[0], reverse=True)


def front(stub, faces):
    """Verify the closed shell and the exposed disk, including the rolled lip."""
    check_shell("W6", stub, faces)
    xyz = stub["pos"].astype(float)
    normals = stub["normal"].astype(float)
    np.testing.assert_allclose(np.linalg.norm(normals, axis=1), 1, atol=1e-6)
    # Five six-sided rings, butt hub, eccentric pith. Use the planar butt
    # for the cut direction, independent of the packed normals and cap winding.
    rings = xyz[:30].reshape(5, 6, 3)
    rays = rings[0] - xyz[30]
    axis = np.cross(rays, np.roll(rays, -1, axis=0)).sum(0)
    axis /= np.linalg.norm(axis)
    if axis @ (xyz[31] - xyz[30]) < 0:
        axis = -axis
    disk = faces[(faces >= 12).all(1) & (faces != 30).all(1)]
    cap = (disk == 31).any(1)
    rim = ~cap & (disk >= 18).all(1)
    assert (cap.sum(), rim.sum(), len(disk)) == (6, 12, 30), "W6 fan or rim"
    a, b, c = xyz[disk].transpose(1, 0, 2)
    area = np.cross(b-a, c-a)
    unit = area / np.linalg.norm(area, axis=1, keepdims=True)
    axial = unit @ axis
    # A simple convex outer loop and strictly positive projected faces
    # give a single cover of the disk, including shared edges at the wrap.
    edges = set(zip(disk.ravel(), np.roll(disk, -1, axis=1).ravel()))
    boundary = edges - {(j, i) for i, j in edges}
    loop = np.arange(12, 18)
    assert boundary == set(zip(loop, np.roll(loop, -1))), "W6 disk boundary"
    edge = np.roll(rings[2], -1, axis=0) - rings[2]
    offsets = rings[2][None] - rings[2][:, None]
    assert (np.cross(edge[:, None], offsets) @ axis >= -1e-12).all(), "W6 lip boundary"
    assert (axial > 0).all(), "W6 folded cap or rim"
    inset = (rings[3] - rings[4]) @ axis
    assert (inset > 0).all(), "W6 lost rim relief"
    # The fan and rim must also stay in front of the shell behind the lip.
    depth = (xyz - xyz[30]) @ axis
    back_gap = depth[disk[cap | rim]].min() - max(depth[:18].max(), depth[30])
    assert back_gap > 0, "W6 cap/rim no longer separated from the back wall along the cut axis"
    corner = (unit[:, None] * normals[disk]).sum(2)
    print(f"  cap/rim min axial cos {axial[cap].min():.5f}/{axial[rim].min():.5f}, "
          f"min corner cos {corner.min():.5f}, min lip relief {1000*inset.min():.3f} mm, "
          f"back gap {1000*back_gap:.3f} mm")
    return xyz[disk]


def separation(a, b):
    """Lower bound per triangle pair in metres, including coplanar pairs."""
    ea, eb = (np.roll(t, -1, axis=1) - t for t in (a, b))
    na, nb = (np.cross(e[:, 0], e[:, 1])[:, None] for e in (ea, eb))
    edges = np.cross(ea[:, :, None], eb[:, None]).reshape(-1, 9, 3)
    axes = np.concatenate((na, nb, edges, np.cross(na, ea), np.cross(nb, eb)), axis=1)
    length = np.linalg.norm(axes, axis=2, keepdims=True)
    axes = np.divide(axes, length, out=np.zeros_like(axes), where=length > 0)
    pa, pb = ((t - a[:, :1]) @ axes.transpose(0, 2, 1) for t in (a, b))
    return np.maximum(pa.min(1)-pb.max(1), pb.min(1)-pa.max(1)).max(1)


def clearance(disk, other):
    # Bound search cost. Any skipped pair has at least this much separation
    # on a world axis. Two world float32 steps flag geometric near-coincidence.
    margin = .05
    eps = 2 * np.spacing(np.float32(np.abs(disk + ORIGIN).max()))
    lo, hi = disk.min((0, 1)), disk.max((0, 1))
    near = ((other.max(1) >= lo-margin) & (other.min(1) <= hi+margin)).all(1)
    other = other[near].astype(float, copy=False)
    if not len(other):
        return margin
    i, j = broad(disk, other, margin)
    gap = separation(disk[i], other[j]).min(initial=margin)
    assert gap > eps, f"W6 cap/rim overlap or near contact ({gap*1000:.4f} mm)"
    return gap


class TestW6Cap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        vertices, groups = packed()
        cls.cuts = side_cuts(vertices, groups)
        cls.vertices = vertices
        cls.faces = np.concatenate(groups)

    def test_packed(self):
        for reach, ids, faces in self.cuts:
            with self.subTest(pith=int(ids[-1])):
                print(f"W6 pith {ids[-1]}, stem distance {1000*reach:.3f} mm")
                disk = front(self.vertices[ids], faces)
                # Exclude only this shell. Check every render batch, including
                # leaf cards at full extent, without alpha or camera assumptions.
                own = np.isin(self.faces, ids).any(1)
                self.assertEqual(own.sum(), len(faces))
                tri = self.vertices["pos"][self.faces[~own]]
                gap = clearance(disk, tri)
                print(f"  external separation >= {gap*1000:.3f} mm")

    def test_bad_shell(self):
        _, ids, faces = self.cuts[0]
        stub = self.vertices[ids]
        fan = np.flatnonzero((faces == 31).any(1))[0]
        rim = np.flatnonzero((faces >= 18).all(1) & (faces < 30).all(1))[0]
        with self.assertRaisesRegex(AssertionError, "open cut"):
            front(stub, np.delete(faces, rim, axis=0))
        flipped = faces.copy()
        flipped[fan] = flipped[fan, ::-1]
        with self.assertRaisesRegex(AssertionError, "open cut"):
            front(stub, flipped)
        # Reversing both faces and normals preserves local agreement and
        # directed edge pairing. The signed volume must still reject it.
        inside_out = stub.copy()
        inside_out["normal"] *= -1
        with self.assertRaisesRegex(AssertionError, "inverted shell"):
            front(inside_out, faces[:, ::-1])
        stub["normal"][24] *= -1
        with self.assertRaisesRegex(AssertionError, "winding"):
            front(stub, faces)

    def test_lost_relief(self):
        _, ids, faces = self.cuts[0]
        stub = self.vertices[ids]
        outward = stub["pos"][31] - stub["pos"][30]
        stub["pos"][26] += .003*outward/np.linalg.norm(outward)
        with self.assertRaisesRegex(AssertionError, "lost rim relief"):
            front(stub, faces)

    def test_overlap(self):
        _, ids, faces = self.cuts[0]
        cap = self.vertices["pos"][ids][faces[(faces == 31).any(1)]].astype(float)
        a, b, c = cap[0]
        n = np.cross(b-a, c-a)
        n /= np.linalg.norm(n)
        patch = (.5*cap[:1] + .5*cap[:1].mean(1))[:, ::-1]
        for distance in (0, .00005):
            with self.assertRaisesRegex(AssertionError, "overlap"):
                clearance(cap, patch + distance*n)
        with self.assertRaisesRegex(AssertionError, "overlap"):
            clearance(cap, patch + np.array([[-.001], [.001], [.001]])*n)
        self.assertGreater(clearance(cap, patch + .001*n), .0009)


if __name__ == "__main__":
    unittest.main()
