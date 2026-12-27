"""Unbranded S24 parking preview. Output visual geometry in local Unity metres."""
import numpy as np
from geometry import LAYOUT

RADIUS = .305
PARKING = tuple(f'V01-{i:02d}' for i in range(1, 7))

# Signed distance outboard, radius (mm), sRGB grey. Inferred cross-section.
# Start inside the wheel well. Finish at the outer cap. Shared bead positions
# weld exactly even though rubber and metal have separate shading normals.
BACK = [(-145, 58, 52), (-105, 70, 67), (-94, 83, 72), (-88, 179, 65)]
RUBBER = [
    (-88, 179, 28), (-92, 204, 34), (-97, 241, 39), (-91, 270, 41),
    (-80, 293, 43), (-66, 303, 47), (-55, 305, 50),
    (-26, 305, 48), (-24, 300, 24), (-19, 300, 24), (-17, 305, 48),
    (17, 305, 48), (19, 300, 24), (24, 300, 24), (26, 305, 48),
    (55, 305, 50), (66, 303, 47), (80, 293, 43), (91, 270, 40),
    (97, 242, 37), (96, 225, 36), (97, 222, 44), (95, 219, 34),
    (91, 202, 32), (85, 191, 26), (85, 183, 28)]
LIP = [(85, 183, 108), (91, 180, 166), (92, 175, 169), (89, 171, 135),
       (78, 166, 88), (74, 159, 100), (75, 148, 138)]
CAP = [(75, 102, 138), (81, 86, 149), (82, 64, 139), (79, 55, 101),
       (79, 49, 91), (84, 46, 150), (86, 40, 157), (88, 23, 148)]

# Two extra samples bound the loaded tread. Keep every cardinal direction.
ANGLES = np.sort(np.r_[np.arange(32) * np.pi / 16, .10, 2*np.pi - .10])
N = len(ANGLES)


def _section(profile, *, start=False, end=False):
    """Revolve a profile around +X. Neighboring rings share smooth normals."""
    rows = []
    for x, radius, grey in profile:
        y = -radius*np.cos(ANGLES)
        if radius == 305:
            y[[0, 1, -1]] = -305
        rows.extend(zip(np.full(N, x), y, radius*np.sin(ANGLES), np.full(N, grey)))
    faces = []
    for j in range(len(profile)-1):
        a = np.arange(N) + j*N
        b = np.roll(a, -1)
        faces.extend(np.column_stack((a, a+N, b+N)))
        faces.extend(np.column_stack((a, b+N, b)))
    if start or end:
        i = 0 if start else len(profile)-1
        mid = len(rows)
        rows.append((profile[i][0], 0, 0, profile[i][2]))
        a = np.arange(N) + i*N
        b = np.roll(a, -1)
        if end:
            a, b = b, a
        faces.extend(np.column_stack((np.full(N, mid), a, b)))
    return rows, faces


def _dish():
    """Eight stamped recesses with closed dark backs and a bevel at each edge."""
    rows, _ = _section([LIP[-1], CAP[0]])
    faces = []
    def strip(a, b, c, d):
        faces.extend(((a, b, c), (a, c, d)))

    # Leave the two extra samples in the solid web centered at six o'clock.
    slots = range(2, N-2, 4)
    for j in range(N):
        h = (j+1) % N
        if j in slots:
            edge = [j, j+N, j+N+1, j+N+2, j+2, j+1]
            outline = np.array([rows[k] for k in edge])
            inset = outline.mean(0) + .76*(outline-outline.mean(0))
            inset[:, 0] -= 14
            inset[:, 3] = 44
            base = len(rows)
            rows.extend(inset)
            for k in range(6):
                m = (k+1) % 6
                strip(edge[k], edge[m], base+m, base+k)
            strip(base, base+1, base+2, base+5)
            strip(base+5, base+2, base+3, base+4)
        elif j-1 not in slots:
            strip(j, j+N, h+N, h)
    return rows, faces


def _part(rows, faces, metal):
    rows, faces = np.asarray(rows), np.asarray(faces, dtype=np.int32)
    v = np.zeros(len(rows), dtype=LAYOUT)
    v['pos'] = rows[:, :3] * .001
    v['color'][:, :3] = rows[:, 3:4] + ([0, 3, 6] if metal else [0, 0, 1])
    v['color'][:, 3] = 255
    a, b, c = v['pos'][faces].astype(float).transpose(1, 0, 2)
    normal = np.cross(b-a, c-a)
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    # Angle weights avoid diagonal shading bias on the narrow profile bands.
    sums = np.zeros((len(rows), 3))
    for k, (p, q, r) in enumerate(((a, b, c), (b, c, a), (c, a, b))):
        angle = np.arctan2(np.linalg.norm(np.cross(q-p, r-p), axis=1),
                           np.sum((q-p)*(r-p), axis=1))
        np.add.at(sums, faces[:, k], normal*angle[:, None])
    v['norm'] = sums / np.linalg.norm(sums, axis=1, keepdims=True)
    return v, faces


def build_wheels(record):
    """Return (material, LAYOUT vertices, triangles) batches for one V01 car."""
    if (record['id'] not in PARKING or record['capture'] != '2024-09-20' or record['evidence'] != 'S24'
            or record['scale'] != [1, 1, 1] or len(record['wheels']) != 4):
        raise ValueError('Expected one of the six S24 school parking records')
    batches = []
    for metal, sections in (
        (False, [_section(RUBBER)]),
        (True, [_section(BACK, start=True), _section(LIP), _dish(), _section(CAP, end=True)]),
    ):
        parts = [_part(*section, metal) for section in sections]
        vertices, triangles, offset = [], [], 0
        for station in record['wheels']:
            sign = 1 if station['x'] > 0 else -1
            center = [station['x'], RADIUS + station['base'], -station['y']]
            for src, idx in parts:
                v = src.copy()
                v['pos'] = src['pos'].astype(float)*[sign, 1, 1] + center
                if not metal:
                    v['pos'][src['pos'][:, 1] == np.float32(-RADIUS), 1] = station['base']
                v['norm'][:, 0] *= sign
                vertices.append(v)
                triangles.append((idx if sign > 0 else idx[:, ::-1]) + offset)
                offset += len(v)
        material = dict(name='V01_unresolved_disc' if metal else 'V01_rubber',
                        albedo='', normal='', cutoff=0, both=False,
                        metallic=.52 if metal else 0., rough=.47 if metal else .72)
        batches.append((material, np.concatenate(vertices), np.concatenate(triangles)))
    return batches
