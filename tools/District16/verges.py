"""Compute road and grass edge coverage from the actual Q01M triangles.

One channel stores the road minus grass coverage. Values affect material shading only.
The 50 cm filter grid adds no positional or height evidence.
"""
import math, json, sys, struct, zlib, hashlib, argparse
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "District15"))
from field_grid import corner, strips
from common import STREAM,QUARTERS,save,sha,ROOT
from probe import load_part

SCALE=2
PATH=STREAM/'textures'/'verges.bytes'
AUDIT=ROOT/'docs/District16/verges.json'
def raster(dst,tri):
    lo=np.maximum(0,np.ceil(tri.min(axis=0)-1e-5).astype(int))
    hi=np.minimum([dst.shape[1]-1,dst.shape[0]-1],np.floor(tri.max(axis=0)+1e-5).astype(int))
    if (hi<lo).any():return
    a,b=tri[1:]-tri[0]
    determinant=a[0]*b[1]-a[1]*b[0]
    if abs(determinant)<1e-10:return
    x0,y0=lo
    x1,y1=hi
    dx=np.arange(x0,x1+1)-tri[0,0]
    dy=np.arange(y0,y1+1)[:,None]-tri[0,1]
    u=(dx*b[1]-dy*b[0])/determinant
    v=(a[0]*dy-a[1]*dx)/determinant
    active=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6)
    dst[y0:y1+1,x0:x1+1][active]=255

def blur(data, cut=None):
    # Five-tap filter at both ends of the same world-space sequence, no per-cell padding.
    for axis in (0,1):
        for region in strips(axis, cut):
            blur_axis(data[region].swapaxes(0,axis))
    if cut:
        # Emulate Clamp at both exposed half-texel boundaries. Keep all
        # other unowned texels neutral. Share the diagonal guard texel.
        row,col=cut
        data[row,:col]=data[row-1,:col]
        data[row+1:,col-1]=data[row+1:,col]
        data[row,col-1]=(int(data[row-1,col-1])+int(data[row,col])+1)//2
    return data

def blur_axis(t):
    for i in range(0,len(t),256):
        a=max(i-4,0)
        b=min(i+256+4,len(t))
        block=t[a:b].astype('u2')
        if i>0:block[:4]=tail
        tail=block[-8:-4].copy()
        if i==0:block=np.pad(block,((4,0),(0,0)),mode='edge')
        if b==len(t):block=np.pad(block,((0,4),(0,0)),mode='edge')
        n=min(len(t)-i,256)
        t[i:i+n]=(sum(block[j:j+n]*w for j,w in enumerate([0,0,2,14,32,14,2,0,0]))+32)//64

def build():
    district=json.loads((QUARTERS/'district.json').read_bytes())
    xyz=np.array(district['walk_vertices'])+district['origin_world']
    xmin,zmin=xyz.min(axis=0)[[0,2]]
    xmax,zmax=xyz.max(axis=0)[[0,2]]
    w,h=int((xmax-xmin)*SCALE),int((zmax-zmin)*SCALE)
    cut=corner(district['cells'],(xmin,zmin),(xmax,zmax),1/SCALE,False)
    masks=np.zeros((h,w,2),dtype='u1')
    hashes={}
    for q in district['cells']:
        cells=json.loads((QUARTERS/(q.lower()+'_override.json')).read_bytes())
        for m in cells['modules']:
            f=m['cache']
            if not f.endswith('_ground.bytes') and f!='q01_roads_seams_nw.bytes':continue
            hashes[f]=sha(QUARTERS/f)
            v,groups=load_part(QUARTERS/f)
            p=(v[:,[0,2]].astype('f8')+np.array(m['origin_world'])[[0,2]]-[xmin,zmin])*SCALE-.5
            for key,col,faces in groups:
                if key in ('paving_asphalt','gravel_road','sand_road','unpaved_estimate','sidewalk_grey'): k=0
                elif key in ('terrain_grass','stadium_grass'): k=1
                else: continue
                for tri in p[faces]:raster(masks[:,:,k],tri)
    if cut:
        row,col=cut
        if 'q32_ground.bytes' not in hashes or masks[row:,:col].any() or not masks[row:,col:].any():
            raise ValueError('Invalid Q32 coverage')
    rawareas=np.count_nonzero(masks,axis=(0,1)).tolist()
    for k in range(2):blur(masks[:,:,k],cut)
    # Encode signed proximity. Neutral shoulders sit halfway between turf and pavement.
    raw=((256+masks[:,:,0].astype("i2")-masks[:,:,1])//2).astype("u1").tobytes()
    assert len(raw)<16*1024**2
    pack=zlib.compressobj(7,wbits=-15)
    blob=struct.pack('<4sIIfff',b'TVG2',w,h,xmin,zmin,1/SCALE)+pack.compress(raw)+pack.flush()
    assert zlib.decompress(blob[24:],wbits=-15)==raw
    return blob,dict(source=hashes,digest=hashlib.sha256(blob).hexdigest(),raw_coverage_px=rawareas,
                     grid=[w,h],metres_per_pixel=1/SCALE,materials=['road and path','grass'])
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    sample=np.zeros((721,87),'u1')
    sample[125:590,20:43]=255
    test=blur(sample.copy())
    assert np.all(test[140:570]==test[200])
    assert np.array_equal(test[124:129],test[586:591][::-1])
    data,output=build()
    if a.check:assert PATH.read_bytes()==data and json.loads(AUDIT.read_bytes())==output
    else:save(PATH,data);save(AUDIT,output)
    print(output['grid'],output['raw_coverage_px'],len(data),'bytes')
if __name__=='__main__':main()
