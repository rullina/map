"""Two estimated Q16 kerbs. World metres, +Y up. Geometric outward winding."""
import numpy as np

START, WIDTH, INSET = 2.4, .145, .081
OUTER, INNER = INSET - WIDTH/2, INSET + WIDTH/2
RUNS = ((-1, 29), (1, 15))
TIP, RISE, BURIAL = .004, .140, .021
BEVEL, DROP, RECESS = .007, .0034, .001


def _source(source):
    if source is None:
        import entrance as source
    return source


def _profile(src, sign, count, detail):
    direction = src.ROAD[2+sign] - src.ROAD[2]
    direction = direction / np.linalg.norm(direction)
    inward = sign * np.array([direction[1], -direction[0]])
    # The same ramp knots drive both surfaces. No joint cuts in the collision strip.
    knots = np.r_[np.arange(8)/8, np.arange(1, count+1)]
    if detail:
        joints = np.arange(1, count)
        knots = np.sort(np.r_[knots, joints-.005, joints+.005])
    edge = src.CURB + (START+knots[:, None])*direction
    grade = np.array([src.base(p)[1] for p in edge])
    bottom = np.array([min(src.base(p+d*inward)[1] for d in (OUTER, INNER))
                       for p in edge]) - BURIAL
    t = np.minimum(knots, 1.)
    crest = grade + TIP + (RISE-TIP)*t*t*(3-2*t)
    if detail:
        # A shallow V joint keeps a visible concrete surface under every footfall.
        seam = (knots == np.floor(knots)) & (knots > 0) & (knots < count)
        crest -= seam * RECESS
    # Contact follows both visible bevels. The 1 mm block joints stay visual.
    offsets = [OUTER, OUTER, OUTER+BEVEL, INNER-BEVEL, INNER, INNER]
    levels = [bottom, crest-DROP, crest, crest, crest-DROP, bottom]
    points = np.empty((len(knots), len(offsets), 3))
    points[:, :, ::2] = edge[:, None] + np.outer(offsets, inward)
    points[:, :, 1] = np.column_stack(levels)
    return knots, points


def _faces(n, m, sign):
    # Shared rings. The two cap fans close the ends of this run only.
    i = np.arange((n-1)*m).reshape(-1, m)
    j = np.roll(i, -1, axis=1)
    strip = np.stack((i, i+m, j+m, i, j+m, j), axis=-1).reshape(-1, 3)
    cap = np.array([[0, k, k+1] for k in range(1, m-1)])
    triangles = np.vstack((strip, cap, (n-1)*m + cap[:, ::-1]))
    return triangles[:, ::sign].copy()


def collider(source=None):
    """Return (float64 XYZ, int32 triangles) for two closed, disjoint solids."""
    src = _source(source)
    vertices, faces = [], []
    offset = 0
    for sign, count in RUNS:
        _, rings = _profile(src, sign, count, False)
        vertices.append(rings.reshape(-1, 3))
        faces.append(_faces(*rings.shape[:2], sign) + offset)
        offset += len(vertices[-1])
    return np.vstack(vertices), np.vstack(faces).astype(np.int32)


def visual(mesh, source=None):
    """Append concrete, including caps, to entrance.Mesh. Leave rails to verge."""
    src = _source(source)
    for sign, count in RUNS:
        knots, rings = _profile(src, sign, count, True)
        n, m = rings.shape[:2]
        faces = _faces(n, m, sign)
        triangles = rings.reshape(-1, 3)[faces]
        a, b, c = triangles.transpose(1, 0, 2)
        normals = np.cross(b-a, c-a)
        normals /= np.linalg.norm(normals, axis=1, keepdims=True)
        # Unwrap longitudinally in metres, with independent UVs on the base
        # and caps. Keep the normal map continuous over each longitudinal edge.
        s = knots[faces//m]
        ids = faces % m
        arc = np.cumsum(np.linalg.norm(np.diff(rings, axis=1), axis=2), axis=1)
        arc = np.column_stack((np.zeros(n), arc))
        uv = np.stack((s, arc[faces//m, ids]), axis=-1)
        caps = np.ptp(s, axis=1) == 0
        d = np.array([0, 0, BEVEL, WIDTH-BEVEL, WIDTH, WIDTH])[ids]
        uv[caps, :, 0] = d[caps]
        uv[caps, :, 1] = triangles[caps, :, 1] - rings[0, 0, 1]
        base = (ids.max(1) == m-1) & (ids.min(1) == 0) & ~caps
        uv[base, :, 1] = d[base]
        # Stable block shades, worn arrises, dark joints and a stained foot.
        block = np.minimum(np.floor(s.mean(1)), count-1)[:, None]
        shade = 201 + (block*13 + sign*5) % 25
        joint = (s == np.floor(s)) & (s > 0) & (s < count)
        shade = shade + np.array([-68, -8, 4, 4, -8, -68])[ids] - joint*55
        rgb = shade[..., None] + np.array([1, 0, -6])
        from kerb_age import aged_rgb
        rgb = aged_rgb(rgb, s, ids, sign, count)
        mesh.add(src.STONE, triangles, rgb.reshape(-1, 3), uv.reshape(-1, 2)/1.6,
                 np.arange(faces.size).reshape(-1, 3), np.repeat(normals, 3, axis=0))
