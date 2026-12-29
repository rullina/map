"""Ease the basal transition of the B1 primary wall, before adding leaders."""
import numpy as np


def apply(body):
    """Adjust only R2. R0 and R1 supply the root flares. R3 starts the shaft."""
    if body.shape != (11*17 + 34,):
        raise ValueError("Expected one capped Park trunk")
    band = body[17:5*17].reshape(4, 17)  # R1 to R4, including the split meridian
    u, v = band["uv"].transpose(2, 0, 1)
    heights = np.diff(band["pos"][:, :, 1].astype(float), axis=0)
    # B1 ends at 86% of its 12.50 m model height. The foot is 0.20 m below grade.
    span = body["pos"][-1, 1] - body["pos"][-2, 1]
    if not (np.isclose(span, .86*12.50 + .20) and
            np.all(np.isfinite(heights) & (heights > 0)) and
            all(np.array_equal(band[k][:, 0], band[k][:, -1]) for k in ("pos", "normal", "color")) and
            np.all(v == v[:, :1]) and np.all(np.diff(v, axis=0) > 0) and 0 < v.min() < v.max() < 1 and
            np.all(np.diff(u, axis=1) == 1/16) and np.all(u[[0, 2, 3], 0] == 0) and
            u[1, 0] in (0, 1/32)):
        raise ValueError("Unexpected B1 profile or bark seam")

    # Balance the two changes in tint slope: s12 - s23 = s23 - s34.
    # Use the actual rise on each tilted meridian and round only once.
    rgb = band["color"][:, :, :3]
    low, _, high, shaft = rgb.astype(float)
    a, b, c = heights[..., None]
    middle = low + a * (2*(high-low) - b*(shaft-high)/c) / (b + 2*a)
    if not np.all((low <= middle) & (middle <= high)):
        raise ValueError("Nonmonotone B1 basal tint")
    rgb[1] = np.rint(middle)

    # Drift half a sector away from the B2/B3 pattern and back by R3.
    # Keep both seam copies one turn apart. Never wrap individual vertices.
    u[1] = u[0] + 1/32
