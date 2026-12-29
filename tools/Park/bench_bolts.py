"""Optional Q16 model detail. Consume one entrance.bench bar slice, in world metres."""
from typing import NamedTuple

import numpy as np


class Site(NamedTuple):
    board: str
    side: int  # -1 west, +1 east along ARM
    surface: np.ndarray
    support: np.ndarray  # support centreline on the same normal
    normal: np.ndarray
    along: np.ndarray


def fasteners(bars):
    """Intersect each board midline with the two support axes in face projection."""
    if len(bars) != 15:
        raise ValueError("Pass exactly the 15 bars of one Q16 bench")
    result = []
    for i, (a, b, w, d, n, *_) in enumerate(bars[8:]):
        length = np.linalg.norm(b - a)
        u = (b - a) / length
        across = np.cross(u, n)
        seat = i < 4
        if not np.allclose([length, w, d, np.linalg.norm(n), u @ n],
                           [1.852, .115, .040 if seat else .036, 1, 0], atol=1e-9, rtol=0):
            raise ValueError("Unexpected Q16 board section or face")
        for side, index in ((-1, 0), (1, 4)):
            start, end = bars[index if seat else index + 3][:2]
            delta = end - start
            span = delta @ across
            if abs(span) < 1e-9:
                raise ValueError("Support parallel to board")
            f = ((a - start) @ across) / span
            q = start + f * delta
            p = q + n * ((a - q) @ n + d / 2)
            if not (0 < f < 1 and .009 < (p - a) @ u < length - .009
                    and .01 < (p - q) @ n - d < .04):
                raise ValueError("Fastener misses support or board")
            result.append(Site(f"S{i+1}" if seat else f"B{i-3}", side, p, q, n, u))
    return result


def _finish(p):
    """One sRGB tint per ring corner, shared across the cap fan and bevel."""
    # Use fixed site millimetres so repainting a board cannot recolor its metal.
    x, z = np.rint(p[::2] * 1000).astype(int)
    turn, tone = divmod(x + z, 11)
    # Slight finish variation around the hex, with a darker foot at the board.
    offset = (tone - 5 + np.roll((2, 0, -2, -2, 0, 2), turn % 6))[:, None]
    rgb = np.empty((4, 6, 3), dtype=int)
    rgb[:2] = (137, 139, 134)  # Keep both shaft rings unchanged.
    rgb[2] = (108, 110, 105) + offset
    rgb[3] = (128, 130, 125) + offset
    return rgb.reshape(-1, 3)


def add_bolts(mesh, bars, metal, *, preview=False):
    """Append only opt-in, closed hex bolts to an untextured Mesh.add group."""
    if not preview:
        return []
    sites = fasteners(bars)
    angles = np.arange(6)[:, None] * (np.pi / 3)
    faces = [(0, k+1, k) for k in range(1, 5)] + [(18, 18+k, 19+k) for k in range(1, 5)]
    for i in range(18):
        j = i - 5 if i % 6 == 5 else i + 1
        faces.extend(((i, j, j+6), (i, j+6, i+6)))
    for _, _, p, q, n, u in sites:
        r = np.cos(angles) * u + np.sin(angles) * np.cross(n, u)
        # End inside the support. Bury the shoulder 1 mm to avoid a flush cap.
        rings = [q + .010*n + .0035*r, p - .001*n + .0035*r,
                 p - .001*n + .009*r, p + .003*n + .0075*r]
        tri = np.vstack(rings)[faces]
        normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        normals /= np.linalg.norm(normals, axis=1)[:, None]
        rgb = _finish(p)[faces].reshape(-1, 3)
        mesh.add(metal, tri, rgb, (0, 0), np.arange(3*len(tri)),
                 np.repeat(normals, 3, axis=0))
    return sites
