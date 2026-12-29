"""Paired static disks on the Q16 export. Model values only, no survey or vehicle dynamics."""
import json

import numpy as np

from entrance import CURB, DATA, NAME, ROAD, require, unit
from test_wheel import centre, section

# TavdaDriveCar dimensions in metres. X is travel from the asphalt edge into the park.
HALF_TRACK, RADIUS = .735, .315
X_MM = np.arange(-550, 501)
CROSSFALL = .04716
# Near station (m), near and far crest heights above the local edge (mm).
# Linear interpolation between the 125 mm ramp knots in kerb.py. None is in the opening.
CASES = ((0., None, None), (2.39, None, 140.), (2.5, 8.675, 140.),
         (2.9, 72., 140.), (3.3, 135.325, 140.), (3.9, 140., 140.))


def surfaces():
    """Use the same float32 collision data and entrance-local metres as test_wheel."""
    doc = json.loads((DATA/(NAME+'.json')).read_bytes())
    district = json.loads((DATA.parent/'quarters/district.json').read_bytes())
    delta = np.array(district['origin_world'], 'f4').astype(float)-doc['origin']
    ground = np.array(district['walk_vertices'], 'f4').astype(float)+delta
    vertices = [[p[k] for k in 'xyz'] for p in doc['kerbVertices']]
    solid = np.array(vertices, 'f4').astype(float)
    return (ground[np.array(district['walk_triangles']).reshape(-1, 3)],
            solid[np.array(doc['kerbFaces']).reshape(-1, 3)], CURB-doc['origin'][::2])


def design_profile():
    """Independently sample the nominal roof every 0.5 mm, relative to a disk on grade."""
    u = np.linspace(8.5, 153.5, 291)
    bevel = np.interp(u, [8.5, 15.5, 146.5, 153.5], [-3.4, 0, 0, -3.4])
    square = (1000*RADIUS)**2-(X_MM[:, None]-u)**2
    roof = np.where(square >= 0, bevel+np.sqrt(np.maximum(square, 0)), -np.inf)
    floor = 1000*RADIUS*np.hypot(1, CROSSFALL)-CROSSFALL*X_MM
    return roof.max(axis=1)-floor


def sweep(triangles, wheels, tangent, inward):
    return 1000*np.array([centre(section(triangles, p, tangent, inward), X_MM/1000, RADIUS)
                          for p in wheels])


def check_pair(floor, kerb, design, grade, label):
    """Compare simultaneous right minus left hub heights, including the street slope."""
    def compare(actual, expected, name):
        error = actual-expected
        i = np.argmax(abs(error))
        require(abs(error[i]) < .2, f'{label} {name} at {X_MM[i]} mm: error {error[i]:+.3f} mm')

    require(np.isfinite(floor).all(), f'{label} missing ground')
    hub = np.maximum(floor, kerb)
    require(np.isfinite(hub).all(), f'{label} invalid support')
    compare(hub[1]-hub[0], grade+design[1]-design[0], 'hub R-L')
    compare(floor[1]-floor[0], grade, 'ground R-L')
    lifts = hub-floor
    compare(lifts[1]-lifts[0], design[1]-design[0], 'lift R-L')
    for side, lift, expected in zip(('left', 'right'), lifts, design):
        require(np.array_equal(lift > 0, expected > 0), f'{label} {side} kerb contact interval')
        compare(lift, expected, side+' lift')
        # R-L can plateau. Each disk peaks about 14.8 mm past the 146.5 mm crest edge.
        if expected.any():
            peak = X_MM[np.argmax(lift)]
            require(abs(peak-161) <= 1, f'{label} {side} peak at {peak} mm')


def reject(reason, floor, kerb, design, grade):
    try:
        check_pair(floor, kerb, design, grade, 'synthetic')
    except ValueError as error:
        if reason not in str(error):
            raise
    else:
        raise AssertionError('missed negative: '+reason)


def test_axle_profile():
    ground, solid, edge = surfaces()
    profile = design_profile()
    # Ground-only hub R-L in mm on the exported west and east approaches.
    for sign, grade in ((-1, -21.193), (1, -21.214)):
        tangent = unit(ROAD[2+sign]-ROAD[2])
        inward = sign*np.array([tangent[1], -tangent[0]])
        # Unity local +Z aims into the park. Right is up cross forward in world XZ.
        right = np.array([inward[1], -inward[0]])
        for station, near, far in CASES:
            mid = edge+(station+HALF_TRACK)*tangent
            wheels = mid+np.outer([-HALF_TRACK, HALF_TRACK], right)
            floor = sweep(ground, wheels, tangent, inward)
            kerb = sweep(solid, wheels, tangent, inward)
            rises = (near, far) if sign < 0 else (far, near)
            design = [np.zeros_like(X_MM) if h is None else np.maximum(0, profile+h)
                      for h in rises]
            check_pair(floor, kerb, design, grade, f'Q16 near {sign*station:+.2f} m')

            if station == 2.9:
                swapped = floor+(kerb-floor)[::-1]  # Exchange lifts, keep the local grades.
                reject('hub R-L', floor, swapped, design, grade)
                # Each disk stays within 0.2 mm, but the pair is off by 0.3 mm.
                biased = kerb.copy()
                biased[:, abs(X_MM-81) <= 5] += np.array([[-.15], [.15]])
                reject('hub R-L', floor, biased, design, grade)
                gap = floor.copy()
                gap[0, X_MM == 161] = -np.inf  # Kerb support would mask this hole.
                reject('missing ground', gap, kerb, design, grade)
            if station == 3.9:
                # Moving the full kerb along grade preserves peak lifts and hub R-L.
                shift = .020*np.array([inward[0], -CROSSFALL, inward[1]])
                moved = sweep(solid+shift, wheels, tangent, inward)
                reject('kerb contact interval', floor, moved, design, grade)
    print(f'PASS Q16 design, {2*len(CASES)} paired sweeps, 1 mm spacing, signed hub R-L, '
          'ground, lift and position, 8 negatives rejected')


if __name__ == '__main__':
    test_axle_profile()
