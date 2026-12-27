"""Bake the noncolliding SchoolCars lower stems, branches and cutouts from the three Q01M forks."""
import argparse
from hashlib import sha256
from itertools import islice
import json
import math
from pathlib import Path
import struct
import sys
import uuid

import numpy as np
from PIL import Image

NAME = 'School-canopy'
LAYOUT = np.dtype([('pos', '<3f4'), ('normal', '<3f4'), ('color', '4u1'), ('uv', '<2f4')])
ATLAS = '401a6a4ba55948de4dff4beed86379580a162b6eff6fa8afb4271a98b3c18fb9'
UP = np.array([0., 1., 0.])
TAU = math.tau


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def radial(a):
    return np.stack((np.cos(a), np.zeros_like(a), np.sin(a)), axis=-1)


def inputs(root):
    sys.path[:0] = [str(root/'tools/District20/TREE'), str(root/'tools/District15')]
    import school
    from probe import load_part
    school.pinned(root)
    d = root/'Assets/StreamingAssets/Details'
    n2 = json.loads((d/'N2-birch.json').read_bytes())
    leaf, = [m for m in n2['materials'] if m.get('leaf')]
    require(leaf['both'] and leaf['cutoff']==.31 and leaf['albedo']=='N2-sprays.bytes', 'N2 contract')
    atlas = d/'Textures'/leaf['albedo']
    require(sha256(atlas.read_bytes()).hexdigest()==ATLAS, 'Unverified spray atlas')
    # PNG rows run down. Unity V runs from the foot of the twig up.
    with Image.open(atlas) as image:
        require(image.mode=='RGBA' and image.size==(512, 512), 'Spray format')
        alpha = np.array(image)[::-1, :, 3] >= 255*leaf['cutoff']
    masks = alpha.reshape(2, 256, 2, 256).transpose(0, 2, 1, 3).reshape(4, 256, 256)
    coverage = masks.mean((1, 2))
    require(masks[:, 1, 128].all() and np.all((coverage>.24)&(coverage<.29)), 'Spray root or coverage')
    rows = list(school.inventory(root, *load_part(d/'plants-strip.bytes')))
    require(len(rows)==32 and [r[0] for r in rows]==sorted(set(school.LINES)) and
            23 in school.LINES, 'Review school selection')
    return school, rows, leaf, coverage


def tubes(paths, radii, sides, tint):
    """Capped irregular leaders and twigs. Transport a radial frame along each path."""
    p = np.asarray(paths)
    count, levels, _ = p.shape
    tangent = unit(np.gradient(p, axis=1))
    angles = TAU*np.arange(sides)/sides
    axis = np.eye(3)[np.argmin(abs(tangent[:, 0]), axis=1)]
    rings = []
    for d in tangent.transpose(1, 0, 2):
        axis = unit(axis-d*(axis*d).sum(1, keepdims=True))
        rings.append(axis[:, None]*np.cos(angles)[:, None]+np.cross(d, axis)[:, None]*np.sin(angles)[:, None])
    normals = np.stack(rings, 1)
    pos = p[:, :, None]+normals*np.asarray(radii)[:, :, None, None]
    # Independent cap normals, identical perimeter positions.
    v = np.zeros((count, levels+2, sides), dtype=LAYOUT)
    v['pos'][:, :levels] = pos
    v['normal'][:, :levels] = normals
    v['pos'][:, levels:] = pos[:, [0, -1]]
    v['normal'][:, levels] = -tangent[:, :1]
    v['normal'][:, levels+1] = tangent[:, -1:]
    v['color'][:, :, :, :3] = np.array(tint)[:, None, None]
    v['color'][:, :, :, 3] = 255
    faces = []
    for j in range(levels-1):
        for i in range(sides):
            a, b = j*sides+i, j*sides+(i+1)%sides
            faces.extend(((a, b, a+sides), (b, b+sides, a+sides)))
    a, b = levels*sides, (levels+1)*sides
    for i in range(1, sides-1):
        faces.extend(((a, a+i+1, a+i), (b, b+i, b+i+1)))
    idx = np.array(faces)[None]+np.arange(count)[:, None, None]*(levels+2)*sides
    return v.ravel(), idx.reshape(-1, 3)


def scaffold(school, row, rng):
    line, base, r, h = row[:4]
    trunk, *forks = islice(school.components(*row), 4)
    require(trunk[0]==school.BARK and len(forks)==3, 'Stem or fork count')
    tips, collars, limbs, branches = [], [], [], []
    uniform = rng.uniform
    for i, (kind, _, tri, _) in enumerate(forks):
        require(kind==school.TWIG and tri.shape==(4, 3, 3) and
                np.all(tri[1:, 2]==tri[1, 2]), 'Unexpected fork')
        tip, neck = tri[1, 2], tri[0].mean(0)
        delta = tip-neck
        require(np.linalg.norm((neck-base)[[0, 2]]) < .00001 and
                base[1]<neck[1]<tip[1]<base[1]+.67*h, 'Unanchored fork')
        # Overlap the last portion of each conical fork. Both new axes start inside this collar.
        collars.append([tip-.14*delta, tip+.025*delta])
        tips.append(tip)
        az = math.atan2(delta[2], delta[0])
        sign = -1 if (i+line)%2 else 1
        for high in (False, True):
            spin = sign*uniform(.44, .91)*(-1 if high else 1)
            reach = uniform(.14, .37) if high else uniform(.67, .89)
            level = uniform(.84, .96) if high else (tip[1]-base[1])/h + uniform(.135, .224)
            end = base+reach*r*radial(az+spin)+UP*h*level
            t = np.linspace(0, 1, 7)[:, None]
            bow = (radial(az)*uniform(.026, .105) + UP*uniform(.025, .094))*r
            path = tip+(end-tip)*t+bow*np.sin(math.pi*t)
            path[1:-1] += uniform(-.026, .026, (5, 3))*r
            limbs.append(path)
            # Each side shoot has its own run, rise and terminal sag.
            for j, origin in enumerate(path):
                a = az+spin*j/6 + (j%2*2-1)*uniform(.70, 1.94) + high*.52
                length = uniform(.24, .51)
                if high and j>4:
                    length *= .86
                offset = (origin-base)/r
                offset[1] = 0
                target = offset+length*radial(a)
                if np.linalg.norm(target)>1.01:
                    target = unit(target)*uniform(.85, 1.01)
                if np.linalg.norm(target-offset)<.18:
                    target = offset*.81+.24*radial(az+spin*j/6+sign*1.58)
                rise = min(uniform(-.17, .27), (.98*h+base[1]-origin[1])/r)
                d = target-offset+UP*rise
                sweep = radial(a+1.57)*uniform(-.07, .07)+UP*uniform(.05, .115)
                branches.append([origin, origin+r*(.34*d+.70*sweep),
                                 origin+r*(.72*d+sweep), origin+r*d])
    require(np.array_equal(np.array(limbs)[::2, 0], tips) and
            np.array_equal(np.array(limbs)[1::2, 0], tips) and
            np.array_equal(np.array(limbs).reshape(-1, 3), np.array(branches)[:, 0]), 'Wood contact')
    return np.array(tips), np.array(collars), np.array(limbs), np.array(branches)


def foliage(row, branches, rng):
    """Fold 24 two-sided sprays per lateral. The bottom center of each UV island is on wood."""
    _, base, radius, h, key = row[:5]
    # Eight staggered attachments per curved segment, with no camera-facing billboards.
    start = np.repeat(branches[:, :-1].reshape(-1, 3), 8, axis=0)
    end = np.repeat(branches[:, 1:].reshape(-1, 3), 8, axis=0)
    n = len(start)
    draw = lambda a, b: rng.uniform(a, b, n)
    f = ((np.arange(n)%8 + draw(.08, .92))/8)[:, None]
    root = start+(end-start)*f
    outward = (root-base)/radius
    outward[:, 1] = 0.
    tilt = np.repeat(rng.uniform(-.72, .78, len(branches)), 24)
    angle = np.repeat(rng.uniform(0, TAU, len(branches)), 24)+np.arange(n)*2.399963+draw(-.44, .44)
    pitch = tilt+draw(-.94, 1.10)-.28*((np.arange(n)%24)>=16)
    axis = unit(radial(angle)+pitch[:, None]*UP+.42*unit(end-start)+.22*outward)
    side = unit(np.cross(axis, radial(angle+draw(.38, 1.43))))
    roll = draw(-1.32, 1.32)[:, None]
    side = side*np.cos(roll)+np.cross(axis, side)*np.sin(roll)
    normal = np.cross(side, axis)
    # Limit envelope growth without flattening tips to a common surface.
    length = (.075+radius*draw(.198, .275))[:, None]
    width = length*draw(.41, .54)[:, None]
    bend = length*draw(.068, .154)[:, None]
    center = root+axis*length-UP*.085*length
    v = np.empty((n, 2, 3), dtype=LAYOUT)
    # Soft light differences follow shoot height and source palette. No directional shadows.
    tint = {'foliage_green': [211, 240, 209], 'foliage_dark': [187, 221, 196],
            'foliage_olive': [243, 229, 184], 'foliage_lime': [251, 249, 186]}[key]
    light = np.clip(.80+.21*(root[:, 1]-base[1])/h+draw(-.094, .059), .74, 1.03)
    color = np.array(tint)*light[:, None]*rng.uniform(.946, 1.038, (n, 3))
    tiles = rng.integers(0, 4, n)
    for i, s in enumerate((-1, 0, 1)):
        fold = s*side*width+abs(s)*normal*bend
        v['pos'][:, 0, i] = root+fold
        v['pos'][:, 1, i] = center+fold*.93
        v['normal'][:, :, i] = unit(normal-s*.21*side)[:, None]
        v['uv'][:, :, i, 0] = ((tiles%2)*.5+i*.25)[:, None]
        v['uv'][:, :, i, 1] = (tiles//2)[:, None]*.5+[0., .5]
    v['color'][:, :, :, :3] = np.clip(color[:, None, None, :]*np.array([.93, 1.])[:, None, None], 0, 255)
    v['color'][:, :, :, 3] = 255
    faces = np.array([[0, 1, 3], [1, 4, 3], [1, 2, 4], [2, 5, 4]])
    require(np.max(abs(v['pos'][:, 0, 1]-root))<.00001, 'Detached spray')
    return v.ravel(), (faces[None]+np.arange(n)[:, None, None]*6).reshape(-1, 3)


def tree(school, row):
    line, base, r = row[:3]
    rng = np.random.default_rng(290924+line*721)
    tips, collars, limbs, branches = scaffold(school, row, rng)
    vertices, wood = [], []
    for paths, widths, sides, color in [
            (collars, [.012, .009], 5, [96, 77, 61]),
            (limbs, [.010, .009, .008, .0065, .005, .004, .0024], 5, [92, 74, 53]),
            (branches, [.0041, .0034, .0021, .00095], 3, [85, 71, 47])]:
        count = len(paths)
        radii = r*np.array(widths)*rng.uniform(.89, 1.08, (count, 1))
        tint = np.array(color)*rng.uniform(.88, 1.12, (count, 1))
        v, ix = tubes(paths, radii, sides, tint)
        wood.append(ix+sum(map(len, vertices)))
        vertices.append(v)
    v, ix = foliage(row, branches, rng)
    leaves = ix+sum(map(len, vertices))
    return np.concatenate([*vertices, v]), np.concatenate(wood), leaves, tips


def grade(root, pos):
    q = root/'tools/Q01'
    info = json.loads((q/'grid.json').read_bytes())
    with Image.open(q/'height_Q01.png') as image:
        grid = np.asarray(image, dtype=float)*info['span_m']/65535
    x = (pos[:, 0]-info['min_x'])/info['dx']
    z = (pos[:, 2]-info['min_z'])/info['dz']
    i, j = np.floor(x).astype(int), np.floor(z).astype(int)
    u, v = x-i, z-j
    a, b, c, d = grid[j, i], grid[j, i+1], grid[j+1, i], grid[j+1, i+1]
    return a+(b-a)*u+(c-a)*v+np.maximum(0, u+v-1)*(a+d-b-c)


def root_collar(root, school, row):
    """A closed render-only sleeve. The two ends disappear into soil and the old heptagon."""
    line, base, _, height = row[:4]
    _, _, trunk, _ = next(school.components(*row))
    feet, tips = trunk[:14:2, 0], trunk[:14:2, 1]
    top_y = tips[0, 1]-base[1]
    rim = feet+(tips-feet)*(.38/(top_y+.38))
    rim -= base
    rim[:, 1] = 0
    radius = np.linalg.norm(rim, axis=1).mean()
    # Double the seven original sectors. End the outer surface just below the lowest fork.
    rng = np.random.default_rng(37211+line)
    i = np.arange(14)
    theta = i*TAU/14
    crest = np.zeros(14)
    runs = [3, 4, 3, 4] if line%3==0 else [2, 3, 3, 2, 4]
    lobes = (rng.integers(14)+np.cumsum(rng.permutation(runs)))%14
    crest[lobes] = rng.uniform(.67, 1., len(lobes))
    # Narrow root toes widen into offset buttresses as they climb the stem.
    wide = crest+.21*np.roll(crest, 1)+.12*np.roll(crest, -1)
    grain = rng.uniform(-1., 1., 14)
    bend = rng.uniform(-.105, .105, 14)
    drift = np.sin(theta+rng.uniform(0., TAU))
    stress = .45*drift+.55*grain
    rings = []
    for radial_scale, twist in [
            (1.21+1.76*crest+.064*stress, 1.),
            (1.14+1.05*crest+.051*stress, .76),
            (1.075+.43*wide+.045*stress, .39),
            (1.02+.11*wide+.034*stress, .15)]:
        a = theta+twist*bend
        rings.append(base+radial(a)*(radius*radial_scale)[:, None])
    lower = np.stack(rings[:2]).reshape(-1, 3)
    terrain = grade(root, lower+school.ORIGIN).reshape(2, 14)-school.ORIGIN[1]
    rings[0][:, 1] = terrain[0]-.045-.015*crest
    rings[1][:, 1] = terrain[1]+radius*(.19+.27*crest+.055*grain)
    rings[2][:, 1] = base[1]+radius*(1.14+.26*wide+.15*grain)
    rings[3][:, 1] = base[1]+radius*(2.72+.29*drift+.24*grain)

    # Interpolate the actual heptagonal edges at the join. Avoid a raised circular lip.
    flat = rim[i//2].copy()
    flat[1::2] = (rim+np.roll(rim, -1, axis=0))*.5
    y = height*(.191+.014*stress)
    taper = 1-.51*y/top_y
    rings.append(base+flat*(taper*(1.066+.026*stress))[:, None]+UP*y[:, None])
    y = height*(.233+.007*drift[::2])
    rings.append(base+rim*(.94*(1-.51*y/top_y))[:, None]+UP*y[:, None])
    p = np.concatenate(rings).astype('<f4').astype(float)

    # Native +Y up. Separate cap normals and weld their coincident rims in check().
    sides = []
    for j in range(4):
        for k in range(14):
            a, b = 14*j+k, 14*j+(k+1)%14
            if crest[k] > crest[(k+1)%14]:
                sides.extend(((a, a+14, b), (b, a+14, b+14)))
            else:
                sides.extend(((a, a+14, b+14), (a, b+14, b)))
    for k in range(7):
        a, b, c = 56+2*k, 57+2*k, 56+(2*k+2)%14
        u, v = 70+k, 70+(k+1)%7
        sides.extend(((a, u, b), (b, u, v), (b, v, c)))
    sides = np.asarray(sides)
    a, b, c = p[sides].transpose(1, 0, 2)
    face = unit(np.cross(b-a, c-a))
    normals = np.zeros_like(p)
    for indices in sides.T:
        np.add.at(normals, indices, face)
    result = np.zeros(99, dtype=LAYOUT)
    result['pos'][:77] = p
    result['normal'][:77] = unit(normals)
    # Coherent bark streaks and darker crevices near the soil, with no directional light baked in.
    bark = np.array([96, 77, 61])
    streak = 6*grain+3*drift+2*wide
    for j, (darken, contrast) in enumerate(((-14, .72), (-8, 1.), (-2, 1.12), (0, .90), (0, .42))):
        variation = darken+contrast*streak+rng.uniform(-1.7, 1.7, 14)
        rgb = bark+variation[:, None]*[1., .92, .80]
        result['color'][14*j:14*j+14, :3] = np.rint(rgb)
    result['color'][70:77, :3] = bark
    result[77:91] = result[:14]
    result[91]['pos'] = base-.055*UP
    result[91]['color'][:3] = bark-14
    result['normal'][77:92] = -UP
    result[92:] = result[70:77]
    result['normal'][92:] = UP
    result['color'][:, 3] = 255
    bottom = [(91, 77+k, 77+(k+1)%14) for k in range(14)]
    lid = [(92, 93+k, 92+k) for k in range(1, 6)]
    return result, np.vstack((sides, bottom, lid))



def encode(obj):
    return (json.dumps(obj, indent=1, allow_nan=False)+'\n').encode()


def check(data, shape, ranges, rows, coverage, root):
    magic, n, ni, nm = struct.unpack_from('<4sIII', data)
    require(magic==b'TVD1' and LAYOUT.itemsize==36 and nm==len(shape['materials'])==2 and
            len(data)==16+n*36+ni*4 and n==shape['vertices'] and
            ni==sum(m['indices'] for m in shape['materials'])==shape['triangles']*3<=525000, 'TVD1 layout')
    v = np.frombuffer(data, LAYOUT, n, 16)
    ids = np.frombuffer(data, '<u4', ni, 16+n*36).reshape(-1, 3)
    p = v['pos'].astype(float)
    require(np.isfinite(p).all() and np.allclose(np.linalg.norm(v['normal'], axis=1), 1, atol=2e-6)
            and np.all(v['color'][:, 3]==255) and p.min(0).tolist()==shape['low'] and
            p.max(0).tolist()==shape['high'], 'Invalid attributes or bounds')
    require(ids.max()<n and np.bincount(ids.ravel(), minlength=n).min()>0, 'Unused or missing vertex')
    a, b, c = p[ids].transpose(1, 0, 2)
    cross = np.cross(b-a, c-a)
    facing = (cross*v['normal'][ids].mean(1)).sum(1)
    require(facing.min()>1e-8, 'Wrong winding or degenerate face')
    world = p+np.asarray(ranges['origin'])
    gaps = world[:, 1]-grade(root, world)
    crown_clearance = []
    split = shape['materials'][0]['indices']//3
    wn, ln, vn = 0, split, 0
    for entry, row in zip(ranges['trees'], rows, strict=True):
        line, base, radius, height = row[:4]
        v0, v1 = entry['vertices']
        w0, w1 = entry['wood_faces']
        l0, l1 = entry['leaf_faces']
        require(line==entry['line'] and (v0, w0, l0)==(vn, wn, ln), 'Order or range gap')
        wn, ln, vn = w1, l1, v1
        wood, leaf = ids[w0:w1], ids[l0:l1]
        start, stop = entry['collar_vertices']
        k, last = entry['collar_faces']
        require((start, stop, k, last)==(v0, v0+99, w0, w0+152) and
                ids[k:last].min()==start and ids[k:last].max()==stop-1 and
                ids[last:w1].min()==stop, 'Collar ranges')
        foot = gaps[start:start+14]
        shoulders = gaps[start+14:start+28]
        require(foot.max()<-.04 and foot.min()>-.065 and shoulders.min()>.01,
                f'Ground contact at {line}')
        require(gaps[stop:v1].min()>.85, 'Canopy near ground')
        crown_clearance.append(float(gaps[stop:v1].min()))
        entry.update(buried_rim_m=round(float(-foot.max()), 5),
                     collar_clearance_m=round(float(shoulders.min()), 5))
        require(wood.min()==v0 and wood.max()+1==leaf.min() and leaf.max()+1==v1, 'Tree ownership')
        # Weld coincident cap rings for the topology check only.
        _, welded = np.unique(p[v0:leaf.min()], axis=0, return_inverse=True)
        tri = welded.ravel()[wood-v0]
        edges = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
        key = len(welded)
        forward = edges[:, 0]*key+edges[:, 1]
        backward = edges[:, 1]*key+edges[:, 0]
        require(len(np.unique(forward))==len(edges) and np.array_equal(np.sort(forward), np.sort(backward)),
                f'Open or doubled wood at line {line}')
        uv = v['uv'][leaf.min():v1].reshape(-1, 2, 3, 2)
        origin = uv[:, :1, :1]
        expected = np.array([[[0, 0], [.25, 0], [.5, 0]], [[0, .5], [.25, .5], [.5, .5]]])
        require(np.all(uv-origin==expected) and np.isin(origin, [0, .5]).all(), 'UV seam or inverted V')
        tiles = (origin[:, 0, 0]@[2, 4]).astype(int)
        tile_counts = np.bincount(tiles, minlength=4)
        require(tile_counts.min()>150 and len(tiles)*4==len(leaf), 'Insufficient atlas diversity')
        local = p[v0:v1]-base
        extent = np.linalg.norm(local[:, [0, 2]], axis=1).max()
        require(extent<1.42*radius and .92*height<local[:, 1].max()<1.15*height, 'Crown envelope')
        # Estimate mask area with each tile's measured occupancy, before self-occlusion.
        areas = np.linalg.norm(cross[l0:l1], axis=1).reshape(-1, 4).sum(1)*.5
        leaf_area = float(areas@coverage[tiles])
        require(leaf_area>10*radius*radius, 'Sparse spray area')
        entry.update(clearance_m=round(crown_clearance[-1], 5), radius_m=round(float(extent), 5),
                     low=p[v0:v1].min(0).tolist(), high=p[v0:v1].max(0).tolist(),
                     tile_counts=tile_counts.tolist(), estimated_cutout_m2=round(leaf_area, 3))
    require((vn, wn, ln)==(n, split, len(ids)), 'Incomplete ranges')
    ranges.update(min_ground_clearance_m=min(crown_clearance), min_facing=float(facing.min()),
                  deepest_root_m=float(-gaps.min()),
                  tile_coverage=coverage.tolist(), sha256=sha256(data).hexdigest())


def build(root):
    school, rows, leaf, coverage = inputs(root)
    vertices, wood, foliage_ids = [], [], []
    ranges = dict(origin=school.ORIGIN.tolist(), trees=[], units='metres, native X/Y/Z, half-open global ranges')
    vn = wn = ln = 0
    for row in rows:
        v, w, f, tips = tree(school, row)
        # Keep the established branch and spray streams intact within each tree.
        stem, collar = root_collar(root, school, row)
        w = np.vstack((collar, w+len(stem)))
        f = f+len(stem)
        v = np.concatenate((stem, v))
        vertices.append(v)
        wood.append(w+vn)
        foliage_ids.append(f+vn)
        ranges['trees'].append(dict(line=row[0], base=row[1].tolist(), tips=tips.tolist(),
                                    collar_vertices=[vn, vn+len(stem)], collar_faces=[wn, wn+len(collar)],
                                    vertices=[vn, vn+len(v)], wood_faces=[wn, wn+len(w)], leaf_faces=[ln, ln+len(f)]))
        vn, wn, ln = vn+len(v), wn+len(w), ln+len(f)
    for obj in ranges['trees']:
        obj['leaf_faces'] = [i+wn for i in obj['leaf_faces']]
    v = np.concatenate(vertices)
    ids = np.concatenate(wood+foliage_ids).astype('<u4')
    data = struct.pack('<4sIII', b'TVD1', vn, ids.size, 2)+v.tobytes()+ids.tobytes()
    shape = dict(file=NAME+'.bytes', vertices=vn, triangles=wn+ln,
                 low=v['pos'].min(0).tolist(), high=v['pos'].max(0).tolist(),
                 materials=[dict(name='School twigs', rough=.88, indices=3*wn),
                            dict(leaf, name='School sprays', indices=3*ln)])
    check(data, shape, ranges, rows, coverage, root)
    return data, shape, ranges


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--root', type=Path, required=True)
    cli.add_argument('--out', type=Path, required=True)
    cli.add_argument('--report', type=Path, help='Viewer ranges and diagnostics outside StreamingAssets')
    cli.add_argument('--private', action='store_true', help='Use index.json as the standalone Shape and skip Unity metadata')
    cli.add_argument('--check', action='store_true', help='Compare existing files without writing')
    args = cli.parse_args()
    data, shape, ranges = build(args.root.resolve())
    files = {NAME+'.bytes': data, NAME+'.json': encode(shape)}
    if args.private:
        require(args.out.resolve()!=(args.root/'Assets/StreamingAssets/Details').resolve(),
                'Private output must be separate from Details')
        files['index.json'] = files.pop(NAME+'.json')
    for filename in ([] if args.private else list(files)):
        uid = uuid.uuid5(uuid.NAMESPACE_URL, 'tavda/Assets/StreamingAssets/Details/'+filename).hex
        files[filename+'.meta'] = (f'fileFormatVersion: 2\nguid: {uid}\nDefaultImporter:\n'
                                   '  externalObjects: {}\n').encode()
    if not args.check:
        args.out.mkdir(parents=True, exist_ok=True)
    for name, payload in files.items():
        path = args.out/name
        if args.check or (name.endswith('.meta') and path.exists()):
            require(path.read_bytes()==payload, f'Unexpected output {name}')
        else:
            path.write_bytes(payload)
    if args.report:
        if args.check:
            require(args.report.read_bytes()==encode(ranges), 'Viewer ranges changed')
        else:
            args.report.write_bytes(encode(ranges))
    print(NAME, len(ranges['trees']), 'trees,', shape['vertices'], 'vertices,', shape['triangles'],
          'triangles, minimum crown clearance', round(ranges['min_ground_clearance_m'], 3), 'm', ranges['sha256'])


if __name__ == '__main__':
    main()
