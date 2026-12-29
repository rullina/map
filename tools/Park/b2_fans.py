"""Separate three close folded sprays on B2. Illustrative angles, local XYZ."""

import hashlib

import numpy as np


# Zero-based spray in foliage order, degrees about vertex 1 -> 4.
# Keep 1128, 1511 and 2276 fixed. Each pair had over 400 cm² of wing
# overlap within 10 mm at less than 5 degrees before the roll.
_TURNS = ((1129, 4), (1498, 6), (2278, -2))

# Bind the sparse selection to the reviewed post-tint B2 buffer. Recheck
# the pairs and their neighbors if the generator or spray order changes.
_INPUT = "0e3ce7666a1c04f94730290088695a904087e123adda7e4952d4cba6a997614d"


def apply(green):
    """Roll both wings in place once, after tint_leaf_sprays in specimen()."""
    if green.shape != (19 * 6 * 24 * 6,) or hashlib.sha256(green.tobytes()).hexdigest() != _INPUT:
        raise ValueError("Recheck fan clearance for changed or untinted B2 sprays")

    cards = green.reshape(-1, 6)
    wings = [0, 2, 3, 5]
    for index, degrees in _TURNS:
        card = cards[index]
        root, tip = card["pos"][[1, 4]].astype(float)
        axis = (tip - root) / np.linalg.norm(tip - root)
        angle = np.deg2rad(degrees)
        sine, versine = np.sin(angle), 1 - np.cos(angle)

        def rotate(v):
            tangent = np.cross(axis, v)
            return v + sine * tangent + versine * np.cross(axis, tangent)

        # Keep both crease positions bit-exact. Their shading normals still turn.
        card["pos"][wings] = root + rotate(card["pos"][wings] - root)
        card["normal"] = rotate(card["normal"].astype(float))
