"""Visual-only adjustment for root_collars._lobe, after UVs and before normals."""


def ease_root(points, rise, reach, turn):
    """Round one four-rib flare in place. Keep the heel, sole and grass anchors."""
    lean = turn / reach
    # Lower the high ridge without moving its plan position or the stem.
    x, y, z = points[7]
    points[7] = (x, y - rise * (.13 + .20 * lean), z)

    # Continue both shoulder edges along their own lines, pinning each
    # grade crossing. The fixed triangle diagonal needs unequal shoulders.
    peak = .30 * rise
    for i, edge, old, new in ((11, 10, .64, .50 + .18 * reach + .20 * lean),
                              (13, 14, .73, .90 - .04 * lean)):
        gain = (.022 + new * peak) / (old * (.022 + peak))
        points[i] = tuple(a + gain * (b - a) for a, b in zip(points[edge], points[i]))

    # Spread the turn across the last strip. Keep the buried
    # centre at -9 mm and copy both moved sides to the split end cap.
    for i, lift in ((16, .0038 + .00045 * lean), (18, .0004 - .0018 * lean)):
        x, y, z = points[i]
        points[i] = points[i + 18] = (x, y + lift, z)
