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
from pushkina import SOURCES, counts, source_path, solid as physical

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


def parent_parts(cell, manifest, obj):
    ground = manifest['terrain']
    parts = manifest['modules']
    if not obj.get('replaces'):
        return [(QUARTERS,p) for p in parts]
    if cell=='Q01':
        pieces = obj['retained']
        assert len(pieces)==3 and [part['target'] for part in pieces]==list(SOURCES.values())
        assert obj['frame']==0 and obj['epoch']=='2024-09'
        result=[(QUARTERS,p) for p in parts if p['cache'] not in SOURCES and p['cache']!='q01_vegetation.bytes']
        for name,item in zip(SOURCES,pieces):
            old=checked(source_path(name),item['source'])
            assert counts(load_part(old)[1])==[item['previousFaces'],item['previousSolid']]
            piece=checked(DETAILS/item['file'],item['sha256'])
            assert piece.name==obj['id']+'-'+name
            assert counts(load_part(piece)[1])==[item['triangles'],item['physical']]
            assert item['triangles']<item['previousFaces']
            result.append((DETAILS,dict(cache=item['file'],origin_world=item['origin'])))
        return result
    if obj['id']=='Q04-128848219':
        if cell=='Q05':
            # The north end crosses the seam. Its old faces all belong to Q04.
            assert 128848219 not in manifest['house_ids']
            return [(QUARTERS,p) for p in parts]
        assert cell=='Q04' and (obj['frame'],obj['epoch'])==(0,'2024-09')
        east=STREAM/'East'
        index=read(east/'index.json')
        assert index['held'].count(128848219)==1
        assert not any(r['way']==128848219 for r in index['sites'])
        result=[(QUARTERS,p) for p in parts if p['cache']==ground]
        assert len(result)==1 and len(obj['retained'])==2
        for piece, name, removed in zip(obj['retained'],['q04_homes.bytes','q04_details.bytes'],[69,960]):
            assert piece['target']=='Q04/East studies/Retained '+name
            assert piece['file']==obj['id']+'-'+name and piece['origin']==[-919,34,-356]
            for path, digest, face_key, solid_key in (
                    (east/name,piece['source'],'previousFaces','previousSolid'),
                    (DETAILS/piece['file'],piece['sha256'],'triangles','physical')):
                assert counts(load_part(checked(path,digest))[1])==[piece[face_key],piece[solid_key]]
            assert piece['previousFaces']-piece['triangles']==piece['previousSolid']-piece['physical']==removed
            result.append((DETAILS,dict(cache=piece['file'],origin_world=piece['origin'])))
        return result
    if cell == 'Q02':
        folder = STREAM/'Kirova'
        row = read(folder/'sites.json')
        assert sum(s['feature']==obj['replaces'] for s in row['sites']) == 1
        return [(QUARTERS,p) for p in parts if p['cache']==ground] + [(folder,p) for p in row['modules']]
    assert cell in ('Q03','Q06')
    folder = STREAM/'Paired'/cell
    row = read(folder/'sites.json')
    assert sum(s['id']==obj['replaces'] for s in row['sites']) == 1
    retained = read(folder/'parts.json')['parts']
    replaced = {p['cache'] for p in retained}
    assert ground not in replaced and replaced <= {p['cache'] for p in parts}
    return [(QUARTERS,p) for p in parts if p['cache'] not in replaced] + [(folder,p) for p in retained]


def road_clearance(visual, surfaces):
    """Conservative lower bound over every intersecting triangle pair, including vertical faces."""
    road = np.concatenate(surfaces)
    xz = visual[:,:,[0,2]]
    on_map = sh.polygons(road[:,:,[0,2]])
    tree = sh.STRtree(on_map)
    # Envelopes include the line and point cases of collapsed XZ triangles.
    low, high = xz.min(axis=1), xz.max(axis=1)
    candidates = tree.query(sh.box(*low.T,*high.T))
    a, b = candidates
    if not len(a):
        return None
    footprints = sh.convex_hull(sh.multipoints(xz[a]))
    hit = sh.intersects(footprints, on_map[b])
    if not hit.any():
        return None
    return float((visual[a[hit],:,1].min(axis=1)-road[b[hit],:,1].max(axis=1)).min())


def check_q16_posts(visual):
    """Require the full pentagonal feet and both side seams to enter the slab."""
    deck = visual[109266:109268]
    surface = project(deck)
    level = deck[0, 0, 1]
    assert np.all(deck[:, :, 1] == level)
    for start in (105616, 107956):
        base = visual[start:start+3]
        wall = visual[start+6:start+16].reshape(-1, 3)
        ring = np.unique(base.reshape(-1, 3), axis=0)
        assert len(ring) == 5 and surface.contains(project(base)), 'Q16 post outside landing'
        assert np.allclose(level-ring[:, 1], .013, rtol=0, atol=1e-5), 'Q16 terminal post depth'
        assert np.array_equal(ring, np.unique(wall[wall[:, 1] < level], axis=0)), 'Q16 open post foot'


def check_editions(objects):
    """The Kirova 63–67 replacement must stay a single dated, contiguous selection."""
    expected={'K63-274846219','K65-274846224','K67-274846228'}
    grouped=[o for o in objects if o.get('edition')]
    assert len(grouped)==3 and {o['id'] for o in grouped}==expected
    assert all((o['edition'],o['epoch'],o['frame'],o['cell'])==('Kirova63-67','2024-09',0,'Q03')
               and o['replaces']==int(o['id'].split('-')[1]) for o in grouped)


def check():
    district = read(QUARTERS/'district.json')
    pins = read(ROOT/'docs/District16/sources.json')
    objects = read(DETAILS/'parcels.json')['objects']
    assert [o['id'].split('-')[0] for o in objects] == list(pins)
    manifests = {p.name.split('_')[0].upper():read(p) for p in QUARTERS.glob('q*_override.json')}
    owners = [(int(i),c) for c,m in manifests.items() for i in m['house_ids']]
    check_editions(objects)
    ids = set()
    paired = {}
    for obj in objects:
        cell = obj['cell']
        pack, token = obj['id'].split('-')
        pin = pins[pack]
        assert pin.get('cell',pack)==cell
        assert obj.get('edition')==pin.get('edition')
        feature = int(token)
        assert feature not in ids
        previous = obj.get('replaces')
        assert previous == (274846201 if pack=='Q02' else pin.get('replaces'))
        assert [c for i,c in owners if i==feature] == ([cell] if previous else [])
        if previous:
            assert feature==previous
            expected = (3,'2024-06') if pack=='Q02' else (pin['frame'],pin['epoch'])
            assert (obj['frame'],obj['epoch'])==expected
        if 'absent_proxy' in pin:
            assert not previous and feature==pin['absent_proxy']
        ids.add(feature)
        origin = np.array(obj['world_xyz'])
        for key in ('glb','collision'):
            assert obj[key]['source'] == pin[key]
        visual = payload(obj['glb'],origin)
        tris = payload(obj['collision'],origin)
        solid = project(tris)
        assert not solid.is_empty
        if obj.get('edition'):
            for name,other in paired.items():
                gap=solid.distance(other)
                assert gap>=.09,(name,obj['id'],gap)
                print(json.dumps({'pair':[name,obj['id']],'gap_m':round(gap,6)}))
            paired[obj['id']]=solid
        if pack=='Q16':
            check_q16_posts(visual)
        if pack=='Q22':
            mats={m['name']:m for m in obj['glb']['materials']}
            assert 'Clay' not in mats and mats['G01 provisional turf']['indices']==18
            for key,value in mats['Turf'].items():
                if key not in ('indices','name'):
                    assert mats['G01 provisional turf'][key]==value
        roads, previous_parts, bounds = [], [], []
        tiles = {cell:pin['terrain'], **pin.get('neighbors',{})}
        for tile, terrain in tiles.items():
            manifest = manifests[tile]
            limits = manifest['bounds']
            bounds.append(sh.box(limits['min_x'],limits['min_z'],limits['max_x'],limits['max_z']))
            ground = manifest['terrain']
            checked(QUARTERS/ground, terrain)
            for directory, part in parent_parts(tile,manifest,obj):
                v, groups = load_part(directory/part['cache'])
                xyz = v[:,:3]+part['origin_world']
                for name, _, faces in groups:
                    if name in ('paving_asphalt','sidewalk_grey','gravel_road','unpaved_estimate','sand_road','q6_slab'):
                        # Q01 uses a dedicated road module separate from its ground cache.
                        roads.append(xyz[faces])
                    elif part['cache']!=ground and (cell!='Q01' or physical(name)):
                        # Skip non-solid verge and crown faces only on the Pushkina strip.
                        # Their visual contacts are reviewed separately by address.
                        triangles=xyz[faces]
                        previous_parts.append(project(triangles))
        area = sh.union_all(bounds)
        assert sh.covers(bounds[0],sh.Point(origin[0],origin[2]))
        for mesh in (visual,tris):
            x,z = mesh[:,:,[0,2]].reshape(-1,2).T
            assert area.covers(sh.box(x.min(),z.min(),x.max(),z.max())), obj['id']
        assert roads
        report = {'id': obj['id'],'tiles':list(tiles),'eye_m':round(eye_height(district,obj['front_eye']),5)}
        for label, shapes in [('road_or_path',[project(group) for group in roads]),('previous_geometry',previous_parts)]:
            if shapes:
                surface = sh.union_all(shapes)
                gap = solid.distance(surface)
                overlap = solid.intersection(surface).area
                report[label+'_gap_m'] = round(gap,5)
                report[label+'_overlap_m2'] = round(overlap,7)
                assert overlap <= .000001,(obj['id'],label,overlap)
        clearance = road_clearance(visual,roads)
        if clearance is not None:
            report['road_visual_lower_bound_m'] = round(clearance,5)
        print(json.dumps(report),flush=True)
        assert abs(report['eye_m']-1.72) < .001
        if pack not in ('Q18','Q36','Q16','Q33','Q35','Q02'):
            assert clearance is None or clearance >= 2., (obj['id'],clearance)


if __name__ == '__main__':
    check()
