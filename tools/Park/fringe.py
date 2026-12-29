"""Illustrative grass along the exposed edges of Park root flares. Render only.
"""
from collections import Counter
import json
from zlib import crc32

import numpy as np
import shapely as geo

import ground as g
from District15.probe import load_part
from park_tufts import SINK
from root_grass import ROOT_TINT, soften


def _turf(tile):
    """Use both planned turf and the actual grass triangles, including Q17."""
    data = json.loads((g.TILES / (tile.lower()+'_override.json')).read_bytes())
    cache = data['terrain']
    module, = (m for m in data['modules'] if m['cache'] == cache)
    v, groups = load_part(g.TILES / cache)
    faces, = (f for name, _, f in groups if name == 'terrain_grass')
    xyz = v[faces, :3].astype(float) + module['origin_world']
    polys = geo.polygons(xyz[..., [0, 2]])
    plan = g.south() if tile == 'Q16' else g.north()
    grass = g.add_park(plan, tile)['terrain_grass'] & geo.coverage_union_all(polys)
    plots = [geo.Polygon(w['xz']) for w in g.PLAN[tile] if w['kind'] == 'building']
    return grass - geo.union_all(plots), xyz, geo.STRtree(polys)


def _patch(lobe, origin):
    # Four transverse ribs from root_collars. The last rib is buried.
    p = np.array([v[0] for v in lobe.vertices[:20]]) + origin
    xz = p[:, [0, 2]]
    tile = 'Q17' if p[7, 2] < -806 else 'Q16'
    level = p[:, 1] - [g.height(x, z, tile) for x, z in xz]
    rng = np.random.default_rng(crc32(f'fringe/{lobe.label}/{lobe.sector}'.encode()))

    def edge(i, j):
        if not level[i] > 0 > level[j]:
            raise ValueError(lobe.label+' changed root profile')
        return xz[i] + (xz[j]-xz[i]) * level[i]/(level[i]-level[j])

    # Keep gaps between staggered groups and a few straws near the buried tip.
    tip = edge(12, 17)
    count = int(rng.integers(5, 9)) + (3 if lobe.label == 'W1' else 0)
    wind = rng.uniform(0, 2*np.pi)
    sites = []
    first = rng.choice([0, 4])
    for side, size in ((first, count-2), (4-first, 2)):
        j = 1 if side == 0 else -1
        a, b = edge(5+side+j, 5+side), edge(10+side+j, 10+side)
        across = xz[5+side] - xz[7]
        across /= np.linalg.norm(across)
        start = rng.uniform(.02, .25) if size > 2 else rng.uniform(.22, .76)
        end = rng.uniform(.78, 1.0) if size > 2 else start+.22
        for f in start + (end-start)*(np.arange(size)+rng.uniform(.05, .95, size))/size:
            center = a+(b-a)*2*f if f < .5 else b+(tip-b)*(2*f-1)
            center += across*rng.uniform(.006, .036)
            sites.append(center)

    n = len(sites)
    # Four blades per clump. Vary the lean, dry fraction and peak height locally.
    angle = rng.uniform(0, 2*np.pi, (n, 1)) + np.arange(4)*np.pi/2
    angle += rng.uniform(-.55, .55, (n, 4))
    ray = np.stack((np.cos(angle), np.sin(angle)), axis=-1)
    base = np.array(sites)[:, None] + ray*rng.uniform(.002, .010, (n, 4, 1))
    width = ray[..., ::-1]*[1, -1]*rng.uniform(.0022, .0051, (n, 4, 1))
    h = rng.uniform(.036, .083, (n, 1)) * rng.uniform(.58, 1., (n, 4))
    direction = ray*rng.uniform(.14, .49, (n, 4, 1)) + .12*np.array([np.cos(wind), np.sin(wind)])
    tips = base + direction*h[..., None]
    width, h = soften(width, h)
    blades = np.stack((base-width, base+width, tips), axis=2)
    floor = np.array([g.height(x, z, tile) for x, z in blades.reshape(-1, 2)]).reshape(n, 4, 3)
    floor[:, :, :2] -= SINK
    floor[:, :, 2] += h
    rgb = np.where(rng.random((n, 4, 1)) < .073, [169, 147, 87], [123, 144, 75])
    rgb = rgb*rng.uniform(.83, 1.08, (n, 1, 1))*rng.uniform(.88, 1.05, (n, 4, 1))
    pos = np.stack((blades[..., 0], floor, blades[..., 1]), axis=-1)
    # Confine all three corners, including the leaning tips, to this lobe's
    # shoulder plus a narrow verge. Never exceed its buried radial extent.
    pivot = 2*xz[2]-xz[7]
    zone = geo.MultiPoint(xz[5:]).convex_hull.buffer(.065)
    keep = geo.contains_xy(zone, *np.moveaxis(blades, -1, 0)).all((1, 2))
    keep &= np.linalg.norm(blades-pivot, axis=-1).max((1, 2)) < np.linalg.norm(xz[17]-pivot)
    return tile, pos[keep], rgb[keep]


def _check(vertices, faces, origin, tiles):
    p = vertices[faces].reshape(-1, 4, 2, 3)
    front, back = p[:, :, 0], p[:, :, 1, ::-1]
    if (not np.array_equal(front['pos'], back['pos']) or
            not np.array_equal(front['normal'], -back['normal']) or
            not np.array_equal(front['color'], back['color'])):
        raise ValueError('Unbacked blade')
    xyz = front['pos'].astype(float) + origin
    a, b, c = np.moveaxis(xyz, 2, 0)
    area = np.cross(b-a, c-a)
    if not np.all((area*front['normal'][:, :, 0]).sum(-1) > 1e-6):
        raise ValueError('Collapsed or inverted blade')
    for tile in set(tiles):
        turf, triangles, index = _turf(tile)
        points = xyz[np.array(tiles) == tile].reshape(-1, 3)
        xz = points[:, [0, 2]]
        if not geo.contains(turf, geo.polygons(xz.reshape(-1, 3, 2))).all():
            raise ValueError('Outside terrain_grass')
        # Interpolate the actual packed ground independently of ground.height.
        i, j = index.query(geo.points(xz), predicate='intersects')
        if len(np.unique(i)) != len(points):
            raise ValueError('Missing terrain support')
        a, b, c = triangles[j].transpose(1, 0, 2)
        normal = np.cross(b-a, c-a)
        gap = ((points[i]-a)*normal).sum(1)/normal[:, 1]
        if not np.all(np.where(i % 3 == 2, gap > .015, abs(gap+SINK) < .0001)):
            raise ValueError('Blade does not straddle grade')


def root_fringe(roots, origin, layout):
    """Return local TVD1 vertices and indices for the existing Park shoots batch."""
    positions, colours, tiles = [], [], []
    for root in roots:
        tile, pos, rgb = _patch(root, origin)
        positions.append(pos)
        colours.append(rgb)
        tiles.extend([tile]*len(pos))
    if not 0 < len(tiles) <= 550:
        raise ValueError('Root grass budget')
    v = np.zeros((len(tiles), 4, 3), dtype=layout)
    v['pos'] = np.concatenate(positions)-origin
    a, b, c = np.moveaxis(v['pos'].astype(float), 2, 0)
    normal = np.cross(b-a, c-a)
    v['normal'] = (normal/np.linalg.norm(normal, axis=-1, keepdims=True))[:, :, None]
    v['color'][..., :3] = np.concatenate(colours)[:, :, None]*ROOT_TINT
    v['color'][..., 3] = 255
    back = v[:, :, ::-1].copy()
    back['normal'] *= -1
    vertices = np.concatenate((v, back), axis=2).ravel()
    faces = np.arange(len(vertices), dtype='<u4').reshape(-1, 3)
    _check(vertices, faces, origin, tiles)
    return vertices, faces


def test_fringe():
    import trees
    roots = []
    for row, base in trees.records():
        v, _ = trees.specimen(row, base)
        roots.extend(trees.collars(row, base, v, trees.ORIGIN, g.height))
    counts, tiles = Counter(), []
    for root in roots:
        tile, pos, _ = _patch(root, trees.ORIGIN)
        assert len(pos), (root.label, root.sector)
        counts[root.label] += len(pos)
        tiles.extend([tile]*len(pos))
    v, f = root_fringe(roots, trees.ORIGIN, trees.LAYOUT)
    assert len(counts) == 18 and min(counts.values()) > 0
    assert sum(counts.values())*8 == len(f) <= 550*8
    assert np.array_equal(v, root_fringe(roots, trees.ORIGIN, trees.LAYOUT)[0])
    # Negative controls on a complete packed pair. Never alter the model.
    for expected in ('Unbacked blade', 'Blade does not straddle grade', 'Outside terrain_grass'):
        broken = v.copy()
        pair = broken['pos'][:6]
        if expected == 'Unbacked blade':
            broken['normal'][4] *= -1
        elif expected == 'Blade does not straddle grade':
            pair[:, 1] += .025
        else:
            road = g.south()['paving_asphalt'].buffer(-.2).representative_point()
            pair[:, [0, 2]] += np.array(road.coords[0]) - trees.ORIGIN[[0, 2]] - pair[0, [0, 2]]
        try:
            _check(broken, f, trees.ORIGIN, tiles)
        except ValueError as err:
            assert str(err) == expected, err
        else:
            raise AssertionError('Missed '+expected)
    print(sum(counts.values()), 'clumps', len(f), 'triangles', dict(counts))


if __name__ == '__main__':
    test_fringe()
