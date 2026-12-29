"""Read-only regression checks. Run from the repository root after baking."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import zlib

import numpy as np

sys.path.append(str(Path.cwd()/'tools'/'District16'))
import grade
import verges
from field_grid import corner


def synthetic():
    # Two analytic rectangles. One missing triangle must still fail coverage.
    xz = np.array([(0,0),(24,0),(24,12),(0,12),(12,12),(12,24),(24,24)])
    y = 9 + xz @ [.09,-.04]
    faces = np.array([[0,1,2],[0,2,3],[4,2,6],[4,6,5]])
    cut = (7,6)
    def sample(f):
        return grade.sample(xz,f,y,np.zeros(2),np.full(2,24),cut)[0]
    h = sample(faces)
    assert np.isnan(h).sum() == 36
    for bad in (faces[:-1], np.vstack((faces,[3,4,5]))):
        try:
            sample(bad)
        except ValueError as exc:
            assert 'coverage' in str(exc)
        else:
            raise AssertionError('Bad footprint accepted')
    s = grade.slopes(h,cut)
    assert np.array_equal(s,grade.slopes(h,cut))
    assert np.max(abs(s[np.isfinite(h)] - [-.09,.04])) < 1e-12
    assert not s[np.isnan(h)].any()
    # Uniform coverage at exposed edges and a step crossing the joined edge.
    m = np.full((360,400),255,dtype='u1')
    m[260:,:210] = 0
    out = verges.blur(m.copy(),(260,210))
    assert (out[:261] == 255).all() and (out[:,209:] == 255).all()
    assert not out[261:,:209].any()
    m[260:] = 0
    out = verges.blur(m.copy(),(260,210))
    assert np.array_equal(out,verges.blur(m.copy(),(260,210)))
    assert (out[259,:208] == 255).all()
    assert 0 < out[260,300] < out[259,300] < 255


def inspect(path, report, key, magic, width, height, step):
    blob = path.read_bytes()
    assert hashlib.sha256(blob).hexdigest() == report[key]
    assert struct.unpack('<4sIIfff',blob[:24]) == (magic,width,height,-1969,-1106,step)
    if magic == b'TNG1':
        a = np.frombuffer(blob,offset=24,dtype='<f2').reshape(height,width,2)
        assert np.isfinite(a).all()
        assert not a[601:,:750].any()
    else:
        a = np.frombuffer(zlib.decompress(blob[24:],wbits=-15),dtype='u1').reshape(height,width)
        assert (a[2401:,:2999] == 128).all()
        if height == 3000:
            assert (a[2400:,3000:] != 128).any()
    check_uv(path.name,magic,width,height,step)


def check_uv(name, magic, width, height, step):
    # TavdaGround.Field transform in float32 followed by DistrictGround sampling.
    size = np.array([width,height],dtype='f4')
    lo = np.array([-1969,-1106],dtype='f4')
    bias = step/2 if magic == b'TNG1' else 0
    scale = size * step
    xy = np.array([lo,[-469,94],[-169,94],lo+scale-2*bias],dtype='f4')
    uv = xy*(1/scale)+(bias-lo)/scale
    error = np.max(abs(uv*size-(xy-lo+bias)/step))
    assert error < .001 and uv.min() >= -1e-6 and uv.max() <= 1.000001
    print(name, width, height, 'max UV error in texels',float(error))


def main():
    synthetic()
    cells = json.loads((grade.QUARTERS/'district.json').read_bytes())['cells']
    extended = 'Q32' in cells
    layout = cells if extended else cells + ['Q32']
    assert corner(layout,(-1969,-1106),(-169,394),2,True) == (601,750)
    assert corner(layout,(-1969,-1106),(-169,394),.5,False) == (2400,3000)
    if not extended:
        check_uv('Q32 layout',b'TNG1',901,751,2)
        check_uv('Q32 layout',b'TVG2',3600,3000,.5)
    g = json.loads(grade.REPORT.read_bytes())
    v = json.loads(verges.AUDIT.read_bytes())
    assert g['source'] == grade.sha(grade.QUARTERS/'district.json')
    assert len(g['borders']) == 38+extended
    if extended:
        assert any(b[:2] == ['Q32','Q33'] for b in g['borders'])
        assert v['source']['q32_ground.bytes'] == grade.sha(grade.QUARTERS/'q32_ground.bytes')
    inspect(grade.DEST,g,'cache',b'TNG1',901,601+150*extended,2)
    inspect(verges.PATH,v,'digest',b'TVG2',3600,2400+600*extended,.5)
    print('Passed synthetic corner, cache and UV checks for',len(cells),'cells')


if __name__ == '__main__':
    main()
