"""Visual dust on улица Ленина, ГПКиО side of Q16 crossing 2805319492.

HQ's July 2026 observation supplies the pale edge deposit. The profile,
granularity and tints are estimates. The 2 mm offset is render-only.
Geometry © OpenStreetMap contributors, ODbL 1.0, frozen 2026-12-26.
"""
import numpy as np
import shapely as geo

import crossing

# entrance.CURB in world XZ. Keep this module independent of the mesh builder.
CURB = np.array([-631.811250622, -741.313972338])
LIFT = .002

# Absolute station from CURB and nominal spread onto asphalt, both in metres.
# Consecutive zeroes leave clear breaks. The first kerb blocks start at 2.4 m.
EAST = (
    (2.41, 0), (2.48, .054), (2.62, .089), (2.78, .128), (3.02, .081),
    (3.12, .094), (3.29, 0), (3.36, 0), (3.43, .044), (3.51, 0),
    (3.55, 0), (3.65, .084), (3.93, .165), (4.12, .119), (4.23, .149),
    (4.41, .102), (4.54, .091), (4.68, 0), (4.85, 0), (4.97, .072),
    (5.16, .096), (5.43, .038), (5.55, 0), (5.66, 0), (5.76, .044),
    (5.89, .021), (5.99, 0),
)
WEST = (
    (2.53, 0), (2.69, .041), (2.79, .035), (2.88, 0), (3.19, 0),
    (3.27, .022), (3.42, 0), (3.69, 0), (3.80, .052), (3.98, .041),
    (4.08, .047), (4.21, 0), (4.66, 0), (4.78, .032), (4.92, .019),
    (4.98, 0), (5.47, 0), (5.53, .014), (5.63, 0),
)


def _edge(surface):
    """Recover the park-side edge from the actual baked triangles in local XZ."""
    edge = surface.boundary.intersection(geo.box(-6.1, -.01, 6.1, .01))
    if not surface.is_valid or not isinstance(edge, geo.LineString) or edge.is_empty:
        raise ValueError("Recheck Q16 asphalt at the kerb")
    u, v = np.asarray(edge.coords).T
    if u[0] > u[-1]:
        u, v = u[::-1], v[::-1]
    if u[0] > -6 or u[-1] < 6 or np.any(np.diff(u) <= 0):
        raise ValueError("Q16 edge no longer covers the dust profile")
    return u, v


def _patches(side, edge):
    # Make disjoint small cells, then break up their outline in the road frame.
    rng = np.random.default_rng([2805319492, 21, side > 0])
    profile = EAST if side > 0 else WEST
    u, d = np.meshgrid(np.linspace(2.41, 5.99, 449),
                       np.arange(40 if side > 0 else 14) * .008)
    u += rng.uniform(-.0018, .0018, u.shape)
    d += rng.uniform(-.0018, .0018, d.shape)
    d[0] = rng.uniform(.0006, .0018, u.shape[1])
    grid = np.stack((u, d), axis=-1)
    cells = np.stack([grid[:-1, :-1], grid[:-1, 1:], grid[1:, 1:], grid[1:, :-1]],
                     axis=2).reshape(-1, 4, 2)
    # Use the shorter diagonal to avoid a single visible grain direction.
    diag = np.sum((cells[:, :2]-cells[:, 2:])**2, axis=2)
    flip = diag[:, 0] > diag[:, 1]
    cells[flip] = cells[flip][:, [1, 2, 3, 0]]
    split = [[0, 1, 2], [0, 2, 3]]
    tri = cells[:, split]
    s, depth = tri.mean(axis=2).transpose(2, 0, 1)
    rough = np.interp(s, np.linspace(2.4, 6, 79), rng.uniform(.72, 1.16, 79))
    spread = rough * np.interp(s, *np.asarray(profile).T)
    t = depth / np.maximum(spread, 1e-6)
    fill = np.clip(1.10 - 1.03*t**1.35, 0, 1) * (1. if side > 0 else .44)
    solid = rng.random(t.shape) < fill

    # A loose grain only occupies an empty cell. Cut across its four edges
    # at different fractions, then shrink the resulting convex fleck.
    chance = .62*np.clip(1.60-t.mean(axis=1), 0, 1)
    loose = cells[~solid.any(axis=1) & (rng.random(len(t)) < chance)]
    loose += (np.roll(loose, -1, axis=1)-loose)*rng.uniform(.07, .93, (len(loose), 4, 1))
    centre = loose.mean(axis=1, keepdims=True)
    loose = centre + (loose-centre)*rng.uniform(.31, .96, (len(loose), 1, 1))
    uv = np.concatenate([tri[solid], loose[:, split].reshape(-1, 3, 2)])
    uv[:, :, 0] *= side
    uv[:, :, 1] += np.interp(uv[:, :, 0], *edge)
    return uv[:, ::-1] if side > 0 else uv


def _tint(uv, edge):
    # Fade towards the Q16 paving_asphalt swatch 73736c with scattered flecks.
    u, v = uv.T
    depth = v - np.interp(u, *edge)
    spread = np.where(u > 0, np.interp(u, *np.asarray(EAST).T),
                      np.interp(-u, *np.asarray(WEST).T))
    rng = np.random.default_rng([2805319492, 21])
    fade = np.clip(1 - depth / np.maximum(spread, .004), 0, 1)
    grain = rng.random(len(u))
    strength = (.34 + .66*fade) * (.48 + .64*grain + .33*grain**12)
    strength *= np.where(u > 0, 1., .58)

    # Broad, irregular patches follow the baked kerb, independent of grain order.
    # Fade at contact and leave 20 mm inside the nominal edge for interpolation.
    def smooth(t):
        t = np.clip(t, 0, 1)
        return t*t*(3 - 2*t)

    east = u > 0
    s, d = u[east], depth[east]
    mottle = (.6*np.sin(29*s + 51*d + 1.2*np.sin(11*s))
              + .4*np.sin(67*s - 83*d))
    weight = smooth(d/.016) * smooth((spread[east] - d - .020)/.032)
    strength[east] += .06 * fade[east] * weight * mottle
    return np.rint([115, 115, 108] + strength[:, None]*[87, 70, 45]).astype('u1')


def _build(node, basis, asphalt):
    road = geo.polygons((asphalt[:, :, ::2]-CURB) @ basis.T)
    if not geo.coverage_is_valid(road):
        raise ValueError("Overlapping or invalid Q16 asphalt")
    surface = geo.coverage_union_all(road)
    edge = _edge(surface)
    patches = np.concatenate([_patches(side, edge) for side in (1, -1)])
    if np.min(np.abs(patches[:, :, 0] + (CURB-node) @ basis[0])) <= crossing.LENGTH/2:
        raise ValueError("Recheck dust clearance from crossing bars")

    # Leave small breaks at seams. Cutting a grain between two planes can
    # create slivers thinner than one float32 step at this world position.
    cells = geo.polygons(patches)
    rows, faces = geo.STRtree(road).query(cells, predicate="within")
    gap = np.ones(len(cells), dtype=bool)
    gap[rows] = False
    if not geo.covers(surface, cells[gap]).all():
        raise ValueError("Missing asphalt under dust")
    uv, first, ix = np.unique(patches[rows].reshape(-1, 2), axis=0,
                              return_index=True, return_inverse=True)
    face = asphalt[faces[first//3]]
    normal = np.cross(face[:, 1]-face[:, 0], face[:, 2]-face[:, 0])
    if np.any(normal[:, 1] <= 0):
        raise ValueError("Invalid asphalt winding")
    xz = CURB + uv @ basis
    slope = np.sum((xz-face[:, 0, ::2])*normal[:, ::2], axis=1) / normal[:, 1]
    xyz = np.column_stack([xz[:, 0], face[:, 0, 1] - slope + LIFT, xz[:, 1]])
    ix = ix.reshape(-1, 3).astype('<i4')
    a, b, c = xyz.astype('f4')[ix].transpose(1, 0, 2)
    if not 0 < len(ix) < 9000 or np.any(np.cross(b-a, c-a)[:, 1] <= 0):
        raise ValueError("Invalid or oversized dust mesh")
    return xyz, _tint(uv, edge), ix


def grit():
    """Return world XYZ metres, uint8 sRGB and upward TVD1 indices like paint()."""
    return _build(*crossing._street())
