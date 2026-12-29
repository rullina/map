"""Sparse SchoolCars depth samples. No images, GPU or Unity are needed."""
import json
import math
import numpy as np
from school import ORIGIN, UP, BARK, TWIG, unit

EYE = np.array([-1209., 51., -283.])
FORWARD = unit([-1223., 36., -309.]-EYE)
RIGHT = unit(np.cross(UP, FORWARD))
BASIS = np.stack((-RIGHT, -np.cross(FORWARD, RIGHT), FORWARD), axis=1)
FOCAL = 450 / math.tan(math.radians(21))


def sample(depth, ids, xyz, labels, step=4):
    # The last display pass reflects X. Positive depth, pixel centers from top left.
    camera = (xyz-EYE) @ BASIS
    front = (camera[:, :, 2] > .1).all(axis=1)
    camera = camera[front]
    q = camera[:, :, :2] * (FOCAL / camera[:, :, 2:]) + [800, 450]
    low = np.maximum(0, np.ceil((q.min(1)-step/2)/step)).astype(int)
    high = np.minimum([1600//step, 900//step], np.floor((q.max(1)-step/2)/step)+1).astype(int)
    valid = (low < high).all(axis=1)
    for (x, y), (x1, y1), (a, b, c), inv, label in zip(
            low[valid], high[valid], q[valid], 1/camera[valid, :, 2], labels[front][valid]):
        u, v = b-a, c-a
        det = u[0]*v[1]-u[1]*v[0]
        if abs(det)<1e-8:
            continue
        dx = (np.arange(x, x1)+.5)*step-a[0]
        dy = (np.arange(y, y1)[:, None]+.5)*step-a[1]
        s = (dx*v[1]-dy*v[0])/det
        t = (dy*u[0]-dx*u[1])/det
        z = inv[0]+s*(inv[1]-inv[0])+t*(inv[2]-inv[0])
        patch = depth[y:y1, x:x1]
        hit = (s>=0) & (t>=0) & (s+t<=1) & (z>patch)
        patch[hit] = z[hit]
        ids[y:y1, x:x1][hit] = label


def background(root):
    from probe import load_part
    q = root/'Assets/StreamingAssets/quarters'
    depth = np.zeros((225, 400))
    ids = np.zeros_like(depth, dtype=int)
    for item in json.loads((q/'q01_override.json').read_bytes())['modules']:
        key = item['cache']
        if 'floor_' in key or key=='q01_vegetation.bytes':
            continue
        path = q.parent/'Details/parking-clear.bytes' if key=='q01_optional.bytes' else q/key
        v, groups = load_part(path)
        xyz = v[np.concatenate([i for _, _, i in groups]), :3] + item['origin_world']
        sample(depth, ids, xyz, np.zeros(len(xyz), int))
    return depth


def review(depth, vertices, groups, labels):
    depth = depth.copy()
    ids = np.zeros_like(depth, dtype=int)
    for key, _, idx in groups:
        sample(depth, ids, vertices[idx, :3]+ORIGIN, labels[key])
    return ids


def compare(root, old, new, rows, generated):
    depth = background(root)
    labels = {k: np.zeros(len(ix), int) for k, _, ix in old[1]}
    after = {k: np.zeros(len(ix), int) for k, _, ix in new[1]}
    for line, _, _, _, key, _, start, _ in rows:
        labels[key][start:start+102] = line
    for key, labels_by_lobe in generated.items():
        if key in (BARK, TWIG) and labels_by_lobe:
            after[key][-len(labels_by_lobe):] = labels_by_lobe
    before = review(depth, *old, labels)
    now = review(depth, *new, after)
    return before, now
