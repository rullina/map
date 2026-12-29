"""Preserve the Q32 concave corner during separable world-space filtering."""
import numpy as np

def corner(cells, lo, hi, step, nodes):
    original = set('Q01 Q02 Q03 Q04 Q05 Q06 Q07 Q08 Q09 Q14 Q15 Q16 Q17 Q18 Q19 Q20 Q21 Q22 Q23 Q24 Q33 Q34 Q35 Q36'.split())
    extended = 'Q32' in cells
    end = 394 if extended else 94
    if not original.issubset(cells) or len(cells) != 24 + extended or \
            tuple(lo) != (-1969, -1106) or tuple(hi) != (-169, end):
        raise ValueError('Expected the 24-cell district with optional Q32')
    if not extended:
        return None
    # The seam row belongs to both surfaces for nodal samples. Pixel centres
    # are strictly inside the footprint, with the first Q32 row south of it.
    return round((94 - lo[1]) / step) + int(nodes), round((-469 - lo[0]) / step)

def strips(axis, cut):
    """Return contiguous sections along axis. Never pad across the Q32 seam."""
    if cut is None:
        return (np.s_[:, :],)
    row, col = cut
    if axis == 0:
        return np.s_[:row, :col], np.s_[:, col:]
    return np.s_[:row, :], np.s_[row:, col:]
