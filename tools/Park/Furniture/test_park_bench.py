"""Check the detached bench geometry and contacts."""
from itertools import combinations
from math import isclose, isfinite

from park_bench import parts


def check():
    boxes = parts()
    assert isinstance(boxes, list) and boxes == parts()
    bounds, materials, radii = {}, {}, {}
    for item in boxes:
        name, mat, centre, size, bevel = item
        assert isinstance(item, tuple) and name and name not in bounds
        assert mat in ("steel", "timber") and len(centre) == len(size) == 3
        assert all(map(isfinite, (*centre, *size, bevel))) and 0 < 2 * bevel < min(size)
        bounds[name] = tuple((c - d / 2, c + d / 2) for c, d in zip(centre, size))
        materials[name], radii[name] = mat, bevel
        assert bounds[name][2][0] >= 0
        if mat == "timber":
            assert bounds[name][2][0] > 0

    def envelope(names):
        return tuple((round(min(bounds[n][i][0] for n in names), 9),
                      round(max(bounds[n][i][1] for n in names), 9)) for i in range(3))

    assert envelope(bounds) == ((-.92, .92), (-.245, .35), (0, .86))
    seat = [n for n in bounds if n.startswith("seat_")]
    assert len(seat) == 5 and envelope(seat) == ((-.853, .853), (-.245, .245), (.41, .45))
    assert bounds["back_lower"][2][1] < bounds["back_upper"][2][0]
    feet = {n for n in bounds if bounds[n][2][0] == 0}
    assert len(feet) == 4 and all(n.endswith("_leg") for n in feet)

    # Accept only face contacts retaining a flat patch after both bevels.
    links = {n: set() for n in bounds}
    for a, b in combinations(bounds, 2):
        overlaps = [min(x[1], y[1]) - max(x[0], y[0])
                    for x, y in zip(bounds[a], bounds[b])]
        assert min(overlaps) <= 1e-9, ("interpenetration", a, b)
        if (isclose(min(overlaps), 0, abs_tol=1e-9)
                and sorted(overlaps)[1] > 2 * max(radii[a], radii[b])):
            links[a].add(b)
            links[b].add(a)

    # Timber must never be needed to connect two steel subassemblies.
    steel = {n for n in bounds if materials[n] == "steel"}
    grounded = {min(feet)}
    for _ in range(len(steel)):
        grounded |= {n for n in steel if links[n] & grounded}
    assert grounded == steel, steel - grounded
    for n in bounds.keys() - steel:
        assert links[n] & grounded, ("floating", n)
        if n.startswith("back_"):
            assert {"left_back_post", "right_back_post"} <= links[n]
        else:
            assert any(isclose(bounds[n][2][0], bounds[s][2][1])
                       for s in links[n] & grounded), ("no bearing", n)
    print(f"PASS: {len(boxes)} boxes, {len(steel)} steel, {len(boxes)-len(steel)} timber,"
          f" {len(feet)} feet, {sum(map(len, links.values()))//2} face contacts,"
          " 0 floating, 0 overlaps")


if __name__ == "__main__":
    check()
