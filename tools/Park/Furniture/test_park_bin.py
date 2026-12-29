"""Check the detached bin geometry and finish."""
from math import isfinite
from park_bin import profile, tone


def radius_at(path, z):
    for (r, a), (s, b) in zip(path, path[1:]):
        if a <= z <= b:
            return r + (s - r) * (z - a) / (b - a)
    raise AssertionError(z)


def check():
    points = profile()
    strips = [tone(i) for i in range(len(points) - 1)]
    assert len(set(points)) == len(points)
    assert all(isfinite(r) and isfinite(z) and r > 0 for r, z in points)
    assert points[0][1] == 0 < points[-1][1] < 0.66
    assert max(z for r, z in points) == 0.66
    assert 2 * max(r for r, z in points) == 0.40
    top = next(i for i, (_, z) in enumerate(points) if z == 0.66)
    outside, inside = points[:top + 1], points[:top:-1]
    assert inside[-1][1] == 0.66 and strips[top] == "rim"
    for side in (outside, inside):
        assert all(a[1] < b[1] for a, b in zip(side, side[1:]))
    # The radial gap is linear between successive heights from either wall.
    gap = min(radius_at(outside, z) - radius_at(inside, z)
              for _, z in points if z >= points[-1][1])
    assert gap > 0
    assert points[0][0] < radius_at(outside, 0.55) < radius_at(outside, 0.63)
    assert radius_at(outside, 0.58) < min(radius_at(outside, z) for z in (0.57, 0.59))
    assert [s for i, s in enumerate(strips) if not i or s != strips[i-1]] == [
        "grey", "shadow", "grey", "rim", "shadow"]
    assert all(tone(i) == "shadow" for i in range(top + 2, len(strips)))
    assert tone(next(i for i, p in enumerate(outside) if p[1] > 0.58) - 1) == "shadow"
    print(f"PASS: {len(points)} rings, {len(strips)} strips, minimum radial gap {gap*1000:.2f} mm")


if __name__ == "__main__":
    check()
