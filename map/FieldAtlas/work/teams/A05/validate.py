import json, math, hashlib, re, base64, gzip, struct, io
from pathlib import Path
import numpy as np
from PIL import Image
root=Path('D:/Unity/Projects')
fire=root/'Tavda-District-Checks/District16/Fire59'
k=root/'Tavda-Map/Model16/K59'
stitch=root/'Tavda-Stitch/Assets/StreamingAssets/Details'
atlas=Path.cwd().parents[2]/'outputs/Tavda-Atlas'
def read(p): return p.read_text(encoding="utf-8-sig")
def sha(b): return hashlib.sha256(b).hexdigest()
png={p.stem:sha(p.read_bytes()) for p in fire.glob('*.png')}
log=read(fire/'capture.txt')
cams={}
for s in log.splitlines():
    if '1920x1080' in s:
        n=s.split()[0]
        with Image.open(fire/(n+'.png')) as im:
            assert im.mode=='RGB' and im.size==(1920,1080)
            im.load()
        cams[n]=[float(x) for x in re.findall(r'-?\d+\.\d+',s.split('position ')[1].replace(',','.'))]
assert set(cams)==set(png) and len(png)==23
shared='Warm Opening Restored Later Early Summer Autumn Winter Evening Night'.split()
assert all(cams[t]==cams['Opening'] for t in shared)
assert png['Opening']==png['Restored']==png['Warm']!=png['Later']
print(len(png),'PNGs',len(set(png.values())),'distinct. Opening',png['Opening'])
shots=json.loads(read(atlas/'cards.js').split('window.SHOTS=')[1].splitlines()[0].rstrip(';'))
linked={a[5:]:sha((atlas/b).read_bytes()) for a,b in shots.items() if a.startswith('fire/')}
print('Atlas references',len(linked),'byte matches',sum(png[a]==b for a,b in linked.items()))
poses=json.loads(read(k/'poses.json'))
for n in list(poses):
    if n=='map12': poses['Street']=poses.pop(n)
errors=[]
for n in sorted(set(poses)&set(cams)):
    p=poses[n]
    eye=np.array(p['eye'])
    x,y,z=np.array(p['target'])-eye
    angles=[-math.degrees(math.atan2(y,math.hypot(x,z)))%360,math.degrees(math.atan2(x,z))%360,0.]
    c=cams[n]
    assert p['vfov']==c[-1]
    errors.append([np.linalg.norm(eye-c[:3]),max(abs(np.array(angles)-c[3:6]))])
print('Comparable',len(errors),'max eye and component errors',np.max(errors,axis=0))
meta=json.loads(read(atlas/'models.js').splitlines()[3].split(' = ')[-1][:-1])['fire59']
src=json.loads(read(k/'placement.json'))['objects'][0]
entry=json.loads(read(stitch/'fire59.json'))
assert meta['xyz']==src['world_xyz']==entry['world_xyz']
info,blob=json.loads(read(atlas/'models/fire59.js').split(' = ',1)[1].strip().rstrip(';'))
buf=gzip.decompress(base64.b64decode(blob))
magic,n,ni,nm=struct.unpack_from('<4I',buf)
assert (magic,n,ni,nm)==(0x31445654,225863,361143,29)
end=16+n*36
v=np.cumsum(np.frombuffer(buf,np.uint8,count=n*36,offset=16).reshape(36,n),axis=1,dtype=np.uint8).T.copy()
idx=np.cumsum(np.frombuffer(buf,np.uint8,count=ni*4,offset=end).reshape(4,ni).T.copy().view('<u4'),dtype=np.uint32)
assert idx.max()<n and sum(m['indices'] for m in info['materials'])==ni
print('Atlas vertex alpha',np.unique(v[:,27]),'masked or two sided',[(m['name'],m['cutoff'],m['both'],m['leaf']) for m in info['materials'] if m['cutoff'] or m['both'] or m['leaf']])
maps={name:buf[o:o+l] for name,(o,l) in info['images'].items()}
assert all(m[key] in maps for m in info['materials'] for key in ['normal','albedo'])
for b in maps.values(): Image.open(io.BytesIO(b)).verify()
print('texture refs',nm*2,len(maps),'unique. Atlas restored geometry, Stitch bytes, catalog')
st=(stitch/'K59-274846205.bytes').read_bytes()
print(sha(buf[:16]+v.tobytes()+idx.tobytes()),sha(st),meta['sha256'])
glb=(k/'K59-274846205.glb').read_bytes()
d=struct.unpack_from('<I',glb,12)[0]
g=json.loads(glb[20:20+d])
print('GLB',sha(glb),len(g['materials']),[(m['name'],m.get('alphaMode'),m.get('alphaCutoff')) for m in g['materials'] if m.get('alphaMode','OPAQUE')!='OPAQUE'])
print('Atlas front factor',math.tan(math.radians(meta['fov']/2))/math.tan(math.radians(17)),np.linalg.norm(np.subtract(meta['cameraEye'],meta['cameraTarget'])))
assert sha(buf[:16]+v.tobytes()+idx.tobytes())==sha(st)==meta['sha256']
assert linked.items()<=png.items()
assert np.max(errors)<.001 and np.all(v[:,27]==255)
assert [(m['name'],m['cutoff']) for m in info['materials'] if m['cutoff']]==[('K59 Leaf',.46)]
assert [m['name'] for m in g['materials'] if m.get('alphaMode','OPAQUE')!='OPAQUE']==['K59 Leaf']
positions=v.view('<f4')[:,:3].astype(float)+src['world_xyz']
ma=np.repeat([m['name'][4:] for m in info['materials']],[m['indices']//3 for m in info['materials']])
def project(view):
    p=poses[view]
    z=np.subtract(p['target'],p['eye'])
    z/=np.linalg.norm(z)
    x=np.cross(z,[0,1,0])
    x/=np.linalg.norm(x)
    y=np.cross(z,x)
    q=(positions-p['eye'])@np.stack([x,y,z]).T
    q[:,:2]=q[:,:2]/q[:,2:]*540/math.tan(math.radians(p['vfov']/2))+[960,540]
    return q[idx].reshape(-1,3,3)
def samples(view,points):
    q=project(view)
    mn=q.min(axis=1)
    mx=q.max(axis=1)
    im=Image.open(fire/(view+'.png'))
    # Test triangles crossing the eye plane directly in camera space.
    crossing=q[(mn[:,2]<=0)&(mx[:,2]>0)].copy()
    crossing[:,:,:2]=(crossing[:,:,:2]-[960,540])*crossing[:,:,2:]
    crossing=crossing[np.abs(np.linalg.det(crossing))>1e-10]
    inverse=np.linalg.inv(crossing)
    for pt in points:
        r=np.array(pt)+.5
        if len(inverse):
            weights=np.array([*(r-[960,540]),1.])@inverse
            assert not np.any((weights>=0).all(axis=1)), 'Forward hit on triangle crossing eye plane'
        a=np.where(((mn[:,:2]<=r)&(mx[:,:2]>=r)).all(axis=1)&(mn[:,2]>0))[0]
        if len(a):
            tri=q[a,:,:2]
            M=np.concatenate([tri,np.ones((len(a),3,1))],axis=2)
            sel=np.abs(np.linalg.det(M))>1e-8
            a=a[sel]
            w=np.array([*r,1])@np.linalg.inv(M[sel])
            sel=np.min(w,axis=1)>=0
            depth=1/(w[sel]/q[a[sel],:,2]).sum(axis=1)
            a=a[sel][np.argsort(depth)]
        if (view,pt) in expected:
            assert (ma[a[0]] if len(a) else None)==expected[view,pt]
            tested.add((view,pt))
        print(view,pt,im.getpixel(pt),list(dict.fromkeys(ma[a].tolist()))[:3])
    return q
expected={(view,(x,y)):material for view,rows in {
    'damage':[(1150,400,None),(939,655,None),(1504,697,None),(1185,480,'Paint'),(1040,664,'Coal'),(483,790,'Clay'),(360,823,'Glass')],
    'entry':[(945,315,None),(950,315,'Iron'),(700,300,'Steel')],
    'front':[(1030,720,'Ash'),(1050,726,'Lime'),(1020,814,'Cast')]
}.items() for x,y,material in rows}
tested=set()
q=samples('damage',[(850,401),(1150,400),(1185,480),(1040,664),(905,620),(483,790),(360,823),(1480,735),(920,320),(710,580),(1200,820)])
samples('entry',[(700,300),(945,315),(950,315),(1070,411)])
samples('front',[(1020,742),(1020,814),(1000,743),(1030,720),(1050,726)])
for name,box in [('Summer',(30,0,500,305)),('Night',(30,0,500,305)),('Winter',(30,0,500,305)),('Early',(30,0,500,305)),('Evening',(30,0,500,305)),('Autumn',(30,0,500,305))]:
    a=np.asarray(Image.open(fire/(name+'.png')))[box[1]:box[3],box[0]:box[2]].mean(axis=2)
    if name=='Summer':ref=a
    print(name,a.mean(),a.std(),np.corrcoef(ref.ravel(),a.ravel())[0,1])
print('Ridge',q.reshape(-1,3)[np.argmin(q.reshape(-1,3)[:,1])])
checks=json.loads(read(k/'checks.json'))
assert checks['visual']['glb']==sha(glb)
images=next(z for z in checks.values() if isinstance(z,dict) and 'front' in z and isinstance(z['front'],dict) and 'sha256' in z['front'])
assert all(sha((k/(key+'.png')).read_bytes())==z['sha256'] for key,z in images.items())
print('Reference hashes',len(images))
print('Behind eye',q[:,:,2].min())
pp=q[ma=='Paint'].reshape(-1,3)
pp=pp[(pp[:,1]>505)&(pp[:,1]<740)&(pp[:,0]>590)&(pp[:,0]<1250)]
print('frame bounds',pp.min(axis=0),pp.max(axis=0))
print('cpu',((pp.min(axis=0)[:2]-[42,0])/1.35),((pp.max(axis=0)[:2]-[42,0])/1.35))
r=np.asarray(Image.open(fire/'damage.png'))
print('Highest dark pixel',np.argwhere((r[:300,:,2]<85)&(r[:300,:,0]<85))[0])
samples('damage',[(939,655),(880,655),(836,615),(1100,656),(1504,697),(1472,690),(851,697),(1125,415)])
print('Atlas asset references',all(m[key]==e[key] for m,e in zip(info['materials'],entry['glb']['materials']) for key in ['name','albedo','normal','both','indices','cutoff']))
print('Opening coordinate consistency',cams['Opening'])

assert set(expected)==tested and len(linked)==16 and len(images)==13
assert len(maps)==53 and len(set(png.values()))==21
report=read(Path('audit.md'))
assert all(('`'+key+'.png`') in report for key in png)
assert meta['sha256'] in report and len(errors)==10
assert all(m[key]==e[key] for m,e in zip(info['materials'],entry['glb']['materials']) for key in ['name','albedo','normal','both','indices','cutoff'])
print('PASS: all Fire59 names present, 13 sightlines verified, material assignments match.')
