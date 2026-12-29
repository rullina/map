"""Bake-only shape and tint for the four grass blades beside each root flare."""

import numpy as np

# Byte sRGB multipliers, in vertex order. Keep the existing tip and dry fraction.
# At .88 the base retains about 76% of tip luminance after FieldSurface decodes sRGB.
ROOT_TINT = np.array([.88, .88, 1.])[:, None]


def soften(half_width, height):
    """After computing the original tips, before assembling XZ and sampling grade.

    Keep each blade's centre, azimuth and tip XZ. Increase the full base by
    7% of the height above 25 mm. Trade that width for vertical length, so
    slender blades fan out most. A further 5% of the old width cushions
    distant coverage. The original grade, exclusion and packing checks apply.
    """
    if height.ndim != 2 or height.shape[1] != 4 or half_width.shape != (*height.shape, 2):
        raise ValueError("Expected four XZ half-widths and heights per root tuft")
    width = 2. * np.linalg.norm(half_width, axis=-1)
    if not (np.isfinite(width).all() and np.isfinite(height).all()
            and (width > 0).all() and (height > 0).all()):
        raise ValueError("Invalid blade dimensions")
    spread = 1. + .07 * np.maximum(height - .025, 0.) / width
    return half_width * (spread + .05)[..., None], height / spread
