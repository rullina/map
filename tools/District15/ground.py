"""Stage explicitly selected cells. Inspect every reciprocal border before baking a single floor."""
from common import *
import argparse,csv,sys,io,contextlib,itertools,numpy as np
from PIL import Image
sys.path.insert(0,str(ROOT/'tools'))
import assemble,district_edges
CORE=['Q01','Q02','Q03','Q04','Q06','Q05','Q07','Q08','Q14']
SECOND=['Q09','Q15','Q17','Q18','Q19','Q21','Q22']
EXT=['Q16','Q20','Q23','Q24','Q33','Q34','Q35','Q36']+SECOND
def prepare(team,ids,patch):
    for q in ids:
        if q in CORE[:5]:continue
        src=team/q
        d=src/'pass2' if q in SECOND or (q in ('Q05','Q08','Q14') and patch) else src
        for file in ['border_heights.csv','seams.csv']:
            save(ROOT/'docs'/q/file,(d/file).read_bytes())
        for file in ['TERRAIN_ATTRIBUTION.md','handoff.md','evidence.md','status.md']:
            if (d/file).exists():save(DOC/'Sources'/q/file,(d/file).read_bytes())
        if q not in EXT and q not in ('Q05','Q08','Q14'):continue
        name=q.lower()+'_override.json'
        m=read(d/name)
        for a in m['modules']:
            p=d/a['cache']
            if not p.exists() and q in ('Q05','Q08','Q14') and not p.name.endswith('_ground.bytes'):p=src/a['cache']
            assert p.name==a['cache'] and p.suffix=='.bytes'
            assert cache(p)==(a['vertices'],a['triangles']),p.name
            save(QUARTERS/p.name,p.read_bytes())
        save(QUARTERS/name,m)
def join(ids,terr,inspect):
    network={q:assemble.validate([q])[q] for q in ids}
    rows=[];failed=[]
    for a,b in itertools.combinations(ids,2):
        try:assemble.shared_sides(network[a]['bounds'],network[b]['bounds'])
        except ValueError:continue
        output=io.StringIO();errors=[]
        try:assemble.check_pair(a,network[a],b,network[b])
        except ValueError as e:errors.append(str(e))
        try:
            with contextlib.redirect_stdout(output):district_edges.check({a:network[a],b:network[b]})
        except ValueError as e:errors.append(str(e))
        n=sum(r[1]==b for r in network[a]['seams'])
        if errors:
            failed.append((a,b,errors))
            print(a,b,output.getvalue().strip(),errors)
        rows.append([a,b,n,output.getvalue().strip(),' | '.join(errors)])
    buf=io.StringIO(newline='');w=csv.writer(buf,lineterminator='\n')
    w.writerow(['tile','neighbor','exits','buffer checks','issues']);w.writerows(rows)
    print(len(rows),'pairs',sum(r[2] for r in rows),'exits',len(failed),'problems')
    if inspect:return
    if failed:raise ValueError(failed)
    save(DOC/'borders.csv',buf.getvalue())
    checked(terr,'7a16d7d97a5a1283d4c8b64280572edab25f9e6c89542f6fd2224e0903e0a946')
    rgb=np.asarray(Image.open(terr),dtype=float)
    codes=np.floor((rgb[:,:,0]*256+rgb[:,:,1]+rgb[:,:,2]/256-32768-44)*65535/70)
    g=read(ROOT/'tools/Q01/grid.json')
    bounds=[t['bounds'] for t in network.values()]
    axes=[]
    for key in ['x','z']:
        origin=g['min_'+key];step=g['d'+key]
        lo=int(np.floor((min(getattr(b,key+'min') for b in bounds)-origin)/step))-1
        hi=int(np.ceil((max(getattr(b,key+'max') for b in bounds)-origin)/step))+1
        axes.append((lo,hi))
    (x0,x1),(z0,z1)=axes
    assert 0<=x0+104<=x1+104<codes.shape[1] and 0<=z0+163<=z1+163<codes.shape[0]
    cut=codes[z0+163:z1+164,x0+104:x1+105].astype(int)
    assert cut.min()>=0 and cut.max()<=65535
    path=ROOT/'tools/District15/bake.json'
    save(path,json.dumps(dict(cells=ids,offset=[x0,z0],codes=cut.tolist()),separators=(',',':'))+'\n')
    import district
    district.CELLS=tuple(ids)
    floor=district.build()
    assert len(floor['exits'])==sum(r[2] for r in rows)
    for key,tile in network.items():
        peak=0
        for (name,color),faces in district_edges.ground(tile):
            pts=np.vstack([faces.reshape(-1,3),faces.mean(1)])
            i=(pts[:,0]-g['min_x'])/g['dx']+104
            j=(pts[:,2]-g['min_z'])/g['dz']+163
            u,v=i%1,j%1
            x,z=i.astype(int),j.astype(int)
            a,b,c,d=codes[z,x],codes[z,x+1],codes[z+1,x],codes[z+1,x+1]
            h=(a+(b-a)*u+(c-a)*v+np.maximum(0,u+v-1)*(a+d-b-c))*70/65535
            peak=max(peak,np.max(abs(pts[:,1]-h)))
        print(key,'max height residual m',peak)
        if peak>.001:raise ValueError(key)
    save(QUARTERS/'district.json',json.dumps(floor,separators=(',',':'))+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('team',type=Path)
    p.add_argument('terr',type=Path)
    p.add_argument('--extra',nargs='*',choices=EXT,default=[])
    p.add_argument('--patch-q05',action='store_true')
    p.add_argument('--inspect',action='store_true')
    a=p.parse_args()
    ids=CORE+a.extra
    prepare(a.team,ids,a.patch_q05)
    join(ids,a.terr,a.inspect)
