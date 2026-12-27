"""Verify baked parcel payloads against the district walk, roads and active house IDs."""
import json
from pathlib import Path
import struct
import sys

import numpy as np
import shapely as sh

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "District15"))
from common import QUARTERS, ROOT, STREAM, checked, sha
from probe import load_part

DETAILS = STREAM/'Details'


def read(path):
    return json.loads(path.read_bytes())


def project(tris):
    polygons = sh.polygons(tris[:, :, [0, 2]])
    return sh.union_all(polygons[sh.area(polygons) > 1e-10])


def payload(row, origin):
    raw = checked(DETAILS/row['file'], row['sha256']).read_bytes()
    tag, n, indices, batches = struct.unpack_from('<4sIII', raw)
    assert (tag, n, indices, batches) == (b'TVD1', row['vertices'], 3*row['triangles'], len(row['materials']))
    assert len(raw) == 16+36*n+indices*4
    assert not row['opposed'] and not row['degenerate']
    xyz = np.ndarray((n, 3), '<f4', raw, 16, (36, 4))
    ids = np.frombuffer(raw, '<u4', offset=16+36*n)
    assert ids.max() < n and np.isfinite(xyz).all()
    assert sum(m['indices'] for m in row['materials']) == indices
    for mat in row['materials']:
        for key in ['albedo', 'normal']:
            if mat[key]:
                assert sha(DETAILS/'Textures'/mat[key])[:24]+'.bytes' == mat[key]
    return (xyz+origin)[ids.reshape(-1, 3)]


def eye_height(district, eye):
    xyz = np.array(district['walk_vertices']) + district['origin_world']
    triangles = xyz[np.array(district['walk_triangles']).reshape(-1, 3)]
    a, b, c = triangles.transpose(1, 0, 2)
    u, v, d = b-a, c-a, eye-a
    det = u[:, 0]*v[:, 2]-u[:, 2]*v[:, 0]
    q = (d[:, 0]*v[:, 2]-d[:, 2]*v[:, 0])/det
    r = (u[:, 0]*d[:, 2]-u[:, 2]*d[:, 0])/det
    inside = (q >= -1e-7) & (r >= -1e-7) & (q+r <= 1.0000001)
    levels = (a[:, 1]+q*u[:, 1]+r*v[:, 1])[inside]
    assert len(levels) and np.ptp(levels) < .001
    return float(eye[1]-levels.mean())


def check():
    district = read(QUARTERS/'district.json')
    pins = read(ROOT/'docs/District16/sources.json')
    objects = read(DETAILS/'parcels.json')['objects']
    assert [o['cell'] for o in objects] == list(pins)
    ids = set()
    for obj in objects:
        cell = obj['cell']
        feature = int(obj['id'].split('-')[1])
        manifest = read(QUARTERS/(cell.lower()+'_override.json'))
        assert feature not in ids
        previous_id = obj.get('replaces')
        if previous_id is None:
            assert feature not in map(int,manifest['house_ids'])
        else:
            assert (cell,feature,previous_id,obj['frame'],obj['epoch']) == ('Q02',274846201,274846201,3,'2024-06')
            assert list(map(int,manifest['house_ids'])).count(feature)==1
            sites = read(STREAM/'Kirova/sites.json')['sites']
            assert sum(s['feature']==feature for s in sites)==1
        ids.add(feature)
        origin = np.array(obj['world_xyz'])
        for key in ['glb', 'collision']:
            assert obj[key]['source'] == pins[cell][key]
            tris = payload(obj[key],origin)
            limits = manifest['bounds']
            for axis, label in [(0,'x'),(2,'z')]:
                assert limits['min_'+label] <= tris[:,:,axis].min() <= tris[:,:,axis].max() <= limits['max_'+label]
        solid = project(tris)
        assert not solid.is_empty
        ground = manifest['terrain']
        checked(QUARTERS/ground, pins[cell]['terrain'])
        road = []
        previous = []
        # Q02 disables its full fallback and uses the detailed row plus three retained modules.
        parts = [(QUARTERS,p) for p in manifest['modules'] if not previous_id or p['cache']==ground]
        if previous_id:
            parts.extend((STREAM/'Kirova',p) for p in read(STREAM/'Kirova/sites.json')['modules'])
        for directory, part in parts:
            v, groups = load_part(directory/part['cache'])
            xyz = v[:,:3]+part['origin_world']
            for name, _, faces in groups:
                if part['cache'] != ground:
                    previous.append(project(xyz[faces]))
                elif name in ('paving_asphalt','sidewalk_grey','gravel_road','unpaved_estimate','sand_road'):
                    road.append(project(xyz[faces]))
        assert road
        report = {'cell':cell,'eye_m':round(eye_height(district,obj['front_eye']),5)}
        for label, shapes in [('road_or_path',road),('previous_geometry',previous)]:
            if shapes:
                area = sh.union_all(shapes)
                report[label+'_gap_m'] = round(solid.distance(area),5)
                report[label+'_overlap_m2'] = round(solid.intersection(area).area,7)
        print(json.dumps(report),flush=True)
        assert abs(report['eye_m']-1.72) < .001
        assert all(value <= .000001 for key,value in report.items() if key.endswith('overlap_m2'))


if __name__ == '__main__':
    check()
