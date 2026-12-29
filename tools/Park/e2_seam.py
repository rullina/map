"""Continue the parent bark height onto E2's raised secondary leader."""
import numpy as np

from entrance_bark import HEIGHT, ORIGINS, START


def align_e2_seam(walls, axes):
    """Shift only the second wall's V before adding the two atlas origins."""
    main, side = walls[:, :187]["uv"].reshape(2, 11, 17, 2)
    y = axes[0][:, 1]
    split = axes[1][0, 1]
    if not (np.all(np.diff(y) > 0) and y[0] < split < y[-1] and
            np.all(side[:, :, 0] == np.arange(17)/16)):
        raise ValueError("expected E2 split and local bark UVs")

    # Use the centre line, including the buried start. The flared rim tilts.
    target = np.interp(split, y, main[:, 0, 1])
    v = side[:, :, 1]
    trial = (v.astype(float) + (target - v[0, 0])).astype(v.dtype)
    strip, _ = ORIGINS["E2"][1]
    # Bound the bilinear footprint by the first and last texel centres.
    rows = trial*HEIGHT
    if not (.5 <= rows.min() < rows.max() <= START[strip+1] - START[strip] - .5
            and np.all(np.diff(trial, axis=0) > 0) and np.array_equal(trial[:, 0], trial[:, -1])):
        raise ValueError("E2 fork would cross a bark strip or break its seam")
    v[:] = trial
