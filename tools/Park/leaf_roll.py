"""Park pollards. Call roll_leaf_fans(green, limbs, habit[1]) after tinting."""

import numpy as np


def roll_leaf_fans(green, limbs, gap_deg):
    """Roll folded sprays in place, preserving both crease vertices and UVs.

    Each primary carries six shoots of 24 sprays in trees.specimen order.
    Give branches pointing toward the authored opening a flatter leaf fan
    and those facing away a steeper one. This is an illustrative bias.
    """
    per_limb = 6 * 24
    if not len(limbs) or green.shape != (len(limbs) * per_limb * 6,):
        raise ValueError("Expected six vertices per spray and 144 sprays per limb")

    gap = np.deg2rad(gap_deg)
    xz = (limbs[:, -1] - limbs[:, 0])[:, (0, 2)]
    reach = np.linalg.norm(xz, axis=1)
    facing = (xz @ [np.cos(gap), np.sin(gap)]) / np.maximum(reach, 1e-12)

    # Fewer limbs grow in the gap. Balance the weights per crown so the
    # opening does not tilt the whole tree in one direction.
    facing -= facing.mean()
    # Give oblique branches a visible share of the roll, then rebalance.
    facing = np.sign(facing) * np.sqrt(np.abs(facing))
    facing -= facing.mean()
    facing /= max(1., np.max(np.abs(facing)))

    cards = green.reshape(-1, 6)
    pos = cards["pos"].astype(float)
    normals = cards["normal"].astype(float)
    crease = pos[:, 4] - pos[:, 1]
    length = np.linalg.norm(crease, axis=1, keepdims=True)
    if np.any(length < 1e-8):
        raise ValueError("Zero-length spray crease")
    axis = crease / length

    # Derivative of squared vertical normal under roll. Bounded by one,
    # invariant to front/back reversal, zero for a vertical crease.
    n = normals[:, 1]
    slope = 2 * n[:, 1] * np.cross(axis, n)[:, 1]
    angle = np.deg2rad(12) * np.repeat(facing, per_limb) * slope
    sine = np.sin(angle)[:, None, None]
    versine = (1 - np.cos(angle))[:, None, None]

    def rotate(v):
        tangent = np.cross(axis[:, None], v)
        return v + sine * tangent + versine * np.cross(axis[:, None], tangent)

    wings = (0, 2, 3, 5)
    root = pos[:, 1:2]
    cards["pos"][:, wings] = root + rotate(pos[:, wings] - root)
    cards["normal"] = rotate(normals)
