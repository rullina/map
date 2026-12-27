"""Build opt-in reviews from verified district handoffs with explicit replacements."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "District15"))
from common import ROOT, STREAM, QUARTERS, checked, save
from geometry import bake

def build(folder):
    objects = []
    for cell, pins in json.loads((ROOT/'docs/District16/sources.json').read_bytes()).items():
        source = folder/cell
        if pins['placement'] not in (source/'READY.txt').read_text('utf-8-sig'):
            raise ValueError(f'{cell} pending review')
        record = json.loads(checked(source/'placement.json',pins['placement']).read_bytes())
        item, = record['objects']
        key = item['id']
        # Only the matching June 2024 root may replace the archived lot.
        replaces = key=='Q02-274846201' and item['epoch']=='2024-06'
        expected = ['274846201'] if replaces else []
        if (record['cell'] != cell or item['replace'] != expected or item['status'] != 'review'
                or item['yaw'] != 0 or key != cell+'-'+item['feature']):
            raise ValueError(key)
        checked(QUARTERS/(cell.lower()+'_ground.bytes'),pins['terrain'])
        files = {k:checked(source/item[k],pins[k]) for k in ('blend','glb','collision')}
        obj = {k:item[k] for k in ('id','address','epoch','world_xyz','front_eye','target')}
        obj['cell'] = cell
        if replaces:
            obj.update(replaces=274846201,frame=3)
        if 'verticalFov' in pins:
            obj['verticalFov']=pins['verticalFov']
        for k in ('glb','collision'):
            style='collision' if k=='collision' and pins.get('geometry_only') else 'building'
            mesh = bake(files[k],key+('-solid' if k=='collision' else ''),style)
            masks=pins.get('leaf_masks',[])
            if k=='glb' and masks:
                found={m['name'] for m in mesh['materials'] if m['cutoff'] and m['both'] and m['albedo']}
                if found!=set(masks):
                    raise ValueError((key,'leaf masks',found))
                for mat in mesh['materials']:
                    mat['leaf']=mat['name'] in masks
            if mesh['opposed'] or mesh['degenerate'] or mesh['source'] != pins[k]:
                raise ValueError((key,k,mesh['opposed'],mesh['degenerate']))
            obj[k] = mesh
            print(key,k,mesh['triangles'],mesh['low'],mesh['high'])
        objects.append(obj)
    save(STREAM/'Details/parcels.json',dict(objects=objects))

if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    build(parser.parse_args().folder)
