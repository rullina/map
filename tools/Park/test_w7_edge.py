"""Read-only W7 edge regression. World metres. Shadow rays are offline witnesses only."""
import hashlib
import json

import numpy as np
from PIL import Image
import shapely as geo

import check_routes as routes
import trees
import district_edges  # trees loads the shared tools path via ground
from test_clearance import broad, inventory, packed, pierce

# TavdaWalk.Start and TavdaFreeCameraController.EyeHeight, in metres.
RADIUS, HEIGHT, LIFT, EYE = .32, 1.8, .12, 1.72


def path(base, ground, floor):
    """Use the packed pavement for XZ and the welded walk mesh for foot heights."""
    way, = [w for w in trees.PLAN["Q16"] if w["id"] == 219023124]
    assert (way["kind"], way["material"], way["width"]) == ("footway", "sidewalk_grey", 1.7)
    pavement = geo.union_all(geo.polygons(ground[way["material"]][:, :, ::2]))
    edge = np.array(geo.shortest_line(geo.Point(base[::2]), pavement).coords[1])
    outward = trees.unit(base[::2] - edge)
    along = outward[[1, 0]] * [1, -1]
    axis = geo.LineString(way["xz"])
    assert abs(axis.distance(geo.Point(edge)) - way["width"]/2) < .001

    # Six metres along the actual edge cover the entire crown and body radius.
    def strip(lo, hi):
        return geo.Polygon([edge + s*along + d*outward
                            for s, d in [(-3, lo), (-3, hi), (3, hi), (3, lo)]])

    local = pavement & strip(-3, 3)
    expected = strip(-way["width"], 0)
    assert local.boundary.hausdorff_distance(expected.boundary) < .001, "wrong walk edge"
    assert local.symmetric_difference(expected).area < .001, "pavement gap"
    # Extremal support heights occur at vertices of each clipped affine patch.
    polys = geo.polygons(floor[:, :, ::2])
    which = geo.STRtree(polys).query(local, predicate="intersects")
    patches = geo.intersection(polys[which], local)
    assert (local - geo.union_all(patches)).area < 1e-8, "missing walk support"
    corners, i = geo.get_coordinates(patches, return_index=True)
    support = floor[which]
    matrix = np.insert(support[:, :, ::2], 2, 1., axis=2)
    planes = np.linalg.solve(matrix, support[:, :, 1:2])
    y = np.einsum("ij,ij->i", np.c_[corners, np.ones(len(i))], planes[i, :, 0])
    # Conservative prism for every capsule centre right up to the pavement edge.
    roof = y.max() + HEIGHT + LIFT
    spans = routes.intervals(support, edge - 2*along, edge + 2*along)
    eyes = []
    for t in np.linspace(0, 1, 9):
        h = max(routes.height(s, t) for s in routes.hits(spans, t))
        eyes.append(np.insert(edge + (4*t-2)*along, 1, h + EYE))
    return local, edge, along, outward, roof, np.array(eyes)


def clearance(faces, paving, roof):
    """Return the all-height gap. Clip possible incursions at the top of the prism."""
    # Preserve vertical triangles as line segments or points in plan.
    footprints = geo.convex_hull(geo.multipoints(faces[:, :, ::2]))
    gaps = geo.distance(footprints, paving)
    for tri in faces[gaps <= RADIUS]:
        low = tri[:, 1] <= roof
        if not low.any():
            continue
        pts = list(tri[low])
        for i in np.flatnonzero(low != np.roll(low, 1)):
            a, b = tri[i-1], tri[i]
            pts.append(a + (b-a)*((roof-a[1])/(b[1]-a[1])))
        clipped = geo.MultiPoint(np.array(pts)[:, ::2]).convex_hull
        assert clipped.distance(paving) > RADIUS, "W7 walk penetration"
    return gaps.min()


def branch_control(wood, paving, edge, along, outward, roof, eye):
    # Replace one packed face in memory. Both lower corners miss the edge
    # and the third clears the roof, yet the face cuts the actual capsule.
    trial = wood.copy()
    tri = trial[0]
    tri[:, ::2] = (edge + np.outer([-.01, .01, 0], along)
                   + np.outer([RADIUS+.12, RADIUS+.12, -.12], outward))
    tri[:, 1] = roof + np.array([-.90, -.90, .06])
    assert all(y > roof or geo.Point(x, z).distance(paving) > RADIUS for x, y, z in tri)
    inside = np.array([.25, .25, .5]) @ tri
    cap = eye + trees.UP*(HEIGHT-RADIUS-EYE)
    assert np.linalg.norm(inside-cap) < RADIUS
    try:
        clearance(trial, paving, roof)
    except AssertionError as error:
        assert str(error) == "W7 walk penetration", error
    else:
        raise AssertionError("missed W7 branch face")
    # After a lift the low edge still lies below the roof, outside the footprint.
    tri[:, 1] += .85
    clearance(trial, paving, roof)


def casters(leaves, uv, material):
    """Keep centroids whose four base-level filter taps all pass FieldSurface.Cut."""
    assert material["leaf"] and material["both"] and material["cutoff"] == .29
    assert material["albedo"] == "N2-sprays.bytes"
    atlas = trees.DATA / "Textures" / material["albedo"]
    assert hashlib.sha256(atlas.read_bytes()).hexdigest() == trees.ATLAS
    with Image.open(atlas) as image:
        assert image.mode == "RGBA" and image.size == (512, 512)
        alpha = np.asarray(image)[::-1, :, 3]  # Unity V runs up.
    u, v = np.floor(uv.mean(axis=1)*512 - .5).astype(int).T
    taps = alpha[v[:, None]+[0, 0, 1, 1], u[:, None]+[0, 1, 0, 1]]
    return leaves[taps.min(axis=1) >= 255*material["cutoff"]].mean(axis=1)


def nearby(mesh, points):
    lo, hi = points.min(axis=0), points.max(axis=0)
    return mesh[((mesh.min(axis=1) <= hi) & (mesh.max(axis=1) >= lo)).all(axis=1)]


def shadows(points, sun, receiver, eyes, blockers):
    """Cast toward the actual receiver, then look at the patch from each edge pose."""
    end = points - (points[:, 1:2]-receiver[:, :, 1].min()+1)*sun/sun[1]
    rays = np.stack([points, end], axis=1)
    mesh = nearby(receiver, rays.reshape(-1, 3))
    assert len(mesh), "no receiver near W7"
    i, j = broad(rays, mesh)
    assert len(i), "no receiver near W7"
    hit, t = pierce(points[i], end[i], mesh[j])
    targets = points[i[hit]] + t[hit, None]*(end-points)[i[hit]]
    assert len(targets), "W7 shadow misses receiver"

    # Track the projected patch centre with the 60 degree vertical scene FOV.
    # Require a common, unoccluded witness inside its inscribed cone at all poses.
    forward = trees.unit(targets.mean(axis=0)-eyes)
    assert np.max(abs(forward[:, 1])) < np.sin(np.deg2rad(85))
    sight = trees.unit(targets[None, :, :] - eyes[:, None, :])
    cosine = np.einsum("ijk,ik->ij", sight, forward)
    visible = (cosine > np.cos(np.deg2rad(30))).all(axis=0)
    assert visible.any(), "shadow leaves view"
    obstacles = nearby(blockers, np.vstack((targets[visible], eyes)))
    assert len(obstacles), "missing W7 receiver geometry"
    for eye in eyes:
        ids = np.flatnonzero(visible)
        rays = np.stack([np.broadcast_to(eye, (len(ids), 3)), targets[ids]], axis=1)
        i, j = broad(rays, obstacles)
        if len(i):
            hit, t = pierce(rays[i, 0], rays[i, 1], obstacles[j])
            visible[ids[i[hit & (t < 1-1e-7)]]] = False  # Exclude the receiver itself.
            assert visible.any(), "occluded W7 shadow"
    return len(targets), targets[visible]


def test_w7_edge():
    v, groups = packed()
    record = next(data for name, data in inventory(v, groups) if name == "W7")
    base, *_, batches = record
    info = json.loads((trees.DATA / "Park-trees.json").read_bytes())
    assert info["file"] == "Park-trees.bytes" and np.array_equal(info["origin"], trees.ORIGIN)
    assert np.all(v["pos"] >= info["low"]) and np.all(v["pos"] <= info["high"])
    stem, wood, leaves = (v["pos"][idx].astype(float) + trees.ORIGIN for idx in batches)
    assert (len(wood), len(leaves)) == (2862, 8064)
    manifest = json.loads((routes.TILES / "q16_override.json").read_bytes())
    ground = {k: f for (k, _), f in district_edges.ground({"manifest": manifest})}
    floor = np.array(routes.walk_mesh())
    paving, edge, along, outward, roof, eyes = path(base+trees.ORIGIN, ground, floor)
    for label, faces in (("wood", wood), ("leaves", leaves)):
        d = faces[:, :, ::2] - edge
        assert np.max(abs(d @ along)) + RADIUS < 3, "extend W7 edge window"
        gap = clearance(faces, paving, roof)
        print(f"W7 {label}: {len(faces)} faces, pavement {gap:.6f} m, XZ reserve {gap-RADIUS:.6f} m")
    branch_control(wood, paving, edge, along, outward, roof, eyes[4])

    points = casters(leaves, v["uv"][batches[2]], info["materials"][2])
    assert len(points), "no alpha-tested W7 casters"
    blockers = np.concatenate([stem, wood, leaves, *ground.values()])
    # Toward the light, east/up/south. Negative static light forward from
    # TavdaMain.unity and the 21 Jun 12:40 evaluator in District16/Solar/README.md.
    az, el = np.deg2rad([179.72123, 55.39187])
    june = np.array([np.sin(az)*np.cos(el), np.sin(el), -np.cos(az)*np.cos(el)])
    for sun, key in ((np.array([.32139378, .76604442, -.55667044]), "terrain_grass"),
                     (june, "sidewalk_grey")):
        n, clear = shadows(points, sun, ground[key], eyes, blockers)
        print(f"{key}: {n} projected W7 samples, {len(clear)} clear of W7 and terrain "
              f"from all {len(eyes)} edge poses")
    print("PASS W7 geometry, branch intrusion rejected, raised control clear. Rendering untested.")


if __name__ == "__main__":
    test_w7_edge()
