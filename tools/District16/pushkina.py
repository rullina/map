"""Build reversible, material-local exclusions for September 2024 Pushkina inspections."""
import hashlib
import json
from pathlib import Path
import numpy as np
from common import ROOT, STREAM, QUARTERS, checked, sha, metadata, save
from probe import load_part, write_part

DETAILS = STREAM/'Details'
SOURCES = {'q01_g3_ne_row.bytes':'Q01/q01_g3_ne_row',
           'q01_static_details.bytes':'Q01/q01_static_details',
           'plants-strip.bytes':'Q01/q01_vegetation/plants-strip'}


def source_path(filename):
    return (DETAILS if filename=='plants-strip.bytes' else QUARTERS)/filename


def solid(name):
    """Match TavdaQuarterMesh.Solid for these three Q01 modules."""
    return not (name.startswith(('yard_', 'print_', 'bloom_', 'foliage_', 'bush_', 'paint_', 'trim_window'))
                or name in ('glass_s1','court_net','road_worn','paving_asphalt','terrain_grass',
                            'stadium_grass','stadium_track_clay','sidewalk_grey','gravel_road',
                            'sand_road','unpaved_estimate','road_shoulder'))


def counts(groups):
    return [sum(len(tri) for name,_,tri in groups if not physical or solid(name)) for physical in (False,True)]


def filter_groups(vertices, groups, selection, feature, building):
    # Work from the unfiltered buffer. Applying adjacent masks in sequence shifts indices.
    faces = {name:tri for name,_,tri in groups}
    keep = {name:np.ones(len(tri),bool) for name,tri in faces.items()}
    if len(faces)!=len(groups) or not selection['ranges']:
        raise ValueError('Invalid source groups')
    for row in selection['ranges']:
        name, start, end = row['material'], row['first'], row['stop']
        if building and str(feature)!=row['id']:
            raise ValueError('Another house owns this range')
        if name not in faces or not 0<=start<end<=len(faces[name]) or row['count']!=end-start:
            raise ValueError('Invalid material span')
        if not keep[name][start:end].all():
            raise ValueError('Repeated face')
        tri = vertices[faces[name][start:end],:3] + selection['origin_world']
        if hashlib.sha256(tri.astype('<f8').tobytes()).hexdigest()!=row['xyz_f64_sha256']:
            raise ValueError('Wrong placement or source triangles')
        keep[name][start:end] = False
    return [(name,rgb,tri[keep[name]]) for name,rgb,tri in groups if keep[name].any()]


def rebuild(source, output, selection, feature):
    vertices, groups = load_part(checked(source,selection['sha256']))
    rest = filter_groups(vertices,groups,selection,feature,source.name=='q01_g3_ne_row.bytes')
    # Preserve original vertex numbers, normals, tints and winding. The two render paths
    # and the two collision paths switch together. Nothing is applied to the baseline.
    write_part(output,vertices,rest)
    metadata(output)
    return counts(groups),counts(rest)


def parts(source, obj, pin):
    if (obj['cell'],obj['epoch'],obj['frame'])!=('Q01','2024-09',0):
        raise ValueError('Exclusions require the September 2024 strip')
    control_file=checked(source/'suppression.json',pin['suppression'])
    fitted=None
    if obj['id']=='Q01-274846178':
        # The boundary at 50 cuts through two retained runs. It needs precise
        # end returns and trimmed foliage, beyond material-range subtraction.
        path=ROOT/'docs/District19/Q01/clearance.json'
        fitted=json.loads(checked(path,pin['clearance']).read_bytes())
        if (fitted['id'],fitted['frame'],fitted['placement'])!=(obj['id'],0,obj['world_xyz']):
            raise ValueError('Wrong fitted address')
    else:
        masks=json.loads(control_file.read_bytes())['selection']
    result=[]
    for filename,target in SOURCES.items():
        output=DETAILS/(obj['id']+'-'+filename)
        if fitted:
            part=fitted['parts'][filename]
            if part['file']!=output.name:
                raise ValueError(output.name)
            control=dict(sha256=part['original_sha256'],origin_world=part['origin'])
            before=counts(load_part(checked(source_path(filename),control['sha256']))[1])
            data=checked(source/part['file'],part['sha256'])
            after=counts(load_part(data)[1])
            save(output,data.read_bytes())
        else:
            control=masks[filename]
            before,after=rebuild(source_path(filename),output,control,obj['replaces'])
        if [a-b for a,b in zip(before,after)]!=pin['cuts'][filename]:
            raise ValueError('Wrong approval scope for '+filename)
        result.append(dict(target=target,file=output.name,origin=control['origin_world'],
                           source=control['sha256'],sha256=sha(output),triangles=after[0],physical=after[1],
                           previousFaces=before[0],previousSolid=before[1]))
    return result
