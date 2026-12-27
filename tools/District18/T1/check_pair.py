"""Read a normalized two-cell Tavda snapshot. See result.md for scope and units."""
import json
import sys
from fractions import Fraction
from pathlib import Path

MM = Fraction(1, 1000)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def label(value):
    return isinstance(value, str) and bool(value.strip())


def numbers(values):
    return all(type(v) in (int, Fraction) for v in values)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "repeated JSON key")
    return obj


def shared(a, b):
    for axis in (0, 1):
        s = 1 - axis
        if a[s::2] == b[s::2]:
            for left, right in ((a, b), (b, a)):
                if left[axis + 2] == right[axis]:
                    return axis, right[axis], *a[s::2]
    raise ValueError("need one full shared edge")


def height(points, s):
    if s == points[0][0]:
        return points[0][1]
    for (u, y), (v, z) in zip(points, points[1:]):
        if u < s <= v:
            return y + Fraction(s - u, v - u) * (z - y)
    raise ValueError("outside profile")


def audit(cells):
    require(isinstance(cells, list) and len(cells) == 2, "need two cells")
    ids = [c["id"] for c in cells]
    require(all(map(label, ids)) and ids[0] != ids[1], "invalid cell IDs")
    boxes = [c["bounds"] for c in cells]
    for box in boxes:
        require(len(box) == 4 and numbers(box) and box[0] < box[2] and box[1] < box[3],
                "invalid XZ bounds")
    axis, edge, lo, hi = shared(*boxes)
    print(*ids, "shared", "XZ"[axis], edge, "span", lo, hi)
    status = 0

    def flag(level, *detail):
        nonlocal status
        status = max(status, level)
        print("REVIEW" if level == 1 else "UNKNOWN", *detail)

    def curbs(a, b):
        for key in sorted(a.keys() | b.keys()):
            if not label(key) or not a.get(key) or not b.get(key):
                flag(2, "curb", key, "missing profile or ID")
                continue
            p, q = a[key], b[key]
            for points in (p, q):
                prev = None
                for s, y in points:
                    require(numbers((s, y)) and lo <= s <= hi and (prev is None or prev < s),
                            f"invalid profile {key}")
                    prev = s
            if (p[0][0], p[-1][0]) != (q[0][0], q[-1][0]):
                flag(2, "curb", key, "different coverage")
            samples = sorted({s for s, _ in p + q if max(p[0][0], q[0][0]) <= s
                              <= min(p[-1][0], q[-1][0])})
            if samples:
                delta, s = max((abs(height(p, s) - height(q, s)), s) for s in samples)
                print("curb", key, "samples", len(samples), "max_mm", delta * 1000)
                if delta > MM:
                    flag(1, "curb jump", key, "at", "ZX"[axis], s, "mm", delta * 1000)

    def roads(a, b):
        exits = [[], []]
        for i, rows in enumerate((a, b)):
            for way, to, x, z in rows:
                require(label(way) and numbers((x, z)), "invalid road end")
                pos = (x, z)
                u, s = pos[axis], pos[1 - axis]
                box = boxes[i]
                require(all(box[j] - MM <= pos[j] <= box[j+2] + MM for j in (0, 1)),
                        "road end outside its cell")
                outer = box[axis] if edge == box[axis+2] else box[axis+2]
                if min(s - lo, hi - s, abs(u - outer)) <= MM:
                    flag(2, "outer edge", ids[i], way, x, z, "continuation unverified")
                elif abs(u - edge) <= MM:
                    require(label(to), "missing exit neighbor")
                    exits[i].append((way, to, x, z))
        for i in (0, 1):
            for way, to, x, z in exits[i]:
                hits = sum(w == way and t == ids[i] and to == ids[1-i]
                           and abs(x-X) <= MM and abs(z-Z) <= MM
                           for w, t, X, Z in exits[1-i])
                if hits != 1:
                    flag(2 if hits else 1, "road end", ids[i], way, x, z, "matches", hits)
        print("shared exits", *map(len, exits))

    def objects(a, b):
        seen = {}
        for i, rows in enumerate((a, b)):
            for n, (key, asset, x, y, z) in enumerate(rows):
                require(label(key) and label(asset) and numbers((x, y, z)), "invalid object")
                loc = f"{ids[i]}[{n}]/{key}"
                for token in (("ID", key), ("placement", asset, x, y, z)):
                    if token in seen:
                        flag(1, "duplicate", token[0], seen[token], loc)
                    else:
                        seen[token] = loc

    for check in (curbs, roads, objects):
        name = check.__name__
        try:
            rows = [c[name] for c in cells]
            require(all(isinstance(r, dict if check == curbs else list) for r in rows),
                    "missing or invalid layer")
            print(name, *map(len, rows))
            require(any(rows), "no records in either cell")
            check(*rows)
        except (ValueError, TypeError, KeyError, IndexError) as error:
            flag(2, name, error)
    print("Result", ["CLEAR", "REVIEW", "UNKNOWN"][status])
    return status


if __name__ == "__main__":
    try:
        require(len(sys.argv) == 2, "usage: python -B check_pair.py pair.json")
        sys.exit(audit(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"),
                                  parse_float=Fraction, object_pairs_hook=unique)))
    except (OSError, ValueError, TypeError, KeyError, IndexError) as error:
        print("UNKNOWN input", error)
        sys.exit(2)
