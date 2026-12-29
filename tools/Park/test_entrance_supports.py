"""Q16 visual joints and rail footprints. Run beside entrance.py without writes."""
from unittest.mock import patch

import numpy as np
import shapely as geo

import entrance as e
from bench_bolts import fasteners
from entrance import require


def inside(point, triangles):
    """Solid angle for a closed oriented mesh. Broadcast over pieces or probes."""
    a, b, c = np.moveaxis(triangles - np.asarray(point)[..., None, None, :], -2, 0)
    x, y, z = (np.linalg.norm(v, axis=-1) for v in (a, b, c))
    def dot(u, v):
        return (u * v).sum(-1)
    denominator = x*y*z + dot(a, b)*z + dot(b, c)*x + dot(c, a)*y
    angle = np.arctan2(dot(a, np.cross(b, c)), denominator)
    return abs(angle.sum(-1)) > np.pi


def rosettes(mesh, xyz, boxes):
    # Each grille motif emits outer stock, inner stock, four petals and a knee loop.
    loops = mesh.groups[e.TRIM][:-1]
    links = [i for i, bar in enumerate(mesh.bars) if bar[6] == e.IRON and bar[2] == .012]
    rails = boxes[[i for i, bar in enumerate(mesh.bars) if bar[6] == e.IRON and bar[2] == .045]]
    require(len(links) == 83 and len(loops) == 7*len(links), "Missing rosette or tie")
    for k, i in enumerate(links):
        outer, inner, *petals, _ = loops[7*k:7*k+7]
        # Probe 1 mm inside each tie cap. The surrounding hoops are nonconvex.
        a, b = mesh.bars[i][:2]
        inset = .001*e.unit(b-a)
        for p, ring in ((a+inset, inner), (b-inset, outer)):
            require(inside(p, boxes[i]) and inside(p, xyz[ring]), f"Detached tie {k}")
        # Cardinal stock centres at the top and bottom must enter distinct rails.
        section = xyz[np.unique(outer)].reshape(24, 5, 3)[[6, 18]].mean(1)
        hits = inside(section[:, None, :], rails)
        require(hits.any(1).all() and hits.any(0).sum() == 2, f"Loose outer ring {k}")
        for petal, axis in zip(petals, (6, 0, 9, 3), strict=True):
            tip = xyz[np.unique(petal)].reshape(12, 5, 3)[axis]
            p = (tip[0]+tip.mean(0))/2
            require(inside(p, xyz[petal]) and inside(p, xyz[inner]), f"Loose petal {k}")
    print(f"Rosettes: {len(links)} ties, {4*len(links)} petals, {2*len(links)} rail joints")


def benches(mesh, boxes):
    require(len(e.BENCHES) == 2, "Expected both benches")
    bearings = [[], []]
    for first in (len(boxes)-30, len(boxes)-15):
        bars = mesh.bars[first:first+15]
        parts = boxes[first:first+15]
        for j in (0, 4):
            for leg in (j+1, j+2):
                a, b = bars[leg][:2]
                require(e.height(*a[::2], "Q16")-a[1] > .07, "Floating leg")
                require(inside(b-.001*e.UP, parts[j]), "Leg misses seat rail")
            brace = parts[j+3]
            require(inside(bars[j+3][0]+.005*e.UP, parts[j]), "Loose back support")
            require((brace @ e.BACK).max() < (parts[8] @ e.BACK).min(), "Support clips seat")
        # Both ends of each bearing must seat. A bolt alone can span a gap.
        for k, (_, side, surface, _, normal, along) in enumerate(fasteners(bars)):
            board = 8+k//2
            back = int(board >= 12)
            support = (0 if side < 0 else 4) + 3*back
            rear = surface-bars[board][3]*normal
            offset = .055*np.cross(along, normal)
            probes = rear+.0005*normal + np.array([-offset, offset])
            for index in (board, support):
                require(inside(probes, parts[index]).all(), f"Open bearing {first}/{k}")
            bearings[back].append(((parts[support]-rear) @ normal).max())
    for name, values in zip(("Seat", "Back"), bearings):
        print(f"{name}: {len(values)} bearings, minimum overlap {min(values)*1000:.3f} mm")


def railing(mesh, xyz, boxes):
    sheet = xyz[mesh.groups[e.STONE][-1], ::2]
    apron = geo.coverage_union_all(geo.polygons(sheet))
    require(apron.is_valid and apron.area > 130, "Invalid apron")
    rails = [i for i, bar in enumerate(mesh.bars)
             if bar[6] == e.LIGHT and bar[2] in (.052, .067, .037, .016)]
    require(len(rails) == 319, "Review rail inventory")
    hulls = geo.convex_hull(geo.multipoints(boxes[rails, ..., ::2].reshape(-1, 36, 2)))
    gap = geo.distance(apron, hulls)
    require(gap.min() > .001, f"Rail over apron or within 1 mm: {(gap <= .001).sum()}")
    print(f"Railing: {len(rails)} solids, minimum apron clearance {gap.min()*1000:.3f} mm")


def test_entrance_supports():
    mesh = e.Mesh()
    with patch.object(e, "Mesh", return_value=mesh):
        raw, manifest = e.bake()
    require(raw == (e.DATA / manifest["file"]).read_bytes(), "Stale entrance mesh")
    require(e.encode(manifest) == (e.DATA / (e.NAME+".json")).read_bytes(), "Stale manifest")
    xyz = np.concatenate(mesh.parts)["pos"].astype(float) + e.ORIGIN
    # Mesh.boxes emits the final batch per bar material, preserving bar order.
    materials = np.array([bar[6] for bar in mesh.bars])
    boxes = np.empty((len(materials), 12, 3, 3))
    for mat in np.unique(materials):
        boxes[materials == mat] = xyz[mesh.groups[mat][-1]].reshape(-1, 12, 3, 3)
    rosettes(mesh, xyz, boxes)
    benches(mesh, boxes)
    railing(mesh, xyz, boxes)


if __name__ == "__main__":
    test_entrance_supports()
