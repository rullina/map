"""W5 shaft seam in the packed Park frontage. No bake or Unity required."""
import json
import unittest

import numpy as np

from test_clearance import packed
from test_pollards import components
from trees import DATA, HERE, bark_map, require, unit


def packed_w5():
    vertices, groups = packed()  # TVD1 header, SHA-256 and four index ranges
    info = json.loads((DATA / "Park-trees.json").read_bytes())
    material = info["materials"][3]
    require(material["name"] == "Park frontage" and
            (material["albedo"], material["normal"]) == bark_map.TEXTURES,
            "W5 frontage material")
    rows = json.loads((HERE / "crowns.json").read_bytes())["frontage"]
    row, = (r for r in rows if r[0] == "W5")
    # Identify the wall by its R1 centre, independently of UVs and tree order.
    # Caps and root lobes are separate components.
    matches = []
    for part in components(groups[3]):
        if len(part) != 10*16*2:
            continue
        faces = groups[3][np.sort(part)].astype(np.intp)
        first = faces.min()
        wall = vertices[first:first+11*17].reshape(11, 17)
        centre = wall["pos"][1, :16].mean(axis=0, dtype=float) + info["origin"]
        if np.allclose(centre[::2], row[1:3], rtol=0, atol=1e-5):
            matches.append((wall, (faces-first).reshape(10, 16, 2, 3)))
    require(len(matches) == 1, "expected one W5 wall")
    return matches[0]


def check_frames(wall, faces):
    """FieldSurface.Daylight cotangents from oriented triangle edges in place of ddx/ddy."""
    # Each upward edge has a triangle on either side. Sector 0 is the UV split.
    pair = np.stack((faces[4:, :, 0], np.roll(faces[4:, :, 1], 1, axis=1)), axis=2)
    tri = wall.ravel()[pair]
    p, q, r = np.moveaxis(tri["pos"].astype(float), -2, 0)
    x, y, z = np.moveaxis(tri["uv"].astype(float), -2, 0)
    du, dv = y-x, z-x
    require(np.all(du[..., 0]*dv[..., 1] > du[..., 1]*dv[..., 0]), "folded W5 UV")
    # The first corner is the lower endpoint in both triangles. The upper
    # endpoint is the third corner on the right and the second on the left.
    normals = tri["normal"].astype(float)
    low = normals[..., 0, :]
    high = np.stack((normals[:, :, 0, 2], normals[:, :, 1, 1]), axis=2)
    for f in (0, .5, 1):
        n = unit((1-f)*low + f*high)
        a, b = np.cross(r-p, n), np.cross(n, q-p)
        t = a*du[..., :1] + b*dv[..., :1]
        v = a*du[..., 1:] + b*dv[..., 1:]
        require(np.all((np.cross(t, v)*n).sum(-1) > 0), "W5 tangent handedness")
        scale = np.maximum(np.linalg.norm(t, axis=-1), np.linalg.norm(v, axis=-1))
        t, v = t/scale[..., None], v/scale[..., None]
        np.testing.assert_allclose(t[:, 0, 0], t[:, 0, 1], rtol=0, atol=1e-7,
                                   err_msg="W5 U tangent split")
        # Taper and facets change V response even along unsplit edges.
        jump = np.linalg.norm(v[:, :, 0] - v[:, :, 1], axis=-1)
        require(jump[:, 0].max() <= jump[:, 1:].max() + 1e-7, "W5 V frame outlier")


def check_wall(wall, faces):
    # R4 starts the shaft. Include R3-R4 faces only for the R4 normal.
    ids = np.arange(11*17).reshape(11, 17)
    expected = ids[3:-1, :-1, None, None] + [[0, 1, 17], [1, 18, 17]]
    require(np.array_equal(faces[3:], expected), "W5 wall topology")
    shaft = wall[4:]
    for field in ("pos", "normal", "color"):
        require(np.array_equal(shaft[field][:, 0], shaft[field][:, -1]), "W5 seam "+field)
    pos = shaft["pos"][:, :16].astype(float)
    require(len(np.unique(pos.reshape(-1, 3), axis=0)) == 7*16, "collapsed W5 shaft")

    u, v = shaft["uv"].astype(float).transpose(2, 0, 1)
    # W5 strip C, phase 11/16. Repeat at sampling only, never before interpolation.
    require(np.array_equal(u[:, 0] % 1, u[:, -1] % 1), "W5 U modulo")
    require(np.all(u[:, -1]-u[:, 0] == 1), "W5 U turn")
    require(np.all(u == (11+np.arange(17))/16), "W5 U progression")
    require(np.all(v == v[:, :1]) and np.all(np.diff(v[:, 0]) > 0) and
            2784/4096 < v.min() < v.max() < 1, "W5 V strip")

    # Weld only the split meridian for the area-weighted geometric normal.
    # Hard cap rims share positions at R10 but contribute no wall faces.
    triangles = faces[3:].reshape(-1, 3)
    a, b, c = wall["pos"].reshape(-1, 3)[triangles].astype(float).transpose(1, 0, 2)
    area = np.cross(b-a, c-a)
    ring, sector = np.divmod(triangles, 17)
    welded = (ring-3)*16 + sector%16
    sums = np.zeros((8*16, 3))
    np.add.at(sums, welded, area[:, None])
    normals = sums.reshape(8, 16, 3)[1:]
    radial = pos - pos.mean(axis=1, keepdims=True)
    require(np.all((normals*radial).sum(-1) > 0), "degenerate or inward W5 normal")
    np.testing.assert_allclose(shaft["normal"][:, :16], unit(normals), rtol=0,
                               atol=np.finfo("f4").eps, err_msg="W5 physical normal")
    check_frames(wall, faces)


class TestW5Bark(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wall, cls.faces = packed_w5()

    def test_packed_seam(self):
        check_wall(self.wall, self.faces)

    def test_one_displaced_uv(self):
        for sector, axis, delta, reason in (
                (16, 0, 1/768, "U modulo"), (16, 0, 1, "U turn"), (16, 0, -1, "U turn"),
                (15, 0, 1/768, "U progression"), (0, 1, 1/4096, "V strip")):
            with self.subTest(reason=reason, delta=delta):
                trial = self.wall.copy()
                trial["uv"][7, sector, axis] += delta
                with self.assertRaisesRegex(ValueError, reason):
                    check_wall(trial, self.faces)

    def test_tangent_without_phase_check(self):
        trial = self.wall.copy()
        trial["uv"][7, 16, 0] += 1/768
        with self.assertRaisesRegex(AssertionError, "U tangent split"):
            check_frames(trial, self.faces)

    def test_flare_uv_outside_shaft(self):
        trial = self.wall.copy()
        trial["uv"][3, 16, 0] += 1/768
        check_wall(trial, self.faces)

    def test_split_duplicate(self):
        for field in ("pos", "normal"):
            with self.subTest(field=field):
                trial = self.wall.copy()
                trial[field][10, 16, 0] += .001
                with self.assertRaisesRegex(ValueError, "seam "+field):
                    check_wall(trial, self.faces)

    def test_equal_but_wrong_normals(self):
        trial = self.wall.copy()
        trial["normal"][4, [0, 16]] *= -1
        with self.assertRaisesRegex(AssertionError, "physical normal"):
            check_wall(trial, self.faces)
        with self.assertRaisesRegex(ValueError, "tangent handedness"):
            check_frames(trial, self.faces)

    def test_unused_duplicate(self):
        trial = self.faces.copy()
        trial[trial == 10*17+16] = 10*17
        with self.assertRaisesRegex(ValueError, "wall topology"):
            check_wall(self.wall, trial)


if __name__ == "__main__":
    unittest.main()
