"""sRGB8 for the five rings and two fan centres in Park pollards._cut."""
import numpy as np


def cut_rgb(bark, t, ridge, phase, *, stub_id=None):
    """Return new RGB bytes in shell order. Angles in radians, bark in byte units.

    Side cuts may pass (tree label, authored azimuth in degrees) as stub_id.
    The first ring and buried hub retain the original truncation. No positions,
    material data, alpha or tree RNG enter this illustrative colour model.
    """
    bark = np.asarray(bark, dtype=float)
    t, ridge = np.asarray(t, dtype=float), np.asarray(ridge, dtype=float)
    n = t.size
    if n not in (6, 11) or t.shape != (n,) or ridge.shape != (n,) or bark.shape != (3,):
        raise ValueError("Expected one 6- or 11-sided cut and a bark RGB triple")
    if not (np.ndim(phase) == 0 and np.isfinite(phase) and np.isfinite(bark).all()
            and np.isfinite(t).all() and np.isfinite(ridge).all()):
        raise ValueError("Non-finite cut input")

    # Suppress the alternating three-lobe signal on six-sided stubs. Let a
    # broader variation follow the rolled bark down the visible outside wall.
    wave = np.cos(t + 2*phase)
    relief = (.11 if n == 11 else .05)*ridge + .08*wave
    age = .5 + .5*np.sin(2*phase)
    wood = .30*bark + [118, 100, 79] - age*np.array([15, 11, 7])

    # A few cuts have a single darker sector across the lip and exposed wood.
    # Key this to the authored cut phase, independent of camera and bake order.
    strength = np.clip((np.cos(3*phase) - .75)/.10, 0, 1)
    stain = strength * (.5 + .5*np.cos(t - phase))**4

    rgb = np.empty((5*n + 2, 3))
    rings = rgb[:-2].reshape(5, n, 3)
    rings[0] = .85*bark * (1 + .085*ridge - .035*np.sin(t))[:, None]
    rings[1] = bark * (.99 + relief - .16*stain)[:, None]
    rings[2] = (.56*bark + .44*wood) * (1.035 + relief - .245*stain)[:, None]
    rings[3] = bark * (.98 + .55*relief - .24*stain)[:, None]
    rings[4] = wood * (1 + .035*wave + .02*ridge - .26*stain)[:, None]
    rgb[-2] = bark
    rgb[-1] = bark*[.95, .89, .82] - age*np.array([14, 10, 6]) - strength*np.array([5, 4, 3])

    if n == 6 and stub_id == ("E1", 129):
        # On the largest E1 stub, the three-lobe ridge alternates every vertex.
        # Smooth each closed rim separately before tinting one broad sector.
        face = rings[3:5]
        face[:] = .5*face + .25*(np.roll(face, 1, axis=1) + np.roll(face, -1, axis=1))
        sector = (.5 + .5*np.cos(t - phase))[:, None]
        rings[3] -= sector * [5, 4, 2]
        rings[4] += sector * [7, 3, 0] + [2, 1, -1]
        rgb[-1] += [3, -1, -3]

    return np.clip(rgb, 0, 255).astype(np.uint8)
