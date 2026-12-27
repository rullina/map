"""Offline replay of Q20 at 308c627. Run with -B, a clean scratch parent and the original Model16 tree."""
import argparse
import io
import json
import os
from pathlib import Path
import sys
import tempfile

for key in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[key] = '1'
import numpy as np
import shapely as sh
from PIL import Image

parser = argparse.ArgumentParser(description=__doc__)
for name in ('base', 'q20', 'scratch'):
    parser.add_argument(name, type=Path)
parser.add_argument('--verify', type=Path, help='Compare with a saved findings.json')
args = parser.parse_args()
if not __debug__:
    raise RuntimeError('Checks require assertions')
base, src, scratch = (p.resolve() for p in (args.base, args.q20, args.scratch))
assert not any(scratch.is_relative_to(p) for p in (base, src))
sys.path.insert(0, str(base/'tools/District16'))
import check_parcels as check
import geometry
import parcels
from common import QUARTERS, read, sha
from probe import load_part

key = 'Q20-129176850'
placement = read(src/'placement.json')
item, = placement['objects']
origin = np.array(item['world_xyz'])
assert placement['cell'] == 'Q20' and item['id'] == key and item['feature'] == '129176850'
assert item['epoch'] == '2026-07' and item['replace'] == [] and item['yaw'] == 0
assert item['status'] == 'review' and item['address'] == '22 Lenina Street, Tavda'
cameras = read(src/'views/cameras.json')
front = cameras['front']
assert front['eye'] == item['front_eye'] and front['target'] == item['target']
pins = dict(placement=sha(src/'placement.json'), terrain=sha(QUARTERS/'q20_ground.bytes'),
            geometry_only=True, verticalFov=front['vertical_fov_deg'])
for k in ('blend', 'glb', 'collision'):
    pins[k] = sha(src/item[k])
assert pins['placement'] in (src/'READY.txt').read_text()
assert pins == read(Path(__file__).with_name('pins.json'))['Q20']

cfg = read(QUARTERS/'q20_override.json')
district = read(QUARTERS/'district.json')
assert district['cells'].count('Q20') == 1 and not cfg['house_ids']
module, = cfg['modules']
assert module['cache'] == cfg['terrain'] == 'q20_ground.bytes'
v, groups = load_part(QUARTERS/cfg['terrain'])
ground = v[:, :3] + module['origin_world']
terrain = {m: ground[f] for m, _, f in groups}
def walk(data):
    return (np.array(data['walk_vertices']) + data['origin_world'])[np.reshape(data['walk_triangles'], (-1, 3))]
assert np.array_equal(np.concatenate(list(terrain.values())), walk(dict(cfg, origin_world=module['origin_world'])))
joined = walk(district)
xz = joined[:, :, [0, 2]]
tree = sh.STRtree(sh.polygons(xz))
def height(p):
    ids = tree.query(sh.Point(p), predicate='intersects')
    levels = [np.linalg.solve(np.vstack((xz[i].T, np.ones(3))), [*p, 1]) @ joined[i,:,1] for i in ids]
    assert levels and np.ptp(levels) < .001, p
    return np.mean(levels)

def xyz(p, y=None):
    return [p[0], height(p) if y is None else y, p[1]]

source = src.parents[1]/'Q20/source.json'
raw = read(source)
ring = np.array(raw['buildings'][item['feature']]['p'][:-1])
assert np.array_equal(origin[[0,2]], ring.mean(0)) and origin[1] == 20
foot = sh.Polygon(ring)
surfaces = {m: check.project(t) for m,t in terrain.items() if m != 'terrain_grass'}
path = surfaces.pop('sidewalk_grey')
road = sh.union_all(list(surfaces.values()))
hard = path.union(road)
details = check.DETAILS
index = read(details/'index.json')['objects']
others = read(details/'parcels.json')['objects'] + [read(details/'fire59.json')]
assert all(o['id'] != key for o in others)

def load_shape(row, collision):
    # Re-read TVD1, then match each imported primitive to its named source node.
    baked = check.payload(row, origin)
    assert not row['opposed'] and not row['degenerate']
    limits = cfg['bounds']
    for i, axis in ((0,'x'), (2,'z')):
        assert limits['min_'+axis] <= baked[:,:,i].min() <= baked[:,:,i].max() < limits['max_'+axis]
    glb = geometry.GLB(src/item['collision' if collision else 'glb'])
    j = glb.j
    mats = read(src/'maps/catalog.json')
    for m in j['materials']:
        spec = mats[m['name']]
        pbr = m['pbrMetallicRoughness']
        assert not m.get('doubleSided') and m.get('alphaMode', 'OPAQUE') == 'OPAQUE'
        assert abs(pbr.get('roughnessFactor',1)-spec['roughness']) < 1e-5
        assert abs(pbr.get('metallicFactor',1)-spec['metallic']) < 1e-5
        for ref, end in ((pbr['baseColorTexture'],'.png'), (m['normalTexture'],'_N.png')):
            im = j['images'][j['textures'][ref['index']]['source']]
            pixels = Image.open(io.BytesIO(glb.view(im['bufferView'])[0]))
            assert np.array_equal(np.asarray(pixels), np.asarray(Image.open(src/'maps'/(m['name']+end))))
    assert len(j['materials']) == (3 if collision else 17)
    parts, chunks, dots = {}, {}, []
    meshes = glb.meshes(collision_only=collision)
    for k in j['scenes'][j.get('scene',0)]['nodes']:
        node = j['nodes'][k]
        name = node['name']
        assert set(node) == {'name','mesh'} and name.startswith('SOLID') == collision
        pieces = []
        for _ in j['meshes'][node['mesh']]['primitives']:
            mat, vertices, ids = next(meshes)
            t = vertices['pos'][ids].astype(float)
            normal = geometry.unit(np.cross(t[:,1]-t[:,0], t[:,2]-t[:,0]))
            dots.append((normal[:,None,:]*vertices['norm'][ids]).sum(2).min())
            pieces.append(t)
            chunks.setdefault(mat['name'], []).append(t)
        t = np.concatenate(pieces)
        assert name not in parts and np.sum(np.cross(t[:,1]-t[:,0], t[:,2]-t[:,0])*t[:,0]) > 0
        parts[name] = t + origin
    assert min(dots) > .999 and len(parts) == (5 if collision else 49)
    assert np.array_equal(baked, np.concatenate([np.concatenate(chunks[m['name']]) for m in row['materials']]) + origin)
    return parts, dict(tvd1=row['sha256'], triangles=len(baked), nodes=len(parts), min_signed_dot=min(dots),
                       material_batches=len(row['materials']), embedded_maps_checked=len(j['images']),
                       world_min=baked.min((0,1)), world_max=baked.max((0,1)))

with tempfile.TemporaryDirectory(dir=scratch) as tmp:
    # All writes, including extracted textures and parcels.json, stay outside the checkout.
    parcels.ROOT = Path(tmp)
    parcels.STREAM = Path(tmp)/'StreamingAssets'
    check.DETAILS = geometry.TARGET = parcels.STREAM/'Details'
    parcels.save(parcels.ROOT/'docs/District16/sources.json', {'Q20':pins})
    from contextlib import redirect_stdout
    with redirect_stdout(io.StringIO()):
        parcels.build(src.parent)
    lot, = read(check.DETAILS/'parcels.json')['objects']
    assert lot['id'] == key and lot['world_xyz'] == item['world_xyz'] and lot['verticalFov'] == pins['verticalFov']
    visual, vis = load_shape(lot['glb'], False)
    solid, col = load_shape(lot['collision'], True)
    assert (vis['triangles'], col['triangles']) == (128200,244)
    assert len(list((geometry.TARGET/'Textures').glob('*.bytes'))) == 34

def select(parts, prefix):
    return np.concatenate([t for name,t in parts.items() if name.startswith(prefix)])

def plan(prefix):
    return check.project(select(visual,prefix))

solids = {name:check.project(t) for name,t in solid.items()}
blocking = sh.union_all(list(solids.values()))
body = select(solid,'SOLID | Stepped')
wall, plinth = plan('03 |'), plan('01 |')
assert max(foot.hausdorff_distance(p) for p in (wall, check.project(body))) < 1e-5
assert blocking.distance(hard) > 1
# Conservative swept bounds of existing details account for arbitrary yaw.
box = sh.box(*vis['world_min'][[0,2]], *vis['world_max'][[0,2]])
def gap(pos, shape):
    radius = np.linalg.norm(np.abs([shape['low'],shape['high']]).max(0)[[0,2]])
    return box.distance(sh.Point(pos[0],pos[2])) - radius
margin = min([gap(o['origin'],o['mesh']) for o in index] +
             [gap(o['world_xyz'],o[k]) for o in others for k in ('glb','collision')])
assert margin > 0
def contact(t):
    p = check.project(t).exterior
    points = sh.get_coordinates(sh.segmentize(p, .1))
    levels = [height(q) for q in points]
    embed = levels - t[:,:,1].min()
    assert min(embed) > .1
    return dict(samples=len(points), min_embed_m=min(embed), max_embed_m=max(embed),
                shallowest=xyz(points[np.argmin(embed)]))
patches = select(visual,'13 |')
patch_gap = check.project(patches).distance(hard)
assert patch_gap > .04
vertices = np.unique(patches.reshape(-1,3),axis=0)
delta = [y-height([x,z]) for x,y,z in vertices]
assert np.max(np.minimum(np.abs(np.array(delta)-.012), np.abs(np.array(delta)+.078))) < .001
# Screen all visible pieces, including foliage, against the actual surface triangles.
over = {}
for name,t in visual.items():
    overlaps = t[sh.intersects(sh.polygons(t[:,:,[0,2]]), hard)]
    if len(overlaps):
        over[name] = min(y-height([x,z]) for x,y,z in np.unique(overlaps.reshape(-1,3), axis=0))
assert all(d > 2.6 for d in over.values()), over
def route(points, surface=None):
    line = sh.LineString(points)
    if surface is not None:
        assert surface.covers(line.buffer(.32))
    assert line.distance(blocking) > .32
    q = sh.get_coordinates(sh.segmentize(line,.1))
    y = np.array([height(p) for p in q])
    grade = np.abs(np.diff(y))/np.linalg.norm(np.diff(q,axis=0),axis=1)
    assert grade.max() < 1
    return dict(waypoints=[xyz(p) for p in points], length_m=line.length, samples=len(q),
                max_grade=grade.max(), rise_m=y[-1]-y[0], center_to_solid_m=line.distance(blocking))

def axis(way):
    return sh.LineString(raw['roads'][way]['p'])
def closest(line, p):
    return np.array(line.interpolate(line.project(sh.Point(p))).coords[0])
front_axis, rear_axis = axis('129101942'), axis('1583909851')
routes = {'129101942':route([closest(front_axis,p) for p in (ring[0],ring[1])],path),
          '1583909851':route([closest(rear_axis,ring[7]), rear_axis.coords[1], closest(rear_axis,ring[2])],
                             surfaces['unpaved_estimate'])}

# Continue around the east end on existing terrain. No new path is implied.
east = (ring[1]-ring[0])/np.linalg.norm(ring[1]-ring[0])
south = np.array([-east[1],east[0]])
corner = ring[1]+4*east
routes['east_link'] = route([closest(front_axis,ring[1]), closest(front_axis,corner),
                            corner+20*south, closest(rear_axis,corner+20*south), closest(rear_axis,ring[2])])
for probe_name,prefix,station in [('tree','T1 trunk',(12.65,-6.47)),('light','Light standard',(8.48,-10.56))]:
    p = ring[0]+station[0]*east+station[1]*south
    t = select(solid,'SOLID | '+prefix)
    assert check.project(t).contains(sh.Point(p)) and t[:,:,1].min() < height(p)
    routes[probe_name] = dict(base=xyz(p), approach_from=xyz(closest(front_axis,p)))

def hits(t, p):
    # Vertical intersections, ignoring edge-on faces.
    a,b,c = t.transpose(1,0,2)
    u,w = b-a,c-a
    x,z = (p-a[:,[0,2]]).T
    det = u[:,0]*w[:,2]-u[:,2]*w[:,0]
    with np.errstate(divide='ignore',invalid='ignore'):
        i,j = (x*w[:,2]-z*w[:,0])/det, (z*u[:,0]-x*u[:,2])/det
        keep = (abs(det)>1e-10)&(i>=-1e-7)&(j>=-1e-7)&(i+j<=1.0000001)
    return np.sort((a[keep,1]+i[keep]*u[keep,1]+j[keep]*w[keep,1]))

entries = {}
for side,k,station in [('west',6,2.69),('east',2,10.31)]:
    a,b = ring[k:k+2]
    along = (b-a)/np.linalg.norm(b-a)
    out = np.array([along[1],-along[0]])
    door = a+along*station
    step = select(solid,'SOLID | Court '+side)
    detail = select(visual,'06 | Court '+side)
    centerline = lambda d: door+d*out
    lane = closest(rear_axis,centerline(2))
    approach = route([lane,centerline(2.12)])
    widths,levels,soffits = [],[],[]
    for dist in (1.55,1.216,.55):
        p = centerline(dist)
        base_y = hits(step,p)[-1]
        levels.append(xyz(p,base_y))
        widths.append([])
        for part in (detail,step):
            top = part[np.all(np.abs(part[:,:,1]-base_y)<1e-6,axis=1)]
            widths[-1].append(np.ptp((top[:,:,[0,2]]-door)@along))
        for offset in (-.32,0,.32):
            q = p+offset*along
            h = hits(detail,q)
            assert abs(hits(step,q)[-1]-base_y)<1e-6 and min(abs(h-base_y)) < 1e-6
            if dist < 1.51:
                soffits.append(min(h[h>21])-base_y)
    assert min(soffits)>2.4
    toe = centerline(1.71)
    rises = np.diff([height(toe)]+[p[1] for p in levels])
    assert min(rises)>.119 and max(rises)<.121
    assert not len(hits(step,centerline(1.72))) and len(hits(step,centerline(1.70)))
    # Quantify the lower side brackets separately from the clear central route.
    support = detail[(detail[:,:,1].min(1)>21.9)&(detail[:,:,1].max(1)>22.74)]
    low = support[support[:,:,1].min(1)<22.1]
    bracket_gap = np.abs((low[:,:,[0,2]]-door)@along).min()
    assert bracket_gap>.43
    assert check.project(body).covers(sh.Point(centerline(-.05)))
    assert max(hits(step,centerline(.55))) < 21
    # Project the door ray onto the wall normal at handle height.
    def depth(t):
        local = t[:,:,[0,2]]-door
        return hits(np.stack([local@along,local@out,t[:,:,1]],axis=2),[0,21.6])
    wall_hit = max(depth(body))
    assert abs(wall_hit)<1e-5 and -.21 < max(depth(detail)) < 0
    edge_probes = []
    for d,offset,level in zip((1.55,1.216),(1.025,1.01),levels):
        for sign in (-1,1):
            p = centerline(d)+sign*offset*along
            # Cast down from Y21 beneath the canopy. Its roof also covers these probes.
            surfaces_y = hits(detail,p)
            assert not len(hits(step,p)) and max(surfaces_y)>22
            assert abs(max(surfaces_y[surfaces_y<21])-level[1])<1e-5
            edge_probes.append(xyz(p,level[1]))
    entries[side] = dict(visual_only_edges=edge_probes, door_face_back_m=-max(depth(detail)),
        approach=approach, toe_walk=xyz(toe), tread_hits=levels,
        rises_m=rises, visible_then_solid_width_m=widths, minimum_sampled_headroom_m=min(soffits),
        bracket_inner_offset_m=bracket_gap, bracket_low_y=low[:,:,1].min(),
        canopy_probe_from=xyz(centerline(.55),22), canopy_visual_y=min(hits(detail,centerline(.55))[hits(detail,centerline(.55))>22]),
        door_ray=[xyz(centerline(.75),21.6),xyz(centerline(-.2),21.6)], expected_wall=xyz(centerline(wall_hit),21.6),
        apron_y=max(hits(patches,centerline(1.8))))

eyes = {k:check.eye_height(district,c['eye']) for k,c in cameras.items() if k not in ('roof','overhead')}
assert all(abs(h-1.72)<.001 for h in eyes.values())
def frame(fov,aspect):
    eye = np.array(front['eye'])
    f = geometry.unit(np.array(front['target'])-eye)
    r = geometry.unit(np.cross([0,1,0],f))
    q = select(visual,tuple('%02d |'%i for i in range(1,13))).reshape(-1,3)-eye
    assert min(q@f)>0
    uv = (q@np.stack([r,np.cross(f,r)]).T)/(q@f)[:,None]/np.tan(np.deg2rad(fov/2))/[aspect,1]
    return np.max(abs(uv),axis=0)
framing = dict(default46=frame(46,16/9), recommended=frame(pins['verticalFov'],16/9))
assert max(framing['recommended']) < 1 < max(framing['default46'])
assert all(not blocking.covers(sh.Point(cameras[k]['eye'][::2])) for k in eyes)
assert plan('10 |').distance(plan('06 |')) > .1
report = dict(base='308c627be6149702612258d82ec5e3fb83acad2b', placement=item, pins=pins,
    excluded='129703800', units='Unity XYZ metres, east up south. Apply origin once.',
    inputs={p.relative_to(base).as_posix():sha(p) for p in [
        QUARTERS/'district.json',QUARTERS/'q20_override.json',details/'index.json',details/'parcels.json',
        details/'fire59.json', base/'tools/District15/geometry.py', base/'tools/District15/common.py',
        base/'tools/District15/probe.py',base/'tools/District16/parcels.py',base/'tools/District16/check_parcels.py']},
    local_inputs={p.relative_to(src.parents[1]).as_posix():sha(p) for p in [source,src/'maps/catalog.json',
        src/'views/cameras.json',src/'hold.json',src/'evidence.md',src/'materials.md',src/'inventory.csv']},
    visual=vis, collision=col, q20_modules=[module['cache']], detail_margin_lower_bound_m=margin,
    visual_contact=contact(select(visual,'01 |')), solid_contact=contact(body),
    gaps_m=dict(wall_path=wall.distance(path),balcony_path=plan('05 |').distance(path),wall_road=wall.distance(road),
                solid_path=blocking.distance(path),solid_road=blocking.distance(road),patch_hard=patch_gap, drain_to_entries=plan('10 |').distance(plan('06 |'))),
    overhead_vertex_clearances_m=over, routes=routes, entries=entries,
    eye_above_walk_m=eyes, front_walk=xyz(np.array(front['eye'])[[0,2]]), pose_correction=None,
    building_max_abs_ndc_xy_16x9=framing, unity='pending HQ')
result = json.dumps(report,allow_nan=False,indent=2,default=lambda a:a.tolist())
if args.verify:
    assert read(args.verify) == json.loads(result)
    print('PASS Q20 129176850 | TVD1, terrain, paths, entries, camera and input hashes match')
else:
    print(result)
