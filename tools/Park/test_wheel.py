"""Q16 static wheel support across the exported kerb. No tyre or suspension model."""
import json

import numpy as np

from entrance import CURB, DATA, NAME, ROAD, require, unit


def section(triangles, origin, tangent, normal):
    """Intersect triangles with the vertical plane of a wheel at one station."""
    delta = triangles[:, :, ::2]-origin
    d = delta @ tangent
    mask = (d.min(axis=1) <= 0) & (d.max(axis=1) > 0)
    cross = delta[mask] @ normal
    for row, x, y in zip(d[mask], cross, triangles[mask, :, 1]):
        ends = []
        for i in range(3):
            if (row[i] > 0) != (row[i-1] > 0):
                t = row[i]/(row[i]-row[i-1])
                ends.append((x[i]+t*(x[i-1]-x[i]), y[i]+t*(y[i-1]-y[i])))
        (a, h), (b, k) = sorted(ends)
        if b >= -1 and a <= 1 and b-a > 1e-8:
            yield a, b, h, (k-h)/(b-a)


def centre(profile, x, radius):
    """Maximum support from each segment, at tangency or a clipped endpoint."""
    best = np.full_like(x, -np.inf)
    for a, b, h, slope in profile:
        t = np.clip(x+radius*slope/np.hypot(1, slope), a, b)
        square = radius**2-(x-t)**2
        height = h+slope*(t-a)+np.sqrt(np.maximum(0, square))
        best = np.maximum(best, np.where(square >= 0, height, -np.inf))
    return best


def test_wheel():
    doc = json.loads((DATA/(NAME+'.json')).read_bytes())
    district = json.loads((DATA.parent/'quarters/district.json').read_bytes())
    delta = np.array(district['origin_world'], 'f4').astype(float)-doc['origin']
    ground = np.array(district['walk_vertices'], 'f4').astype(float)+delta
    ground = ground[np.array(district['walk_triangles']).reshape(-1, 3)]
    vertices = [[p[k] for k in 'xyz'] for p in doc['kerbVertices']]
    solid = np.array(vertices, 'f4').astype(float)[np.array(doc['kerbFaces']).reshape(-1, 3)]
    # On a planar crossfall the peak occurs at the inner end of the flat crest.
    # Moving that edge 7 mm towards the road at 4.716% grade reduces each peak by 0.330 mm.
    stations = [(0, 0), (2.5, 15.58), (2.9, 78.91), (3.3, 142.23), (3.9, 146.91), (6.9, 146.91)]
    x = np.linspace(-.55, .50, 1051)
    for sign in (-1, 1):
        tangent = unit(ROAD[2+sign]-ROAD[2])
        normal = sign*np.array([tangent[1], -tangent[0]])
        for station, expected in stations:
            origin = CURB-doc['origin'][::2]+station*tangent
            base = list(section(ground, origin, tangent, normal))
            kerb = list(section(solid, origin, tangent, normal))
            for radius in (.27, .33, .39):
                floor = centre(base, x, radius)
                require(np.isfinite(floor).all(), 'Missing ground in wheel sweep')
                lift = np.maximum(centre(kerb, x, radius)-floor, 0)*1000
                require(abs(lift.max()-expected) < .2 and lift[0] == lift[-1] == 0,
                        f'Kerb at {sign*station} m, radius {radius} m: {lift.max():.3f} mm')
    print('PASS 36 rigid disk sections, 3 radii, crossing clear, both ramps and full kerbs')


if __name__ == '__main__':
    test_wheel()
