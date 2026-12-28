"""Test outward winding on the actual Unity cache, independently of stored normals."""
from collections import Counter, defaultdict
import numpy as np
from shapely.geometry import Point, Polygon


def vehicle_shells(faces):
    # Weld matching positions across submeshes (paint, glazing and underbody).
    vertices, indices = np.unique(np.asarray(faces).reshape(-1,3), axis=0, return_inverse=True)
    indices = indices.reshape(-1,3)
    adjacent = defaultdict(set)
    for i, tri in enumerate(indices):
        for v in tri:
            adjacent[v].add(i)
    remaining = set(range(len(faces)))
    count = 0
    while remaining:
        component = set()
        pending = {remaining.pop()}
        while pending:
            i = pending.pop()
            component.add(i)
            for v in indices[i]:
                pending.update(adjacent[v] & remaining)
                remaining.difference_update(adjacent[v])
        ids = indices[list(component)]
        xyz = vertices[ids]
        if np.ptp(xyz[:,:,2]) < 3:
            continue  # Wheel, hub or trim
        edges = Counter((a,b) for tri in ids for a,b in zip(tri,np.roll(tri,-1)))
        assert all(n==1 and edges[b,a]==1 for (a,b),n in edges.items()), 'Open or reversed car panel'
        a,b,c = (xyz-xyz.mean(axis=(0,1))).transpose(1,0,2)
        volume = (np.cross(b-a,c-a)*a).sum()/6
        assert volume>0, f'Inside-out car shell, signed volume {volume:.3f} m3'
        count += 1
    assert count==6, f'Expected six closed car bodies, found {count}'


def school_walls(faces, source):
    footprint = Polygon(source['buildings']['291268462']['points'])
    link = Polygon(source['extra']['128848234']['points'])
    upper = footprint.difference(link)
    # The only walls above the connector roof start higher than the main wall bases.
    base = min(t[:,1].min() for t in faces)
    joints = 0
    for tri in faces:
        a,b,c = tri
        normal = np.cross(b-a,c-a)[::2]
        normal /= np.linalg.norm(normal)
        center = tri.mean(axis=0)[::2]
        joint = tri[:,1].min()>base+1
        shape = upper if joint else footprint
        assert shape.contains(Point(center-normal*.025)) and not shape.contains(Point(center+normal*.025)), (
            'Wrong school wall winding or position', center)
        joints += int(joint)
    assert joints==4, 'Missing upper wall at the connector'


def check_shells(school, cars, source):
    errors = []
    for check,args in [(school_walls,(school,source)),(vehicle_shells,(cars,))]:
        try:
            check(*args)
        except AssertionError as exc:
            errors.append(str(exc))
    assert not errors, errors
    print('PASS | outward school walls and six closed, outward vehicle bodies')
