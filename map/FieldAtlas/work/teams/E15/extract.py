from pathlib import Path
import csv,math,json,struct,itertools,collections
s=Path('D:/Unity/Projects/Tavda-Stitch')
q=s/'Assets/StreamingAssets/quarters'
cells=(15,16,35,34)
A=(-470.09479639209036,-506)
B=(-469,-509.77210204525096)
L=math.dist(A,B)
C=tuple((a+b)/2 for a,b in zip(A,B))
u,v=[(b-a)/L for a,b in zip(A,B)]
print(L,C,u,v)
def point(t,w=0): return (A[0]+t*u-w*v,A[1]+t*v+w*u)
def geom(i):
    m=json.loads((q/f'q{i}_override.json').read_text(encoding="utf-8"))
    mod=next(k for k in m['modules'] if k['cache']==f'q{i}_ground.bytes')
    x,y,z=mod['origin_world']
    data=(q/mod['cache']).read_bytes()
    sig,version,n,sub=struct.unpack_from('<4siii',data)
    assert sig==b'Q01M' and version==1
    verts=[(x+a,z+c) for a,b,c in struct.iter_unpack('<fff12x',data[16:16+n*24])]
    pos=16+n*24
    for _ in range(sub):
        length=data[pos]; assert length<128
        name=data[pos+1:pos+length+1].decode()
        pos+=4+length
        cnt,=struct.unpack_from('<i',data,pos)
        pos+=4
        for ids in struct.iter_unpack('<iii',data[pos:pos+cnt*4]):
            tri=[verts[id] for id in ids]
            if all(min(p[j] for p in tri)<C[j]+8 and max(p[j] for p in tri)>C[j]-8 for j in (0,1)):
                yield name,tri
        pos+=cnt*4
    assert pos==len(data)
def contains(tri,pt):
    x,z=pt
    e=[(a-x)*(d-z)-(b-z)*(c-x) for (a,b),(c,d) in zip(tri,tri[1:]+tri[:1])]
    return max(e)<=1e-10 or min(e)>=-1e-10
mesh={i:list(geom(i)) for i in cells}
def ground(pt):
    x,z=pt
    i=(16 if x<-469 else 35) if z<-506 else (15 if x<-469 else 34)
    return i,{name for name,tri in mesh[i] if contains(tri,pt)}
if __name__=='__main__':
    for i,ls in mesh.items():
        print(i,collections.Counter(k for k,t in ls))
    for t in [-2,-.1,0,.1,L/2,L-.1,L,L+.1,L+2]:
        print(t,ground(point(t)),[ground(point(t,j/10))[1] for j in (-10,-8,8,10)])
def clip(poly):
    for axis in (0,1):
        for sign in (-1,1):
            out=[]
            for a,b in zip(poly,poly[1:]+poly[:1]):
                da,db=[(p[axis]-C[axis])*sign-8 for p in (a,b)]
                if da<=0: out.append(a)
                if (da>0)!=(db>0):
                    out.append(tuple(x+(y-x)*da/(da-db) for x,y in zip(a,b)))
            poly=out
    return [[round(a,7),round(b,7)] for a,b in poly]
polys=collections.defaultdict(list)
for i in cells:
    for name,tri in mesh[i]:
        poly=clip(tri)
        if len(poly)>2: polys[name].append(poly)
def area(p):
    return abs(sum(a*d-b*c for (a,b),(c,d) in zip(p,p[1:]+p[:1]))/2)
assert abs(sum(area(p) for ps in polys.values() for p in ps)-256)<1e-4
if __name__=='__main__':
    dest=Path('index.html')
    src=dest.read_text(encoding='utf-8')
    data=json.dumps({n:p for n,p in polys.items() if n!='terrain_grass'},separators=(',',':'))
    dest.write_text(src.split('const surfaces = ')[0]+'const surfaces = '+data+';\n'+src.split('const surfaces = ')[1].split('\n',1)[1],encoding='utf-8')
    print('Mesh area', {n:sum(area(p) for p in ps) for n,ps in polys.items()})
