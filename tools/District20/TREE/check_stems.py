"""Compare installed root flares against the District 20 canopy from f4212c4."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

import numpy as np

import canopy

SOURCE = '0d722ccc30be56337066f1bc4dc6c373e8b41d448e518beb84b932d3cc58d05e'
PLANTED = 'd82613d475a441130449b9255dfc4782d21f205f680da207cebfd78ad722f701'
WALK = '9c3e602a0e32845631a267c4b080169383208b5c1058a928af13a1fdbb6a4913'


def decode(raw):
    magic, n, indices, batches = struct.unpack_from('<4sIII', raw)
    assert magic==b'TVD1' and batches==2 and len(raw)==16+n*36+indices*4
    return (np.frombuffer(raw, canopy.LAYOUT, n, 16),
            np.frombuffer(raw, '<i4', indices, 16+n*36).reshape(-1, 3))


def ground(triangles, points):
    # Independent barycentric evaluation of the walk mesh loaded by TavdaQuarterMesh.
    lo, hi = points.min(0), points.max(0)
    local = triangles[((triangles.max(1)>=lo)&(triangles.min(1)<=hi))[:, [0, 2]].all(1)]
    y = np.full(len(points), np.nan)
    for a, b, c in local:
        mat = np.stack([b-a, c-a], axis=1)[[0, 2]]
        u, v = ((points-a)[:, [0, 2]] @ np.linalg.inv(mat).T).T
        inside = (u>=-1e-7)&(v>=-1e-7)&(u+v<=1.0000001)
        y[inside] = (a[1]+u*(b[1]-a[1])+v*(c[1]-a[1]))[inside]
    assert np.isfinite(y).all()
    return points[:, 1]-y


def width(points):
    # Width from every horizontal bearing, independent of camera rotation.
    az = np.arange(180)*np.pi/180
    return np.ptp(points[:, [0, 2]]@np.array([np.cos(az), np.sin(az)]), axis=0)


def contact(row, trunk, v, faces, surface):
    line, base, _, height = row[:4]
    p = v['pos'].astype(float)
    assert p.shape==(99, 3) and faces.shape==(152, 3)
    a, b, c = p[faces].transpose(1, 0, 2)
    cross = np.cross(b-a, c-a)
    assert np.all((cross[:, None]*v['normal'][faces]).sum(2)>0)
    outward = ((a+b+c)/3-base)[:133]
    outward[:, 1] = 0
    assert np.all((cross[:133]*outward).sum(1)>0)
    assert np.all(cross[133:147, 1]<0) and np.all(cross[147:, 1]>0)
    # Include cap centroids and side midpoints so the buried surface cannot act as a decal.
    cap = faces[133:147]
    samples = np.vstack((p[77:92], p[cap].mean(1), (p[cap[:, 1]]+p[cap[:, 2]])*.5))
    assert ground(surface, samples).max()<-.025
    assert ground(surface, p[14:77]).min()>.01
    lo, hi = p[:14].copy(), p[14:28].copy()
    for _ in range(14):
        q = (lo+hi)*.5
        above = ground(surface, q)>0
        hi[above], lo[~above] = q[above], q[~above]
    contact_pts = (hi+lo)*.5
    assert np.max(abs(ground(surface, contact_pts)))<.00002
    # Grade ring and taper from the original collider, including its real seven-sided cross section.
    foot, top = trunk[:14:2, 0], trunk[:14:2, 1]
    rim = foot+(top-foot)*((base[1]-foot[0, 1])/(top[0, 1]-foot[0, 1]))
    assert np.max(abs(rim.mean(0)-base))<.00002
    # Face normals of the original collider point outward. The final cap must sink inside it.
    x, y, z = trunk[:14:2].transpose(1, 0, 2)
    directions = canopy.unit(np.cross(y-x, z-x))
    dist = ((p[:, None]-x)*directions).sum(2).max(1)
    assert dist[70:77].max()<-.003 and dist[56:70].min()>.002
    assert p[:, 1].max()-base[1]<.242*height
    # Confirm asymmetry, taper, and bark continuity at the upper join.
    r = np.linalg.norm((contact_pts-base)[:, [0, 2]], axis=1)
    peaks = (r>np.roll(r, 1))&(r>np.roll(r, -1))&(r>1.50*.07*row[2])
    assert 4<=peaks.sum()<=5 and np.ptp(r)>.06
    assert width(contact_pts).mean()>width(p[28:42]).mean()>width(p[42:56]).mean()>width(p[56:70]).mean()
    assert np.ptp(v['color'][28:56, 0])>=6 and np.all(v['color'][70:77, :3]==[96, 77, 61])
    return dict(line=line, ridges=int(peaks.sum()), min_width_m=float(width(contact_pts).min()),
                max_width_m=float(width(contact_pts).max()), grade_width_ratio=float((width(contact_pts)/width(rim)).mean()),
                join_height_m=float(p[:, 1].max()-base[1]), ground_span_m=float(np.ptp(contact_pts[:, 1])))


def main(root, baseline, report):
    d = root/'Assets/StreamingAssets/Details'
    school, rows, _, coverage = canopy.inputs(root)
    from probe import load_part
    sys.path.insert(0, str(root/'tools/District19/Materials'))
    from check_materials import payload
    walk = (d.parent/'quarters/q01_override.json').read_bytes()
    q = json.loads(walk)
    support = json.dumps([q['walk_vertices'], q['walk_triangles']], separators=(',', ':'))
    assert sha256(support.encode()).hexdigest()==WALK
    surface = np.asarray(q['walk_vertices'], dtype='<f4').astype(float)[np.reshape(q['walk_triangles'], (-1, 3))]
    orig = (baseline/'School-canopy.bytes').read_bytes()
    assert sha256(orig).hexdigest()==SOURCE and sha256((d/school.FILE).read_bytes()).hexdigest()==PLANTED
    vertices, groups = load_part(d/school.FILE)
    bark, = [vertices[ix, :3].astype(float) for k, _, ix in groups if k==school.BARK]
    stems = bark[-32*19:].reshape(32, 19, 3, 3)
    old, old_faces = decode(orig)
    data = (d/'School-canopy.bytes').read_bytes()
    new, ids = decode(data)
    spec = json.loads((d/'School-canopy.json').read_bytes())
    ranges = json.loads(report.read_bytes())
    assert ranges['origin']==school.ORIGIN.tolist() and sha256(data).hexdigest()==ranges['sha256']
    assert spec['file']=='School-canopy.bytes' and len(ids)==174976 and len(new)==231456
    before = json.loads((baseline/'School-canopy.json').read_bytes())
    assert spec['materials'][1]==before['materials'][1]
    assert spec['materials'][0]==dict(before['materials'][0], indices=3*45952)
    defaults = dict(normal='', albedo='', metallic=0, both=False, leaf=False, cutoff=0)
    expanded = dict(spec, materials=[defaults|m for m in spec['materials']], opposed=0, sha256=ranges['sha256'])
    assert payload(data, expanded)==[(0, 0), (0, 0)]
    canopy.check(data, spec, ranges, rows, coverage, root)
    results = []
    for i, (entry, row, trunk) in enumerate(zip(ranges['trees'], rows, stems, strict=True)):
        v0, v1 = entry['vertices']
        c0, c1 = entry['collar_vertices']
        f0, f1 = entry['collar_faces']
        w0, w1 = entry['wood_faces']
        l0, l1 = entry['leaf_faces']
        assert entry['line']==row[0] and np.array_equal(entry['base'], row[1])
        assert (c0, f0)==(v0, w0)
        assert new[c1:v1].tobytes()==old[i*7134:(i+1)*7134].tobytes()
        assert np.array_equal(ids[f1:w1]-c1, old_faces[i*1284:(i+1)*1284]-i*7134)
        assert np.array_equal(ids[l0:l1]-c1, old_faces[41088+i*4032:41088+(i+1)*4032]-i*7134)
        results.append(contact(row, trunk, new[c0:c1], ids[f0:f1]-c0, surface))
    print(json.dumps(dict(stems=len(results), unchanged_sprays=32*1008, unchanged_old_faces=len(old_faces),
                          triangles=len(ids), added=len(ids)-len(old_faces), bytes=len(data), sha256=ranges['sha256'],
                          tree23=next(x for x in results if x['line']==23),
                          min_mean_width_ratio=min(x['grade_width_ratio'] for x in results),
                          max_mean_width_ratio=max(x['grade_width_ratio'] for x in results),
                          max_ground_span_m=max(x['ground_span_m'] for x in results)), indent=2))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--root', type=Path, required=True)
    cli.add_argument('--baseline', type=Path, required=True)
    cli.add_argument('--report', type=Path, required=True)
    args = cli.parse_args()
    main(args.root.resolve(), args.baseline.resolve(), args.report)
