"""Illustrative distal growth on the west side of ГПКиО. Local metres, +Z south."""
import numpy as np


# Zero-based primary and shoot, final bud displacement in local XYZ cm.
# Only shoots 4/5 grow from the terminal span. Preserve the authored gaps,
# forks and outer XYZ limits. These offsets are modelling choices.
BUDS = {
    "W7": (
        (3,  5,   4,  -2,  15),
        (10, 4,   4,  -4, -17),
        (11, 4,   0,  -2,  21),
        (13, 4,  18,   6,   4),
        (13, 5, -12,   8,  -6),
    ),
    "W4": (
        (11, 5,  -8,  -6,  19),
        (12, 4,  -3,  -5,  -7),
        (14, 4,  25,   5,   4),
        (15, 4, -12,  21,   1),
        (15, 5, -20,  -7,  -6),
    ),
    "W3": (
        (2,  4, -11,  15,  -4),
        (11, 5,  20,  -8,  13),
        (12, 4,   1,  21,  -1),
        (14, 4,  10,  17,   5),
        (15, 5,  -8,  14,  -7),
    ),
}


def west_shoots(label, tips):
    """Return shaped paths for tubes and foliage. Never mutate the input."""
    if label not in BUDS:
        return tips
    expected = {"W7": 14, "W4": 17, "W3": 16}[label]
    if tips.shape != (6*expected, 4, 3) or not np.isfinite(tips).all():
        raise ValueError(f"Unexpected shoot layout for {label}")
    out = tips.copy()
    for k, j, dx, dy, dz in BUDS[label]:
        path = out[6*k+j]
        # Keep the first segment. W4's left peak also owns the crown
        # height on its second segment, so bend only its last segment.
        shift = np.array([dx, dy, dz]) * .01
        if (label, k, j) != ("W4", 15, 5):
            path[2] += .38 * shift
        path[3] += shift
    return out
