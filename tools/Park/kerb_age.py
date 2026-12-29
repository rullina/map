"""Optional Q16 concrete tint. All variation is illustrative, with no surveyed marks."""
import numpy as np


def aged_rgb(rgb, s, ids, sign, count, *, strength=1.0):
    """Use in kerb.visual just before Mesh.add. Return new sRGB8 triangle corners.

    s is the original longitudinal station in metres, including at the caps.
    ids runs from the road foot (0) across the crown (2, 3) to the park foot (5).
    """
    if (sign, count) not in ((-1, 29), (1, 15)) or not 0 <= strength <= 1:
        raise ValueError("Expected the two Q16 runs and strength in [0, 1]")
    if (rgb.shape != s.shape + (3,) or ids.shape != s.shape or
            not np.all((s >= 0) & (s <= count) & (ids >= 0) & (ids < 6))):
        raise ValueError("Check the kerb station and six-point profile")

    # Give the existing V joint and its two 5 mm shoulders the same offset.
    nearest = np.rint(s)
    x = np.where(np.abs(s - nearest) <= .005001, nearest, s)
    rng = np.random.Generator(np.random.PCG64(3300 + sign))

    def variation(step, low, high):
        anchors = np.arange(0, count + step, step)
        return np.interp(x, anchors, rng.uniform(low, high, len(anchors)))

    # Vary the existing gradient. The road face carries more of the warm tint.
    age = variation(3, -3.5, 1.5)
    edge = variation(1, -4., 7.5) * np.array([1., .42, .12, .04, .18, .55])[ids]
    delta = age[..., None] - edge[..., None] * np.array([.76, .95, 1.12])
    t = np.minimum(x, 1.)
    fade = strength * t*t*(3 - 2*t)  # Leave both low crossing tips intact.
    return np.clip(rgb + np.rint(fade[..., None] * delta), 0, 255).astype(np.uint8)
