"""Sample-only Q17 terrain strip. One vertex/index buffer for rendering and contact."""
from math import isfinite
from tracks import PINS, REV, heights, depression

START, END, FADE = 42, 78, 6
EDGES = (0, 16, 24, 40)
COLUMNS = EDGES[-1]+1


def envelope(s):
    t = max(0., min(1., (s-START)/FADE, (END-s)/FADE))
    return t*t*(3-2*t)


def build(data, *, depth_m):
    if not isfinite(depth_m) or depth_m < 0:
        raise ValueError("Supply a finite nonnegative trial depth in metres")
    if data["revision"] != REV or data["sha256"] != PINS or data["observed_depth_m"] is not None:
        raise ValueError("Expected the pinned, unmeasured Q17 sample")
    rows = [s for s in data["sections"] if START <= s["station_m"] <= END]
    stations = [s["station_m"] for s in rows]
    if stations != list(range(START, END+1)) or not all(s["trial_eligible"] for s in rows):
        raise ValueError("Missing or interrupted track section")
    xyz, base_y, indices, bands = [], [], [], []
    for row, s in enumerate(rows):
        x, z = s["origin_xz"]
        nx, nz = s["normal_xz"]
        edges = s["edges_m"]
        amplitude = depth_m * envelope(s["station_m"])
        for band, (lo,hi) in enumerate(zip(EDGES, EDGES[1:])):
            a, b = edges[band:band+2]
            for c in range(lo, hi+int(band == 2)):
                t = a+(b-a)*(c-lo)/(hi-lo)
                y = heights(s, t, depth_m=0.)[1]
                drop = depression(t, edges, depth_m=amplitude)
                xyz.append([round(x+t*nx,8), round(y-drop,8), round(z+t*nz,8)])
                base_y.append(round(y,8))
                if row < len(rows)-1 and c < hi:
                    i = row*COLUMNS+c
                    j = i+COLUMNS
                    indices.extend((i,j,i+1, i+1,j,j+1))
                    bands.extend((band,band))
    return dict(revision=REV, mode="offline_trial", observed_depth_m=None, depth_m=depth_m,
                coordinates="Unity world XYZ metres, Y up", base_source="district.json / walk_triangles",
                fade_m=FADE, fade="smoothstep", stations_m=stations, columns=COLUMNS,
                edge_columns=list(EDGES), centre_columns=[8,20,32],
                band_names=["west_outer","terrain_grass","west_inner"],
                xyz=xyz, base_y=base_y, indices=indices, bands=bands)
