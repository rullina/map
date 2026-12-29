"""Build opt-in reviews from verified district handoffs with explicit replacements."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "District15"))
from common import ROOT, STREAM, QUARTERS, checked, save
from geometry import bake
from pushkina import parts
import proletarskaya

def seat_q16_posts(mesh, folder):
    """Extend the two terminal stair posts to the landing rail datum after baking."""
    import hashlib
    import numpy as np
    from geometry import LAYOUT

    expected = '527cbac0b190d48d03a35aa1b66a9eedd209343584e88356ee3c6e00cee6bbde'
    target = folder/'Q16-128848227.bytes'
    raw = bytearray(target.read_bytes())
    if mesh['file'] != target.name or mesh['sha256'] != expected or hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('Recheck Q16 terminal post vertex ranges')
    vertices = np.frombuffer(raw, LAYOUT, mesh['vertices'], 16)
    # Five corners, each split between the end cap and two side faces.
    for start in (199687, 204265):
        foot = vertices[start:start+15]
        foot['pos'][:, 1] = 1.94  # same as the 28 landing bars, 13 mm into the slab
        foot['uv'][foot['norm'][:, 1] == 0, 1] = 1.94 / .8  # vertical iron mapping, metres per repeat
    mesh['sha256'] = hashlib.sha256(raw).hexdigest()
    save(target, bytes(raw))

def add_q20_braces(obj):
    """Reuse only the four low diagonal braces. Face ranges require these exact TVD1 builds."""
    import hashlib
    import struct
    import numpy as np
    from geometry import LAYOUT

    folder = STREAM/'Details'
    view, solid = obj['glb'], obj['collision']
    source = checked(folder/view['file'], '78e1d786ba78895870abfcd3b4bdce3f51b2e41373a129023e1df22b051cc404')
    target = checked(folder/solid['file'], '0fee76d8754cac66e45d0e60e8da4044da14f027fc73ced19a95c21479f5a7ab')
    raw, old = source.read_bytes(), target.read_bytes()
    vertices = np.frombuffer(raw, LAYOUT, view['vertices'], 16)
    faces = np.frombuffer(raw, '<u4', offset=16+vertices.nbytes).reshape(-1, 3)
    # Each seven-sided rod spans two batches of 16 and 8 triangles, east pair then west.
    rods = [(10036,10156), (10084,10180), (10696,10816), (10744,10840)]
    extra = np.concatenate([np.vstack((faces[i:i+16],faces[j:j+8])) for i,j in rods])
    used, ids = np.unique(extra.ravel(), return_inverse=True)
    split = 16 + solid['vertices'] * LAYOUT.itemsize
    count = solid['vertices'] + len(used)
    material, = solid['materials']
    material['indices'] += extra.size
    header = struct.pack('<4sIII', b'TVD1', count, material['indices'], 1)
    indices = (ids + solid['vertices']).astype('<u4').tobytes()
    data = header + old[16:split] + vertices[used].tobytes() + old[split:] + indices
    solid.update(vertices=count, triangles=material['indices']//3, sha256=hashlib.sha256(data).hexdigest())
    save(target, data)

def build(folder):
    objects = []
    for pack, pins in json.loads((ROOT/'docs/District16/sources.json').read_bytes()).items():
        cell = pins.get('cell',pack)
        source = folder/pack
        if pins['placement'] not in (source/'READY.txt').read_text('utf-8-sig'):
            raise ValueError(f'{cell} pending review')
        record = json.loads(checked(source/'placement.json',pins['placement']).read_bytes())
        if record['cell'] != cell:
            raise ValueError(f'Wrong owner for {pack}')
        item, = [o for o in record['objects'] if o['status']=='review']
        key = item['id']
        # A replacement refers to a real, individually switchable lot. Q22's
        # source requests a future proxy exclusion, but the district has none.
        original = 274846201 if pack=='Q02' else pins.get('replaces')
        feature = int(item['feature'])
        expected = original or pins.get('absent_proxy')
        epoch = '2024-06' if pack=='Q02' else pins.get('epoch',item['epoch'])
        if (item['replace'] != ([str(expected)] if expected else []) or
                (expected and feature!=expected) or item['epoch']!=epoch or
                item['yaw']!=0 or key!=f'{pack}-{feature}'):
            raise ValueError(key)
        checked(QUARTERS/(cell.lower()+'_ground.bytes'),pins['terrain'])
        files = {k:checked(source/item[k],pins[k]) for k in ('blend','glb','collision')}
        obj = {k:item[k] for k in ('id','address','epoch','world_xyz','front_eye','target')}
        obj['cell'] = cell
        if original:
            obj.update(replaces=original,frame=3 if pack=='Q02' else pins['frame'])
        if cell=='Q01':
            obj['retained']=parts(source,obj,pins)
        elif cell=='Q04':
            obj['retained']=proletarskaya.parts(source,obj,pins)
        if 'edition' in pins:
            obj['edition']=pins['edition']
        if 'verticalFov' in pins:
            obj['verticalFov']=pins['verticalFov']
        for k in ('glb','collision'):
            style='collision' if k=='collision' and pins.get('geometry_only') else 'building'
            mesh = bake(files[k],key+('-solid' if k=='collision' else ''),style)
            masks=pins.get('leaf_masks',[])
            if k=='glb':
                found={m['name'] for m in mesh['materials'] if m['cutoff'] and m['both'] and m['albedo']}
                if found!=set(masks):
                    raise ValueError((key,'leaf masks',found))
                for mat in mesh['materials']:
                    mat['leaf']=mat['name'] in masks
            if mesh['opposed'] or mesh['degenerate'] or mesh['source'] != pins[k]:
                raise ValueError((key,k,mesh['opposed'],mesh['degenerate']))
            if key=='Q22-274846127' and k=='glb':
                # Later soil imagery cannot establish cultivation in September 2014.
                mats = {mat['name']:mat for mat in mesh['materials']}
                if mats['Clay']['indices']!=18:
                    raise ValueError('Q22 garden mask changed')
                mats['Clay'].update(mats['Turf'],name='G01 provisional turf',indices=18)
            obj[k] = mesh
            if key=='Q16-128848227' and k=='glb':
                seat_q16_posts(mesh, STREAM/'Details')
            if key=='Q20-129176850' and k=='collision':
                add_q20_braces(obj)
            print(key,k,mesh['triangles'],mesh['low'],mesh['high'])
        objects.append(obj)
    save(STREAM/'Details/parcels.json',dict(objects=objects))

if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    build(parser.parse_args().folder)
