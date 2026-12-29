"""Q16 west apron edge against the district walk floor. The stone is visual only."""
from collections import Counter
from itertools import pairwise

import numpy as np

import entrance as park
from check_routes import height, hits, intervals, walk_mesh
from entrance import require
from entrance_blender import HEADER, read_tvd1


def apron_faces():
    # The kerb shares STONE. Identify the final sheet by its generated float32
    # positions, independent of colour and of the size of earlier batches.
    mesh = park.Mesh()
    park.apron(mesh)
    expected = np.concatenate(mesh.parts)["pos"][np.concatenate(mesh.groups[park.STONE])]
    doc, origin, raw, offset = read_tvd1(park.DATA / (park.NAME + ".json"))
    vertices = np.frombuffer(raw, park.LAYOUT, doc["vertices"], HEADER.size)
    indices = np.frombuffer(raw, "<u4", offset=offset)
    count = 3*len(expected)
    require(doc["materials"][park.STONE]["indices"] >= count, "Incomplete STONE group")
    end = sum(m["indices"] for m in doc["materials"][:park.STONE+1])
    sheet = indices[end-count:end].reshape(-1, 3)
    packed = vertices["pos"][sheet]
    require(np.array_equal(packed, expected) and np.array_equal(origin, park.ORIGIN),
            "Review packed apron positions or STONE order")
    return packed.astype(float) + origin


def west_edge(faces):
    # TVD1 sheets repeat vertices per face. Cancel the shared edges by XYZ.
    counts = Counter(tuple(sorted((tuple(a), tuple(b))))
                     for tri in faces for a, b in zip(tri, np.roll(tri, 1, axis=0)))
    require(max(counts.values()) <= 2, "Non-manifold apron")
    west = {edge for edge, n in counts.items() if n == 1
            and all((p[::2]-park.MID) @ park.ALONG < 0 for p in edge)}
    chain = sorted({p for edge in west for p in edge}, key=lambda p: (p[::2]-park.MID) @ park.IN)
    require(len(chain) == 9 and {tuple(sorted(pair)) for pair in pairwise(chain)} == west,
            "Expected one continuous west edge including both native splits")
    xyz = np.array(chain)
    ends = (xyz[[0, -1], ::2]-park.MID) @ np.column_stack((park.ALONG, park.IN))
    np.testing.assert_allclose(ends, [(-2.52, -17.06), (-2.87, 1.31)], rtol=0, atol=1e-6)
    return xyz


def profile(edge, walk):
    """Return plan distance from the street (m) and stone minus walk height (mm)."""
    samples = []
    distance = 0.
    for a, b in pairwise(edge):
        p, q = a[::2], b[::2]
        length = np.linalg.norm(q-p)
        require(length > 0, "Collapsed apron edge")
        spans = intervals(walk, p, q)
        knots = sorted({0., 1., *(t for span in spans for t in span[:2] if 0 < t < 1)})
        # Between knots the same faces support the edge. Both heights are
        # affine there, so each extreme occurs at an endpoint.
        for lo, hi in pairwise(knots):
            require(hits(spans, (lo+hi)/2, 1e-12),
                    f"Missing walk support after {distance+lo*length:.9f} m")
        for t in knots:
            at = distance + t*length
            floors = [height(s, t) for s in hits(spans, t, 1e-12)]
            require(floors and max(floors)-min(floors) < 1e-9, f"Ambiguous floor at {at:.9f} m")
            gap = (a[1]+t*(b[1]-a[1])-floors[0])*1000
            # Incident faces can report the same crossing a few ulps apart.
            if samples and at-samples[-1][0] < 1e-9:
                require(abs(gap-samples[-1][1]) < 1e-6, f"Floor jump at {at:.9f} m")
            else:
                samples.append((at, gap))
        distance += length
    return np.array(samples).T


def check_lip(stations, gaps):
    # apron() adds 4 mm. The 1 micrometre margin pins this serialized model.
    residual = abs(gaps-4.)
    i = residual.argmax()
    require(residual[i] <= .001, f"West lip {gaps[i]:+.6f} mm at {stations[i]:.6f} m")


def test_apron_west():
    edge = west_edge(apron_faces())
    walk = walk_mesh()
    stations, gaps = profile(edge, walk)
    check_lip(stations, gaps)
    # The walk diagonal and grid edge miss the corresponding stone vertices
    # by only 13.46 and 13.14 micrometres. Keep both short spans.
    require(len(stations) == 11, "Expected nine stone vertices and two walk crossings")
    np.testing.assert_allclose(stations[[3, 6, -1]], [1.943648942, 12.103689053, 18.886440058],
                               rtol=0, atol=1e-7)

    raised = edge.copy()
    raised[-1, 1] += .015
    at, bad = profile(raised, walk)
    np.testing.assert_array_equal(at, stations)
    np.testing.assert_allclose(bad-gaps, [0.]*(len(gaps)-1)+[15.], rtol=0, atol=1e-8)
    with np.testing.assert_raises_regex(ValueError, r"West lip \+19\..* at 18\.886440 m"):
        check_lip(at, bad)
    print(f"PASS Q16 west {stations[-1]:.9f} m, {len(stations)-1} spans, "
          f"visual minus walk {gaps.min():+.9f} to {gaps.max():+.9f} mm, "
          f"peak at {stations[gaps.argmax()]:.9f} m, lifted corner rejected")


def test_diagonal():
    # Synthetic nonplanar square. The endpoints match the visual bias but
    # the diagonal at z = 0.25 m hides a further 7.5 mm of separation.
    nw, se = (0., 0., 0.), (1., 0., 1.)
    walk = [(nw, (0., .020, 1.), se), (nw, se, (1., .020, 0.))]
    edge = np.array([[.25, .009, 0.], [.25, .019, 1.]])
    at, gaps = profile(edge, walk)
    np.testing.assert_allclose(at, [0., .25, 1.], rtol=0, atol=1e-12)
    np.testing.assert_allclose(gaps, [4., 11.5, 4.], rtol=0, atol=1e-9)
    with np.testing.assert_raises_regex(ValueError, r"West lip \+11\.500000 mm at 0\.250000 m"):
        check_lip(at, gaps)
    with np.testing.assert_raises_regex(ValueError, "Missing walk support"):
        profile(edge, walk[:1])
    print("PASS synthetic diagonal peak and missing support rejected")


if __name__ == "__main__":
    test_apron_west()
    test_diagonal()
