"""Build a desktop Atlas preview from the local Tavda checkout, read-only.

Run python -B generate.py [PROJECT] [--check]. Requires NumPy and mapbox-earcut.
Coordinates are native world metres (+X east, +Y up, +Z south), H = 44 + Y.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import io
import json
import math
from pathlib import Path
import struct

import mapbox_earcut as earcut
import numpy as np

OUT = Path(__file__).resolve().parent
MAIN = (-1969, -1106, -169, 94)
Q32 = (-469, 94, -169, 394)
LIMITS = (*MAIN[:3], Q32[3])
PROVENANCE = {}


def raw(path):
    buf = path.read_bytes()
    PROVENANCE[path.relative_to(ROOT).as_posix()] = hashlib.sha256(buf).hexdigest()
    return buf


def read(path):
    return json.loads(raw(path))


def mesh(module):
    """Q01M caches are in Unity axes. Their origin applies exactly once."""
    f = io.BytesIO(raw(QUARTERS / module['cache']))
    magic, version, n, ngroups = struct.unpack('<4s3i', f.read(16))
    assert (magic, version) == (b'Q01M', 1)
    xyz = np.frombuffer(f.read(n * 24), '<f4').reshape(n, 6)[:, :3] + module['origin_world']
    groups = {}
    for _ in range(ngroups):
        name = f.read(f.read(1)[0]).decode()
        f.read(3)
        length, = struct.unpack('<i', f.read(4))
        groups[name] = np.frombuffer(f.read(length * 4), '<i4').reshape(-1, 3)
    assert not f.read()
    return xyz, groups


class Aggregate:
    """Weld equal vertices for the browser. Preserve materials across cell boundaries."""
    def __init__(self):
        self.indices = defaultdict(list)
        self.vertices = {}

    def put(self, key, tri, up=False, digits=4):
        if up:
            a,b,c = tri
            area = (b[2]-a[2])*(c[0]-a[0]) - (b[0]-a[0])*(c[2]-a[2])
            if abs(area) < 1e-7:
                return
            if area < 0:
                tri = (a,c,b)
        ids = [self.vertices.setdefault(tuple(round(float(w), digits) for w in p), len(self.vertices)) for p in tri]
        if len(set(ids)) == 3:
            self.indices[key].extend(ids)

    def export(self):
        return dict(vertices=[v for p in self.vertices for v in p], groups=self.indices)


def cross(a,b,p):
    return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])


def clip(poly,a,b):
    """Keep the positive half-plane, interpolating exact intersections."""
    if not poly:
        return []
    p = poly[-1]
    h = cross(a,b,p)
    out = []
    for q in poly:
        k = cross(a,b,q)
        if (h >= 0) != (k >= 0):
            t = h / (h-k)
            out.append((p[0]+(q[0]-p[0])*t, p[1]+(q[1]-p[1])*t))
        if k >= 0:
            out.append(q)
        p,h = q,k
    return out


def cropped(p, bounds=LIMITS):
    l,t,r,b = bounds
    for a,c in [((l,t),(r,t)),((r,t),(r,b)),((r,b),(l,b)),((l,b),(l,t))]:
        p = clip(p,a,c)
    return p


def segment_ranges(x,z,dx,dz):
    # Parameter intervals for the union. Merge the shared Q33/Q32 edge once.
    spans = []
    for l,t,r,b in (MAIN,Q32):
        lo,hi = 0,1
        for p,q in ((-dx,x-l),(dx,r-x),(-dz,z-t),(dz,b-z)):
            if p < 0:
                lo = max(lo,q/p)
            elif p > 0:
                hi = min(hi,q/p)
            elif q < 0:
                hi = -1
        if lo < hi:
            spans.append((lo,hi))
    spans.sort()
    if len(spans)==2 and spans[1][0]<=spans[0][1]:
        return [(spans[0][0],max(spans[0][1],spans[1][1]))]
    return spans


def lines(data):
    for kind,pts,*_ in data:
        if kind == 'proposed':
            continue
        active = []
        for (x,z),(xx,zz) in zip(pts,pts[1:]):
            dx,dz = xx-x,zz-z
            if not dx and not dz:
                continue
            for lo,hi in segment_ranges(x,z,dx,dz):
                u,v = [[round(x+dx*k,4),round(z+dz*k,4)] for k in (lo,hi)]
                if u == v:
                    continue
                if not active or active[-1] != u:
                    active = [u]
                    yield dict(kind=kind,points=active)
                active.append(v)


def triangles(poly):
    return earcut.triangulate_float64(np.asarray(poly, dtype='f8'),np.array([len(poly)],dtype='u4')).reshape(-1,3)


class Walk:
    """Drape footprint triangles on the native terrain without changing a diagonal."""
    def __init__(self,d):
        self.xyz = np.array(d['walk_vertices']) + d['origin_world']
        self.faces = np.array(d['walk_triangles']).reshape(-1,3)
        self.surfaces = Aggregate()
        f = self.xyz[self.faces]
        n = np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0])
        assert n[:,1].min() > 0 and abs(n[:,1].sum() - 2*25*300**2) < 1e-6
        xz = f[:,:,[0,2]]
        heights = np.linalg.solve(np.concatenate([xz,np.ones((*xz.shape[:-1],1))],axis=2),f[:,:,1:2])[:,:,0]
        self.planes = heights.tolist()
        self.xz = xz[:,::-1].tolist()
        self.bins = defaultdict(list)
        for i,poly in enumerate(self.xz):
            for key in self.keys(poly):
                self.bins[key].append(i)

    @staticmethod
    def keys(poly):
        x,z = zip(*poly)
        for i in range(math.floor(min(x)/24), math.floor(max(x)/24)+1):
            for j in range(math.floor(min(z)/24), math.floor(max(z)/24)+1):
                yield i,j

    def cut(self,kind,poly):
        p = cropped(poly)
        if len(p) < 3:
            return
        for indices in triangles(p):
            tri = [p[i] for i in indices]
            for i in sorted({k for key in self.keys(tri) for k in self.bins[key]}):
                a,b,c = self.xz[i]
                shape = clip(clip(clip(tri,a,b),b,c),c,a)
                if len(shape) < 3:
                    continue
                u,v,h = self.planes[i]
                points = [(x,x*u+z*v+h,z) for x,z in shape]
                for b,c in zip(points[1:],points[2:]):
                    self.surfaces.put(kind,(points[0],b,c),True)

    def export(self):
        return dict(vertices=self.xyz.round(6).ravel().tolist(),indices=self.faces.ravel().tolist())


def known_buildings():
    """Match local records by footprint. Keep archival outlines and known source IDs."""
    records = []
    def add(p,i,levels=None,material=None):
        if len(p)>3 and p[0] == p[-1]:
            p = p[:-1]
        if len(p)<3:
            return
        lv = int(levels) if str(levels).isdigit() else 0
        records.append((np.array(p),str(i),lv,material))
    tools = ROOT / 'tools'
    for k,b in read(tools/'Q01/source.json')['buildings'].items():
        add(b['points'],k,b['levels'],b.get('material'))
    for b in read(tools/'Q02/strip.json')['houses']:
        add(b['points'],b['id'])
    for b in read(tools/'Q03/osm.json')['objects']+read(tools/'Q04/osm.json'):
        if b.get('tags',{}).get('building'):
            add(b.get('p',b.get('points')),b['id'],b['tags'].get('building:levels'))
    for k,b in read(tools/'Q06/source.json')['buildings'].items():
        add(b['p'],k,b.get('levels'))
    centres = np.array([p.mean(axis=0) for p,*_ in records])
    studies = {s['id'].split('-')[1]:np.array(s['world_xyz'])[::2] for s in read(STREAM/'Details/parcels.json')['objects']}
    def find(p,xz):
        for q in np.where(abs(centres-xz).max(axis=1) < .3)[0]:
            pts,i,lv,material = records[q]
            if len(p)==len(pts) and np.abs(np.array(p)[:,None,:]-pts[None,:,:]).max(axis=2).min(axis=1).max() < .11:
                return i,lv,material
        for i,c in studies.items():
            if max(abs(c-xz)) < .4:
                return i,{'129302144':2,'128818913':5}.get(i,0),None
        return None,0,None
    return find


def buildings(atlas,cells):
    find = known_buildings()
    rows = []
    grid = {(c['xmin'],c['zmin']):c['id'] for c in cells}
    l,t,r,b = LIMITS
    for seq,(kind,points) in enumerate(atlas['buildings']):
        p = points[:-1] if points[0] == points[-1] else points
        x,z = np.mean(p,axis=0)
        if not (l<=x<r and t<=z<b):
            continue
        cell = grid.get((l+300*((x-l)//300),t+300*((z-t)//300)))
        if cell is None:
            continue
        way,levels,material = find(p,[x,z])
        # A footprint may cross the shared seam, but never extend into Q13.
        shape = cropped(p, MAIN if max(a for a,_ in p)<=Q32[0] else LIMITS)
        assert min(a for a,_ in shape)>=Q32[0] or max(b for _,b in shape)<=MAIN[3], (cell,seq)
        area = sum(cross((0,0),a,b) for a,b in zip(shape,shape[1:]+shape[:1]))*.5
        if area < 0:
            shape.reverse()
            area = -area
        assert area > 1
        ring = [[round(a,4),round(b,4)] for a,b in shape]
        edge = max(((u-a,v-b) for (u,v),(a,b) in zip(ring,ring[1:]+ring[:1])),key=lambda s: math.hypot(*s))
        angle = math.atan2(edge[1],edge[0])
        verts = np.array(ring)
        ax = np.array([math.cos(angle),math.sin(angle)])
        az = np.array([-ax[1],ax[0]])
        if np.ptp(verts@ax) < np.ptp(verts@az):
            ax,az = az,-ax
        along,across = verts@ax,verts@az
        length,width = float(np.ptp(along)),float(np.ptp(across))
        regular = area > .88*length*width
        garage = kind in ('garages','garage')
        if not levels:
            if garage:
                levels = 1
            elif kind in ('school','kindergarten','hotel','police'):
                levels = 2
            elif kind=='apartments' or (kind=='yes' and area>680 and length>43 and (regular or len(p)>13)):
                levels = 5 if length > 47 else 2
            elif area>285 and kind in ('yes','house','commercial'):
                levels = 2
            else:
                levels = 1
        h = round((2.68 if garage else 3.05*levels+.4),2)
        roof = 'flat' if levels>=3 or garage or width>24 or not regular else 'hip' if width>=10 or levels==2 else 'gable'
        row = dict(id=way or f'atlas-{seq}',cell=cell,x=round(x,4),z=round(z,4),kind=kind,points=ring,
                   height=h,levels=levels,roof=roof,faces=triangles(ring).ravel().tolist(),
                   axis=ax.round(7).tolist(),span=[round(float(across.min()),4),round(float(across.max()),4)])
        if material:
            row['material'] = material
        if way == '291268462':
            row.update(roof='school',height=10.4)
        rows.append(row)
    # The archive includes a nested outer and inner outline with a shared run
    # of more than a dozen vertices in Q16. Keep its record available for search.
    for a in rows:
        if a['cell']=='Q16' and len(a['points'])>15:
            s = set(map(tuple,a['points']))
            for b in rows:
                if b['cell']=='Q16' and len(b['points'])>len(s) and len(s.intersection(map(tuple,b['points'])))>12:
                    a['coveredBy'] = b['id']
    counts = Counter(b['cell'] for b in rows)
    assert len(rows)==len({r['id'] for r in rows})==1005 and counts['Q32']==31
    assert sum('coveredBy' in b for b in rows)==1
    assert sum(b['roof']=='school' for b in rows)==1
    for q,x,z,n,*rest in atlas['cells']:
        if q in counts:
            assert n == counts[q], q
    return rows


def components(xyz,idx):
    """Mesh piece bounds by connected positions, including split-normal vertices."""
    pts,inv = np.unique(xyz[idx.ravel()].round(4),axis=0,return_inverse=True)
    parent = list(range(len(pts)))
    def root(i):
        while parent[i]!=i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for a,b,c in inv.reshape(-1,3).tolist():
        r = root(a)
        parent[root(b)] = r
        parent[root(c)] = r
    parts = defaultdict(list)
    for i in range(len(pts)):
        parts[root(i)].append(i)
    for indices in parts.values():
        points = pts[indices]
        yield points.min(axis=0),points.max(axis=0)


def plants(xyz,groups):
    # Only upright, rooted trunk pieces with a nearby canopy contribute.
    stems,canopies = [],[]
    for k,t in groups.items():
        key = k.lower()
        if key.endswith(('trunk','bark','birch','_pine')):
            for lo,hi in components(xyz,t):
                size = hi-lo
                if size[1] > .85 and max(size[0],size[2]) < size[1]*.7:
                    stems.append([(lo[0]+hi[0])*.5,(lo[2]+hi[2])*.5,lo[1],hi[1]])
        elif any(token in key for token in ('foliage','leaf','leaves','q3_lime','q3_sage','q3_gold','q6_gold','q07_canopy')):
            for lo,hi in components(xyz,t):
                if hi[1]-lo[1]>.32:
                    canopies.append([(lo[0]+hi[0])*.5,(lo[2]+hi[2])*.5,lo[1],hi[1],max((hi-lo)[::2])*.5])
    if not stems or not canopies:
        return
    leaves = np.array(canopies)
    seen = []
    for x,z,b,t in sorted(stems,key=lambda p:p[2]):
        if any((x-u)**2+(z-v)**2 < .42**2 for u,v in seen):
            continue
        d = np.hypot(leaves[:,0]-x,leaves[:,1]-z)
        valid = (d<np.maximum(1,leaves[:,4]*1.15)) & (leaves[:,3]>b+1.3) & (leaves[:,2]<t+2.5)
        if not valid.any():
            continue
        height = max(leaves[valid,3])-b
        radius = min(max(leaves[valid,4]),height*.48)
        if height>1.6 and radius>.35:
            seen.append([x,z])
            yield [x,z,height,radius]


def make_layers(maps):
    ground,school = Aggregate(),Aggregate()
    trees = []
    tree_modules = {'q01_vegetation','q02_green','q03_estimates','q04_estimates','q05_sites','q05_garden',
                    'q06_optional','q07_yard','q08_yard','q14_property','q23_trees'}
    for doc in maps:
        for m in doc['modules']:
            key = Path(m['cache']).stem
            if key in tree_modules:
                trees.extend(plants(*mesh(m)))
            if not (key.endswith('_ground') or key in ('q01_roads_seams_nw','q01_g1_school1')):
                continue
            v,g = mesh(m)
            for name,idx in g.items():
                if name=='terrain_grass':
                    continue
                if key=='q01_g1_school1' and name not in ('stadium_grass','stadium_track_clay','paint_sport','paint_goal'):
                    if name in ('metal_fence_dark','court_net','court_screen','goal_white','metal_pole','lamp_brace','handle'):
                        continue
                    for tri in v[idx]:
                        school.put(name,tri)
                else:
                    for tri in v[idx]:
                        ground.put(name,tri,True,5)
    # Preserve active district replacements by their model origins and bounds.
    for rec in read(STREAM/'Details/index.json')['objects']:
        if rec['kind']!='plant' or rec['mode']!='district':
            continue
        x,y,z = rec['origin']
        low,high = rec['mesh']['low'],rec['mesh']['high']
        radius = max(high[0]-low[0],high[2]-low[2])*.5
        trees = [t for t in trees if math.hypot(x-t[0],z-t[1])>1.2]
        trees.append([x,z,high[1],radius])
    return ground.export(),school.export(),np.asarray(trees).round(3).tolist()


def generate():
    district = read(QUARTERS/'district.json')
    maps = [read(QUARTERS/(q.lower()+'_override.json')) for q in sorted(district['cells'])]
    cells = []
    for doc in maps:
        box = doc['bounds']
        cells.append(dict(id=doc['quarter_id'],xmin=box['min_x'],zmin=box['min_z'],xmax=box['max_x'],zmax=box['max_z']))
    assert len(cells)==len(set(district['cells']))==25
    assert [c['id'] for c in cells]==sorted(district['cells'])
    assert {(c['xmin'],c['zmin']) for c in cells}=={(x,z) for x in range(-1969,-169,300) for z in range(-1106,94,300)} | {Q32[:2]}
    assert all(c['xmax']==c['xmin']+300 and c['zmax']==c['zmin']+300 for c in cells)
    assert next(c for c in cells if c['id']=='Q32')['zmin']==Q32[1]
    atlas = json.loads(raw(ROOT/'index.html').decode().split('<script id="data" type="application/json">',1)[1].split('</script>',1)[0])
    centres = {q:(x,z) for q,x,z,*_ in atlas['cells']}
    assert all(centres[c['id']]==(c['xmin']+150,c['zmin']+150) for c in cells)
    assert sorted(triangles([(1,0),(0,1),(0,0)]).ravel())==[0,1,2], 'Check NumPy and mapbox-earcut compatibility'
    walk = Walk(district)
    lots = list(atlas['lots']) + [['forest',p] for k,p in atlas['forests']]
    for kind,points in lots:
        walk.cut(kind,points[:-1] if points[0]==points[-1] else points)
    rails = list(lines(atlas['railways']))
    for line in rails:
        for a,b in zip(line['points'],line['points'][1:]):
            p,q = np.array(a),np.array(b)
            dx,dz = q-p
            side = np.array([-dz,dx])/math.hypot(dx,dz)
            for lateral,width in [(0,1.57),(-.76,.125),(.76,.125)]:
                lo,hi = side*(lateral-width),side*(lateral+width)
                walk.cut('steel' if lateral else 'railway',np.array([p+lo,q+lo,q+hi,p+hi]).tolist())
    houses = buildings(atlas,cells)
    ground,school,trees = make_layers(maps)
    return dict(cells=cells,bounds=LIMITS,terrain=walk.export(),ground=ground,lots=walk.surfaces.export(),school=school,
                buildings=houses,trees=trees,roads=list(lines(atlas['roads'])),railways=rails,exits=district['exits'],
                credits='Map data © OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright · Mapzen Terrain Tiles, USGS GMTED2010 and SRTM. See TERRAIN_ATTRIBUTION.md.',
                note='Overview. Building forms, heights, vegetation, and undated surfaces include estimates. Terrain uses the joined walking mesh with unverified vertical datum.',
                sourceHashes=PROVENANCE)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project',nargs='?',type=Path,default=Path('D:/Unity/Projects/Tavda-Stitch'))
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    ROOT = args.project
    STREAM = ROOT/'Assets/StreamingAssets'
    QUARTERS = STREAM/'quarters'
    data = generate()
    credit = raw(ROOT/'docs/Q01/TERRAIN_ATTRIBUTION.md')
    payload = b'window.DISTRICT=' + json.dumps(data,separators=(',',':'),allow_nan=False).encode() + b';\n'
    assert len(payload)<10*1024*1024
    for filename,buf in [('TERRAIN_ATTRIBUTION.md',credit),('district.js',payload)]:
        dest = OUT/filename
        if args.check:
            assert dest.read_bytes()==buf, filename+' differs'
        else:
            dest.write_bytes(buf)
    print('cells, buildings, trees, centre lines, railways, shared exits',
          *(len(data[k]) for k in ('cells','buildings','trees','roads','railways','exits')))
    print('mesh counts', {k:sum(len(v) for v in data[k]['groups'].values())//3 for k in ('ground','lots','school')})
    print('bytes',len(payload),'sha256',hashlib.sha256(payload).hexdigest())
