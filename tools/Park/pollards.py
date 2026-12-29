"""Illustrative old cuts on the ГПКиО frontage. Local metres, Y up, Z south."""
import numpy as np


# Authored variations, not surveyed scars. Head bearing (+X towards +Z), tilt,
# then (drop in tip radii, preferred bearing, elevation, reach, cut radius).
# Reach and cut radius use the local stem radius. Short cuts form healed knots.
_CUTS = {
    'W1': (146, .13, [(1.6,  40, 33, 1.86, .31), (4.1, 211,  9, 1.21, .36)]),
    'W2': (170, .22, [(2.4, 147, 20, 1.52, .42)]),
    'W3': (185, .10, [(1.7, 241, 41, 1.82, .36), (2.7,  53, 11, 1.26, .28),
                       (4.8, 154, 16, 1.43, .29)]),
    'W4': (194, .17, [(2.9,  13, 37, 1.99, .33)]),
    'W5': (196, .12, [(1.4, 114, 17, 1.57, .37), (3.6, 302, 28, 1.73, .27)]),
    'W6': (259, .19, [(2.2, 184, 31, 1.65, .33), (4.7,  74,  8, 1.23, .39)]),
    'W7': (103, .16, [(1.9, 317, 39, 1.71, .41), (3.3, 130, 22, 1.38, .26)]),
    'E1': ( 14, .21, [(1.5, 129, 35, 1.93, .38), (2.1, 320, 18, 1.51, .31),
                       (4.1,  76, 10, 1.22, .32)]),
    'E2': (230, .14, [(3.5,  34, 15, 1.30, .36)]),
    'E3': (131, .09, [(1.6, 204, 24, 1.62, .32), (4.5,  91, 14, 1.38, .29)]),
    'E4': (296, .18, [(2.0,  74, 44, 1.86, .33), (3.1, 251, 17, 1.50, .38)]),
    # Optional secondary leaders in growth.FORKS, with no duplicate side cuts.
    'E1-fork': (80, .14, []),
    'E2-fork': (345, .18, []),
}


def _radial(axis, degrees):
    a = np.radians(degrees)
    d = np.stack((np.cos(a), np.zeros_like(a), np.sin(a)), axis=-1)
    d -= (d @ axis)[..., None] * axis
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def _clear_ray(origin, axis, bearing, reach, limbs):
    """Prefer the authored cut unless a live branch passes through its face."""
    offsets = np.array([0, 14, -14, 29, -29, 45, -45])
    rays = _radial(axis, bearing + offsets)
    a = limbs[:, :-1].reshape(-1, 3)
    ab = (limbs[:, 1:] - limbs[:, :-1]).reshape(-1, 3)
    ap = origin + reach * rays[:, None] - a
    t = np.clip((ap * ab).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-12), 0, 1)
    gap = np.linalg.norm(ap - ab * t[..., None], axis=-1).min(1)
    score = np.minimum(gap / reach, .75) - .002 * abs(offsets)
    return rays[np.argmax(score)]


def _cut(axis, across, center, width, depth, tilt, phase, bark, layout, n, bias=.17):
    """Five rings and two fans. Roll the bark lip over an inset, eccentric scar."""
    t = np.arange(n) * (2 * np.pi / n)
    x, y = np.cos(t), np.sin(t)
    ray = x[:, None] * across + y[:, None] * np.cross(axis, across)
    ridge = np.sin(3*t + phase) + .46*np.cos(2*t - phase)
    scale = width[:, None] * (1 + .063 * ridge)
    drift = np.array([0, .035, .06, .76*bias, .90*bias])[:, None] * width[2]
    height = depth[:, None] + np.array([0, .21, .42, 1, .62])[:, None] * (
        tilt * x + .038 * np.sin(2*t + phase)) * width[2]
    rings = (center + height[..., None]*axis + scale[..., None]*ray +
             drift[..., None]*across)
    v = np.zeros(5*n + 2, dtype=layout)
    v['pos'][:-2] = rings.reshape(-1, 3)
    v['pos'][-2] = center + depth[0]*axis
    v['pos'][-1] = center + (depth[4] - .05*width[2])*axis + bias*width[2]*across
    light = 1 + .085*ridge - .035*y
    rgb = np.array([.85*bark, bark, 1.12*bark, .83*bark, [139, 119, 96]])
    v['color'][:-2, :3] = np.clip(rgb[:, None] * light[:, None], 0, 255).reshape(-1, 3)
    v['color'][-2:, :3] = [bark, [86, 71, 57]]
    v['color'][:, 3] = 255
    i = np.arange(4*n)
    j = i - i % n + (i + 1) % n
    s = i[:n]
    q = j[:n]
    hub = np.full(n, 5*n)
    faces = np.vstack((np.column_stack((i, j, i+n)), np.column_stack((j, j+n, i+n)),
                       np.column_stack((hub, q, s)), np.column_stack((hub+1, 4*n+s, 4*n+q))))
    a, b, c = v['pos'][faces].astype(float).transpose(1, 0, 2)
    normal = np.cross(b-a, c-a)
    total = np.zeros((len(v), 3))
    np.add.at(total, faces, normal[:, None])
    v['normal'] = total / np.linalg.norm(total, axis=1, keepdims=True)
    return v, faces


def pollard(label, line, radii, limbs, tint, layout):
    """Return vertices and local Park shoots triangles without consuming tree RNG."""
    if label not in _CUTS:
        return np.empty(0, dtype=layout), np.empty((0, 3), dtype=int)
    bearing, tilt, stubs = _CUTS[label]
    phase = np.radians(bearing)
    # Approximate the upper N2-bark sample in the untextured woody batch.
    bark = np.asarray(tint) * [.76, .74, .71]
    stem = line[-1] - line[-2]
    axis = stem / np.linalg.norm(stem)
    r = radii[-1]
    # Leave the central regrowth in place. The old leader's exposed cut sits
    # on the less crowded shoulder of the swollen crown.
    across = _clear_ray(line[-1] + .303*r*axis, axis, bearing, .616*r, limbs)
    v, f = _cut(axis, across, line[-1],
                r*np.array([.66, 1.29, 1.34, .72, .40]),
                r*np.array([-1.50, -.58, .16, .47, .37]),
                tilt, phase, bark, layout, 11, bias=.46)
    parts, faces = [v], [f]
    for drop, azimuth, angle, reach, size in stubs:
        # Locate the cut on the original leaning stem at a live fork height.
        target = line[-1, 1] - drop*r
        y = limbs[np.argmin(abs(limbs[:, 0, 1] - target)), 0, 1]
        p = np.array([np.interp(y, line[:, 1], col) for col in line.T])
        radius = np.interp(y, line[:, 1], radii)
        i = np.searchsorted(line[:, 1], y).clip(1, len(line)-1)
        stem = line[i] - line[i-1]
        axis = stem / np.linalg.norm(stem)
        a = np.radians(angle)
        length = radius * reach / np.cos(a)
        ray = _clear_ray(p + axis*length*np.sin(a), axis, azimuth, radius*reach, limbs)
        out = ray*np.cos(a) + axis*np.sin(a)
        w = radius*size
        v, f = _cut(out, np.cross(axis, ray), p + length*out,
                    w*np.array([1.19, 1.38, 1, .83, .49]),
                    np.array([.28*radius-length, .83*radius-length, -.19*w, .02*w, -.05*w]),
                    tilt*.63, phase + np.radians(azimuth), bark, layout, 6)
        faces.append(f + sum(map(len, parts)))
        parts.append(v)
    return np.concatenate(parts), np.concatenate(faces)
