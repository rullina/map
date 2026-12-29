"""Unplaced ГПКиО bin study. Model dimensions only, Z up, metres."""

# Radius, height, tone of the strip leading to the next ring.
_STRIPS = (
    (0.150, 0.000, "grey"),
    (0.157, 0.007, "grey"),
    (0.184, 0.565, "grey"),
    (0.184, 0.570, "shadow"),  # recessed groove
    (0.177, 0.574, "shadow"),
    (0.177, 0.585, "shadow"),
    (0.185, 0.589, "grey"),
    (0.186, 0.606, "rim"),
    (0.195, 0.609, "rim"),
    (0.200, 0.615, "rim"),
    (0.200, 0.652, "rim"),
    (0.193, 0.660, "rim"),
    (0.167, 0.660, "rim"),
    (0.160, 0.653, "shadow"),  # inner wall
    (0.160, 0.606, "shadow"),
    (0.134, 0.051, "shadow"),
)
_FLOOR = (0.126, 0.043)


def profile():
    """Open (radius_m, z_m) section from the outer base to the inner floor."""
    return [(r, z) for r, z, _ in _STRIPS] + [_FLOOR]


def tone(i):
    """Material for the strip between rings i and i + 1."""
    if i < 0:
        raise IndexError(i)
    return _STRIPS[i][2]
