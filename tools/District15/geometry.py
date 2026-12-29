"""Bake a strict, static subset of glTF 2 and V01 OBJ for the desktop review.
All axes are numeric Unity axes. Only V01 mirrors X in storage.
"""
import hashlib, io, json, math, re, struct
from pathlib import Path
from collections import defaultdict
import numpy as np
from common import save, sha, STREAM

TARGET = STREAM / 'Details'
LAYOUT = np.dtype([('pos','<3f4'),('norm','<3f4'),('color','4u1'),('uv','<2f4')])
assert LAYOUT.itemsize == 36

def srgb(v):
    v = np.clip(v,0,1)
    return np.rint(np.where(v<=0.0031308,12.92*v,1.055*np.power(v,1/2.4)-0.055)*255).astype('u1')

def unit(v):
    lengths = np.linalg.norm(v,axis=-1,keepdims=True)
    if np.any(lengths<1e-10) or not np.isfinite(v).all():
        raise ValueError('Non-finite or zero normal')
    return v / lengths

def pose(n):
    if 'matrix' in n:
        return np.array(n['matrix']).reshape(4,4).T
    x,y,z,w = n.get('rotation',[0,0,0,1])
    if abs(x*x+y*y+z*z+w*w-1)>.0001:
        raise ValueError(n['name'])
    m = np.eye(4)
    m[:3,:3] = np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                          [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                          [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]) * n.get('scale',[1,1,1])
    m[:3,3] = n.get('translation',[0,0,0])
    return m

class GLB:
    def __init__(self,p):
        src = p.read_bytes()
        magic,version,ln,sz,kind = struct.unpack_from('<4sIII4s',src)
        assert (magic,version,ln,kind)==(b'glTF',2,len(src),b'JSON')
        self.j = j = json.loads(src[20:20+sz])
        count,btype = struct.unpack_from('<I4s',src,20+sz)
        self.blob = memoryview(src)[28+sz:]
        assert len(self.blob)==count and btype==b'BIN\0' and len(j['buffers'])==1
        if j.get('skins') or j.get('animations') or j.get('extensionsRequired'):
            raise ValueError('Unsupported glTF feature in '+p.name)
    def view(self,k):
        v=self.j['bufferViews'][k]
        assert v.get('buffer',0)==0
        a=v.get('byteOffset',0)
        b=a+v['byteLength']
        assert 0<=a<b<=len(self.blob)
        return self.blob[a:b],v.get('byteStride')
    def array(self,k):
        a=self.j['accessors'][k]
        assert not a.get('sparse')
        blob,stride=self.view(a['bufferView'])
        d=np.dtype({5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']])
        size={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        v=np.ndarray((a['count'],size),d,buffer=blob,offset=a.get('byteOffset',0),strides=(stride or size*d.itemsize,d.itemsize))
        if a.get('normalized'):
            return np.maximum(-1,v.astype('f4')/np.iinfo(d).max)
        return v
    def texture(self,s):
        if not s:
            return ''
        assert s.get('texCoord',0)==0 and not s.get('extensions')
        t=self.j['textures'][s['index']]
        im=self.j['images'][t['source']]
        assert im['mimeType'] in ('image/png','image/jpeg')
        buf,_=self.view(im['bufferView'])
        key=hashlib.sha256(buf).hexdigest()[:24]+'.bytes'
        save(TARGET/'Textures'/key,bytes(buf))
        return key
    def material(self,k):
        m=self.j['materials'][k]
        a=m.get('pbrMetallicRoughness',{})
        name=m.get('name','untitled')
        factor=a.get('baseColorFactor',[1.,1.,1.,1.])
        # Dated vehicle glass is a dark solid surface in the exterior review.
        # Alpha cutouts belong only to texture masks, never to the car shell.
        if m.get('alphaMode','OPAQUE')=='BLEND' and not re.search('glass|window|glaz|screen|lens|shield',name,re.I):
            raise ValueError('Unsupported transparent surface '+name)
        tex=self.texture(a.get('baseColorTexture'))
        normal=self.texture(m.get('normalTexture'))
        cutoff=m.get('alphaCutoff',.5) if m.get('alphaMode')=='MASK' else 0
        if cutoff and not tex:
            raise ValueError(name)
        if a.get('metallicRoughnessTexture') or m.get('occlusionTexture'):
            raise ValueError('Unbaked material '+name)
        return dict(name=name,albedo=tex,normal=normal,cutoff=cutoff,
                    metallic=a.get('metallicFactor',1),rough=a.get('roughnessFactor',1),
                    both=m.get('doubleSided',False)),np.array(factor[:3],'f4')
    def meshes(self, *, collision_only=False):
        j=self.j
        visited=set()
        def visit(k,parent):
            assert k not in visited
            visited.add(k)
            node=j['nodes'][k]
            m=parent@pose(node)
            for child in node.get('children',[]):
                yield from visit(child,m)
            if 'mesh' not in node:
                return
            r=m[:3,:3]
            normal=np.linalg.inv(r)
            flip=np.linalg.det(r)<0
            for prim in j['meshes'][node['mesh']]['primitives']:
                assert prim.get('mode',4)==4 and not prim.get('targets')
                keys=prim['attributes']
                pos=self.array(keys['POSITION'])
                v=np.zeros(len(pos),LAYOUT)
                v['pos']=pos@r.T+m[:3,3]
                v['norm']=unit(self.array(keys['NORMAL'])@normal)
                if 'TEXCOORD_0' in keys:
                    u=self.array(keys['TEXCOORD_0'])
                    v['uv'][:,0]=u[:,0]
                    v['uv'][:,1]=1-u[:,1]
                if collision_only:
                    # PhysX consumes only positions and indices. TVD1 needs one index range.
                    mat=dict(name='Collision',albedo='',normal='',cutoff=0,
                             metallic=0,rough=1,both=False)
                    col=np.ones(3,'f4')
                else:
                    mat,col=self.material(prim['material'])
                if 'COLOR_0' in keys:
                    col=col*self.array(keys['COLOR_0'])[:,:3]
                v['color'][:,:3]=srgb(col)
                v['color'][:,3]=255
                indices=(self.array(prim['indices']) if 'indices' in prim else np.arange(len(v))).reshape(-1,3)
                if flip:
                    indices=indices[:,[0,2,1]]
                yield mat,v,indices
        for k in j['scenes'][j.get('scene',0)]['nodes']:
            yield from visit(k,np.eye(4))

def car_obj(p):
    mats={}
    for line in (p.parent/'V01.mtl').read_text().splitlines():
        w=line.split()
        if w and w[0]=='newmtl':
            mat=mats[w[1]]={}
        elif w and w[0] in ('Kd','Pr','Pm','d'):
            mat[w[0]]=list(map(float,w[1:]))
    vert=[]
    groups=defaultdict(list)
    for line in p.read_text().splitlines():
        w=line.split()
        if not w or w[0].startswith('#') or w[0] in ('mtllib','o','g','s'):continue
        if w[0]=='v':
            x,y,z=map(float,w[1:])
            vert.append([-x,y,z])
        elif w[0]=='usemtl':
            k=w[1]
        elif w[0]=='f':
            a,b,c=map(int,w[1:])
            groups[k].append([a-1,c-1,b-1])
        else:raise ValueError(line)
    vertices=np.array(vert)
    for k,faces in groups.items():
        m=mats[k]
        assert m['d']==[1.]
        xyz=vertices[np.asarray(faces)]
        v=np.zeros(len(xyz)*3,LAYOUT)
        v['pos']=xyz.reshape(-1,3)
        v['norm']=np.repeat(unit(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])),3,axis=0)
        v['color'][:,:3]=srgb(m['Kd'])
        v['color'][:,3]=255
        yield dict(name=k,albedo='',normal='',cutoff=0,metallic=m['Pm'][0],rough=m['Pr'][0],both=False),v,np.arange(len(v)).reshape(-1,3)

def bake(path,key,style='plant',*,items=None):
    assert re.fullmatch(r'[\w.-]+',key)
    batches={}
    vertices=[]
    base=0
    total=bad=flipped=0
    if items is None:
        items=car_obj(path) if path.suffix=='.obj' else GLB(path).meshes(collision_only=style=='collision')
    for mat,v,idx in items:
        if len(v)<3 or not np.isfinite(v['pos']).all() or not np.isfinite(v['uv']).all() or idx.min()<0 or idx.max()>=len(v):
            raise ValueError(path)
        a,b,c=v['pos'][idx].transpose(1,0,2)
        cross=np.cross(b-a,c-a)
        area=np.linalg.norm(cross,axis=1)
        keep=area>1e-12
        bad+=int(np.sum(~keep))
        total+=len(idx)
        dot=np.sum(cross*v['norm'][idx].sum(axis=1),axis=1)
        flipped+=int(np.sum((dot<-.05*area)&keep))
        mat['leaf']=style=='plant' and (mat['both'] or bool(re.search('leaf|leaves|foliage|lamina|frond',mat['name'],re.I)))
        ident=json.dumps(mat,sort_keys=True)
        if ident not in batches:
            batches[ident]=(mat,[])
        batches[ident][1].append(idx[keep].astype('<u4')+base)
        vertices.append(v)
        base+=len(v)
    vert=np.concatenate(vertices)
    if bad>total*.005 or flipped>total*.04:
        raise ValueError((path.name,'inconsistent winding',total,flipped,bad))
    target=TARGET/(key+'.bytes')
    payload=io.BytesIO()
    payload.write(struct.pack('<4sIII',b'TVD1',base,3*(total-bad),len(batches)))
    payload.write(vert.tobytes())
    materials=[]
    for mat,chunks in batches.values():
        idx=np.concatenate(chunks).astype('<u4')
        mat['indices']=idx.size
        materials.append(mat)
        payload.write(idx.tobytes())
    save(target,payload.getvalue())
    return dict(file=target.name,vertices=base,triangles=total-bad,materials=materials,
                low=vert['pos'].min(axis=0).tolist(),high=vert['pos'].max(axis=0).tolist(),
                source=sha(path),sha256=sha(target),degenerate=bad,opposed=flipped)
