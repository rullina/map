from pathlib import Path
import math,json,csv,hashlib
st=Path('D:/Unity/Projects/Tavda-Stitch')
docs=st/'docs/Q01'
out=Path.cwd().parents[2]/'outputs/Tavda-Atlas'
def read(p):return json.loads(p.read_text('utf-8-sig'))
d=read(st/'Assets/StreamingAssets/quarters/district.json')
a=json.loads((out/'district.js').read_text('utf8').split('=',1)[1].strip().rstrip(';'))
sha=hashlib.sha256((st/'Assets/StreamingAssets/quarters/district.json').read_bytes()).hexdigest()
assert sha==a['sourceHashes']['Assets/StreamingAssets/quarters/district.json']
v=[[x+o for x,o in zip(p,d['origin_world'])] for p in d['walk_vertices']]
f=d['walk_triangles']
assert a['terrain']['indices']==f and max(abs(x-y) for x,y in zip(a['terrain']['vertices'],(x for p in v for x in p)))<1e-9
def faces():
 for i in range(0,len(f),3):
  A,B,C=[v[k] for k in f[i:i+3]]
  xs,ys,zs=zip(A,B,C)
  if min(xs)<-1083 and max(xs)>-1391 and min(zs)<-94 and max(zs)>-507:
   yield A,B,C
tri=list(faces())
def det(a,b,c,e):return a*e-b*c
def height(x,z):
 for (a,y,b),(p,h,q),(r,k,s) in tri:
  den=det(p-a,q-b,r-a,s-b)
  if den==0:continue
  t=det(x-a,z-b,r-a,s-b)/den
  u=det(p-a,q-b,x-a,z-b)/den
  if min(t,u,1-t-u)>=-1e-8:return 44+y+t*(h-y)+u*(k-y)
 raise ValueError([x,z])
def cut(path):
 result=[]
 dist=0
 for (x,z),(p,q) in zip(path,path[1:]):
  dx,dz=p-x,q-z
  seg=math.hypot(dx,dz)
  ts=[0,1]
  for face in tri:
   for (a,_,b),(r,_,s) in zip(face,face[1:]+face[:1]):
    den=det(dx,dz,r-a,s-b)
    if abs(den)<1e-10:continue
    t=det(a-x,b-z,r-a,s-b)/den
    u=det(a-x,b-z,dx,dz)/den
    if 0<t<1 and 0<=u<=1:ts.append(t)
  for t in sorted(ts):
   l=dist+t*seg
   if result and l-result[-1][0]<1e-7:continue
   X,Z=x+t*dx,z+t*dz
   result.append([round(n,9) for n in [l,X,Z,height(X,Z)]])
  dist+=seg
 return result
def rows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
checkA=[[float(row[k]) for k in ['distance_m','x','z','grid_H_m']] for row in rows(docs/'relief.csv') if row['route']=='Rabochaya']
ki=[row for row in rows(st/'docs/Q02/slopes.csv') if row['section'] in ['S1','S2']]
checkB=[[float(row['s_m'])+(float(ki[20]['s_m']) if row['section']=='S2' else 0),*[float(row[k]) for k in ['X','Z','H']]] for row in ki]
rab=read(st/'tools/Q01/source.json')['roadways']['132737931']['points'][1:5]+[next(e[3:5] for e in d['exits'] if e[:3]==['Q01','Q06','132737931'])]
controls={r['control']:[float(r['X']),float(r['Z'])] for r in rows(st/'docs/Q02/controls.csv')}
kir=[controls[n+' S'] for n in ['Rabochaya','Narodnaya','Zavodskaya']]
paths=[cut(rab),cut(kir)]
def sample(P,l):
 l=min(l,P[-1][0])
 for left,right in zip(P,P[1:]):
  if left[0]<=l<=right[0]:return [a+(b-a)*(l-left[0])/(right[0]-left[0]) for a,b in zip(left,right)]
 raise ValueError(l)
checks=[]
for P,ctrl in zip(paths,[checkA,checkB]):
 errors=[max(abs(sample(P,r[0])[j]-r[j]) for r in ctrl) for j in range(4)]
 print('n',len(P),'ends',P[0],P[-1],'grade',100*(P[-1][-1]-P[0][-1])/P[-1][0],'checks',len(ctrl),'max errors',errors)
 checks.append([len(ctrl),max(errors)])
 assert max(errors)<0.001
 for j in range(int(P[-1][0]*10)+1):
  _,x,z,h=sample(P,j/10)
  assert abs(height(x,z)-h)<1e-5
def context(seq):
 return [item['points'] for item in a[seq] if any(-1540<x<-930 and -600<z<0 for x,z in item['points']) or (seq=='roads' and min(x for x,z in item['points'])< -1400 and max(x for x,z in item['points'])> -1060)]
data=dict(paths=paths,roads=context('roads'),lots=context('buildings'),sha=sha,checks=checks)
print(len(data['lots']),len(data['roads']))
template=Path('_work/page.html')
if template.exists():
 s=template.read_text('utf-8-sig')
 assert s.count('DATA_HERE')==1
 Path('index.html').write_text(s.replace('DATA_HERE',json.dumps(data,separators=(',',':'))),'utf-8')
