"""Compare both gate states and opposite plate with the original and residual colliders."""
import numpy as np
from residual import solid, PIVOT, R, STRIP
from ground import nearby


def hits(tri, start, end):
    """Two-sided segment/triangle contacts, measured from start."""
    vec = np.subtract(end,start)
    a,b,c = tri.transpose(1,0,2)
    e,f = b-a,c-a
    p = np.cross(vec,f)
    dot = lambda x,y: (x*y).sum(1)
    det = dot(e,p)
    ok = abs(det)>1e-10
    det[~ok]=1.
    offset = start-a
    u = dot(offset,p)/det
    q = np.cross(offset,e)
    v = dot(q,vec)/det
    t = dot(q,f)/det
    return np.sort(t[ok & (u>=-1e-8) & (v>=-1e-8) & (u+v<=1+1e-8) & (t>=0) & (t<=1)])


def contacts(base, folder, parts, collision, visual):
    from probe import load_part
    q = base/'Assets/StreamingAssets/quarters'
    before,after = [],[]
    for k,rec in parts.items():
        for path,dst in [(q.parent/'Details'/k if k==STRIP else q/k,before), (folder/rec['file'],after)]:
            v, groups = load_part(path)
            for name,_,idx in groups:
                if solid(name):
                    dst.append(nearby(v[idx,:3].astype(float)+rec['origin']))
    before,after = np.vstack(before),np.vstack(after)
    closed = np.vstack(list(collision.values()))
    opened = np.vstack([t for k,t in collision.items() if k not in ('F02','F03')])
    world = lambda x,y,z: np.array([x,y,z]) @ R + PIVOT
    ray = lambda x,y: (world(x,y,-13.5),world(x,y,-8.5))
    probes = dict(vegetation=vegetation(q,folder/parts[STRIP]["file"]))
    for name,x in [('left',-10.9),('right',-9.),('wicket',-7.45)]:
        a,b = ray(x,.93)
        assert len(hits(before,a,b)) and not len(hits(after,a,b))
        assert not len(hits(opened,a,b)) and len(hits(closed,a,b))
        probes[name] = dict(start=a.tolist(),end=b.tolist(),proxy_first=(a+hits(before,a,b)[0]*(b-a)).tolist(),
                            new_first=(a+hits(closed,a,b)[0]*(b-a)).tolist())
    count = 0
    for x in np.r_[np.linspace(-11.81,-10.04,19),np.linspace(-9.92,-8.15,19),np.linspace(-7.89,-6.85,19)]:
        for y in (.26,.93,1.24):
            a,b = ray(x,y)
            assert not len(hits(after,a,b)) and not len(hits(opened,a,b)) and len(hits(closed,a,b))
            count+=1
    for x in (-19.8,9.29):
        side = 1 if x<0 else -1
        for shift in (.1,.6,1.):
            assert len(hits(after,*ray(x-side*shift,.48)))
        assert len(hits(collision['F04'],*ray(x,.48)))
        z = -11.28 if x<0 else -10.793
        assert len(hits(after,world(x-.15,.48,z),world(x+.15,.48,z)))>=2
    probes['aperture_clear_without_leaves_and_blocked_closed'] = count
    for key, x, z in [('50',-1142.075,-251.19),('31',-1138.015,-288.6275),('roof',PIVOT[0],PIVOT[2])]:
        a,b = np.array([x,50.,z]),np.array([x,35.,z])
        old, kept = hits(before,a,b),hits(after,a,b)
        if key=='31':
            assert len(old)>0 and np.array_equal(old,kept)
        elif key=='50':
            assert len(old)>0 and not len(kept)
        else:
            assert not len(kept)
        probes[key] = dict(start=a.tolist(),end=b.tolist(),
                           first_y={k:(float(50.-15.*v[0]) if len(v) else None)
                                    for k,v in [('before',old),('residual',kept),('new_solid',hits(closed,a,b)),
                                                ('new_visual',hits(np.vstack(list(visual.values())),a,b))]})
    return probes


def vegetation(q, path):
    from probe import load_part
    probes = {}
    for k,x,z,materials,cut in [
        (142,-1141.795,-259.308,['bark_trunk','foliage_dark'],True),
        (345,-1151.618,-259.641,['bush_green'],True),
        (241,-1155.203,-257.532,['bark_trunk','foliage_olive'],False),
        (287,-1151.045,-268.730,['bush_green'],False)]:
        for mat in materials:
            a,b = ([x-3,36.999,z],[x+3,36.999,z]) if mat=='bark_trunk' else ([x+.03,43.999,z],[x+.03,35.999,z])
            contacts = []
            for f in (q.parent/'Details'/STRIP,path):
                v,g = load_part(f)
                idx, = [i for name,_,i in g if name==mat]
                contacts.append(hits(v[idx,:3]+[-1219.,35.,-356.],a,b))
            before,after = contacts
            assert len(before) and (len(after)==0 if cut else np.array_equal(before,after))
            probes[f'{k}/{mat}'] = dict(start=a,end=b,before=len(before),after=len(after),
                                         first_world=(a+before[0]*np.subtract(b,a)).tolist())
    return probes
