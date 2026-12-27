"""S24 preview. Closed sections in Unity local metres. No baked yaw or mirror."""
from math import pi, sin
import numpy as np
from geometry import LAYOUT

# Existing V01/source/build.py shoulder taper, window/roof breaks and crown.
# Final columns are authored B-pillar station, rear quarter width, shoulder rise.
PROFILES = {
    'V01-01': (.79, .974, .980, .84, -.286, -.075, .182, .328, 1.46, .024, .047, .052),
    'V01-02': (.80, .971, .983, .80, -.320, -.150, .150, .320, 1.47, -.012, .064, .043),
    'V01-03': (.77, .955, .967, .78, -.310, -.140, .140, .310, 1.45, .004, .058, .065),
    'V01-04': (.84, .982, .973, .79, -.238, -.063, .157, .326, 1.49, .038, .044, .038),
    'V01-05': (.81, .965, .970, .81, -.316, -.152, .152, .316, 1.46, .009, .073, .049),
    'V01-06': (.81, .988, .972, .82, -.264, -.097, .178, .346, 1.48, .032, .052, .054),
}
PAINT = {'light': 'd7d8d4', 'dark': '393d42'}
# sRGB vertex albedo, scalar roughness and metallic. Lenses share one finish.
FINISH = {
    'paint': (None, .30, .23), 'glazing': ('263844', .145, .23),
    'seal': ('191d21', .54, .025), 'satin': ('899096', .34, .61),
    'lens': ('d8e3e7', .20, .29),
}
# Each side runs from floor centre via the wheel well and belt to the roof centre.
# The end grid uses these fractions in reverse order along the crown.
U = (0., .16, .30, .415, .467, .516, .57, .68, .79, .864, .913, .95, .981, 1.)
END = .486


def build_body(record):
    key = record['id']
    if key not in PROFILES or record['capture'] != '2024-09-20' or record['evidence'] != 'S24':
        raise ValueError('Outside S24 parking')
    L, W = record['length'], record['width']/2
    p, a, b, q, gs, rs, rn, gn, height, post, quarter, rise = PROFILES[key]
    widths = [(-END, p), (-.478, p+.073), (-.458, a), (-.395, .995),
              (-.33, 1.), (-.08, .992), (.30, 1.), (.41, .993), (.458, b),
              (.478, q+.071), (END, q)]
    levels = [(-END, .767), (-.478, .806), (-.458, .841), (-.395, .872),
              (gs-.025, .911), (gs, .934), (gs+.017, .974),
              (rs-.040, height-.114), (rs-.021, height-.058), (rs, height-.023),
              ((rs+rn)/2, height), (rn, height-.028), (rn+.023, height-.076),
              (gn-.024, 1.033), (gn, .977), (gn+.025, .948), (.41, .919),
              (.458, .889), (.478, .853), (END, .821)]
    lo, hi = gs+.034, gn-quarter
    # Recessed panes between painted posts and narrow black weather seals.
    dz = .014/L
    panes = [(lo, post-.049/L), (post+.049/L, hi)]
    lights = [(gs+.008, rs-.025), (rn+.024, gn-.009)]
    seams = (max(gs+.018, -.201), post, min(hi+.008, .232))
    pulls = (post-.025, min(.196, hi-.027))
    stations = {t for t, _ in widths+levels}
    for left, right in panes+lights:
        stations.update((left, left+dz, right-dz, right))
    for t in seams:
        stations.update((t-.004/L, t, t+.004/L))
    for t in pulls:
        stations.update(t+d/L for d in (-.082, -.065, .065, .082))
    for axle in (-.297, .297):
        stations.update(axle+.360*sin(i*pi/20)/L for i in range(-10, 11))
        stations.update(axle+d/L for d in (-.424, -.388, -.369, .369, .388, .424))
    # At this district offset world X can quantize at 0.122 mm. Keep the jamb
    # centre over coincident profile samples and avoid sub-millimetre slivers.
    ts = []
    for t in sorted(stations):
        if ts and (t-ts[-1])*L < .001:
            if t in seams:
                ts[-1] = t
        else:
            ts.append(t)
    points, triangles, finishes, colors = [], [], [], []

    def vertex(x, y, z):
        points.append((x, y, z))
        return len(points)-1

    def polygon(ids, side, mat='paint', tint=None):
        if side < 0:
            ids = ids[::-1]
        for j in range(1, len(ids)-1):
            triangles.append((ids[0], ids[j], ids[j+1]))
            finishes.append(mat)
            colors.append(tint or FINISH[mat][0] or PAINT[record['tone']])

    def inside(t, pairs, margin=0.):
        return any(left+margin-1e-7 <= t <= right-margin+1e-7 for left, right in pairs)

    def section(t):
        w = W*np.interp(t, *zip(*widths))
        top = np.interp(t, *zip(*levels))
        dist = abs(abs(t)-.297)*L
        floor = .166+max(0., abs(t)-.405)*.95
        if dist <= .360001:
            arch = .305+max(0., .360**2-dist**2)**.5
        else:
            arch = np.interp(dist, [.360, .369, .388, .424], [.305, .258, .224, .211])
        arch = max(arch, floor+.045)
        belt = min(top-.097, .842+rise*(t-gs)/(gn-gs))
        gap = belt-arch
        lift = top-belt
        well = W-.265 if abs(t) < .41 else min(W-.265, w-.14)
        jamb = any(abs(t-s)*L < .002 for s in seams)
        x = w-(.005 if jamb else 0.)
        grip = any(abs(t-s)*L < .066 for s in pulls)
        # Arch return, folded rocker, lower swage, handle pocket, beltline.
        edge = [(0., floor), (well, floor), (well, arch-.014),
                (w-.064, arch), (w-.031, arch+.010), (w-.013, arch+.026)]
        for f, offset in [(.21, .013), (.29, .006), (.43, .003), (.50, .008),
                          (.60, .009), (.69, .005), (.82, .0), (.915, .004), (1., .011)]:
            edge.append((x-offset-(.010 if grip and f in (.69, .82) else 0.), arch+gap*f))
        recess = .012 if inside(t, panes, dz*.95) else 0.
        inset = .053+.256*max(0., top-.94)
        edge += [(w-.025, belt+.095*lift), (w-.041, belt+.137*lift),
                 (w-.047-recess, belt+.177*lift)]
        for f in (.37, .59, .78, .846):
            edge.append((w-.047-(inset-.047)*((f-.177)/.69)**1.35-recess, belt+f*lift))
        edge += [(w-inset, belt+.875*lift), (w-inset-.029, belt+.929*lift)]
        # Rolled roof rail and curved, inset windscreens. The centreline fixes crown height.
        screen = .010 if inside(t, lights, dz*.95) else 0.
        edge += [(w-inset-.058, top-.046*lift-screen),
                 ((w-inset)*.73, top-.022*lift-screen),
                 ((w-inset)*.39, top-.006*lift-screen), (0., top-screen)]
        return edge

    def strip(t, k):
        if k <= 2:
            return 'seal', '24272a' if k == 0 else '15191d'
        if 5 <= k <= 14 and any(abs(t-s)*L < .00401 for s in seams):
            return 'seal', None
        if k == 11 and any(abs(t-s)*L < .065 for s in pulls):
            return 'satin', None
        if 16 <= k <= 21 and inside(t, panes):
            if k in (16, 21) or not inside(t, panes, dz):
                return 'seal', None
            return 'glazing', None
        if 16 <= k <= 21 and abs(t-post) < .049/L:
            return 'seal', '22262a'
        if k >= 23 and inside(t, lights):
            if k == 23 or not inside(t, lights, dz):
                return 'seal', None
            return 'glazing', '2d414e'
        return 'paint', None

    # Reuse both centreline vertices. Reflection swaps winding only once.
    sections = [section(t) for t in ts]
    centres = [(vertex(0., row[0][1], -t*L), vertex(0., row[-1][1], -t*L))
               for row, t in zip(sections, ts)]
    centre_ends = {}
    for side in (1, -1):
        rings = [[c[0]]+[vertex(side*x, y, -t*L) for x, y in row[1:-1]]+[c[1]]
                 for row, t, c in zip(sections, ts, centres)]
        for i, (r, s) in enumerate(zip(rings, rings[1:])):
            t = (ts[i]+ts[i+1])/2
            for k in range(27):
                if k == 0 and i in (0, len(ts)-2):
                    continue  # split below to meet the bumper grid
                polygon([r[k], s[k], s[k+1], r[k+1]], side, *strip(t, k))

        for end, ix, inner in ((1, 0, 1), (-1, -1, -2)):
            r, row = rings[ix], sections[ix]
            front = end == 1  # illustrative street-facing lights, unknown polarity
            grid = []
            for j in range(1, 15):
                x, y = row[j]
                depth = (.12, .24, .34, .58, .74, .95, 1., .98, .77, .72,
                         .77, .83, .72, .58)[j-1]
                line = []
                for col, u in enumerate(U[:-1]):
                    # The bottom perimeter stays on the original floor section.
                    z = end*L*(END+(.5-END)*depth*(1-u*u))
                    if j == 1:
                        z = end*L*END
                    if col == 0 and j == 1:
                        v = r[0]
                    elif col == 0 and side < 0:
                        v = centre_ends[end, j]
                    else:
                        sweep = max(0., u-.45)*(.038 if front else .022) if 10 <= j <= 12 else 0.
                        v = vertex(side*x*u, y+sweep, z)
                        if col == 0:
                            centre_ends[end, j] = v
                    line.append(v)
                grid.append(line+[r[j]])
            # A split floor at the end keeps all welded edges paired.
            near = rings[inner]
            for l, h in zip(grid[0], grid[0][1:]):
                polygon([l, near[0], h], side*end, 'seal')
            polygon([grid[0][-1], near[0], near[1]], side*end, 'seal')
            grid.append(r[27:13:-1])
            for j, (low, high) in enumerate(zip(grid, grid[1:]), 1):
                for k in range(len(U)-1):
                    m, color = 'paint', None
                    if j <= 3 or (front and 5 <= j <= 7 and k <= 5):
                        m = 'seal'
                    elif front and 9 <= j <= 11 and k <= 3:
                        m = 'satin' if j == 11 else 'seal'
                    elif 10 <= j <= 12 and 5 <= k <= 10 and not (j == 10 and k in (5, 10)):
                        m = 'lens'
                        color = ('dac39c' if k >= 10 else 'd8e3e7') if front else (
                            'd2c9bc' if j == 11 and k in (6, 7) else 'aa2522')
                    elif j == 8 and k < 11:
                        m, color = 'seal', '34383b'
                    ids = [low[k], low[k+1], high[k+1], high[k]]
                    if ids[1] == ids[2]:
                        ids.pop(2)
                    polygon(ids, side*end, m, color)
    return batches(points, triangles, finishes, colors, record['tone'])


def batches(points, triangles, finishes, colors, tone):
    """Split material boundaries. Smooth slight bends, retain hard returns."""
    p = np.array(points, dtype='<f4')
    faces = np.asarray(triangles)
    labels = np.asarray(finishes)
    rgb = np.frombuffer(bytes.fromhex(''.join(colors)), 'u1').reshape(-1, 3)
    for label, (_, rough, metal) in FINISH.items():
        use = labels == label
        ids = faces[use]
        a, b, c = p[ids].astype(float).transpose(1, 0, 2)
        cross = np.cross(b-a, c-a)
        normals = cross/np.linalg.norm(cross, axis=1, keepdims=True)
        # Angle weighting avoids bias from long thin strips and station density.
        avg = np.zeros_like(p, dtype=float)
        for i, (u, v, w) in enumerate(((a,b,c), (b,c,a), (c,a,b))):
            angle = np.arctan2(np.linalg.norm(cross, axis=1), ((v-u)*(w-u)).sum(axis=1))
            np.add.at(avg, ids[:, i], normals*angle[:, None])
        avg /= np.maximum(np.linalg.norm(avg, axis=1, keepdims=True), 1e-12)
        ns = avg[ids]
        ns = np.where((ns*normals[:, None]).sum(axis=2, keepdims=True) > .89,
                      ns, normals[:, None])
        vertices = np.zeros(ids.size, dtype=LAYOUT)
        vertices['pos'] = p[ids.ravel()]
        vertices['norm'] = ns.reshape(-1, 3)
        vertices['color'][:, :3] = np.repeat(rgb[use], 3, axis=0)
        vertices['color'][:, 3] = 255
        if label == 'paint' and tone == 'dark':
            rough, metal = .32, .22
        mat = dict(name='V01_'+(label if label != 'paint' else ('pale' if tone == 'light' else 'deep')),
                   albedo='', normal='', cutoff=0, metallic=metal, rough=rough, both=False)
        # Weld only identical position, normal and colour tuples within one finish.
        unique, inverse = np.unique(vertices, return_inverse=True)
        yield mat, unique, inverse.reshape(-1, 3)
