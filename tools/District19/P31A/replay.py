"""Compile and replay the P31A residuals in memory. No cache writes."""
import argparse
from pathlib import Path
import sys
import os
import hashlib
import json

for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key] = '1'
import numpy as np


def digest(data):
    return hashlib.sha256(data).hexdigest()


def replay(base,pack):
    sys.path.insert(0,str(base/'tools/District15'))
    from probe import load_part
    from masks import tree_parts
    src = base/'Assets/StreamingAssets'
    data = (pack/'suppression.json').read_bytes()
    assert digest(data)=='f71b50be2e2c8af4434553adf01f66b12b786295c6240d023656344acabe0f52'
    selection = json.loads(data)['selection']
    # Verify raw bytes before tree_parts decodes the original vegetation.
    for file, record in selection.items():
        path = src/('Details' if file.startswith('plants-') else 'quarters')/file
        assert digest(path.read_bytes())==record['sha256']
    groups = {}
    rows = (base/'tools/Q01/plants.csv').read_text().splitlines()
    _, retained, _ = tree_parts(rows,dict.fromkeys((165,207,219,252,333,343,371),'P31A'))
    plants = {name:ix for name,_,ix in retained}
    solid_cs = (base/'Assets/Scripts/Tavda/TavdaQuarterMesh.cs').read_bytes()
    assert digest(solid_cs)=='ba9bb5128ed615e6e5b9454be564ad79d83e38734b4e9e1212552d6e0a182baa'
    for file, record in selection.items():
        path = src/('Details' if file.startswith('plants-') else 'quarters')/file
        assert digest(path.read_bytes())==record['sha256']
        vertices, original = load_part(path)
        residual = []
        physical = []
        visual_count = physical_count = 0
        intervals = []
        for mat, _, idx in original:
            keep = np.ones(len(idx),bool)
            # Only the selected Q01 material subset enters this classification.
            solid = mat!='glass_s1' and not mat.startswith(('trim_window','bush_','foliage_'))
            for row in record['ranges']:
                if row['material']!=mat:
                    continue
                a,b = row['first'],row['stop']
                assert 0<=a<b<=len(idx) and keep[a:b].all()
                world = vertices[idx[a:b],:3].astype('<f8')+record['origin_world']
                assert digest(world.tobytes())==row['xyz_f64_sha256']
                intervals.append([mat,a,b,solid])
                keep[a:b] = False
                visual_count += b-a
                physical_count += (b-a)*int(solid)
            if file=='q01_vegetation.bytes':
                assert np.array_equal(idx[keep],plants[mat])
            restored = np.empty_like(idx)
            restored[keep], restored[~keep] = idx[keep], idx[~keep]
            assert restored.tobytes()==idx.tobytes()
            if keep.any():
                residual.append(idx[keep])
                if solid:
                    physical.append(idx[keep])
        assert len(intervals)==len(record['ranges'])
        expected = (196,88) if 'g3' in file else (176,176) if 'static' in file else (574,76)
        assert (visual_count,physical_count)==expected
        used = np.unique(np.concatenate(residual))
        dense = np.full(len(vertices),-1,dtype='<i4')
        dense[used] = np.arange(len(used))
        def summarize(parts):
            ix = np.concatenate(parts)
            compact = dense[ix]
            assert compact.min()>=0 and np.array_equal(vertices[used][compact], vertices[ix])
            return dict(triangles=len(ix), dense_indices_sha256=digest(compact.tobytes()))
        groups[file] = dict(sha256=record['sha256'],origin_world=record['origin_world'],
                            exclude=intervals,removed_visual=visual_count,removed_solid=physical_count,
                            vertices_retained=len(used),visual=summarize(residual),collision=summarize(physical))
    return dict(feature='274846130',schema='[material, first, stop_exclusive, solid] in original per-material triangles',
                rule='Use g3 + static + exactly one matching vegetation buffer before compaction. Never stack plant variants.',
                caches=groups)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base',type=Path,required=True)
    parser.add_argument('--pack',type=Path,default=Path('D:/Unity/Projects/Tavda-Map/Model16/P31A'))
    args = parser.parse_args()
    print(json.dumps(replay(args.base.resolve(),args.pack.resolve()),sort_keys=True,allow_nan=False))
