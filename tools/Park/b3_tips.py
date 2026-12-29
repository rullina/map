"""Two illustrative bends on B3. Coordinates in local metres, Y up."""

import numpy as np


# Zero-based primary, shoot, original root-to-bud vector, extra downward
# pitch and X-to-Z turn in degrees on spans 2 and 3. Pin the shoot order.
_BENDS = (
    # The longer of the two nearly parallel shoots hanging from primary 1.
    (1, 3, (.4480, -.5275, .4168), (3, 9), (0, 0)),
    # Pass beside primary 7, then ease back towards the original heading.
    (5, 2, (-.3073, -.1805, .5727), (2, 5), (-8.5, -2)),
)


def apply(tips):
    """Return B3 paths for both tubes and foliage, leaving the first span fixed."""
    if (tips.shape != (23*6, 4, 3) or tips.dtype.kind != "f"
            or not np.isfinite(tips).all()):
        raise ValueError("Unexpected B3 shoot layout")
    out = tips.copy()
    for k, j, chord, drop, turn in _BENDS:
        path = out[6*k+j]
        if not np.allclose(path[-1]-path[0], chord, rtol=0, atol=.0001):
            raise ValueError(f"Recheck B3 shoot {k}/{j} before bending")
        x, y, z = np.diff(path[1:], axis=0).T
        run = np.hypot(x, z)
        length = np.hypot(run, y)
        pitch = np.arctan2(-y, run) + np.radians(drop)
        yaw = np.arctan2(z, x) + np.radians(turn)
        if np.any(run <= 1e-6) or np.any(pitch >= np.pi/2):
            raise ValueError("Invalid B3 hanging span")
        reach = length*np.cos(pitch)
        spans = np.column_stack((reach*np.cos(yaw), -length*np.sin(pitch), reach*np.sin(yaw)))
        path[2:] = path[1] + np.cumsum(spans, axis=0)
        if np.linalg.norm(path[2:]-tips[6*k+j, 2:], axis=1).max() > .070:
            raise ValueError("B3 bend exceeds 70 mm")
    return out
