"""Optional Q16 concrete tint. All variation is illustrative, with no surveyed marks."""
import numpy as np


def aged_rgb(rgb, s, ids, sign, count, *, strength=1.0):
    """Return new sRGB8 corners for one complete run from kerb.visual.

    Both blocks supply the joint colour. Zero strength bypasses all tinting.
    s is the original longitudinal station in metres, including at the caps.
    ids runs from the road foot (0) across the crown (2, 3) to the park foot (5).
    """
    if (sign, count) not in ((-1, 29), (1, 15)) or not 0 <= strength <= 1:
        raise ValueError("Expected the two Q16 runs and strength in [0, 1]")
    if (rgb.shape != s.shape + (3,) or ids.shape != s.shape or
            not np.all((s >= 0) & (s <= count) & (ids >= 0) & (ids < 6))):
        raise ValueError("Check the kerb station and six-point profile")

    # Share the broad tint across each V and its two 5 mm shoulders.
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
    color = rgb + np.rint(fade[..., None] * delta)

    # Only the recessed ring is shared by two block shades. Give each side
    # equal weight regardless of triangle order or the number of corner copies.
    joint = (s == nearest) & (s > 0) & (s < count)
    if strength and joint.any():
        key = s[joint].astype(int) - 1, ids[joint]
        lo = np.full((count-1, 6, 3), np.inf)
        hi = np.full_like(lo, -np.inf)
        np.minimum.at(lo, key, color[joint])
        np.maximum.at(hi, key, color[joint])
        midpoint = (lo[key] + hi[key]) * .5

        # One neutral ramp per joint, at most one code per profile step.
        road, park = rng.uniform(-2.5, 2.5, (2, count-1))
        tint = np.linspace(road, park, 6, axis=1)
        color[joint] = np.floor(midpoint + strength * tint[key][:, None] + .5)
    return np.clip(color, 0, 255).astype(np.uint8)
