"""Illustrative E3 regrowth at the clipped head. Local metres, +Y up, +Z south."""

import numpy as np


def e3_fork(label, limbs):
    """Separate four primary branches as they emerge from the same cut."""
    if label != "E3":
        return limbs
    if (limbs.shape != (13, 6, 3) or limbs.dtype.kind != "f"
            or not np.isfinite(limbs).all()):
        raise ValueError("Unexpected E3 branch layout")

    # Move the first bend closer to the head, then fan out in XZ. Keep
    # the roots and nodes 2..5, which already carry the six laterals.
    out = limbs.copy()
    roots = limbs[9:13, 0]
    bend = roots + .375 * (limbs[9:13, 1] - roots)
    out[9:13, 1] = bend + np.array([
        [ .04, 0., -.05],
        [ .03, 0.,  .06],
        [-.03, 0., -.07],
        [ .06, 0.,  .00],
    ])
    return out
