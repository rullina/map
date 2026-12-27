"""Compare District 19 or frozen District 20 with the optical pass without starting Unity."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from struct import unpack

import numpy as np

from school_finish import COLORS, PREFIX

BASE = "a356af2eba094cf1a60f97904d9d71dc6ea3c87c843e61457aa6f9551ba003a8"
FROZEN = "c0398d3f1a167b585519fbf9aa6d155f748a7013837aedb290356794c18fd6e5"
# TavdaQuarterMesh.Solid exclusions present in the pinned G1 school module.
EXCLUDED = {"court_net", "glass_s1", "stadium_grass", "stadium_track_clay"}


def require(test, message):
    if not test:
        raise ValueError(message)


def read(data):
    stream = BytesIO(data)
    magic, rev, n, k = unpack("<4siii", stream.read(16))
    require((magic, rev) == (b"Q01M", 1) and 0 < n <= 1000000 and 0 < k <= 512, "header")
    vertices = np.frombuffer(stream.read(n*24), "<f4").reshape(n, 6)
    require(np.isfinite(vertices).all(), "non-finite vertex")
    require(np.allclose(np.linalg.norm(vertices[:, 3:], axis=1), 1, atol=1e-5), "normals")
    ids, rgb = {}, {}
    for _ in range(k):
        key = stream.read(stream.read(1)[0]).decode("ascii")
        require(key not in ids, "duplicate material")
        rgb[key] = stream.read(3).hex()
        count, = unpack("<i", stream.read(4))
        require(count > 0 and count % 3 == 0, key)
        indices = np.frombuffer(stream.read(count*4), "<u4").reshape(-1, 3)
        require(indices.size == count and indices.max() < n, key)
        ids[key] = indices
    require(not stream.read(), "trailing data")
    return vertices, ids, rgb


def is_solid(key):
    return key not in EXCLUDED and not key.startswith(("paint_", "trim_window"))


def collision(vertices, ids):
    # SetCollision compacts referenced vertices in ascending source index order.
    physical = np.concatenate([idx for key, idx in ids.items()
                               if is_solid(key)])
    used, remap = np.unique(physical.ravel(), return_inverse=True)
    return vertices[used, :3].tobytes(), remap.astype("<u4").tobytes()


def normals(tri):
    return np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])


def check_obj(obj, vertices, ids):
    xyz, normal, faces = [], [], defaultdict(list)
    for line in obj.read_text(encoding="ascii").splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] in ("v", "vn"):
            (xyz if fields[0] == "v" else normal).append(list(map(float, fields[1:])))
        elif fields[0] == "usemtl":
            key = fields[1]
        elif fields[0] == "f":
            a, b, c = [int(s.split("//")[0])-1 for s in fields[1:]]
            faces[key].append((a, c, b))
    require(np.array_equal(np.array(xyz, "f")*[-1, 1, 1], vertices[:, :3]), "OBJ X reflection")
    require(np.array_equal(np.array(normal, "f")*[-1, 1, 1], vertices[:, 3:]), "OBJ normals")
    require(ids.keys() == faces.keys() and all(np.array_equal(ids[k], faces[k]) for k in ids),
            "OBJ reversed winding")


def view_checks(vertices, ids):
    """Front-face tests in G1 only. TavdaMapView flips the final 1600 x 900 frame."""
    keys = np.concatenate([np.repeat(k, len(v)) for k, v in ids.items()])
    solid = np.concatenate([np.full(len(v), is_solid(k)) for k, v in ids.items()])
    tri = vertices[np.concatenate(list(ids.values())), :3].astype(float)+[-1218.94, 35.585, -356.83]
    a, b, c = tri.transpose(1, 0, 2)
    e, f = b-a, c-a

    def unit(v):
        return v/np.linalg.norm(v)

    def probe(name, eye, at, fov, samples):
        eye = np.array(eye)
        forward = unit(at-eye)
        right = unit(np.cross([0, 1, 0], forward))
        up = np.cross(forward, right)
        r = eye-a
        q = np.cross(r, e)
        for x, y, material in samples:
            d = unit(forward+np.tan(np.deg2rad(fov/2))*((800-x)*right+(450-y)*up)/450)
            h = np.cross(d, f)
            det = (e*h).sum(1)
            front = det > 1e-10
            det = np.where(front, det, 1.)
            u, v, t = (r*h).sum(1)/det, (q@d)/det, (f*q).sum(1)/det
            t = np.where(front & (u >= 0) & (v >= 0) & (u+v <= 1) & (t > 0), t, np.inf)
            render = t.argmin()
            hit = np.where(solid, t, np.inf).argmin()
            require(keys[render] == material and keys[hit] == "wall_s1_white"
                    and 0 < t[hit]-t[render] < .16, (name, x, y, keys[render], keys[hit]))
            print(f"{name} {x},{y} {material} {t[render]:.4f} m, solid wall {t[hit]:.4f} m")

    probe("RearSchool", [-1210, 43, -375], [-1217, 42, -354], 38,
          [(720, 435, PREFIX+"chalk"), (720, 386, PREFIX+"wash"), (1168, 445, PREFIX+"return"),
           (1186, 405, PREFIX+"sky"), (1186, 445, "glass_s1"), (1186, 485, PREFIX+"shade")])
    probe("SchoolCars", [-1209, 51, -283], [-1223, 36, -309], 42,
          [(797, 71, PREFIX+"bead"), (809, 71, "glass_s1"), (817, 52, "glass_s1"),
           (1030, 96, PREFIX+"chalk")])


def paired(v, idx):
    return v[idx, :3].astype(float).reshape(-1, 2, 3, 3)


def ray_hit(tris, start, direction):
    """Two-sided occlusion test per opening, direction has unit outward depth."""
    a, b, c = tris.transpose(2, 0, 1, 3)
    e, f = b-a, c-a
    h = np.cross(direction[:, None], f)
    det = (e*h).sum(2)
    valid = abs(det) > 1e-10
    det = np.where(valid, det, 1.)
    r = start[:, None]-a
    q = np.cross(r, e)
    u = (r*h).sum(2)/det
    v = (q*direction[:, None]).sum(2)/det
    t = (f*q).sum(2)/det
    keep = valid & (u >= 0) & (v >= 0) & (u+v <= 1) & (t > .0001)
    return np.where(keep, t, np.inf).min(1)


def optics(old, was, new, now, frozen):
    # The two final pairs belong to the door. The previous release split its
    # windows into two sheets. Recover their full extents before comparison.
    win = paired(old, was["glass_s1"][:-4])
    require(len(win) == 131, "unexpected opening count")
    require(np.array_equal(new[now["glass_s1"][-4:]], old[was["glass_s1"][-4:]]), "door panes")
    if frozen:
        top = paired(old, was[PREFIX+"sky"])
        win[:, 0, 1:] = top[:, 0, 1:]
        win[:, 1, 1] = top[:, 1, 1]
    heights = win[:, 0, 1, 1]-win[:, 0, 0, 1]
    along = win[:, 0, 2]-win[:, 0, 1]
    widths = np.linalg.norm(along, axis=1)
    sizes = Counter(zip(widths.round(3), heights.round(3)))
    require(sizes == {(1.52, 2.06): 66, (1.52, 2.04): 49, (1.93, 2.46): 16}, "apertures")
    axis = along/widths[:, None]
    up = np.array([0., 1., 0.])
    out = np.cross(up, axis)
    start = win[:, 0, 0]-.021*out
    gloss = paired(new, now["glass_s1"][:-4])
    require(len(gloss) == 262, "gloss count")
    bands = np.stack([paired(new, now[PREFIX+"shade"]), gloss[::2],
                      paired(new, now[PREFIX+"haze"]), paired(new, now[PREFIX+"sky"]),
                      gloss[1::2]], axis=1)
    # Every strip must span the exact opening and meet its neighbors without
    # overlap, gaps, duplicate triangles, lifted decals or a reversed edge.
    local = bands-start[:, None, None, None, :]
    require(np.max(abs((local*out[:, None, None, None]).sum(-1))) < .00004, "glass setback")
    across = (local*axis[:, None, None, None]).sum(-1)
    require(np.max(abs(across-widths[:, None, None, None]*np.array([[0,0,1],[0,1,1]]))) < .00004,
            "glazing width")
    y = local[..., 1]
    rise = y[:, :, 0, 1:]-y[:, :, 1, ::2]
    require(np.min(rise) > .08, "collapsed optical region")
    require(np.array_equal(y[:, :, 0, ::2], y[:, :, 1, :2]), "split diagonal")
    require(np.array_equal(y[:, :-1, 0, 1:], y[:, 1:, 1, ::2]), "sheet continuity")
    require(abs(y[:, 0, 1, ::2]).max() < .00001 and
            abs(y[:, -1, 0, 1:]-heights[:, None]).max() < .00001 and
            abs(y[:, 2, 0, 1:]-(heights[:, None]-.48)).max() < .00001, "opening heights or rail")
    require(np.ptp(rise[:, 0].mean(1)) > .2 and np.ptp(rise[:, 2].mean(1)) > .2,
            "lost frontage variation")
    require(abs(rise[:, 0, 0]-rise[:, 0, 1]).max() < .13, "abrupt reflection slope")
    area = rise.mean(2)*widths[:, None]
    coverage = area[:, [1,4]].sum()/area.sum()
    require(coverage > .55, "loss of glossy surface")
    print(f"Glazing {area.sum():.2f} m2, glass_s1 {coverage:.1%}, 33 mm from solid shell")

    bead = new[now[PREFIX+"bead"], :3].astype(float)
    expected = np.stack([axis, -axis]*3+[np.tile(up, (131, 1)), np.tile(-up, (131, 1))], axis=1)
    directions = np.tile(expected, (1, 2, 1)).repeat(2, axis=1)
    require((normals(bead).reshape(131, 32, 3)*directions).sum(2).min() > 0, "bead winding")
    delta = bead.reshape(131, -1, 3)-start[:, None]
    depth = (delta*out[:, None]).sum(2)
    require(np.max(abs(depth.min(1))) < 4e-5 and np.max(abs(depth.max(1)-.061)) < 4e-5,
            "frame depth")
    cheeks = new[now[PREFIX+"lining"], :3].astype(float)
    toward = np.stack([axis, -axis, np.tile(-up, (131, 1))], axis=1).repeat(2, axis=1)
    require((normals(cheeks).reshape(131, 6, 3)*toward).sum(2).min() > 0, "reveal winding")
    cheeks = cheeks.reshape(131, 6, 3, 3)
    d = ((cheeks-start[:, None, None])*out[:, None, None]).sum(-1)
    require(abs(d.max((1, 2))-.130).max() < 4e-5, "missing reveal projection")
    frames = new[now["trim_window_white"][:131*14], :3].astype(float).reshape(131, 14, 3, 3)
    inner = np.concatenate([frames, bead.reshape(131, 32, 3, 3)], axis=1)
    # A steep ray clears the white frame but meets the projected head.
    # A shallower ray exits the same opening. Repeat at both sides.
    for k, side in enumerate((-axis, axis, up[None, :])):
        if k == 2:
            origin = start+along*.5+up*(heights[:, None]-.14)
            steep = out+side*1.45
        else:
            origin = start+(along if k == 1 else 0)-side*.15+up*.73
            steep = out+side*1.6
        shallow = out+side*.70
        require(np.isinf(ray_hit(inner, origin, steep)).all(), "ray blocked before reveal")
        hit = ray_hit(cheeks[:, 2*k:2*k+2], origin, steep)
        require(((hit > .09) & (hit < .131)).all(), "missing physical return")
        require(np.isinf(ray_hit(cheeks, origin, shallow)).all() and
                np.isinf(ray_hit(inner, origin, shallow)).all(), "reveal obstructs shallow light")
    print("393 oblique rays hit reveals beyond the frame, 393 shallow rays clear")


def check(before, after, obj=None):
    digest = sha256(before).hexdigest()
    require(digest in (BASE, FROZEN), "expected pinned District 19 or 20 G1 baseline")
    old, was, palette = read(before)
    new, now, colors = read(after)
    require(colors == {**palette, **COLORS}, "G1 palette")
    require(all(k.startswith("trim_window_sch_") for k in COLORS), "new solid key")
    require(collision(old, was) == collision(new, now), "collision positions or ordered indices changed")
    if digest == FROZEN:
        # Only the two old jamb quads of each tone are replaced. Signed zero
        # may differ after Q01M deduplicates vertices across material keys.
        for tone in ("wash", "return"):
            key = PREFIX+tone
            original = {tuple(row.ravel()) for row in old[was[key]]}
            current = {tuple(row.ravel()) for row in new[now[key]]}
            require(len(original-current) == 4*131 and len(current-original) == 8*131,
                    f"unexpected change outside the {tone} jambs and heads")
    changed = {"glass_s1"} | {PREFIX+k for k in ("bead", "return", "wash", "sky")}
    for key in was.keys()-changed:
        require(np.array_equal(old[was[key]], new[now[key]]), f"changed {key}")
    all_faces = new[np.concatenate(list(now.values()))].astype(float)
    cross = normals(all_faces[:, :, :3])
    require((np.linalg.norm(cross, axis=1) > 1e-6).all(), "collapsed triangle")
    require(((cross[:, None, :]*all_faces[:, :, 3:]).sum(axis=2) > 0).all(), "stored winding")
    tokens = {tuple(sorted(map(tuple, tri))) for tri in all_faces[:, :, :3]}
    require(len(tokens) == len(all_faces), "duplicate face")

    optics(old, was, new, now, digest == FROZEN)

    # Project all front-facing finish triangles onto the two blank connector
    # closures. A whole wall must be covered once, including its upper field.
    skin = new[np.concatenate([now[PREFIX+k] for k in ("chalk", "wash", "runoff")]), :3].astype(float)
    walls = paired(old, was["wall_s1_white"])
    base = walls[:, 0, 0, 1].min()
    joints = walls[walls[:, 0, 0, 1] > base+1]
    require(len(joints) == 2, "connector closure count")
    for pair in joints:
        a, b, c = pair[0]
        length = np.linalg.norm(c-b)
        u = (c-b)/length
        normal = np.cross([0., 1., 0.], u)
        offset = (skin-a) @ normal
        mask = ((offset > .0139) & (offset < .0211)).all(1)
        x = (skin-a) @ u
        mask &= ((x > -.0001) & (x < length+.0001)).all(1)
        area = normals(skin[mask]) @ normal / 2
        require(len(area) > 0 and area.min() > 0 and abs(area.sum()-length*(b[1]-a[1])) < .001,
                "connector finish coverage or outward winding")
        print(f"Blank closure {length:.3f} x {b[1]-a[1]:.3f} m, projected finish {area.sum():.3f} m2")
    view_checks(new, now)
    if obj:
        check_obj(obj, new, now)
    positions, indices = collision(new, now)
    print(f"PASS 131 apertures, 2 door panes, {len(all_faces)} render triangles, "
          f"{len(indices)//12} solid triangles, {len(positions)//12} collision vertices")
    print("Collision SHA-256", sha256(positions+indices).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--obj", type=Path)
    args = parser.parse_args()
    check(args.baseline.read_bytes(), args.candidate.read_bytes(), args.obj)
