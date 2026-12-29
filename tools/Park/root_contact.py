"""Colour one Park root lobe after ease_root, before zipping its vertices."""
from math import cos, dist, isfinite, sin
from struct import Struct


_POSITION = Struct("<3f")
_W1 = (-636.02, -750.50)  # Stem XZ in crowns.json
# Sources for the eight sole vertices, then the heel and tip caps.
_SPLITS = (4, 0, 9, 5, 14, 10, 19, 15, 0, 1, 2, 3, 4, 15, 16, 17, 18, 19)


def _smooth(t):
    t = max(0., min(1., t))
    return t*t*(3. - 2.*t)


def shade_root(points, colors, origin, grade):
    """Return new RGBA8 tuples for root_collars._lobe. Pass its original colours."""
    if len(points) != 38 or len(colors) != 38:
        raise ValueError("Expected one four-rib Park root with sole and caps")
    xyz = tuple(tuple(map(float, p)) for p in points)
    rgba = tuple(map(tuple, colors))
    if len(set(xyz[:20])) != 20 or any(
            xyz[i] != xyz[j] or rgba[i] != rgba[j] for i, j in enumerate(_SPLITS, 20)):
        raise ValueError("Check root layout and split vertices")

    ox, oy, oz = map(float, origin)
    # As in fringe._patch, the heel centre is halfway to the buttress in XZ.
    # Select the whole lobe within the 1 mm stem tolerance of collars().
    stem = (ox + 2*xyz[2][0] - xyz[7][0], oz + 2*xyz[2][2] - xyz[7][2])
    # W1's basal texture and rib shading already darken the edge. The buried
    # vertices also tint the exposed triangles through linear interpolation.
    occlusion, warmth = (.030, .40) if dist(stem, _W1) < .001 else (.055, 1.)

    result = []
    for p, (r, g, b, a) in zip(xyz[:20], rgba[:20], strict=True):
        # Sample the rendered TVD1 position. Double precision can change
        # an 8-bit rounding decision on a sloped triangle.
        x, y, z = _POSITION.unpack(_POSITION.pack(*p))
        x, z = x + ox, z + oz
        if not (isfinite(x) and isfinite(z)):
            raise ValueError("Invalid root coordinates")
        gap = y + oy - float(grade(x, z, "Q17" if z < -806 else "Q16"))
        if not isfinite(gap):
            raise ValueError("Missing grade under root")

        # Keep the upper bark. Contact peaks 10 mm below grade. A warmer
        # soil stain peaks at grade and varies smoothly in world space.
        contact = occlusion * _smooth((.045 - gap) / .055)
        stain = warmth * _smooth((.045 - gap) / .045) * (.72 + .28*sin(6*x + 3*z)*cos(5*z - 2*x))
        # Scale the existing sRGB bytes, retaining the authored rib shading.
        rgb = tuple(round(c * (1. - contact - loss*stain))
                    for c, loss in zip((r, g, b), (.008, .026, .050), strict=True))
        result.append(rgb + (a,))

    return tuple(result) + tuple(result[j] for j in _SPLITS)
