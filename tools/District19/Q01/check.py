"""Replay against a read-only checkout. Run with -B and one numerical thread."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from residual import build, digest, read, PIVOT, ROW, FENCE
from ground import assets, terrain
from rays import contacts
import contacts_xz
import margin


def run(base, pack, folder):
    sys.path.insert(0,str(base/'tools/District15'))
    if not __debug__:
        raise RuntimeError('Run without -O')
    assert digest(pack/'placement.json')=='4c15f923ad4784a7ff52b5aee30b2c163705bd33f4da312a9cb2f4917ec45b1f'
    assert digest(pack/'placement.json') in (pack/'READY.txt').read_text(encoding='utf-8-sig')
    item, = read(pack/'placement.json')['objects']
    assert item['replace']==['274846178'] and item['yaw']==0 and np.array_equal(item['world_xyz'],PIVOT)
    q = base/'Assets/StreamingAssets/quarters'
    inputs = [pack/k for k in ('placement.json','suppression.json','cameras.json','views.json','evidence.md',
              'materials.json','packed.json','poses.json','context.json','raster.py',item['blend'],item['glb'],item['collision'])]
    inputs += [q/'district.json',q/'q01_override.json',q/'q01_ground.bytes',q/'q01_roads_seams_nw.bytes',
               base/'tools/Q01/source.json',base/'tools/District15/geometry.py',base/'tools/District15/probe.py',
               q.parent/'Details/index.json',q.parent/'Details/parking-clear.bytes',base/'tools/District15/common.py']
    inputs += [base/'Assets/Scripts/Tavda'/f'Tavda{name}.cs' for name in ('QuarterMesh','Parcels','Studies','WorldBootstrap')]
    pins = {f.name:digest(f) for f in inputs}
    assert pins['district.json']=='c168d987059ead2cc535713d340ab5ae0eec3892b2b63180f1745b42a09eaca5'
    assert pins['q01_override.json']=='a14722b5acf443df0b8a00ebd534e3036b33cce5905e39e8a20c6bb858257043'
    assert pins[item['glb']]=='f1954595e23ab6722db5664f96c2af806042d3c846caf78ca1c82f0d7fb163fd'
    assert pins[item['collision']]=='b6f84e0c26df39d2bb814ceace8c93376a9eb63e4f71f6b35e88075191ef4c7f'
    assert pins[item['blend']]=='21d1717c986e9357d30961409462c03c47a3d5db21268aaf947055363147dcc9'
    visual,collision = assets(pack,item)
    checks = terrain(base,pack,item,visual,collision)
    parts = build(base,pack,folder)
    evidence = contacts(base,folder,parts,collision,visual)
    edge = margin.run(base,folder,parts,visual,collision)
    joints = contacts_xz.run(base,folder,parts,collision)
    # Negative controls. Leaving any one old layer enabled must fail the ray suite.
    from residual import STRIP
    for name in parts:
        original = (q.parent/'Details'/name if name==STRIP else q/name).resolve()
        swapped = dict(parts)
        swapped[name] = dict(parts[name],file=str(original))
        try:
            contacts(base,folder,swapped,collision,visual)
        except AssertionError:
            continue
        raise AssertionError('Uncaught stale layer '+name)
    evidence['stale_layers_detected'] = sorted(parts)
    import mesh,foreground
    model = mesh.run(base,pack)
    fg = foreground.run(base,pack,folder,visual,collision)
    assert fg['proxy']['faces']==parts[ROW]['remove_inclusive']
    assert fg['frontage']['faces']==parts[FENCE]['remove_inclusive']
    assert all(digest(f)==pins[f.name] for f in inputs)
    return dict(base='308c627be6149702612258d82ec5e3fb83acad2b',id=item['id'],epoch=item['epoch'],
                frame=0,world_xyz=item['world_xyz'],yaw=0,sha256=pins,parts=parts,
                placement=checks,probes=evidence,contacts=joints,west_margin=edge,mesh=model,foreground=fg)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base',type=Path)
    parser.add_argument('pack',type=Path)
    parser.add_argument('out',type=Path,help='New local staging directory')
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    report = run(args.base,args.pack,args.out)
    path = args.out/'findings.json'
    path.write_bytes((json.dumps(report,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode())
    print('Q01 offline replay',digest(path))
