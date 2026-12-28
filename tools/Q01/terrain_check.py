"""Check actual float32 positions against the indexed walk mesh. Does not require Unity."""
import json,csv,struct,io
from pathlib import Path
import numpy as np
from shapely import STRtree,polygons,points
here=Path(__file__).resolve().parent
directory=here.parents[1]/'Assets/StreamingAssets/quarters'
cfg=json.loads((directory/'q01_override.json').read_text(encoding='utf8'))
vertices=(np.float32(cfg['walk_vertices'])+np.float32([-1219,35,-356])).astype(float)
ids=np.array(cfg['walk_triangles']).reshape(-1,3)
floor=vertices[ids]
edge,counts=np.unique(np.sort(np.concatenate([ids[:,[i,(i+1)%3]] for i in range(3)]),axis=1),axis=0,return_counts=True)
assert counts.max()==2
a,b=vertices[edge[counts==1]].transpose(1,0,2)
assert np.all(((a[:,0]==b[:,0])&np.isin(a[:,0],[-1369,-1069])) | ((a[:,2]==b[:,2])&np.isin(a[:,2],[-506,-206])))
tree=STRtree(polygons(floor[:,:,[0,2]]))
norm=np.cross(floor[:,1]-floor[:,0],floor[:,2]-floor[:,0])
assert np.all(norm[:,1]>0)
grad=-norm[:,[0,2]]/norm[:,1,None]
def sample(xz):
    i,j=tree.query(points(xz),predicate='intersects')
    assert len(np.unique(i))==len(xz),xz[np.setdiff1d(np.arange(len(xz)),i)][:4]
    y=np.empty(len(xz));y[i]=floor[j,0,1]+((xz[i]-floor[j,0,::2])*grad[j]).sum(axis=1)
    return y
print('Welded DEM | vertices',len(vertices),'triangles',len(floor),'open edges strictly at perimeter',len(a))
print('H min/max:',np.round(vertices[:,1].min()+44,3),np.round(vertices[:,1].max()+44,3),'max triangle grade %',round(np.linalg.norm(grad,axis=1).max()*100,3))
checks=[];walls=[];posts=[]
for spec in cfg['modules']:
    f=io.BytesIO((directory/spec['cache']).read_bytes())
    tag,rev,n,k=struct.unpack('<4siii',f.read(16))
    v=np.frombuffer(f.read(24*n),dtype='<f4').reshape(n,6)[:,:3]
    v=(v+np.float32(spec['origin_world'])).astype(float)
    for j in range(k):
        mat=f.read(f.read(1)[0]).decode()
        f.read(3);size=struct.unpack('<i',f.read(4))[0]
        tri=v[np.frombuffer(f.read(size*4),dtype='<i4').reshape(-1,3)]
        if mat in ('paving_asphalt','sidewalk_grey','sand_road','gravel_road','unpaved_estimate','stadium_grass','stadium_track_clay','road_shoulder','terrain_grass','yard_pale','yard_track','yard_olive','yard_edge','yard_green','yard_earth','yard_loam'):
            allp=np.concatenate([tri.reshape(-1,3),tri.mean(1),((tri+np.roll(tri,1,axis=1))/2).reshape(-1,3)])
            dy=allp[:,1]-sample(allp[:,::2])
            assert abs(dy).max()<.0003
            checks.extend(dy)
        elif mat in ('plinth_s1_grey','fence_wood','fence_steel','fence_grey','metal_fence_dark','bark_trunk','metal_pole','goal_white','porch_concrete'):
            # Sample the lower edge of vertical panels and solid posts in the local square.
            pairs=tri[np.ptp(tri[:,:,1],axis=1)>.62]
            pairs=pairs[np.arange(len(pairs))[:,None],np.argsort(pairs[:,:,1])[:,:2]]
            pairs=pairs[abs(pairs[:,0,1]-pairs[:,1,1])<.55]
            if mat=='metal_fence_dark':
                # Grounded posts have a square 10 or 18 cm cross-section.
                # Infill above bottom rails and 12 cm roof supports on the porch are separate.
                w=np.linalg.norm(pairs[:,0,::2]-pairs[:,1,::2],axis=1)
                pairs=pairs[(abs(w-.10)<.002)|(abs(w-.18)<.002)]
            q=(pairs[:,0:1]+(pairs[:,1:]-pairs[:,0:1])*np.arange(21)[None,:,None]/20).reshape(-1,3)
            q=q[(q[:,0]>=-1369)&(q[:,0]<=-1069)&(q[:,2]>=-506)&(q[:,2]<=-206)]
            if len(q):
                dy=q[:,1]-sample(q[:,::2])
                print(mat,len(dy),'max bottom vs ground',round(dy.max(),4),'above by >1cm',np.sum(dy>.01))
                assert dy.max()<.01
print('Visible surface vs floor | samples',len(checks),'max (mm)',round(max(abs(np.array(checks)))*1000,5))
for name in ('border_heights','seams'):
    rows=list(csv.reader((here.parents[1]/'docs/Q01'/(name+'.csv')).open(encoding='utf-8-sig')))[1:]
    x,z,y=(2,3,4) if name=='border_heights' else (4,5,8)
    dif=sample(np.array([[float(r[x]),float(r[z])] for r in rows]))-np.array([float(r[y]) for r in rows])
    print(name,len(rows),'max error (mm)',round(abs(dif).max()*1000,4))
    assert max(abs(dif))<.0003
