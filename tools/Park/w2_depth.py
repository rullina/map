"""Small, one-time diffuse tint correction for the W2 park study."""

import numpy as np


def _smooth(t):
    t = np.clip(t, 0., 1.)
    return t*t*(3-2*t)


def apply(green, base):
    """Run once on W2 after tint_leaf_sprays. Modify sRGB bytes in place."""
    base = np.asarray(base, dtype=float)
    if green.shape != (15*6*24*6,) or base.shape != (3,):
        raise ValueError("Expected W2 folded sprays and a local XYZ base")
    cards = green.reshape(-1, 6)
    p = cards["pos"].astype(float) - base
    color = cards["color"]
    if not np.isfinite(p).all() or color.shape != (*cards.shape, 4) or color.dtype != np.uint8:
        raise ValueError("Expected finite positions and RGBA bytes")

    # W2 in crowns.json. Even the furthest wing must be well inside the crown.
    q = (p - [-.49, 5.725, .18]) / [1.92, 2.875, 1.92]
    extent = np.linalg.norm(q, axis=2).max(axis=1)
    rgb = color[:, :, :3]
    code = np.arange(256)/255.
    linear = np.where(code <= .04045, code/12.92, ((code+.055)/1.055)**2.4)
    light = linear[rgb].mean(axis=1) @ [.2126, .7152, .0722]
    # The underside already receives less light in both the bake and FieldSurface.
    # Fade over the inner 0.19-0.29 m of the guard and ease in on highlights.
    weight = _smooth((.70-extent)/.10) * _smooth((light-.35)/.15)

    # Estimate layers above each crease with a tapered 55 cm disk. Use the
    # projected trapezoid area, 0.93 tip width and ~26.6% coverage at cutoff .29.
    # This is a local proxy for sky cover. No sun direction is baked in.
    center = .5*(p[:, 1]+p[:, 4])
    area = np.abs(np.cross(p[:, 2]-p[:, 0], p[:, 4]-p[:, 1])[:, 1]) * (.965*.266)
    interior = np.flatnonzero(weight > 0)
    for start in range(0, len(interior), 64):
        ids = interior[start:start+64]
        x, y, z = (center[None] - center[ids, None]).transpose(2, 0, 1)
        disk = np.maximum(0., 1-(x*x+z*z)/.55**2)
        above = np.clip((y-.20)/.40, 0., 1.)
        layers = (above*disk) @ area / (.5*np.pi*.55**2)
        weight[ids] *= _smooth((layers-2)/2)

    # Round upward in the sRGB codebook to stay within 5% linear attenuation.
    ids = np.flatnonzero(weight > 0)
    target = linear[rgb[ids]] * (1-.05*weight[ids, None, None])
    shaded = np.searchsorted(linear, target)
    # Skip a weak correction if rounding would affect only part of the fold.
    whole = (shaded != rgb[ids]).any(axis=2).all(axis=1)
    rgb[ids[whole]] = shaded[whole]
