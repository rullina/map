"""Static longitudinal support of independent rigid disks on three Q17 trial profiles."""
from hashlib import sha256
import json
from math import dist, hypot, isfinite, sqrt
from mesh import START, END, FADE, envelope

NAMES = ['west_outer','between','west_inner']


def support(path, heights, x, radius):
    """Maximize y(u)+sqrt(R²-(u-x)²) on every segment of the unfolded XZ path."""
    if x-radius < path[0] or x+radius > path[-1]:
        raise ValueError('Insufficient ground beyond the profile')
    best = (-float('inf'),0.,0.)
    for a,b,y,z in zip(path,path[1:],heights,heights[1:]):
        if b < x-radius or a > x+radius:
            continue
        slope = (z-y)/(b-a)
        u = min(b, max(a, x+radius*slope/hypot(1,slope)))
        h = y+(u-a)*slope
        best = max(best, (h+sqrt(max(0.,radius**2-(u-x)**2)), u-x, h))
    return best


def check_mesh(mesh, data, depth):
    expected = dict(mode='offline_trial',revision=data['revision'],observed_depth_m=None,
                    depth_m=depth,fade_m=FADE,fade='smoothstep',columns=41,
                    centre_columns=[8,20,32],stations_m=list(range(START,END+1)))
    if any(mesh[k]!=v for k,v in expected.items()):
        raise ValueError('Mesh and scenario disagree')
    ids = mesh['indices']
    if len(ids)!=36*40*6 or len(mesh['base_y'])!=37*41 or len(mesh['xyz'])!=37*41:
        raise ValueError('Incomplete mesh')
    edges = set()
    for a,b,c in zip(ids[::3],ids[1::3],ids[2::3]):
        for u,v in ((a,b),(b,c),(c,a)):
            edges.add((min(u,v),max(u,v)))
    error = 0.
    for row,s in enumerate(mesh['stations_m']):
        for column, (x,z,_,y,_) in zip(mesh['centre_columns'],data['sections'][s-1]['centres']):
            i = row*41+column
            if row and (i-41,i) not in edges:
                raise ValueError('Missing longitudinal edge')
            if not all(map(isfinite,[mesh['base_y'][i],*mesh['xyz'][i]])):
                raise ValueError('Non-finite profile')
            h = y if column==20 else y-depth*envelope(s)
            error = max(error,abs(mesh['base_y'][i]-y),dist(mesh['xyz'][i],[x,h,z]))
    if error > 1e-7:
        raise ValueError('Wrong centreline heights or coordinates')
    return error


def simulate(sections_blob, mesh_blob, *, depth, radius):
    if not (isfinite(depth) and depth>=0 and isfinite(radius) and radius>0):
        raise ValueError('Specify a finite nonnegative depth and a positive finite radius')
    data = json.loads(sections_blob)
    rows = data['sections']
    if data['centre_order']!=NAMES or any(not s['trial_eligible'] for s in rows[START-1:END]):
        raise ValueError('Unexpected profile or interrupted trial')
    out = dict(revision=data['revision'], sections_sha256=sha256(sections_blob).hexdigest(), observed_depth_m=None,
               mode='offline_trial',depth_m=depth,radius_m=radius,fade_m=FADE,fade='smoothstep',
               model='Independent rigid disk on each XZ polyline unfolded by arc length. Linear between 1 m sections. No vehicle or tyre dynamics.',
               columns=['station_m','x','z','base_y','trial_y','base_centre_y','trial_centre_y',
                        'drop_m','base_contact_offset_m','trial_contact_offset_m','base_contact_y','trial_contact_y'],
               profiles={})
    out['mesh_max_error_m'] = check_mesh(json.loads(mesh_blob),data,depth)
    out['mesh_sha256'] = sha256(mesh_blob).hexdigest()
    for j,name in enumerate(NAMES):
        points = [r['centres'][j] for r in rows]
        path = [0.]
        for a,b in zip(points,points[1:]):
            path.append(path[-1]+dist(a[:2],b[:2]))
        base = [p[3] for p in points]
        trial = [y-(depth*envelope(i+1) if j!=1 else 0.) for i,y in enumerate(base)]
        samples = out['profiles'][name] = []
        for i in range(START-1, END):
            h0,u0,y0 = support(path,base,path[i],radius)
            h1,u1,y1 = support(path,trial,path[i],radius)
            values = [*points[i][:2],base[i],trial[i],h0,h1,h0-h1,u0,u1,y0,y1]
            samples.append([i+1]+[round(v,9) for v in values])
    return out
