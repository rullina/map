"""Visual root flares for tools/Park/trees.py. Standard library only.

Coordinates and vertex order match the existing Park bark batch. All lobe
dimensions and bearings are illustrative. Never feed this mesh to walking.
"""
from math import dist, hypot, isfinite, tau
from typing import NamedTuple

from ease_root import ease_root
from root_contact import shade_root
from entrance_bark import ORIGINS, origin as bark_origin


# Ridge sector on the 16-sided stem, extra reach and turn in stem radii.
# Avoid the split UV meridian. Use conservative reach on the alley.
PROFILES = {
    "W1": ((2, 1.10, -.16), (5, 1.44, .22), (8, .75, .10),
           (11, 1.24, -.26), (15, .91, .18)),
    "W2": ((1, .79, .19), (4, 1.21, -.13), (7, .98, -.20),
           (10, 1.35, .22), (13, .62, -.15)),
    "W3": ((3, .98, .12), (6, .77, -.16), (9, 1.03, -.18), (14, .65, .11)),
    "W4": ((1, .87, -.10), (5, 1.18, .17), (10, .73, -.09), (13, .91, .11)),
    "W5": ((2, .68, .16), (7, .79, -.15), (11, 1.08, .12)),
    "W6": ((2, .81, .13), (6, .98, .18), (10, .69, -.11), (14, 1.10, .08)),
    "W7": ((3, .81, -.18), (6, .87, .10), (11, 1.21, -.26), (15, .83, .19)),
    "E1": ((2, .89, .09), (5, .94, -.13), (8, 1.16, .13), (12, .98, -.14)),
    "E2": ((1, .75, .14), (5, .83, -.17), (9, .72, -.09), (13, 1.11, .12)),
    "E3": ((3, .84, .12), (8, 1.04, -.09), (12, .93, .20)),
    "E4": ((2, .97, -.15), (6, .84, .13), (11, 1.03, -.11), (14, .77, .09)),
    "B2": ((1, .65, .09), (5, .88, -.13), (10, 1.01, .17), (14, .71, -.1)),
    "B3": ((2, .71, -.15), (6, 1.21, .12), (9, .74, -.13), (13, 1.05, .19)),
    "Q16-CROWN-W01": ((3, .78, .12), (8, .85, -.13), (13, .70, .09)),
    "Q16-CROWN-E01": ((2, .81, .11), (6, .91, .13), (11, .73, -.12), (14, .61, .14)),
    "Q17-W2-W01": ((3, .75, .16), (9, .98, -.13), (14, .69, .12)),
    "Q17-W2-E01": ((2, .72, .10), (6, .78, -.18), (9, .83, -.17), (13, .76, .10)),
    "B1": ((1, .74, .13), (4, .91, -.18), (8, .58, .10), (11, 1.09, .16)),
}


class Lobe(NamedTuple):
    label: str
    sector: int
    vertices: tuple  # ((local XYZ, normal, RGBA8, UV), ...)
    faces: tuple     # local triangle indices


def _normals(positions, faces):
    sums = [[0., 0., 0.] for _ in positions]
    for i, j, k in faces:
        a, b, c = positions[i], positions[j], positions[k]
        x, y, z = (p-q for p, q in zip(b, a))
        u, v, w = (p-q for p, q in zip(c, a))
        cross = (y*w-z*v, z*u-x*w, x*v-y*u)
        for index in (i, j, k):
            for axis in range(3):
                sums[index][axis] += cross[axis]
    for total in sums:
        length = hypot(*total)
        if not isfinite(length) or length < 1e-10:
            raise ValueError("Collapsed root section")
        yield tuple(component / length for component in total)


def _lobe(label, base, radius, wall, origin, grade, sector, reach, turn):
    # R1 is tilted. Use its radial direction and bark phase, never its Y as soil.
    rim = wall[17 + sector]
    x, _, z = base
    rx, _, rz = map(float, rim["pos"])
    span = hypot(rx-x, rz-z)
    if not 1.2*radius < span < 1.8*radius:
        raise ValueError(f"{label} displaced stem or wrong vertex slice")
    dx, dz = (rx-x)/span, (rz-z)/span
    u0, v0 = map(float, rim["uv"])
    scale = (v0 - float(wall[sector]["uv"][1])) / .20
    du, dv = bark_origin(label, "grey") if label in ORIGINS else (0, 0)
    u0, v0 = u0 - du, v0 - dv
    if abs(u0 - sector/16) > 1e-6 or not .08 < scale < .10:
        raise ValueError(f"{label} unexpected bark unwrap")
    rgb = tuple(map(int, rim["color"][:3]))
    length, bend = radius * reach, radius * turn
    width = radius * (.30 + .105 * reach)
    rise = radius * (.24 + .115 * reach)

    # A hidden heel, a buttress, a low shoulder and a buried end.
    # The underside follows the same grade as the crest at each XZ.
    sections = (
        (.50*span,             0., 1.12*width, 2.65*rise),
        (span,                 0.,      width,      rise),
        (span + .48*length, .23*bend, .56*width, .30*rise),
        (span + length,         bend, .16*width,    -.009),
    )
    points, colors, uv = [], [], []
    # (lateral offset, fraction of section height, relative tone)
    rib = ((-1., 0., .76), (-.69, .64, .92), (0., 1., 1.),
           (.62, .73, .96), (1., 0., .76))
    for distance, shift, half, peak in sections:
        # V runs towards the trunk, confined to the original basal bark band.
        v = v0 + scale * (.40*(span-distance) + .60*peak)
        for side, fraction, shade in rib:
            offset = shift + side*half
            px = x + distance*dx + offset*dz
            pz = z + distance*dz - offset*dx
            soil = float(grade(px+origin[0], pz+origin[2], "Q17" if z+origin[2] < -806 else "Q16")) - origin[1]
            if not isfinite(soil):
                raise ValueError("Missing grade under root")
            py = soil - .022 + fraction*(.022 + peak)
            points.append((px, py, pz))
            colors.append(tuple(round(c*shade) for c in rgb) + (255,))
            uv.append((u0 + offset/(tau*span), v))

    # Separate UV islands and normals for the buried sole and both end caps.
    faces = []
    for j in range(3):
        for i in range(5*j, 5*j+4):
            faces.extend(((i, i+5, i+1), (i+1, i+5, i+6)))
    for j in range(4):
        # Right to left across the underside.
        for i in (5*j+4, 5*j):
            points.append(points[i])
            colors.append(colors[i])
            uv.append((2*u0-uv[i][0], uv[i][1]))
        if j:
            i = 18 + 2*j
            faces.extend(((i, i+2, i+1), (i+1, i+2, i+3)))
    for start, sign in ((0, -1), (15, 1)):
        cap = len(points)
        for i in range(start, start+5):
            points.append(points[i])
            colors.append(colors[i])
            uv.append((u0 + sign*(uv[i][0]-u0), v0 + (points[i][1]-points[start][1])*scale))
        for i in range(cap+1, cap+4):
            faces.append((cap, i, i+1) if sign < 0 else (cap, i+1, i))

    if not all(0 < u < 1 and .004 <= v < .06 for u, v in uv):
        raise ValueError(f"{label} bark wrap")
    ease_root(points, rise, reach, turn)
    colors = shade_root(points, colors, origin, grade)
    uv = [(u + du, v + dv) for u, v in uv]
    vertices = tuple(zip(points, _normals(points, faces), colors, uv, strict=True))
    return Lobe(label, sector, vertices, tuple(faces))


def collars(row, base, stem, origin, grade):
    """Call with a trees.records() pair, specimen vertices, ORIGIN and ground.height.

    Returns a tuple of independent closed visual lobes. An unselected ID
    returns () before any sampling. No writes to inputs or use of the tree RNG.
    """
    label = row[0]
    if label not in PROFILES:
        return ()
    x, z, radius = map(float, (row[1], row[2], row[6]))
    base, origin = tuple(map(float, base)), tuple(map(float, origin))
    y = float(grade(x, z, "Q17" if z < -806 else "Q16"))
    world = tuple(b+o for b, o in zip(base, origin, strict=True))
    if (not (-769 < x < -469 and -1106 < z < -506) or
            not dist(world, (x, y, z)) < .001 or len(stem) < 34):
        raise ValueError(f"{label} unexpected park anchor or stem")
    return tuple(_lobe(label, base, radius, stem, origin, grade, *profile)
                 for profile in PROFILES[label])


def tail(lobes, first_vertex):
    """Return vertex records and global bark triangles for one append after ALL trees."""
    vertices, triangles = [], []
    for lobe in lobes:
        offset = first_vertex + len(vertices)
        triangles.extend((offset+a, offset+b, offset+c) for a, b, c in lobe.faces)
        vertices.extend(lobe.vertices)
    return vertices, triangles
