"""Illustrative straight swale in local metres. No survey, placement or engine."""
import argparse
import json
from dataclasses import asdict, dataclass, replace
from math import isfinite
from pathlib import Path
from sys import float_info

HALO = 1.0
STEPS = 16  # intervals per runout
EPS = 1e-9  # minimum resolved spacing in metres


def finite(v):
    return type(v) in (int, float) and abs(v) <= float_info.max


@dataclass(frozen=True)
class Swale:
    channel_width_m: float
    floor_width_m: float
    depth_m: float
    length_m: float
    runout_m: float

    def __post_init__(self):
        if not all(map(finite, asdict(self).values())):
            raise ValueError("Use finite dimensions in metres")
        if not 0 < self.floor_width_m < self.channel_width_m:
            raise ValueError("Require 0 < floor width < lip-to-lip width")
        if not 0 < self.runout_m < self.length_m / 2:
            raise ValueError("Runouts must be positive and leave a full-depth interval")
        if self.depth_m != 0 and self.depth_m < EPS:
            raise ValueError("Depth must be zero or at least 1 nm")

    def drop(self, station_m):
        """Positive depth along the floor. Both end slopes vanish analytically."""
        if not finite(station_m):
            raise ValueError("Use a finite station in metres")
        t = min(1., max(0., min(station_m, self.length_m - station_m) / self.runout_m))
        return self.depth_m * (t*t*(3 - 2*t))

    def mesh(self):
        w, f = self.channel_width_m / 2, self.floor_width_m / 2
        # Sample the straight banks in quarters and keep both floor breaks.
        right = [(0., 1.), (f, 1.), *((f + (w-f)*t, 1-t) for t in (.25, .5, .75)),
                 (w, 0.), (w + HALO, 0.)]
        columns = [(-x, a) for x, a in right[:0:-1]] + right
        start = [-HALO] + [self.runout_m * (i/STEPS) for i in range(STEPS+1)]
        zs = start + [self.length_m/2] + [self.length_m-z for z in reversed(start)]
        # Strictly increasing grid lines make XZ cells disjoint, even at zero depth.
        for axis in ([x for x, _ in columns], zs):
            if any(not isfinite(b-a) or b-a < EPS for a, b in zip(axis, axis[1:])):
                raise ValueError("Collapsed or reversed grid interval")
        xyz = []
        for z in zs:
            d = self.drop(z)
            xyz.extend([x, -d*a if d and a else 0., z] for x, a in columns)
        indices, bands = [], []
        n = len(columns)
        for row in range(len(zs)-1):
            for col in range(n-1):
                i = row*n + col
                j = i + n
                # Alternating diagonals preserve both symmetries. Winding faces +Y.
                if (row + col) % 2:
                    indices.extend((i, j, j+1, i, j+1, i+1))
                else:
                    indices.extend((i, j, i+1, i+1, j, j+1))
                channel = 0 < col < n-2 and 0 < row < len(zs)-2
                bands.extend([int(channel)] * 2)
        return dict(mode="illustrative_unlocated", observed_depth_m=None,
                    coordinates="local XYZ metres, Y up, X across, Z station",
                    parameters=asdict(self), runout="smoothstep", halo_m=HALO,
                    surfaces={"render": "top", "walk": "top"},
                    top=dict(xyz=xyz, indices=indices, bands=bands,
                             band_names=["grade", "channel"], stations_m=zs, columns=n))


def section(mesh, station_m):
    """Intersect the exported triangle edges, including diagonals between rows."""
    if not finite(station_m) or not 0 <= station_m <= mesh["parameters"]["length_m"]:
        raise ValueError("Station must be within the channel")
    top = mesh[mesh["surfaces"]["render"]]
    xyz, ids = top["xyz"], iter(top["indices"])
    points = {(x, y) for x, y, z in xyz if z == station_m}
    if not points:
        for i, j, k in zip(ids, ids, ids, strict=True):
            for a, b in ((i, j), (j, k), (k, i)):
                # Canonical direction gives one identical sample for a shared edge.
                (x, y, z), (u, v, s) = xyz[min(a, b)], xyz[max(a, b)]
                if z < station_m < s:
                    t = (station_m-z)/(s-z)
                    points.add((x + t*(u-x), y + t*(v-y)))
    return dict(mode=mesh["mode"], station_m=station_m, columns=["x_m", "y_m"],
                surfaces=mesh["surfaces"], top=sorted(points), control_y_m=0.)


EXAMPLE = Swale(channel_width_m=2., floor_width_m=.5, depth_m=.25, length_m=12., runout_m=3.)


def generate(spec, station_m):
    cut = spec.mesh()
    files = {"cut.json": cut, "control.json": replace(spec, depth_m=0.).mesh(),
             "section.json": section(cut, station_m)}
    return {name: (json.dumps(data, allow_nan=False, separators=(",", ":")) + "\n").encode()
            for name, data in files.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key, value in asdict(EXAMPLE).items():
        parser.add_argument("--" + key.replace("_", "-"), type=float, default=value)
    parser.add_argument("--station-m", type=float, default=6.)
    parser.add_argument("--out", type=Path, required=True, help="New or empty directory")
    args = vars(parser.parse_args())
    out, station = args.pop("out"), args.pop("station_m")
    try:
        result = generate(Swale(**args), station)
        out.mkdir(parents=True, exist_ok=True)
        if any(out.iterdir()):
            raise ValueError("Choose an empty directory")
        for name, content in result.items():
            with (out / name).open("xb") as stream:
                stream.write(content)
    except (ValueError, OSError) as error:
        parser.error(str(error))
