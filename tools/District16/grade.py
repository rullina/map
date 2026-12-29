"""Derive a continuous lighting field from the welded walk triangles, in metres.

Never write a height, a mesh or a collider. Row 0 is north. Sample as RGHalf
using (world.xz - min + halfStep)/(span + step), UV y increases south.
"""
from pathlib import Path
import argparse, json, math, struct, sys, hashlib
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "District15"))
from field_grid import corner, strips
from common import ROOT, QUARTERS, STREAM, save, sha

DEST = STREAM / 'textures' / 'grade.bytes'
REPORT = ROOT / 'docs/District16/grade.json'
STEP = 2.
SIGMA = 5.

def sample(xz, faces, height, lo, hi, cut=None):
    """Rasterize the authoritative piecewise linear surface at level spacings."""
    width, depth = np.rint((hi-lo)/STEP).astype(int) + 1
    surface = np.full((depth,width),np.nan)
    hits = 0
    mismatch = 0.
    g = (xz-lo)/STEP
    for f in faces:
        tri = g[f]
        l,t = np.maximum(0,np.ceil(tri.min(axis=0)-1e-7).astype(int))
        r,b = np.minimum([width-1,depth-1],np.floor(tri.max(axis=0)+1e-7).astype(int))
        if l>r or t>b:
            continue
        a, c = tri[1:] - tri[0]
        det = a[0]*c[1]-a[1]*c[0]
        if abs(det)<1e-14:
            raise ValueError('Degenerate walk surface')
        dx = np.arange(l,r+1)-tri[0,0]
        dz = np.arange(t,b+1)[:,None]-tri[0,1]
        u,v = (dx*c[1]-dz*c[0])/det,(a[0]*dz-a[1]*dx)/det
        ok = (u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)
        y0,y1,y2 = height[f]
        h = y0+u*(y1-y0)+v*(y2-y0)
        block = surface[t:b+1,l:r+1]
        duplicate = ok & np.isfinite(block)
        if duplicate.any():
            mismatch=max(mismatch,float(np.max(np.abs(block[duplicate]-h[duplicate]))))
            hits+=int(duplicate.sum())
        block[ok]=h[ok]
    expected = np.ones_like(surface, dtype=bool)
    if cut:
        row, col = cut
        expected[row:, :col] = False
    if not np.array_equal(~np.isnan(surface), expected):
        raise ValueError('Walk coverage differs from the district footprint')
    if not np.isfinite(surface[expected]).all() or mismatch>.001:
        raise ValueError((np.isnan(surface).sum(),mismatch))
    return surface,hits,mismatch

def slopes(h, cut):
    # Use the original one-sided derivative only on exposed edges.
    result = np.zeros(h.shape + (2,))
    for axis in (0, 1):
        for region in strips(axis, cut):
            result[region][..., 1-axis] = -np.gradient(h[region], STEP, axis=axis)
    return blur(result, cut)

def blur(m, cut=None):
    radius=math.ceil(3*SIGMA/STEP)
    k=np.exp(-.5*(np.arange(-radius,radius+1)*STEP/SIGMA)**2)
    k/=k.sum()
    for axis in (0,1):
        pad=[(0,0)]*m.ndim
        pad[axis]=(radius,radius)
        for region in strips(axis, cut):
            view=m[region]
            p=np.pad(view,pad,mode='edge')
            view[:]=sum(weight*p.take(np.arange(view.shape[axis])+i,axis=axis) for i,weight in enumerate(k))
    return m

def build():
    manifest=QUARTERS/'district.json'
    doc=json.loads(manifest.read_bytes())
    xyz=np.array(doc['walk_vertices'],dtype='f8')+doc['origin_world']
    idx=np.array(doc['walk_triangles']).reshape(-1,3)
    xz=xyz[:,[0,2]]
    lo,hi=xz.min(axis=0),xz.max(axis=0)
    if not np.allclose((hi-lo)%STEP,0): raise ValueError('Grid dimensions')
    cut=corner(doc['cells'],lo,hi,STEP,True)
    h,hits,gap=sample(xz,idx,xyz[:,1],lo,hi,cut)
    # Positive x slope points the normal west, positive z slope points it north.
    gradient=slopes(h,cut)
    v=gradient.astype('<f2')
    if not np.isfinite(v).all(): raise ValueError('Lighting gradients must be finite')
    z,x=h.shape
    payload=struct.pack('<4sIIfff',b'TNG1',x,z,*lo,STEP)+v.tobytes()
    diff=np.max(np.linalg.norm(gradient-v.astype('f8'),axis=2))
    # Test two independent tile-local positions on every shared border. Sample
    # in the same order as the shader, including float conversion at world scale.
    def directions(xz):
        pt=np.clip((xz.astype('f4')-lo.astype('f4'))/STEP,[0,0],[x-1,z-1])
        i=np.minimum(np.floor(pt).astype(int),[x-2,z-2])
        tx,tz=(pt-i).T
        a,b=i.T
        n=(v[b,a]*(1-tx[:,None])+v[b,a+1]*tx[:,None])*(1-tz[:,None])+(v[b+1,a]*(1-tx[:,None])+v[b+1,a+1]*tx[:,None])*tz[:,None]
        n=np.column_stack((n[:,0],np.ones(len(n)),n[:,1]))
        return n/np.linalg.norm(n,axis=1,keepdims=True)
    boundaries={}
    for key in doc['cells']:
        manifest_cell=json.loads((QUARTERS/(key.lower()+'_override.json')).read_bytes())
        box=manifest_cell['bounds']
        p=np.array([box['min_x'],box['min_z']])
        q=np.array([box['max_x'],box['max_z']])
        origin=next(r['origin_world'] for r in manifest_cell['modules'] if r['cache']==key.lower()+'_ground.bytes')
        boundaries[key]=(p,q,np.asarray(origin,dtype='f4')[[0,2]])
    tests=[]
    for k,(a,b,o) in boundaries.items():
        for j,(c,d,u) in boundaries.items():
            m,n=np.maximum(a,c),np.minimum(b,d)
            if k>=j or (m>n).any() or sum(n-m)!=300: continue
            points=np.linspace(m,n,1201)
            f=directions((points-o).astype('f4')+o)
            g=directions((points-u).astype('f4')+u)
            error=float(np.max(np.rad2deg(np.arccos(np.clip((f*g).sum(axis=1),-1,1)))))
            if error>.1: raise AssertionError((k,j,error))
            tests.append([k,j,round(error,8)])
    assert len(tests)==38+int(cut is not None)
    if cut:
        assert any(t[:2]==['Q32','Q33'] for t in tests)
    # Analytic slopes validate sign, scale, both axes, and constant regions.
    for a,b in [(0.,0.),(-.12,.16),(.075,-.027)]:
        y=np.add.outer(np.arange(40)*b,np.arange(30)*a)*STEP
        z0,x0=np.gradient(y,STEP)
        assert np.max(abs(blur(-np.stack((x0,z0),axis=2))+[a,b]))<1e-12
    report=dict(source=sha(manifest),cache=hashlib.sha256(payload).hexdigest(),bounds=[*lo,*hi],samples=[x,z],
                walk_vertices=len(xyz),walk_faces=len(idx),shared_samples=hits,max_shared_delta_m=gap,
                filtered_normal_sigma_m=SIGMA,step_m=STEP,quantization_error=float(diff),height_range=[np.nanmin(h),np.nanmax(h)],
                max_filtered_grade=float(np.linalg.norm(gradient,axis=2).max()),max_border_angle_degrees=max(t[2] for t in tests),
                samples_per_border=1201,borders=tests)
    return payload,report

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    data,report=build()
    if args.check:
        assert DEST.read_bytes()==data
        assert json.loads(REPORT.read_bytes())==report
    else:
        save(DEST,data)
        save(REPORT,report)
    print('Lighting gradient',report['samples'],'borders',len(report['borders']),'max angle',report['max_border_angle_degrees'],'peak grade',report['max_filtered_grade'])
if __name__=='__main__':main()
