"""Generate a private bark pair for the dark ГПКиО frontage.

The sampling origin is constant across a whole wall or root lobe. Neither
generation nor selection needs the Park RNG or a reference photograph.
"""
import io

import numpy as np
from PIL import Image

TEXTURES = ("63958ecbd7ba31f2900a0ac3.bytes", "012e92e343d33d9205a95b30.bytes")
WIDTH, HEIGHT = 768, 4096
START = (0, 1440, 2784, HEIGHT)  # bottom to top, in texels
# (strip, sixteenth of a turn) for each primary, then its optional leader.
# Keep the tallest W1/W4 on A. Adjacent stems never use the same strip.
ORIGINS = {
    "W1": ((0, 0),), "W2": ((1, 3),), "W3": ((2, 7),), "W4": ((0, 5),),
    "W5": ((2, 11),), "W6": ((1, 6),), "W7": ((0, 9),),
    "E1": ((1, 1), (2, 15)), "E2": ((0, 13), (1, 10)),
    "E3": ((2, 3),), "E4": ((1, 14),),
}


def origin(label, bark, axis=0):
    """Return an additive sample offset in UV units, or None for original N2."""
    if label not in ORIGINS:
        return None
    choices = ORIGINS[label]
    if bark != "grey" or not 0 <= axis < len(choices):
        raise ValueError(f"Unexpected frontage bark or axis: {label}/{bark}/{axis}")
    strip, sector = choices[axis]
    return sector / 16, START[strip] / HEIGHT


def _strip(index):
    """Bottom-up array. Periodic U, nonperiodic V. One RNG per independent strip."""
    rng = np.random.Generator(np.random.PCG64(0xB451 + index))
    h = START[index + 1] - START[index]
    v = (np.arange(h, dtype=np.float32)[:, None] + .5) / HEIGHT
    u = np.arange(WIDTH, dtype=np.float32)[None, :]

    def field(nx, ny):
        # Neighbouring cells from the opposite edge provide cubic support at U=0.
        lattice = rng.standard_normal((ny, nx), dtype=np.float32)
        padded = np.pad(lattice, ((0, 0), (2, 2)), mode="wrap")
        return np.asarray(Image.fromarray(padded).resize(
            (WIDTH, h), Image.Resampling.BICUBIC, box=(2, 0, nx+2, ny)))

    # Slow cambial drift and short irregular breaks. Warp only the synthesis
    # domain. The texture lookup on the mesh is always a pure translation.
    drift = 9*field(10, 5) + 3.1*field(27, 18) + .95*field(92, 73) + .40*field(242, 323)
    rows = np.arange(h)[:, None]

    def fibre(nx, ny, amount=1.):
        a = field(nx, ny)
        x = u + amount * drift
        x0 = np.floor(x).astype(np.int32)
        f = x - x0.astype(np.float32)
        return (1-f)*a[rows, x0 % WIDTH] + f*a[rows, (x0+1) % WIDTH]

    plate = fibre(21, 8)
    strands = fibre(98, 38, .83)
    wood = fibre(232, 107, .61)
    pores = field(490, 710)
    grit = field(713, 1240)
    # Narrow valleys interrupt at plate ends. Offset shoulders lift the edges.
    split = fibre(58, 15) + .24*strands + .14*wood + .072*pores
    broken = np.clip(.85 + .35*field(43, 34), 0, 1)
    cleft = np.clip((-split-.55)*1.7, 0, 1)**1.5 * broken
    lip = np.clip(1 - np.abs(split+.40)*3, 0, 1) * broken
    small = np.clip((-fibre(170, 63, .75) - .64 + .21*pores)*1.6, 0, 1)
    # Intermittent splits in the grain, with an exposed edge next to each.
    edge = fibre(101, 23, .89) + .13*wood + .074*pores
    fleck = np.clip(.32 - .38*strands + .22*field(59, 91), 0, 1)
    score = np.clip(1-3.9*np.abs(edge), 0, 1)*fleck
    rim = np.clip(1-4.1*np.abs(edge-.33), 0, 1)*fleck
    # Retain the N2 base-to-shaft tone transition. RGB is sRGB byte space.
    t = np.clip((.136 - v)/.108 + .105*field(8, 8), 0, 1)
    foot = t*t*(3-2*t)
    grain = 10*wood + 6*pores + 4*grit
    tone = (11*plate + 12*strands + grain + 18*lip + 17*rim - 41*score
            - (64+6*foot)*cleft - 36*small)
    light = 192 - 73*foot + (tone-tone.mean())*(.90 + .19*foot)
    warm = 1 + 1.13*foot + np.clip(.23*plate+.16*wood, -.65, .65)
    # Smooth shoulders keep groove detail after the dark vertex tint and
    # avoid clipping the warm channel on the lifted rims.
    low = np.maximum(72-light, 0)
    high = np.maximum(light+6*warm-231, 0)
    light += low*low/(low+30) - high*high/(high+24)
    rgb = np.stack((light+6*warm, light, light-8*warm), axis=-1)
    albedo = np.clip(np.rint(rgb), 0, 255).astype(np.uint8)

    # Shared height features drive relief. V increases up the stem. Differentiate
    # within each strip so no tap reads the next tree's basal tone.
    z = (.24*plate + .20*strands + .127*wood + .066*pores + .046*grit
         + .084*lip - .68*cleft - .25*small + .085*rim - .28*score)
    dx = np.roll(z, 1, 1) - np.roll(z, -1, 1)
    dy = -2*np.gradient(z, axis=0)
    n = np.stack((dx, dy, np.ones_like(z)), axis=-1)
    n /= np.sqrt((n*n).sum(axis=-1, keepdims=True))
    normal = np.rint(127.5*(n+1)).astype(np.uint8)
    return albedo, normal


def generate():
    """RGB8 sRGB base and RGB8 linear tangent normal in PNG row order."""
    color = np.empty((HEIGHT, WIDTH, 3), dtype=np.uint8)
    normal = np.empty_like(color)
    for i, (lo, hi) in enumerate(zip(START, START[1:])):
        color[::-1][lo:hi], normal[::-1][lo:hi] = _strip(i)
    return color, normal


def encode(array):
    """Matching PNG payload for a private .bytes texture."""
    f = io.BytesIO()
    Image.fromarray(array).save(f, format="PNG", compress_level=4)
    return f.getvalue()


if __name__ == "__main__":
    import argparse
    from hashlib import sha256
    from pathlib import Path

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    folder = Path(__file__).resolve().parents[2]/"Assets/StreamingAssets/Details/Textures"
    for name, pixels in zip(TEXTURES, generate(), strict=True):
        image = encode(pixels)
        if sha256(image).hexdigest()[:24] != name[:24]:
            raise ValueError("Check PNG encoder and texture bindings")
        if args.write:
            (folder/name).write_bytes(image)
        elif (folder/name).read_bytes() != image:
            raise ValueError("Stale frontage texture")
        print(name, len(image))
