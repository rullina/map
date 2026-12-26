"""Identify every projected canopy in the Kirova 57/59 player view from the actual mesh triangles."""
import json, io, zipfile, math, struct
from pathlib import Path
import numpy as np
from PIL import Image
def load_part(p):
 f=io.BytesIO(p.read_bytes())
 magic, version,n,m=struct.unpack('<4s3i',f.read(16));assert magic==b'Q01M' and version==1
 v=np.frombuffer(f.read(n*24),dtype='<f4').reshape(n,6).copy()
 groups=[]
 for k in range(m):
  count=f.read(1)[0];assert count<128
  name=f.read(count).decode()
  rgb=f.read(3);nidx=struct.unpack('<i',f.read(4))[0]
  idx=np.frombuffer(f.read(nidx*4),dtype='<i4').reshape(-1,3)
  groups.append((name,rgb,idx))
 assert not f.read()
 return v,groups
def write_part(p,v,groups):
 with p.open('wb') as f:
  f.write(struct.pack('<4s3i',b'Q01M',1,len(v),len(groups)));f.write(np.asarray(v,'<f4').tobytes())
  for name,rgb,idx in groups:
   b=name.encode();assert len(b)<128
   f.write(bytes([len(b)])+b+rgb+struct.pack('<i',idx.size));f.write(np.asarray(idx,'<i4').tobytes())
def project(xyz):
 yaw=math.radians(176);pitch=math.radians(-5);c,s=math.cos(yaw),math.sin(yaw);cp,sp=math.cos(pitch),math.sin(pitch)
 inv=np.array([[c,0,-s],[sp*s,cp,sp*c],[cp*s,-sp,cp*c]])
 p=(xyz-[-1134,38.71900816,-145])@inv.T
 f=212/math.tan(math.radians(22.5))
 return np.column_stack([350-f*p[:,0]/p[:,2],212-f*p[:,1]/p[:,2],p[:,2]])
def components(v,ids):
 parent={}
 def root(i):
  while parent.setdefault(i,i)!=i:
   j=parent[i];parent[i]=parent[j];i=j
  return i
 xyz,inv=np.unique(v[ids.ravel(),:3].round(5),axis=0,return_inverse=True)
 faces=inv.reshape(-1,3).tolist()
 for a,b,c in faces:
  ra=root(a);parent[root(b)]=ra;parent[root(c)]=ra
 clusters={}
 for i,(a,b,c) in enumerate(faces):clusters.setdefault(root(a),[]).append(i)
 return list(clusters.values())
def boxes(x):
 return (np.min(x,axis=0).round(2).tolist(),np.max(x,axis=0).round(2).tolist())
def trace(sa):
 items=[];k=sa/'Kirova'
 for p in sorted((sa/'quarters').glob('q*_override.json')):
  m=json.loads(p.read_bytes())
  parts=m['modules'] if p.name[:3]!='q02' else json.loads((k/'sites.json').read_bytes())['modules']
  for part in parts:
   if not any(x in part['cache'] for x in ('green','optional','tree','yard','garden','vegetation','_g1_','_g2_','_g3_','plant')):continue
   file=(k if p.name[:3]=='q02' else p.parent)/part['cache']
   v,groups=load_part(file)
   for name,rgb,idx in groups:
    if not any(x in name.lower() for x in ('tree','leaf','crown','trunk','pine','bush','foliage','poplar','canop','spruce','hedge','shrub','birch','plant','green','leaves','oak','veg')):continue
    for i,c in enumerate(components(v,idx)):
     pos=v[idx[c].ravel(),:3]+part['origin_world'];pr=project(pos)
     lo,hi=boxes(pr)
     if lo[2]<1 or lo[0]>720 or hi[0]<-10 or lo[1]>236 or hi[1]<80:continue
     items.append((file.name,name,i,len(c),boxes(pos),[round(lo[0]),round(lo[1]),round(hi[0]),round(hi[1])],round(lo[2],1)))
 print('Projected',len(items))
 for a in sorted(items,key=lambda x:x[-1])[:36]:print(*a)
 return items

def lots(sa):
 k=sa/'Kirova'
 with zipfile.ZipFile(k/'row.bytes') as z:
  for site in json.loads((k/'sites.json').read_bytes())['sites']:
   id=site['feature'];r=math.radians(site['yaw_y_deg']);c,s=math.cos(r),math.sin(r)
   rot=np.array([[c,0,s],[0,1,0],[-s,0,c]])
   raw=z.read(str(id))
   count=struct.unpack_from('<i',raw,4)[0];i=8
   for j in range(count):
    a=i
    def name():
     nonlocal i
     n=raw.index(b'\0',i);ret=raw[i:n].decode();i=n+1;return ret
    label,part,mat=name(),name(),name();solid,n,ni=struct.unpack_from('<?ii',raw,i);i+=9
    xyz=np.frombuffer(raw,'<f4',count=n*8,offset=i).reshape(n,8)[:,:3];i+=n*32+ni*4
    yield id,label,part,mat,solid,ni//3,xyz@rot.T+site['origin_world'],raw[a:i]
   assert i==len(raw)
