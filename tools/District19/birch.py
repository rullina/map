"""Bake the illustrative Q02 / N2 verge tree. Source dimensions are in Unity metres.
Use tools/Q01/requirements.txt. Run --check to verify the cache and both source masks.
"""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import random
import struct
import sys
import uuid
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'Assets/StreamingAssets/Details'
HASH = 'f0bb713cb15accd6394cad3918bde123bc196b1c8db481934eaf8e4a149796f6'
PIVOT = np.array([-1142.2763405,36.9685687,-155.0515275])
UP = np.array([0.,1.,0.])
LAYOUT = np.dtype([('pos','<3f4'),('normal','<3f4'),('color','4u1'),('uv','<2f4')])
rng = random.Random(274846201)
rand = rng.uniform


def check_source(root):
    sys.path.insert(0,str(root/'tools/District15'))
    from probe import load_part
    stream = root/'Assets/StreamingAssets'
    for folder in ('quarters','Kirova'):
        path = stream/folder/'q02_green.bytes'
        assert hashlib.sha256(path.read_bytes()).hexdigest() == HASH
    verts, groups = load_part(path)
    assert len(verts)==47088 and len(groups)==6
    pos = verts[:,:3]+[-1219,35,-156]
    kept = []
    for key,_,ix in groups:
        if key=='k_birch':
            assert len(ix)==984 and np.array_equal(ix[960:972].ravel(),np.arange(47016,47052))
            xyz = pos[ix[960:972].ravel()]
            assert np.allclose(xyz.min(0)-PIVOT,[-.16,-.18,-.16],atol=.00002)
            assert np.allclose(xyz.max(0)-PIVOT,[.16,8.02,.16],atol=.00002)
            ix = np.delete(ix,np.s_[960:972],axis=0)
        if key=='foliage_olive':
            assert len(ix)==3528 and np.array_equal(ix[3360:].ravel(),np.arange(43632,44136))
            ix = ix[:3360]
        kept.extend(ix.ravel())
    assert groups[4][0]=='foliage_olive' and groups[5][0]=='k_birch'
    assert len(kept)==(15696-180)*3
    assert set(kept)==set(range(len(verts)))-set(range(47016,47052))-set(range(43632,44136))
    assert sum(len(ix) for key,_,ix in groups if not key.startswith('foliage_'))==1920


def unit(a):
    return a/np.linalg.norm(a)


def radial(angle):
    return np.array([math.cos(angle),0,math.sin(angle)])


def geometry():
    vertices, wood, sprays = [], [], []
    def add(p,n,tint,uv):
        vertices.append((p,n,(*np.clip(tint,0,255).astype('u1'),255),uv))

    def tube(points,radii,sides,tint,main=False):
        # Transport the radial frame, including the duplicated UV seam.
        axis = np.array([1.,0.,0.])
        for j,(p,r) in enumerate(zip(points,radii)):
            start = len(vertices)
            d = unit(points[min(j+1,len(points)-1)]-points[max(j-1,0)])
            axis = unit(axis-d*(axis@d))
            across = np.cross(d,axis)
            for i in range(sides+1):
                u = i/sides
                a = u*math.tau
                n = axis*math.cos(a)+across*math.sin(a)
                w = 1+.037*math.sin(3*a+.65*p[1])+.031*math.cos(7*a-.82*p[1])
                if main:
                    w += max(0,.54-p[1])*.22*math.cos(5*a)
                add(p+n*w*r,n,tint,(u,(p[1]+.23)/10.7))
                if i and j:
                    b = start+i-1
                    a0 = b-sides-1
                    wood.extend([(a0,a0+1,b),(a0+1,b+1,b)])
            if j in (0,len(points)-1):
                # Separate flat cap vertices keep the end grain from interpolating side normals.
                sign = 1 if j else -1
                center = len(vertices)
                add(p,d*sign,tint,(.5,.6))
                for i in range(sides+1):
                    a = math.tau*i/sides
                    add(vertices[start+i][0],d*sign,tint,(.5+.05*math.cos(a),.6+.01*math.sin(a)))
                    if i:
                        b = center+i
                        wood.append((center,b,b+1) if j else (center,b+1,b))

    def spray(p,axis,a,length):
        # Two folded halves per twig, with a bent central vein and a mild lengthwise arc.
        t = unit(axis)
        side = unit(np.cross(t,radial(a)))
        normal = np.cross(side,t)
        width = rand(.42,.55)*length
        u0,v0 = rng.randrange(2)*.5,rng.randrange(2)*.5
        shade = rand(.83,1)*min(1,.65+np.linalg.norm(p[[0,2]])*.26+p[1]*.014)
        color = np.array([rand(226,255),rand(235,255),rand(201,255)])*shade
        start = len(vertices)
        for j in range(3):
            v=j*.5
            mid=p+t*v*length-UP*.12*length*v*v
            for i in range(3):
                s=i-1
                edge=mid+side*s*width+normal*abs(s)*length*.11
                add(edge,unit(normal-s*.18*side),color*(.93+.08*v),(u0+.25*i,v0+.5*v))
                if i and j:
                    k=start+3*j+i
                    sprays.extend([(k-4,k-3,k-1),(k-3,k,k-1)])

    # Collar buried 18 cm into the existing grade. Preserve the sight line in front of window 3.
    control = np.array([[-.18,0,0,.262],[.05,0,0,.222],[.38,.008,.005,.193],
                        [1.3,.012,-.009,.182],[2.5,-.004,.01,.169],[3.38,-.021,.012,.141],
                        [4.7,.065,.036,.109],[5.7,.015,-.05,.083],[7.2,-.093,-.03,.062],
                        [8.5,-.018,-.09,.044],[9.1,-.13,.01,.023],[9.88,-.07,.092,.006]])
    levels = np.sort(np.r_[control[:,0],np.arange(.16,9.81,.235)])
    def stem(y):
        x,z,r = (np.interp(y,control[:,0],col) for col in control.T[1:])
        return np.array([x,y,z]),r
    tube(*zip(*(stem(y) for y in levels)),24,[255,255,255],True)

    # Irregular scaffold. The lower projecting limb carries the low east curtain.
    for j in range(27):
        h=3.04+j*.238+rand(-.06,.06)
        a=.18+2.4*j+rand(-.26,.26)
        spread=np.interp(h,[3,4.4,6,7.6,9.4],[1.18,1.40,1.46,1.16,.30])*rand(.88,1.07)
        rise=min(rand(.94,1.72),9.87-h)
        d=radial(a)
        side=radial(a+math.pi/2)
        base,r=stem(h)
        limb=[base+d*spread*t+UP*rise*(t*1.68-.68*t*t)+side*rand(-.10,.10)*t
              for t in np.linspace(0,1,7)]
        radius=min(.053,r*.51)
        tube(limb,np.linspace(radius,.008,7),7,[202,190,176])
        for i in range(2,7):
            start=limb[i]
            angle=a+(-1 if i%2 else 1)*rand(.45,1.46)
            branch=radial(angle)*rand(.31,.57)
            length=rand(.54,1.16) if h<8.9 else rand(.22,.59)
            end=start+branch+UP*rand(-.14,.15)
            bough=[start,start+.54*branch+.12*UP,end,
                   end+.06*d-.37*length*UP,end+.09*d-length*.78*UP]
            tube(bough,[.014,.011,.008,.005,.002],4,[107,85,71])
            for k in range(1,5):
                for sign in (-1,1):
                    q=angle+sign*rand(.49,1.85)
                    down=rand(-1.9,-.62) if k>=3 else rand(-.42,1.22)
                    size=rand(.34,.56)
                    spray(bough[k],radial(q)+UP*down,q+rand(-.82,.82),size)
            spray(bough[-1],d*.23-UP,a,rand(.32,.57))
    # Top shoots meet the leader, including sparse tips above the last scaffold.
    for y in np.linspace(9.25,9.88,7):
        for a in (y*11,y*11+math.pi):
            spray(stem(y)[0],radial(a)+UP*1.3,a+.5,.44)

    v=np.array(vertices,dtype=LAYOUT)
    ids=np.array(wood+sprays,dtype='<u4')
    assert len(ids)<25000 and len(v)<30000
    return v,ids,len(wood)*3


def bark():
    # A single unwrap runs from -0.23 to +10.47 m, repeated only around lateral branches.
    w,h=384,2048
    yy,xx=np.mgrid[0:h,0:w].astype('f')
    y=(h-1-yy)*(10.7/h)-.23
    def noise(nx,ny):
        z=np.random.default_rng(rng.randrange(2**32)).standard_normal((ny,nx)).astype('f')
        z=np.c_[z,z[:,0]]
        return np.array(Image.fromarray(z).resize((w,h),Image.Resampling.BICUBIC))
    plate=noise(10,31)
    crack=noise(58,70)
    grain=noise(221,1380)
    line=noise(16,1230)
    dry=np.clip((.94-y+.23*plate)*1.5,0,1)
    fissure=np.clip((np.abs(crack+.13*grain)-.73)*2.5,0,1)*dry
    value=201+10*plate+9*grain+7*line+8*crack-55*dry-74*fissure
    # Strips of peeling paper, small dark lenticels, old pruning wounds and rough knots.
    for big in [False]*1120+[True]*48:
        cx=rng.randrange(w)
        cy=rng.randrange(h)
        a,b=(rand(7,27),rand(3,13)) if big else (rand(1,18),rand(.45,1.95))
        xi=np.arange(cx-int(2*a)-2,cx+int(2*a)+3)%w
        yi=np.arange(max(0,cy-int(3*b)-7),min(h,cy+int(3*b)+8))
        ij=np.ix_(yi,xi)
        dx=((xx[ij]-cx+w/2)%w-w/2)/a
        dy=(yy[ij]-cy)/b+rand(-.27,.27)*dx+.16*grain[ij]
        if big:
            dy+=rand(-.86,.86)*np.abs(dx)
        rho=dx**2+dy**2
        edge=np.maximum(0,1-np.abs(rho-1.44)*1.7)
        opacity=np.clip((1-rho)*3,0,1)*rand(.52,.98)
        value[ij]=value[ij]*(1-opacity)+opacity*(26+12*grain[ij])+edge*np.sign(dy)*26
    tone=np.clip(1+dry+fissure,1,3)
    base=np.stack([value+4*tone,value-2*tone,value-10*tone],axis=-1)
    # Wrap horizontally. Positive V runs up the trunk, opposite the stored PNG rows.
    height=value*.005+.15*grain-.4*fissure
    normal=np.stack([np.roll(height,1,1)-np.roll(height,-1,1),
                     np.roll(height,-1,0)-np.roll(height,1,0),np.full_like(height,1.8)],axis=-1)
    normal=127.5*(1+normal/np.linalg.norm(normal,axis=2,keepdims=True))
    return tuple(Image.fromarray(np.clip(a,0,255).astype('u1')) for a in (base,normal))


def leaves():
    # Four original sprays. Each transparent quarter of the atlas covers a 34–56 cm twig.
    atlas=Image.new('RGBA',(1024,1024),(91,133,44,0))
    draw=ImageDraw.Draw(atlas)
    def leaf(start,theta,length):
        forward=np.array([math.cos(theta),math.sin(theta)])
        side=np.array([-forward[1],forward[0]])
        half=length*rand(.27,.43)
        color=np.array([rand(86,147),rand(128,172),rand(32,64)])
        def point(t,q=0):
            return tuple(start+t*length*forward+q*side*half)
        for s in (-1,1):
            poly=[point(0)]
            for i in range(1,26):
                t=i/26
                width=(math.sin(math.pi*t)**.71)*(1.27-.67*t)*(1 if i%2 else .865)
                poly.append(point(t,width*s))
            poly.append(point(1))
            draw.polygon(poly,tuple((color*rand(.83,1.07)).astype(int)))
            for t in (.17,.31,.46,.61):
                draw.line([point(t),point(t+.16,s*(1-t)*.82)],tuple((color*1.1).astype(int)),1)
        draw.line([point(0),point(.9)],tuple((color*1.19).astype(int)),2)
    for j in range(4):
        x=256+j%2*512
        y=512+j//2*512
        origin=np.array([x,y-2])
        sway=rand(-26,26)
        def center(t):
            return origin+[sway*t*t,-t*408]
        for k in range(6):
            draw.line([tuple(center(k/6)),tuple(center((k+1)/6))],(88,81,40),6-k)
        for k in range(8):
            t=.115+.098*k
            s=1 if k%2 else -1
            p=center(t)
            q=p+[s*rand(90,149)*(1.22-t*.5),-rand(53,100)]
            draw.line([tuple(p),tuple(q)],(114,111,47),3)
            for f,angle in ((.35,-1.13),(.62,.37),(.80,-1.16),(1,-.30)):
                leaf(p+(q-p)*f,angle if s>0 else math.pi-angle,rand(54,83))
        leaf(center(.92),-2.2,84)
        leaf(center(.99),-1.09,76)
    # Unity averages straight channels for mips. Preserve a leaf colour in transparent texels.
    rgba=np.array(atlas.resize((512,512),Image.Resampling.LANCZOS))
    rgba[rgba[:,:,3]<5,:3]=(100,141,45)
    return Image.fromarray(rgba)


def encode(im):
    stream=io.BytesIO()
    im.save(stream,format='PNG',compress_level=7)
    return stream.getvalue()


def inspect(data,shape):
    magic,n,ni,nm=struct.unpack_from('<4sIII',data)
    assert magic==b'TVD1' and nm==2 and ni==3*shape['triangles'] and n==shape['vertices']
    assert len(data)==16+n*36+ni*4
    v=np.frombuffer(data,LAYOUT,n,16)
    idx=np.frombuffer(data,'<u4',ni,16+n*36).reshape(-1,3)
    assert idx.max()<n and sum(s['indices'] for s in shape['materials'])==ni
    assert np.isfinite(v['pos']).all() and np.allclose(np.linalg.norm(v['normal'],axis=1),1,atol=1e-5)
    assert v['uv'].min()>=0 and v['uv'].max()<=1
    a,b,c=v['pos'][idx].transpose(1,0,2)
    cross=np.cross(b-a,c-a)
    facing=np.sum(cross*v['normal'][idx].mean(1),axis=1)
    assert facing.min()>0,('winding',np.count_nonzero(facing<=0),facing.min())
    p=v['pos']
    assert np.allclose(p.min(0),shape['low']) and np.allclose(p.max(0),shape['high'])
    assert p[:,1].min()<=-.175 and 9.9<p[:,1].max()<10.65
    assert np.abs(p[:,[0,2]]).max()<2.94
    eye=np.array([-1144.234585,38.719008,-146.125433])
    f=unit(np.array([-1144.835928,38.910945,-167.572353])-eye)
    right=unit(np.cross(f,UP))
    view=(p+PIVOT-eye)@np.array([right,-np.cross(right,f),f]).T
    screen=np.array([800,450])+450/math.tan(math.radians(15.7))*view[:,:2]/view[:,2:]
    stem=screen[(p[:,1]>.25)&(p[:,1]<2.45)]
    low=screen[idx[shape['materials'][0]['indices']//3:].ravel(),1].max()
    print('Stem px',stem[:,0].min(),stem[:,0].max(),'lowest spray px',low)
    assert 1150<stem[:,0].min()<1175 and 1220<stem[:,0].max()<1247 and 200<low<380
    print('Bounds',p.min(0),p.max(0),'vertices',n,'triangles',ni//3)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=ROOT)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    rng.seed(274846201)
    check_source(args.source)
    v,ids,split=geometry()
    data=struct.pack('<4sIII',b'TVD1',len(v),ids.size,2)+v.tobytes()+ids.tobytes()
    shape=dict(file='N2-birch.bytes',vertices=len(v),triangles=len(ids),
               low=v['pos'].min(0).tolist(),high=v['pos'].max(0).tolist(),materials=[
        dict(name='N2 bark',indices=split,rough=.87,albedo='N2-bark.bytes',normal='N2-normal.bytes'),
        dict(name='N2 sprays',indices=ids.size-split,both=True,leaf=True,rough=.78,
             cutoff=.31,albedo='N2-sprays.bytes')])
    inspect(data,shape)
    files={OUT/'N2-birch.json':(json.dumps(shape,indent=1)+'\n').encode(),OUT/shape['file']:data}
    for name,picture in zip(('bark','normal','sprays'),(*bark(),leaves())):
        files[OUT/'Textures'/('N2-'+name+'.bytes')]=encode(picture)
    for path,content in files.items():
        if args.check:
            assert path.read_bytes()==content,('cache drift',path)
        else:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(content)
    for path in [*files,ROOT/'Assets/Scripts/Tavda/TavdaN2Birch.cs']:
        meta=Path(str(path)+'.meta')
        if args.check:
            assert meta.exists(),path
        elif not meta.exists():
            uid=uuid.uuid5(uuid.NAMESPACE_URL,'tavda/'+path.relative_to(ROOT).as_posix()).hex
            importer='MonoImporter' if path.suffix=='.cs' else 'DefaultImporter'
            body=f'fileFormatVersion: 2\nguid: {uid}\n{importer}:\n  externalObjects: {{}}\n'
            if importer=='MonoImporter':
                body+='  serializedVersion: 2\n  defaultReferences: []\n  executionOrder: 0\n  icon: {instanceID: 0}\n'
            meta.write_bytes(body.encode())
    print('N2 masks and geometry OK. Cache bytes',sum(map(len,files.values())))


if __name__=='__main__':
    main()
