"""Render-only paint on улица Ленина at ГПКиО, node 2805319492.

Geometry © OpenStreetMap contributors, ODbL 1.0, frozen 2026-12-26.
Alternating colours from HQ observations on Яндекс Карты, 22 июля 2026
(3026252550/89, 3026252581/101, 3026252580/102). Dimensions and wear
are estimates. All edge and colour variation is procedural.
"""
import json
from pathlib import Path
import sys

import numpy as np
import shapely as geo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import district_edges

COUNT, LENGTH, WIDTH, PITCH = 15, 3.80, .38, .48
LIFT = .003


def _street():
    ways = {w["id"]: w for w in json.loads((HERE / "plan.json").read_bytes())["Q16"]}
    road, link = ways[172869995], ways[275868778]
    node = link["xz"][1]
    i = road["xz"].index(node)
    if road["width"] != 7.5 or not 0 < i < len(road["xz"])-1:
        raise ValueError("Recheck the crossing against the updated road")
    # Bisect the shallow bend. Local u follows traffic, v increases away from the park.
    d = np.diff(road["xz"][i-1:i+2], axis=0)
    along = (d / np.linalg.norm(d, axis=1)[:, None]).sum(axis=0)
    x, z = along / np.linalg.norm(along)
    basis = np.array([[x, z], [-z, x]])
    manifest = json.loads((HERE.parents[1] / "Assets/StreamingAssets/quarters/q16_override.json").read_bytes())
    asphalt, = (faces for (key, _), faces in district_edges.ground({"manifest": manifest})
                if key == "paving_asphalt")
    return np.array(node), basis, asphalt


def _patches():
    # Narrow outer rows let the colour fade and the paint chip along both edges.
    u = np.linspace(-LENGTH/2, LENGTH/2, 30)
    v = np.array([-WIDTH/2, -.16, -.08, 0, .08, .16, WIDTH/2])
    grid = np.tile(np.stack(np.meshgrid(u, v, indexing="ij"), axis=-1), (COUNT, 1, 1, 1))
    rng = np.random.default_rng(2805319492)
    for side, j in ((-1, 0), (1, -1)):
        grid[:, :, j, 1] -= side * .014 * rng.random((COUNT, len(u)))**3
        grid[:, j, :, 0] -= side * .025 * rng.random((COUNT, len(v)))**2
    grid[..., 1] += (np.arange(COUNT) - COUNT//2)[:, None, None] * PITCH
    corners = np.stack([grid[:, :-1, :-1], grid[:, :-1, 1:],
                        grid[:, 1:, 1:], grid[:, 1:, :-1]], axis=-2)
    return geo.polygons(corners.reshape(-1, 4, 2))


def _tint(uv):
    u, v = uv.T
    bar = np.rint(v/PITCH).astype(int)
    pigment = np.array([[232, 226, 207], [237, 191, 62]])[(bar + COUNT//2) % 2]
    edge = np.minimum(LENGTH/2 - abs(u), WIDTH/2 - abs(v - bar*PITCH))
    track = abs(abs(v) - 1.875) - .76
    grit = np.random.default_rng(275868778).random(len(v))
    wear = (.06 + .14*grit + .39*grit**10 + .17*np.exp(-(track/.25)**2)
            + .28*np.clip(1 - edge/.03, 0, 1))
    return np.rint(pigment + np.minimum(wear, .85)[:, None] * ([115, 115, 108] - pigment)).astype('u1')


def _drape(node, basis, asphalt):
    # Clip every small convex patch in the road frame before sampling its plane.
    support = geo.polygons((asphalt[:, :, [0, 2]] - node) @ basis.T)
    patches = _patches()
    which, face = geo.STRtree(support).query(patches, predicate="intersects")
    cut = geo.intersection(patches[which], support[face])
    if abs(geo.area(cut).sum() - geo.area(patches).sum()) > 1e-8:
        raise ValueError("Missing or overlapping Q16 asphalt under the crossing")

    # Fan from each polygon's first corner. Weld both sides of clipped edges.
    rings = geo.orient_polygons(cut, exterior_cw=True)
    uv, owner = geo.get_coordinates(rings, return_index=True)
    k = np.flatnonzero(owner[3:] == owner[:-3])
    start = np.searchsorted(owner, owner[k])
    triangles = np.column_stack([start, k+1, k+2])
    xyz = asphalt[face[owner]]
    normal = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
    if np.any(normal[:, 1] <= 0):
        raise ValueError("Invalid Q16 asphalt winding")
    xz = uv @ basis + node
    delta = xz - xyz[:, 0, [0, 2]]
    y = xyz[:, 0, 1] - (delta * normal[:, [0, 2]]).sum(axis=1) / normal[:, 1]
    _, first, weld = np.unique(uv.round(9), axis=0, return_index=True, return_inverse=True)
    pos = np.column_stack([xz[:, 0], y + LIFT, xz[:, 1]])[first]
    ix = weld[triangles]
    a, b, c = pos[ix].transpose(1, 0, 2)
    area = np.cross(b-a, c-a)[:, 1] / 2
    if area.min() < 1e-6 or abs(area.sum() - geo.area(patches).sum()) > 1e-8:
        raise ValueError("Degenerate, reversed or incomplete crossing")
    return pos, _tint(uv[first]), ix.astype('<i4')


def paint():
    """Return world XYZ metres, uint8 sRGB and upward triangle indices for TVD1."""
    from paint_finish import paint_rgb
    node, basis, asphalt = _street()
    pos, rgb, faces = _drape(node, basis, asphalt)
    return pos, paint_rgb(pos, rgb, faces, node, basis), faces


def _check(mesh, node, basis, asphalt):
    pos, rgb, ix = mesh
    triangles = pos[ix]
    # Locate the supporting face independently by centroid. Barycentric tests at
    # all three vertices bound the entire triangle, including the asphalt seams.
    road = geo.polygons(asphalt[:, :, ::2])
    centres = geo.points(triangles.mean(axis=1)[:, ::2])
    rows, faces = geo.STRtree(road).query(centres, predicate="within")
    assert np.array_equal(np.sort(rows), np.arange(len(ix)))
    support = asphalt[faces]
    ground = np.ones_like(support)
    ground[:, :, :2] = support[:, :, ::2]
    paint_xz = np.ones_like(support)
    paint_xz[:, :, :2] = triangles[rows, :, ::2]
    weights = paint_xz @ np.linalg.inv(ground)
    assert weights.min() >= -1e-8
    y = (weights @ support[:, :, 1:2])[:, :, 0]
    assert abs(triangles[rows, :, 1] - y - LIFT).max() < 1e-8

    # Check unshifted float32 too. TVD1 stored relative to a nearby origin
    # has more precision than this direct conversion to world coordinates.
    a, b, c = triangles.astype('f4').transpose(1, 0, 2)
    assert np.cross(b-a, c-a)[:, 1].min() > 0
    bars = geo.coverage_union_all(geo.polygons(triangles[:, :, ::2]))
    assert bars.is_valid and len(bars.geoms) == COUNT
    assert all(not bar.interiors for bar in bars.geoms)
    assert bars.distance(geo.union_all(road).boundary) > .199
    uv = (pos[:, ::2] - node) @ basis.T
    bar = np.rint(uv[:, 1]/PITCH).astype(int) + COUNT//2
    assert np.array_equal(np.unique(bar), np.arange(COUNT))
    assert (abs(uv[:, 0]) <= LENGTH/2 + 1e-8).all()
    assert abs(uv[:, 1] - (bar - COUNT//2)*PITCH).max() <= WIDTH/2 + 1e-8
    assert np.array_equal(rgb[:, 0].astype(int) - rgb[:, 2] > 30, bar % 2 == 1)
    return bars.area, np.unique(faces)


def _test():
    node, basis, asphalt = _street()
    mesh = paint()
    area, faces = _check(mesh, node, basis, asphalt)
    assert all(np.array_equal(a, b) for a, b in zip(mesh, paint()))
    for altered in (np.delete(asphalt, faces[0], axis=0), np.vstack([asphalt, asphalt[faces[:1]]])):
        try:
            _drape(node, basis, altered)
        except ValueError as error:
            assert "Missing or overlapping" in str(error)
        else:
            raise AssertionError("Accepted a gap or duplicate asphalt")
    print(f"Q16 OK: {COUNT} stripes, {len(mesh[0])} vertices, {len(mesh[2])} triangles, "
          f"{area:.6f} m², {len(faces)} asphalt faces, +{LIFT*1000:g} mm")


if __name__ == "__main__":
    _test()
