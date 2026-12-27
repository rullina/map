"""Projected solid contacts, including deliberate joins. Preserve the district overlap gate."""
from shapely import area, polygons, union_all
import numpy as np
from residual import PIVOT, R, ROW, FENCE, STRIP, read, solid


def footprint(t):
    p = polygons(t[:, :, [0,2]])
    return union_all(p[area(p)>1e-10])


def run(base,folder,parts,collision):
    from probe import load_part
    q = base/'Assets/StreamingAssets/quarters'
    bodies = {k:footprint(v) for k,v in collision.items()}
    all_bodies = union_all(list(bodies.values()))
    modules, touches = {}, {}
    for rec in read(q/'q01_override.json')['modules']:
        key = rec['cache']
        if key in ('q01_ground.bytes','q01_roads_seams_nw.bytes') or 'floor_' in key:
            continue
        path = q/key
        origin = rec['origin_world']
        if key=='q01_vegetation.bytes':
            key = STRIP
        if key in parts:
            path = folder/parts[key]['file']
            assert origin==parts[key]['origin']
        elif key=='q01_optional.bytes':
            path = q.parent/'Details/parking-clear.bytes'
            parking, = [p for p in read(q.parent/'Details/index.json')['parts'] if p['file']==path.name]
            assert parking['origin']==origin and parking['solid']
        v,g = load_part(path)
        xyz = v[:,:3].astype(float)+origin
        solid_count = 0
        for name,_,idx in g:
            if not solid(name):
                continue
            solid_count+=len(idx)
            t = xyz[idx]
            # Broad phase in parcel axes. Contains every collision vertex.
            lo,hi = [-21,-1,-17],[10,7,35]
            local = (t-PIVOT) @ R.T
            mask = ((local.max(1)>=lo)&(local.min(1)<=hi)).all(1)
            if not mask.any():
                continue
            shape = footprint(t[mask])
            if shape.intersection(all_bodies).area==0:
                continue
            assert key==FENCE and name in ('fence_grey','fence_wood')
            # Last 20 faces are the clipped panel (9) and new return (11).
            assert footprint(t[:-20][mask[:-20]]).intersection(all_bodies).area==0
            for suffix,tris in [('clipped',t[-20:-11]),('return',t[-11:])]:
                for tag,body in bodies.items():
                    overlap = footprint(tris).intersection(body)
                    if overlap.area:
                        touches[f'{name}/{suffix}/{tag}'] = overlap.area
        modules[path.name]=solid_count
    pts = (np.vstack(list(collision.values()))-PIVOT) @ R.T
    assert (pts>lo).all() and (pts<hi).all()
    assert set(touches)=={'fence_grey/clipped/F05','fence_grey/return/F05',
                          'fence_grey/return/F04','fence_wood/return/F04'}
    return dict(module_solid_triangles=modules,contact_xz_m2=touches,
                district16_unmodified_overlap_gate_pass=False)
