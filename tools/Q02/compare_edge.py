"""Compare actual decoded Q02 terrain sections against the Q03 worker's baked west edge."""
from test_street import unpack, ASSETS, json, csv, PAL, Path, sys
def compare(edge):
    west=[]
    with Path(edge).open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if r['edge']=='W':
                west.append((float(r['start']),float(r['end']),float(r['Y0']),float(r['Y1']),r['material'],r['rgb']))
    assert west
    parts=json.loads((ASSETS/'q02_override.json').read_text())['modules']
    spec=next(m for m in parts if m['cache']=='q02_ground.bytes')
    east=[]
    for mat,triangles in unpack(ASSETS/spec['cache'],spec).items():
        for tri in triangles:
            hits=tri[abs(tri[:,0]+1069)<.00001]
            if len(hits)==2:
                a,b=sorted(hits,key=lambda p:p[2])
                east.append((206+a[2],206+b[2],a[1],b[1],mat,PAL[mat]))
    def sample(rows,d):
        result=[(k,rgb,y+(h-y)*(d-a)/(b-a)) for a,b,y,h,k,rgb in rows if a<d<b]
        assert len(result)==1,(d,result)
        return result[0]
    knots=sorted({s for row in east+west for s in row[:2]})
    heights=[]
    diffs=[]
    for a,b in zip(knots,knots[1:]):
        if b-a<1e-9:continue
        x,y=[sample(side,(a+b)/2) for side in [east,west]]
        heights.append(abs(x[2]-y[2]))
        if x[:2]!=y[:2]:diffs.append((b-a,a,b,x[0],y[0]))
    print(len(knots),'decoded section knots, max mid-height delta mm',max(heights)*1000)
    print('Largest differing intervals',sorted(diffs,reverse=True)[:4])
    print('Total differing length in meters',sum(d[0] for d in diffs))
    assert max(heights)<=.001 and sum(d[0] for d in diffs)<.001
if __name__=='__main__':compare(sys.argv[1])
