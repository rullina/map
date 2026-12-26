"""Rebuild Q14 pass 2 beside the frozen Q14 package. No writes outside this folder."""
from pathlib import Path
from hashlib import sha256
import csv, io, json, struct
import numpy as np
import shapely as s

P = Path(__file__).resolve().parent
Q = P.parent
G = 'q14_ground.bytes'
B = 'q14_property.bytes'
M = 'q14_override.json'
F = 'q14_study.json'
pins = {G:'63ea3dd317ee9d4a8bb34b1da48d4e6576fe385fd0bb3840e6e3b31c51c51fdf',
        F:'77f1d8f396ca083c3b738e1ecb7c1b52bdb5f1111718215e75820775e25a1bed',
        B:'e3a811b9c20ba3d2017ebf8f2de6bbcf2bf7dce5622fc207be8dc60fb4bc9e6e'}
sides = {'W':(0,-769,-206,'Q03'),'N':(2,-206,-769,'Q15'),
         'E':(0,-469,-206,'Q33'),'S':(2,94,-769,'Q13')}
cell = s.box(-769,-206,-469,94)

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def save(name, data):
    (P/name).write_text(json.dumps(data,indent=1)+'\n',encoding='utf8',newline='\n')

def table(name, header, rows):
    with (P/name).open('w',encoding='utf8',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(header.split(','))
        writer.writerows(rows)

def unpack(raw):
    stream = io.BytesIO(raw)
    magic,ver,n,count = struct.unpack('<4siii',stream.read(16))
    assert (magic,ver)==(b'Q01M',1)
    verts = np.frombuffer(stream.read(n*24),'<f4').reshape(n,6)
    groups = {}
    pos = 0
    for _ in range(count):
        key = stream.read(stream.read(1)[0]).decode()
        rgb = stream.read(3).hex()
        m, = struct.unpack('<i',stream.read(4))
        assert np.array_equal(np.frombuffer(stream.read(4*m),'<i4'),np.arange(pos,pos+m))
        groups[key,rgb] = verts[pos:pos+m].reshape(-1,3,6)
        pos += m
    assert pos==n and len(groups)==count and not stream.read()
    return groups

def pack(groups):
    v = np.concatenate(list(groups.values())).reshape(-1,6).astype('<f4')
    data = bytearray(struct.pack('<4siii',b'Q01M',1,len(v),len(groups)))
    data.extend(v.tobytes())
    start = 0
    for (key,rgb),group in groups.items():
        n = len(group)*3
        data.extend(bytes([len(key)])+key.encode()+bytes.fromhex(rgb)+struct.pack('<i',n))
        data.extend(np.arange(start,start+n,dtype='<i4').tobytes())
        start += n
    return data, v[:,:3]

def masks():
    way = json.loads((P/'way.json').read_text())
    axis = s.LineString(way['xz_m'])
    road = axis.buffer(way['profile_width_m']/2,cap_style=2,join_style=2)
    outer = road.buffer(way['shoulder_m'],join_style=2)
    assert axis.disjoint(cell) and road.intersects(cell)
    return axis,road,outer

def split(groups, origin):
    axis,road,outer = masks()
    grass = ('terrain_grass','94a365')
    shoulder = ('road_shoulder','998565')
    gravel = ('gravel_road','b69c79')
    new = {grass:[],shoulder:[],gravel:[]}
    removed = []
    for i,face in enumerate(groups[grass]):
        poly = s.Polygon((face[:,:3]+origin)[:,[0,2]])
        if not poly.intersects(outer) or (poly & outer).area==0:
            continue
        removed.append(i)
        assert np.ptp(face[:,1])==0 and np.all(face[:,4]==1)
        for key,shape in ((grass,poly-outer),(shoulder,(poly & outer)-road),(gravel,poly & road)):
            for t in s.get_parts(s.constrained_delaunay_triangles(shape)):
                points = s.orient_polygons(t,exterior_cw=True).exterior.coords[:3]
                new[key].append([[x-origin[0],face[0,1],z-origin[2],0,1,0] for x,z in points])
    assert len(removed)==2
    groups[grass] = np.delete(groups[grass],removed,axis=0)
    for k,faces in new.items():
        groups[k] = np.concatenate([groups[k],np.asarray(faces,dtype='<f4')])
    print('Grass source indices (zero based)',removed,'split into', {k[0]:len(v) for k,v in new.items()})

def edges(groups,origin):
    segments,profile = [],[]
    for side,(axis,value,zero,neighbor) in sides.items():
        knots = set(range(301))
        seg = []
        for key,faces in groups.items():
            tri = faces[:,:,:3]+origin
            on = tri[:,:,axis]==value
            ok = on.sum(axis=1)==2
            for pair in tri[ok][on[ok]].reshape(-1,2,3):
                a,b = sorted(pair,key=lambda v:v[2-axis])
                low,high = a[2-axis]-zero,b[2-axis]-zero
                seg.append((low,high,a[1],b[1],*key))
                knots.update([low,high])
        seg.sort()
        assert seg[0][0]==0 and seg[-1][1]==300
        assert all(a[1]==b[0] and a[3]==b[2] for a,b in zip(seg,seg[1:]))
        segments.extend([[side,neighbor,*r] for r in seg])
        for t in sorted(knots):
            u,v,a,b,*_ = next(row for row in seg if row[0]<=t<=row[1])
            x,z = (value,t+zero) if axis==0 else (t+zero,value)
            profile.append([side,t,x,z,a+(b-a)*(t-u)/(v-u)])
    table('edge_materials.csv','edge,neighbor,start,end,Y0,Y1,material,rgb',segments)
    table('border_heights.csv','side,m from west or north edge,X,Z,ground Y',profile)

def main():
    for name,h in pins.items():
        assert digest(Q/name)==h, name
    manifest = json.loads((Q/F).read_text())
    terrain,prop = manifest['modules']
    assert terrain['cache']==G and prop['cache']==B
    org = np.array(terrain['origin_world'])
    raw = (Q/G).read_bytes()
    groups = unpack(raw)
    assert pack(groups)[0]==raw
    split(groups,org)
    out,v = pack(groups)
    (P/G).write_bytes(out)
    verts,idx = np.unique(v,axis=0,return_inverse=True)
    manifest.update(walk_vertices=verts.tolist(),walk_triangles=idx.flatten().tolist(),
                    total_triangles=len(v)//3+prop['triangles'])
    terrain.update(vertices=len(v),triangles=len(v)//3)
    save(M,manifest)
    edges(unpack(out),org)
    for name in [B,'seams.csv','TERRAIN_ATTRIBUTION.md']:
        (P/name).write_bytes((Q/name).read_bytes())
    print(len(v)//3,'ground faces',digest(P/G))

if __name__=='__main__':
    main()
