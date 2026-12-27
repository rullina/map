"""Build the June 2019 historical slot for 59 Kirova. Recheck cached geometry offline."""
import argparse
import sys
from pathlib import Path

import numpy as np

from check_parcels import payload, read, project
from common import ROOT, STREAM, QUARTERS, checked, save
from geometry import bake

DOC = ROOT/'docs/District18'
DEST = STREAM/'Details/fire59.json'
KEY = 'K59-274846205'
PINS = DOC/'fire-sources.json'


def build(source):
    pins = read(PINS)
    if pins['placement'] not in (source/'READY.txt').read_text('utf-8-sig'):
        raise ValueError('59 Kirova review handoff missing')
    record = read(checked(source/'placement.json', pins['placement']))
    item, = record['objects']
    if (record['cell'] != 'Q02' or item['id'] != KEY or item['feature'] != '274846205'
            or item['epoch'] != '2019-06' or item['replace'] != ['274846205']
            or item['yaw'] != 0 or item['status'] != 'review'):
        raise ValueError('Unexpected historical replacement')
    obj = {k:item[k] for k in ('id','address','epoch','world_xyz','front_eye','target')}
    obj.update(cell='Q02', replaces=274846205, frame=1)
    files = {k:checked(source/item[k],pins[k]) for k in ('blend','glb','collision')}
    for k in ('glb','collision'):
        solid = k == 'collision'
        mesh = bake(files[k], KEY+('-solid' if solid else ''), 'collision' if solid else 'building')
        for m in mesh['materials']:
            m['leaf'] = bool(m['cutoff'] and m['both'] and m['albedo'] and m['name']=='K59 Leaf')
        obj[k] = mesh
    validate(obj)
    save(DEST, obj)


def validate(obj):
    pins = read(PINS)
    assert (obj['id'],obj['epoch'],obj['cell'],obj['frame'],obj['replaces']) == (KEY,'2019-06','Q02',1,274846205)
    district = read(QUARTERS/'q02_override.json')
    assert list(map(int,district['house_ids'])).count(obj['replaces']) == 1
    checked(QUARTERS/district['terrain'], pins['terrain'])
    manifest = read(STREAM/'Kirova/sites.json')
    assert sum(s['feature']==obj['replaces'] for s in manifest['sites']) == 1
    assert [m['name'] for m in obj['glb']['materials'] if m['cutoff']] == ['K59 Leaf']
    assert [m['name'] for m in obj['glb']['materials'] if m['leaf']] == ['K59 Leaf']
    for k in ('glb','collision'):
        shape = obj[k]
        assert shape['source'] == pins[k]
        tris = payload(shape, np.array(obj['world_xyz']))
        assert len(tris) == pins[k+'_triangles']
        bounds = district['bounds']
        for axis, label in [(0,'x'),(2,'z')]:
            assert bounds['min_'+label] <= tris[:,:,axis].min() <= tris[:,:,axis].max() < bounds['max_'+label]
        print(KEY,k,len(tris),len(shape['materials']),shape['sha256'])
    neighbor, = [s for s in read(STREAM/'Details/parcels.json')['objects'] if s.get('replaces')==274846201]
    assert neighbor['frame']==3
    adjacent = project(payload(neighbor['collision'],np.array(neighbor['world_xyz'])))
    assert not project(tris).intersects(adjacent)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',nargs='?',type=Path,help='Reviewed K59 folder. Omit to check the existing bake.')
    args = parser.parse_args()
    if args.folder:
        build(args.folder)
    else:
        validate(read(DEST))
