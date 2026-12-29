"""Redistribute bark V on the primary wall returned by Park.trees.trunk."""
import numpy as np


def ease_root_v(main):
    """Call once on the primary trunk, before adding leaders. Return whether V changed."""
    if main.shape != (11*17 + 34,):
        raise ValueError("expected one 11-ring Park trunk with caps")
    wall = main[:6*17].reshape(6, 17)
    pos = wall["pos"].astype(float)
    u, v = wall["uv"].transpose(2, 0, 1)
    length = np.linalg.norm(np.diff(pos, axis=0), axis=2)
    if not (np.all(np.isfinite(length) & (length > 0)) and
            np.array_equal(pos[:, 0], pos[:, -1]) and
            np.all(u == np.arange(17)/16) and np.array_equal(v[:, 0], v[:, -1]) and
            np.all(np.diff(v, axis=0) > 0) and v.min() > 0 and v.max() < 1):
        raise ValueError("check Park trunk layout and bark seam")

    # R0/R1 feed root_collars. R4 starts the unmodified shaft. R3 is at
    # half the axial height of R4 (.13 vs .26). Blend halfway to its arc
    # fraction so the entire density change does not move to the exit.
    old = v.astype(float)
    start, span = old[1], old[4] - old[1]
    to_r3 = length[1] + length[2]
    rise = span * (.5 + to_r3/(to_r3 + length[3])) * .5
    trial = old.copy()
    trial[2] = start + rise*length[1]/to_r3
    trial[3] = start + rise

    # Project sectors 15, 0, 1 onto equal one-sided V slopes at the split.
    # The squared length of the second-difference stencil (1,-2,1) is 6.
    mid = trial[2:4]
    error = (mid[:, 15] - 2*mid[:, 0] + mid[:, 1])/6
    mid[:, 15] -= error
    mid[:, 1] -= error
    mid[:, 0] += 2*error
    mid[:, 16] = mid[:, 0]
    trial = trial.astype(v.dtype)
    if not np.all(np.diff(trial, axis=0) > 0):
        raise ValueError("collapsed or reversed bark UV")

    def peak_step(values):
        density = np.diff(values.astype(float), axis=0)/length
        return np.abs(np.diff(density, axis=0)).max()

    # Include both adjacent bands. Tall stems can lose continuity at R1.
    if peak_step(trial) >= peak_step(v):
        return False
    v[2:4] = trial[2:4]
    return True
