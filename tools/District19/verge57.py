"""Generate the provisional June 2024 frontage detail seen only in the 57 Kirova inspection.

Bake with numpy 2.3.5, Pillow 13 and shapely 2.2. Use --check for a read-only replay.
All artwork is original. The random seed controls the appearance of a continuous
grass margin and sand, never an inventory of individual plants or a measured survey.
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
import shapely as sh

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'Assets/StreamingAssets/Details'
BASE = 'K57-verge'
PIVOT = np.array([-1141.26568555,36.480945038186526,-170.42457445])
VERTEX = np.dtype([('p','<3f4'),('n','<3f4'),('rgb','4u1'),('uv','<2f4')])
rng = random.Random(1593141443)
r = rng.uniform


def unit(x):
    return x/np.linalg.norm(x)


def checked(path, digest):
    b = path.read_bytes()
    if path.suffix=='.json':
        b=b.replace(b'\r\n',b'\n')
    if hashlib.sha256(b).hexdigest()!=digest:
        raise ValueError(f'Review the 57 Kirova placement against {path}')
    return b


class Surface:
    """Interpolate only within the actual visible triangle under each vertex."""
    def __init__(self,p,y):
        a,b,c = p.transpose(1,0,2)
        edges = np.stack((b-a,c-a),1)
        ok = np.abs(np.linalg.det(edges))>1e-9
        self.area = sh.union_all(sh.polygons(p[ok]))
        self.a = a[ok]
        self.inv = np.linalg.inv(edges[ok])
        self.y = y[ok]

    def heights(self,points):
        uv = np.einsum('nki,kij->nkj',points[:,None,:]-self.a,self.inv)
        w = np.concatenate((1-uv.sum(2,keepdims=True),uv),2)
        which = w.min(2).argmax(1)
        weights = w[np.arange(len(points)),which]
        assert weights.min()>-1e-5, 'Vertex outside its source triangle'
        return (weights*self.y[which]).sum(1)


def frame(source):
    sys.path.insert(0,str(source/'tools/District15'))
    from probe import load_part
    stream=source/'Assets/StreamingAssets'
    reg=json.loads(checked(source/'docs/District18/registration.json',
        'f8c1c0b1b4496c684158967d220766ffa691bf7e05d837d9503159b4da937471'))
    assert np.allclose(reg['origin_model'],PIVOT,rtol=0,atol=1e-7)
    # Local U increases along the wall to the east. D increases toward Kirova.
    basis=np.array(reg['basis_xz'])*[[1,1],[-1,-1]]
    assert np.allclose(basis@basis.T,np.eye(2)) and np.linalg.det(basis)>0
    ground=stream/'quarters/q02_ground.bytes'
    checked(ground,reg['ground_sha256'])
    verts,groups=load_part(ground)
    surfaces={}
    for name,_,idx in groups:
        if name not in ('terrain_grass','road_shoulder','paving_asphalt'):
            continue
        xyz=verts[idx,:3]+reg['origin_ground']-PIVOT
        plan=xyz[:,:,[0,2]]@basis.T
        inside=((plan.max(1)>[-11,7]) & (plan.min(1)<[5,18])).all(1)
        surfaces[name]=Surface(plan[inside],xyz[inside,:,1])
    parcel=next(o for o in json.loads((stream/'Details/parcels.json').read_bytes())['objects']
                if o['id']=='Q02-274846201')
    assert parcel['epoch']=='2024-06' and np.allclose(parcel['world_xyz'],PIVOT,rtol=0,atol=1e-7)
    for key,digest in [('glb','aea5a80b7b1ad17f4ad86b536d4392fcf03f14d444e26de48377e42ce8106065'),
                       ('collision','46534ea0784bd254dae09953a6bd1080391ee2d4b4514a4def2599587f5a1f5b')]:
        row=parcel[key]
        data=checked(stream/'Details'/row['file'],digest)
        n=row['vertices']
        v=np.ndarray((n,3),'<f4',data,16,(36,4)).astype(float)
        idx=np.frombuffer(data,'<u4',offset=16+36*n)
        start=0
        for mat in row['materials']:
            name=mat['name']
            ids=idx[start:start+mat['indices']].reshape(-1,3)
            start+=mat['indices']
            if name not in ('Collision','K57 Lawn','K57 Apron','K57 Loam','K57 Leaf'):
                continue
            xyz=v[ids]
            plan=xyz[:,:,[0,2]]@basis.T
            if name=='K57 Leaf':
                hedge=sh.convex_hull(sh.multipoints(plan.reshape(-1,2)))
            else:
                surfaces[name]=Surface(plan,xyz[:,:,1])
        assert start==len(idx)
    # Limit the open band to the log-house frontage. Stay west of the 59 pier,
    # clear of the wicket return, and outside the entire H24 crown projection.
    along=sh.Polygon([(-4.30,7.35),(4.30,7.35),(4.30,17.5),(-5.32,17.5),(-5.32,9.2)])
    apron=surfaces['K57 Apron'].area
    excluded=sh.union_all([surfaces[k].area for k in ('Collision','K57 Loam','paving_asphalt')])
    strip=along.difference(sh.union_all([hedge.buffer(.045),excluded.buffer(.06),apron.buffer(.05)]))
    # The green tongue is a separate visible surface 23 mm above district grade.
    tongue=surfaces['K57 Lawn'].area.intersection(sh.box(-9,8,-7.9,14.25)).difference(excluded.buffer(.045))
    zones={'verge':('terrain_grass',strip),'sand':('road_shoulder',strip),'middle':('K57 Lawn',tongue)}
    for label,(src,shape) in zones.items():
        mask=shape.intersection(surfaces[src].area).buffer(-.012)
        assert mask.area>1 and mask.disjoint(excluded)
        if label!='middle': assert mask.disjoint(apron)
        sh.prepare(mask)
        zones[label]=(surfaces[src],mask)
    return basis,zones,excluded,parcel


def atlas():
    """Sixteen unique silhouettes in a 4 × 4 atlas, each rooted on its lower edge."""
    image=Image.new('RGBA',(2048,2048),(100,129,48,0))
    for tile in range(16):
        panel=Image.new('RGBA',(512,512),(98,115,36,0))
        draw=ImageDraw.Draw(panel)

        def stroke(x,y,end,bow,width,color):
            # Quadratic blade with a sharp taper and a folded, lighter margin.
            tip=np.array(end)
            start=np.array([x,y])
            t=np.linspace(0,1,13)[:,None]
            arc=(1-t)*start+t*tip+4*t*(1-t)*bow
            tangent=np.gradient(arc,axis=0)
            offset=tangent[:,::-1]*[-1,1]/np.linalg.norm(tangent,axis=1)[:,None]*width*(1-t**1.6)
            for sign,tint in ((1,1),(-1,.81)):
                draw.polygon([tuple(p) for p in np.vstack([arc,(arc+offset*sign)[::-1]])],
                             tuple(int(min(c*tint,255)) for c in color))
        short=tile<6
        seed=10<=tile<14
        flower=tile>=14
        palette=[(89,128,37),(151,166,49),(135,155,55),(108,138,37),(75,117,42),(188,173,91)]
        if tile in (3,7,11): palette.extend([(167,155,65),(178,169,96)])
        breeze=r(-43,43)
        for k in range(52 if short else 45):
            x=r(97,415)
            extent=r(.38,1)**1.35*(1-.35*abs(x-256)/159)
            h=extent*(r(340,455) if not seed and not flower else r(162,304))
            dx=r(-135,135)+(x-256)*.35+breeze
            dx=max(15-x,min(496-x,dx))
            tone=r(.83,1.20)
            color=np.array(rng.choice(palette))*tone
            stroke(x,518,(x+dx,516-h),[-dx*.24,-abs(dx)*r(.16,.47)],r(3,9) if short else r(2.7,6.8),color)
        if seed or flower:
            for k in range(rng.randrange(2,6) if seed else tile-12):
                x0=r(98,414)
                x=x0+r(-67,67)
                y=r(84,198)
                draw.line([(x0,514),((x+x0)*.5+9,(514+y)*.5),(x,y)],(149,159,79),5)
                if seed:
                    swing=r(-24,24)
                    for n in range(10):
                        d=n/10
                        u=x+swing*d
                        v=y-60*d
                        side=1 if n%2 else -1
                        draw.line([(u,v),(u+side*(1-d*.55)*r(8,16),v-r(16,25))],
                                  (207,195,131) if n%3 else (228,220,178),rng.randrange(3,7))
                    draw.line([(x,y),(x+swing,y-61)],(186,175,112),4)
                else:
                    size=r(21,30)
                    aspect=r(.47,.86)
                    for n in range(16):
                        a=(n+r(-.2,.2))*math.pi/8
                        cx=x+size*math.cos(a)*.65
                        cy=y+size*math.sin(a)*aspect*.65
                        rad=size*r(.24,.52)
                        draw.ellipse((cx-rad,cy-rad*aspect,cx+rad,cy+rad*aspect),
                                     rng.choice([(232,228,204),(246,240,209),(215,213,179)]))
                    draw.ellipse((x-7,y-5,x+7,y+5),(221,183,71))
        image.paste(panel,(tile%4*512,(3-tile//4)*512))
    rgba=np.array(image.resize((1024,1024),Image.Resampling.LANCZOS))
    rgba[rgba[:,:,3]<7,:3]=(108,136,52)
    b=io.BytesIO()
    Image.fromarray(rgba).save(b,format='PNG',compress_level=7)
    return b.getvalue()


def geometry(basis,zones):
    verts,grass,grit=[],[],[]
    checks=[]

    def add(p,y,n,color,uv):
        x,z=p@basis
        verts.append(((x,y,z),n,(*np.clip(color,0,255).astype('u1'),255),uv))

    def direction(a):
        return np.array([math.cos(a),math.sin(a)])

    def noise(x,d):
        return (math.sin(x*1.9+d*.84)+math.cos(d*3.6-x*2.1)*.57+
                math.sin(x*4.3+d*5.7)*.38+math.cos(x*10-d*6)*.26)*.46

    def card(p,a,w,h,tile,label):
        ground,mask=zones[label]
        side=direction(a)*w*.5
        drift=direction(a+1.57)*h*r(-.18,.21)
        plan=np.array([p+side*i+drift*t*t for t in (0,.54,1) for i in (-1,1)])
        if not mask.contains(sh.convex_hull(sh.multipoints(plan))):return
        bottom=ground.heights(plan[:2])
        across=side@basis
        normal=unit(np.array([-across[1],0,across[0]]))
        tint=np.array([r(219,254),r(234,254),r(197,251)])*r(.90,1.03)
        if tile>=10:tint=np.array([249,250,240])
        k=len(verts)
        for j,t in enumerate((0,.54,1)):
            n=unit(normal+np.array([0,t*.20,0]))
            for i in (0,1):
                add(plan[2*j+i],bottom[i]+h*t-.004,n,tint*(.64+.36*min(t*1.6,1)),
                    ((tile%4+.015+.97*i)/4,(tile//4+.985*t)/4))
        grass.extend([(k+i,k+i+1,k+i+2) for i in (0,2)])
        grass.extend([(k+i+1,k+i+3,k+i+2) for i in (0,2)])
        checks.append((label,k,6,tile))

    def clipped(x):
        return min(1,max(0,x))

    for _ in range(1880):
        x,d=r(-5.32,4.30),r(7.35,16.78)
        if not sh.contains_xy(zones['verge'][1],x,d):continue
        field=noise(x,d)
        margin=16.27-.054*x-d
        tall=clipped((10.45-d+field*1.2)/2.1)*clipped((x+4.53)*2.5)
        worn=clipped((1.95-margin-.7*field)/1.8)
        eastern=clipped((4.32-x)*.71+.14*field)
        feather=eastern*(1-.62*worn)
        if rng.random()>feather*(.66+.42*tall+.49*field):continue
        p=np.array([x,d])
        vitality=clipped(.59+.29*field+.24*tall-.39*worn)
        h=(r(.068,.186)*(.46+vitality)+tall*r(.119,.288))*(.42+.58*eastern)
        if worn>.4:h=min(h,.15)
        a=r(0,math.tau)
        seed=rng.random()<(.038+.14*tall)*(1-worn)
        bloom=(not seed and worn<.64 and 8.3<d<15.65 and rng.random()<.023)
        tile=rng.randrange(6,10) if h>.205 else rng.randrange(6)
        w=min(.42,r(.87,1.4)*h+.044)
        card(p,a,w,h,tile,'verge')
        if seed or bloom:
            size=r(.19,.255) if bloom else min(.58,h*r(1.18,1.64))
            card(p,a+r(.56,2.1),size*.85,size,rng.randrange(14,16) if bloom else rng.randrange(10,14),'verge')
        elif rng.random()<.36+.37*tall:
            card(p+direction(a)*r(-.05,.05),a+r(.86,2.3),w*r(.63,.98),h*r(.65,1),rng.randrange(10),'verge')

    # Short, isolated tufts follow the existing modelled tongue between the tyre tracks.
    for _ in range(169):
        x,d=r(-8.72,-7.99),r(8.1,14.22)
        if sh.contains_xy(zones['middle'][1],x,d):
            card(np.array([x,d]),r(0,math.tau),r(.086,.175),r(.049,.119),rng.randrange(6),'middle')

    # Embedded, low irregular fragments give the sand a profile at grazing angles.
    # Each rim sits below grade. Nothing bridges onto a neighbouring surface.
    for _ in range(108):
        a=r(-5.22,4.25)
        d=16.27-a*.054+r(-1.15,.68)
        for _ in range(rng.randrange(4,14)):
            p=np.array([a+r(-.41,.41),d+r(-.165,.165)])
            label='sand' if sh.contains_xy(zones['sand'][1],*p) else 'verge'
            ground,mask=zones[label]
            radius=.009+.042*rng.random()**2
            if label=='verge':radius*=1.29
            if p[0]>3.2:radius*=max(.49,4.2-p[0])
            start=r(0,math.tau)
            rim=np.array([p+direction(start+i*math.tau/5)*radius*r(.65,1.21) for i in range(5)])
            if not mask.contains(sh.convex_hull(sh.multipoints(rim))):continue
            ys=ground.heights(np.vstack((p,rim)))
            tint=rng.choice([(173,145,113),(144,124,95),(166,151,126),(104,88,63)])
            if label=='verge':tint=(126,102,70)
            tint=np.array(tint)*r(.78,1.12)
            k=len(verts)
            add(p,ys[0]+radius*r(.19,.42),[0,1,0],tint,(.5,.5))
            for i,q in enumerate(rim):
                x,z=unit((q-p)@basis)
                add(q,ys[i+1]-.002,unit(np.array([x*.55,1,z*.55])),tint*r(.64,.96),(.5,.5))
                grit.append((k,k+1+(i+1)%5,k+1+i))
            checks.append((label,k,6,-1))
    return np.array(verts,dtype=VERTEX),np.array(grass+grit,'<u4'),3*len(grass),checks


def validate(v,ix,checks,basis,zones,excluded,parcel):
    assert len(v)<28000 and len(ix)<20000
    assert np.isfinite(v['p']).all() and np.allclose(np.linalg.norm(v['n'],axis=1),1,atol=1e-5)
    assert ix.max()<len(v) and v['uv'].min()>=0 and v['uv'].max()<=1
    a,b,c=v['p'][ix].transpose(1,0,2)
    dot=(np.cross(b-a,c-a)*v['n'][ix].mean(1)).sum(1)
    assert dot.min()>0
    plan=v['p'][:,[0,2]]@basis.T
    footprint=sh.convex_hull(sh.multipoints(plan[ix]))
    assert not sh.intersects(footprint,excluded).any()
    roots=[]
    high=[]
    for label,(surface,mask) in zones.items():
        here=[(k,n,tile) for name,k,n,tile in checks if label==name]
        print(label,'eligible m2',round(mask.area,3),'cards',sum(tile>=0 for _,_,tile in here),
              'clasts',sum(tile<0 for _,_,tile in here))
        for k,n,tile in here:
            points=plan[k:k+n]
            assert mask.contains(sh.convex_hull(sh.multipoints(points)))
            relative=v['p'][k:k+n,1]-surface.heights(points)
            if tile>=0:
                roots.extend(relative[:2])
                high.append(relative.max())
                assert np.allclose(relative[:2],-.004,atol=.0001) and relative[2:].min()>.01
            else:
                assert relative[0]>.001 and np.allclose(relative[1:],-.002,atol=.0001)
    print('Grass base range',min(roots),max(roots),'tips',min(high),max(high),
          'seed cards',sum(10<=t<14 for *_,t in checks),'flower cards',sum(t>=14 for *_,t in checks))
    eye=np.array(parcel['front_eye'])
    f=unit(parcel['target']-eye)
    right=unit(np.cross(f,[0,1,0]))
    view=(v['p']+PIVOT-eye)@np.array([right,-np.cross(right,f),f]).T
    screen=np.array([800,450])+450/math.tan(math.radians(15.7))*view[:,:2]/view[:,2:]
    assert view[:,2].min()>0 and screen[:,1].min()>590
    print('Projected screen Y',screen[:,1].min(),screen[:,1].max(),
          'local bounds',plan.min(0),plan.max(0))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=ROOT)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    rng.seed(1593141443)
    basis,zones,excluded,parcel=frame(args.source)
    v,ix,split,checks=geometry(basis,zones)
    validate(v,ix,checks,basis,zones,excluded,parcel)
    data=struct.pack('<4sIII',b'TVD1',len(v),ix.size,2)+v.tobytes()+ix.tobytes()
    assert len(data)==16+36*len(v)+ix.size*4
    shape=dict(file=BASE+'.bytes',vertices=len(v),triangles=len(ix),
               low=v['p'].min(0).tolist(),high=v['p'].max(0).tolist(),materials=[
        dict(name='K57 verge June study',indices=split,rough=.86,both=True,leaf=True,
             cutoff=.30,albedo=BASE+'-grass.bytes'),
        dict(name='K57 margin grit',indices=ix.size-split,rough=.96)])
    files={OUT/(BASE+'.json'):(json.dumps(shape,indent=1)+'\n').encode(),
           OUT/shape['file']:data, OUT/'Textures'/shape['materials'][0]['albedo']:atlas()}
    for path,content in files.items():
        if args.check:
            assert path.read_bytes()==content,('cache drift',path)
        else:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(content)
    for path in [*files,ROOT/'Assets/Scripts/Tavda/TavdaVerge57.cs']:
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
    print('Vertices',len(v),'triangles',len(ix),'cache bytes',sum(map(len,files.values())))


if __name__=='__main__':
    main()
