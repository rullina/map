"""Small ambient colour variation for the park's folded leaf sprays."""

import numpy as np


def tint_leaf_sprays(green, center, radius, half_height):
    """Adjust sRGB bytes once, after roll. Each six-vertex spray is independent."""
    if green.ndim != 1 or green.size % 6 or not (radius > 0 and half_height > 0):
        raise ValueError("Expected complete folded sprays and positive crown radii")
    cards = green.reshape(-1, 6)
    # Crease midpoint inside the authored, lean-offset crown ellipsoid.
    p = cards["pos"].astype(float)
    offset = .5 * (p[:, 1] + p[:, 4]) - center
    up = cards["normal"][:, 1, 1].astype(float)
    if not (np.isfinite([radius, half_height]).all() and np.isfinite(offset).all() and np.isfinite(up).all()):
        raise ValueError("Non-finite leaf or crown data")
    depth = 1 - np.minimum(1, np.linalg.norm(offset / [radius, half_height, radius], axis=1))
    # Both faces receive skylight. Leave time-dependent sunlight to FieldSurface.
    sky = np.abs(up).clip(0, 1)
    weight = (.020 - .070 * depth + .032 * (sky - .5))[:, None, None]
    rgb = cards["color"][:, :, :3].astype(float)
    rgb += weight * np.where(weight < 0, rgb, 255 - rgb)
    # The last row of each folded UV island is its tip. Keep bright-channel headroom.
    pale = (.016 + .038 * (1 - depth) * sky)[:, None, None]
    rgb[:, 3:] += pale * (255 - rgb[:, 3:])
    cards["color"][:, :, :3] = np.rint(rgb)
