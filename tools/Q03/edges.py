"""Read border segments from the actual float32 ground surface and rank common grade candidates."""
from check import *
def edge_materials():
    segs=[];checks=[]
    b=rows(doc/'border_heights.csv')
    for side,(pt,dr,n) in sides.items():
        segments=[]
        for group,key,col,t in decode():
            if group!='ground':continue
            for tri in t:
                for p,q in zip(tri,np.roll(tri,-1,axis=0)):
                    i,j=(2,0) if dr[0] else (0,2)
                    if p[i]!=pt[i//2] or q[i]!=pt[i//2]:continue
                    if p[j]>q[j]:p,q=q,p
                    segments.append([p[j]-pt[j//2],q[j]-pt[j//2],p[1],q[1],key,bytes(col).hex()])
        segments.sort()
        assert segments[0][0]==0 and segments[-1][1]==300
        for a,c in zip(segments,segments[1:]):assert a[1]==c[0] and a[3]==c[2]
        for s0,s1,h0,h1,key,rgb in segments:
            segs.append([side,n,s0,s1,h0,h1,key,rgb])
            for d,h in ((s0,h0),(s1,h1)):checks.append(abs(Y(*(np.array(pt)+np.array(dr)*d))-h))
        for row in b:
            if row['side']!=side:continue
            d=float(row['m from west or north edge'])
            s0,s1,h0,h1,*_=next(r for r in segments if r[0]<=d<=r[1])
            checks.append(abs(h0+(h1-h0)*(d-s0)/(s1-s0)-float(row['ground Y'])))
    print('Actual edge segments',len(segs),'max m',max(checks))
    assert max(checks)<.0001
    table('edge_materials.csv','edge,neighbor,start,end,Y0,Y1,material,rgb',segs)
def rank():
    a=rows(doc/'profiles.csv')
    ranked=[]
    for span in [10,25,50]:
        for k in lines:
            if k==274483442:continue
            b=[r for r in a if int(r['way'])==k]
            choices=[]
            for u,v in zip(b,b[span:]):
                if abs(float(v['chainage_m'])-float(u['chainage_m'])-span)>1e-6:continue
                delta=[float(v[s])-float(u[s]) for s in ['preview_H','cop_H','ged_H']]
                if min(delta)*max(delta)>0:
                    choices.append((min(map(abs,delta)),k,names[k],span,u['chainage_m'],u['X'],u['Z'],v['X'],v['Z'],*delta))
            if choices:ranked.append(max(choices))
    table('candidates.csv','min_abs_delta,way,name,span,start_m,X0,Z0,X1,Z1,preview_delta,cop_delta,ged_delta',sorted(ranked,reverse=True))
if __name__=='__main__':edge_materials();rank()
