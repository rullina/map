"""Compare the Q03 west edge with a supplied Q02 tile archive, read-only."""
from check import *
import zipfile,io
with zipfile.ZipFile(sys.argv[1]) as z:
    names=[n for n in z.namelist() if n.endswith('/tile/q02_override.json')]
    assert len(names)==1
    q=json.loads(z.read(names[0]))
    assert set(q['house_ids']).isdisjoint(load(cache/'q03_override.json')['house_ids'])
    spec=next(m for m in q['modules'] if m['cache']=='q02_ground.bytes')
    f=io.BytesIO(z.read(names[0].replace('override.json','ground.bytes')))
    tag,v,n,k=struct.unpack('<4siii',f.read(16))
    assert tag==b'Q01M' and v==1
    vertices=np.frombuffer(f.read(24*n),dtype='<f4').reshape(-1,6)[:,:3]+spec['origin_world']
    east=[]
    for i in range(k):
        mat=f.read(f.read(1)[0]).decode();rgb=f.read(3).hex()
        ids=np.frombuffer(f.read(4*struct.unpack('<i',f.read(4))[0]),dtype='<i4')
        for tri in vertices[ids].reshape(-1,3,3):
            pts=tri[np.abs(tri[:,0]+1069)<.0001]
            if len(pts)!=2:continue
            p,b=sorted(pts,key=lambda p:p[2])
            if b[2]-p[2]<1e-6:continue
            east.append((p[2]+206,b[2]+206,p[1],b[1],mat,rgb))
west=[(float(r['start']),float(r['end']),float(r['Y0']),float(r['Y1']),r['material'],r['rgb']) for r in rows(doc/'edge_materials.csv') if r['edge']=='W']
def at(edge,d):
    return [(m,r,h+(d-a)*(g-h)/(b-a)) for a,b,h,g,m,r in edge if a<d<b]
knots=sorted(set(x for r in east+west for x in r[:2]))
out=[]
for a,b in zip(knots,knots[1:]):
    mid=(a+b)/2
    v=at(east,mid);w=at(west,mid)
    assert len(w)==1
    tags='|'.join(m+':'+r for m,r,_ in v)
    status='missing' if not v else 'same' if len(v)==1 and v[0][:2]==w[0][:2] else 'different'
    out.append((a,b,tags,w[0][0]+':'+w[0][1],status,max([abs(y-w[0][2]) for _,_,y in v],default=0)))
table('west_mesh.csv','start_m,end_m,Q02,Q03,result,midpoint_max_dY_m',out)
for x in sorted(set((r[2],r[3],r[4]) for r in out)):
    print(x,sum(r[1]-r[0] for r in out if r[2:5]==x))
print('Max Y diff m',max(r[5] for r in out))
