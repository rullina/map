"""Seat the rear corner of one illustrative W4 shoot inside its parent."""
import numpy as np


def apply(tips, limbs):
    """Return W4 paths for tubes and foliage after west_shoots, in local metres."""
    if (tips.shape != (102, 4, 3) or limbs.shape != (17, 6, 3)
            or not np.isfinite(tips).all() or not np.isfinite(limbs).all()):
        raise ValueError("Unexpected W4 shoot layout")

    # Pin the seeded attachment fraction, chord and original bow in metres.
    # The back corner of its triangular cap made a second, 4.71 mm loop.
    i = 6*3 + 5
    path = tips[i]
    a, b = limbs[3, 4:6]
    chord = path[3] - path[0]
    if (not np.allclose(path[0], a + .93715049*(b-a), rtol=0, atol=4e-6)
            or not np.allclose(chord, [.31276135, .17857746, .12062240], rtol=0, atol=4e-6)):
        raise ValueError("W4 shoot (3, 5) no longer matches its graft")

    # Turn the shallow bow sideways about the root-to-bud chord. This
    # tilts the first segment by 8.45 degrees, retaining the root, bud and
    # all three segment lengths. Reapplying the same orientation is inert.
    axis = chord / np.linalg.norm(chord)
    side = np.cross(axis, [0., 1., 0.])
    side /= np.linalg.norm(side)
    span = path[1:3] - path[0]
    along = np.outer(span @ axis, axis)
    bow = np.linalg.norm(span - along, axis=1, keepdims=True)
    target = along + bow*side
    if np.allclose(span, target, rtol=0, atol=4e-6):
        return tips
    if not np.allclose(span, np.outer([1/3, 2/3], chord) + [0., .01592080, 0.],
                       rtol=0, atol=4e-6):
        raise ValueError("W4 shoot (3, 5) has a different bend")
    out = tips.copy()
    out[i, 1:3] = path[0] + target
    return out
