"""Q17 offline spill depths on the exported strip. No scene edits."""
from collections import Counter
import csv
from hashlib import sha256
from heapq import heapify, heappop, heappush
from io import StringIO
import json
from reference import trial, write_csv

TRACKS = (("west_outer", 8), ("west_inner", 32))
MESH_SHA = "9c40c463e5ba8a237a1533f470144ad18f93f531d8cc254e7087b697e85aea31"
SECTIONS_SHA = "bc4c2685f3fe714698960ae7ccfaa2ee421f0cd14270e72396776976a33d2ea9"


def read_trial(name, digest):
    data = trial()[name]
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Changed trial input: {name}")
    return json.loads(data)


def topology(mesh):
    """Use only actual triangle edges, including the exported diagonals."""
    adj = [set() for _ in mesh["xyz"]]
    edges = Counter()
    for a, b, c in zip(*[iter(mesh["indices"])] * 3, strict=True):
        for i, j in ((a, b), (b, c), (c, a)):
            adj[i].add(j)
            adj[j].add(i)
            edges[min(i, j), max(i, j)] += 1
    if set(edges.values()) != {1, 2}:
        raise ValueError("Expected an open manifold strip")
    rim = {i for pair, count in edges.items() if count == 1 for i in pair}
    return adj, rim


def spill(y, adj, exits):
    """Minimum possible highest elevation along a path to any free exit."""
    level = [float("inf")] * len(y)
    queue = [(y[i], i) for i in exits]
    heapify(queue)
    for h, i in queue:
        level[i] = h
    while queue:
        h, i = heappop(queue)
        if h != level[i]:
            continue
        for j in adj[i]:
            candidate = max(h, y[j])
            if candidate < level[j]:
                level[j] = candidate
                heappush(queue, (candidate, j))
    if float("inf") in level:
        raise ValueError("No finite spill for a component")
    return level


def line_depths(y):
    """Isolated polyline, both ends free. A diagnostic without lateral paths."""
    return [min(max(y[:i+1]), max(y[i:])) - h for i, h in enumerate(y)]


def cases(mesh):
    adj, rim = topology(mesh)
    width = mesh["columns"]
    ends = {i for i in rim if i < width or i >= len(adj) - width}
    for mm, y in [(0, mesh["base_y"]), (40, [v[1] for v in mesh["xyz"]])]:
        yield mm, y, spill(y, adj, rim), spill(y, adj, ends)


def report(mesh):
    buf = StringIO()
    out = csv.writer(buf, lineterminator="\n")
    out.writerow(["track", "station_m", *[f"{key}_{mm}_{unit}" for mm in (0, 40)
                  for key, unit in (("y", "m"), ("line", "mm"), ("rim", "mm"), ("ends", "mm"))]])
    variants = list(cases(mesh))
    for name, c in TRACKS:
        ids = list(range(c, len(mesh["xyz"]), mesh["columns"]))
        lines = [line_depths([y[i] for i in ids]) for _, y, _, _ in variants]
        for r, (station, i) in enumerate(zip(mesh["stations_m"], ids, strict=True)):
            row = [name, station]
            for (_, y, rim, ends), line in zip(variants, lines, strict=True):
                row.append(f"{y[i]:.8f}")
                row.extend(f"{1000*d:.5f}" for d in (line[r], rim[i]-y[i], ends[i]-y[i]))
            out.writerow(row)
    return buf.getvalue().encode("ascii")


if __name__ == "__main__":
    write_csv(report(read_trial("mesh.json", MESH_SHA)))
