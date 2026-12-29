"""Bake the reversible ГПКиО and улица Ленина foliage study. No collision geometry."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

import numpy as np
from shapely.geometry import LineString, Point, Polygon

from ground import ROOT, PLAN, height
from check_routes import walk_mesh
from growth import HABIT, branch_habit, leaders, on_axis
from pollards import pollard
from park_tufts import grass_tufts
from fringe import root_fringe
from root_collars import collars, tail
from leaf_roll import roll_leaf_fans
from leaf_tint import tint_leaf_sprays
from root_uv import ease_root_v
from e2_seam import align_e2_seam
from west_shoots import west_shoots
from e3_fork import e3_fork
import b3_tips
import entrance_bark as bark_map

sys.path.insert(0, str(ROOT / "tools/District20/TREE"))
from canopy import ATLAS, LAYOUT, UP, TAU, encode, foliage, radial, require, tubes, unit

HERE = Path(__file__).resolve().parent
DATA = ROOT / "Assets/StreamingAssets/Details"
ORIGIN = np.array([-620., 19., -780.])
NAME = "Park-trees"


def trunk(line, radii, color, rng):
    """Flared collar and a closed, textured stem with a continuous seam."""
    sides, levels = 16, len(line)
    tube, _ = tubes(line[None], radii[None], sides, color[None])
    grid = tube.reshape(levels+2, sides)
    # Duplicate the meridian to avoid sampling back across the texture.
    wall = grid[:levels, np.arange(sides+1) % sides].copy()
    angles = TAU*np.arange(sides+1)/sides
    groove = np.sin(angles*5+rng.uniform(0, TAU)) + .4*np.cos(3*angles)
    fade = (.023 + .085*np.exp(-np.arange(levels)))[:, None]
    wall["pos"] += wall["normal"]*(radii[:, None]*fade*groove)[..., None]
    wall["color"][:, :, :3] = np.clip(
        color*(1+.09*groove[:, None])*(1-1.8*fade[:, :, None]), 0, 255)
    wall["uv"][:, :, 0] = np.arange(sides+1)/sides
    wall["uv"][:, :, 1] = (line[:, 1]-line[0, 1])[:, None]/6.2
    caps = grid[levels:].copy()
    caps["pos"] = wall[[0, -1], :-1]["pos"]
    caps["uv"][:] = .5+.18*np.stack((np.sin(angles[:-1]), np.cos(angles[:-1])), -1)
    idx = []
    for j in range(levels-1):
        for k in range(sides):
            i = j*(sides+1)+k
            idx.extend(((i,i+1,i+sides+1), (i+1,i+sides+2,i+sides+1)))
    # The flare changes the surface after tubes() supplies the normals.
    # Join both copies of the UV seam, excluding the two hard cap rims.
    faces = np.asarray(idx)
    a, b, c = wall["pos"].reshape(-1, 3)[faces].astype(float).transpose(1, 0, 2)
    sums = np.zeros((wall.size, 3))
    np.add.at(sums, faces, np.cross(b-a, c-a)[:, None, :])
    sums = sums.reshape(*wall.shape, 3)
    sums[:, 0] += sums[:, -1]
    sums[:, -1] = sums[:, 0]
    wall["normal"] = unit(sums)
    require(np.array_equal(wall["normal"][:, 0], wall["normal"][:, -1]), "bark seam")
    # This bark contains a dark basal band. Never repeat it up the stem.
    # Preserve its authored scale unless a tall stem needs more coverage.
    v = line[:, 1]-line[0, 1]
    wall["uv"][:, :, 1] = (.004 + v / max(10.7, v[-1]/.992))[:, None]
    require(wall["uv"][:, :, 1].max() < 1, "bark wraps into base")
    a = wall.size
    b = a+sides
    # The ridged collar can be concave. Fan from the axis, not a perimeter vertex.
    hubs = caps[:,0].copy()
    hubs["pos"] = line[[0,-1]]
    hubs["uv"] = .5
    for i in range(sides):
        j = (i+1)%sides
        idx.extend(((b+sides,a+j,a+i), (b+sides+1,b+i,b+j)))
    return np.concatenate((wall.ravel(), caps.ravel(), hubs)), np.array(idx)


# Yaw only the inner segments where regrowth would pass through a second
# stem. Keep the attachment, terminal bud and random sequence unchanged.
LEADER_CLEARANCE = {
    ("B2", 7): (2, 4),
    ("B3", 2): (-10, -10, -1),
    ("E2", 0): (-125, -92, -49, -18),
    ("E2", 1): (60, 36, 14, 3),
}
SHOOT_CLEARANCE = {("E2", 1, 0): 12, ("B3", 0, 2): -24, ("B3", 2, 1): -52}

# E4 terminal twig bases (limb, shoot), mm. For each exposed cap, take
# the first parent triangle along the three corner rays from its centre.
# Leave 0.1 mm radially and round down to tenths. Model clearances only.
E4_TWIG_BASE_MM = {
    (0, 4): 4.5, (0, 5): 5.7, (1, 4): 5.1, (3, 4): 6.7, (4, 4): 4.8,
    (4, 5): 7.4, (5, 4): 5.6, (5, 5): 6.6, (6, 4): 5.5, (6, 5): 7.7,
    (7, 4): 4.5, (7, 5): 4.2, (8, 4): 6.8, (8, 5): 7.6, (9, 4): 8.0,
    (11, 4): 5.6, (12, 5): 8.3, (13, 4): 6.6, (13, 5): 4.4,
    (16, 4): 5.7, (16, 5): 6.1,
}


def steer(path, angles):
    span = path[1:1+len(angles), ::2]
    x, z = (span - path[0, ::2]).T
    yaw = np.radians(angles)
    c, s = np.cos(yaw), np.sin(yaw)
    span[:] = path[0, ::2] + np.column_stack((x*c - z*s, x*s + z*c))


def specimen(row, base):
    label, _, _, radius, h, fork, r, dx, dz, bark, palette = row
    seed = int(hashlib.sha256(label.encode()).hexdigest()[:8], 16)
    rng = np.random.default_rng(seed)
    pale = bark == "pale"
    clipped = label[0] in "WE"
    lean = np.array([dx,0.,dz])
    # A short heavy pollard head below regrowth, or a continuous tapered leader.
    length = fork+.22 if clipped else h*.86
    t = np.array([-.20/length,0,.042,.13,.26,.41,.55,.68,.80,.92,1.])
    line = base + UP*(length*t[:,None]) + t[:, None]*lean*(.73 if clipped else .9)
    line += radial(rng.uniform(0,TAU))*(.11*np.sin(t*4.8)*t)[:,None]
    radii = r*np.array([1.61,1.48,1.24,1.063,1,.97,.91,.86,.82,.77,.74])
    if not clipped:
        radii[3:] *= np.linspace(1,.067,len(t)-3)
    tint = np.array([239,236,229] if pale else [124,114,100])*rng.uniform(.92,1.04)
    body, stem_faces = trunk(line, radii, tint, rng)
    ease_root_v(body)
    if label == "B1" and pale:
        import b1_base
        b1_base.apply(body)
    axes, leaders_radii = [line], [radii]
    for axis, sizes in leaders(label, line, base, length, r, clipped):
        axes.append(axis)
        leaders_radii.append(sizes)
        # Subordinate leaders have their own bark seam and share the parent.
        v, faces = trunk(axis, sizes, tint*.97, rng)
        stem_faces = np.vstack((stem_faces, faces+len(body)))
        body = np.concatenate((body,v))
    # Keep a continuous U across the meridian for the shader derivatives.
    # Each wall and its attached flares share the same constant offset.
    if label in bark_map.ORIGINS:
        walls = body.reshape(len(axes), 221)
        if label == "E2":
            align_e2_seam(walls, axes)
        for i, wall in enumerate(walls):
            wall["uv"][:187] += bark_map.origin(label, bark, i)
    branches, shoots = [], []
    start = rng.random()
    habit = HABIT[label]
    for k in range(habit[0]):
        layer, bearing, lateral, lift, droop = branch_habit(habit,start,k,rng)
        aim = radial(bearing)
        side = radial(bearing+math.pi/2)
        reach = radius*lateral*(.52+.36*math.sin(math.pi*(.05+layer)))*rng.uniform(.74,1.03)
        if layer > .80:
            reach *= 1-2.4*(layer-.80)
        # Spawn on the stem centre line, never on a detached radial shell.
        axis = axes[k%len(axes)]
        top = axis[-1,1]-base[1]
        low = fork*(.61 if clipped else 1.)
        anchor = low+(top-low)*layer*(.97 if clipped else .87)
        a = on_axis(axis, anchor+base[1])
        tip_y = fork+(h-fork)*(.10+.83*lift) + rng.uniform(-.18,.18)
        # Each fork carries a lobe of the crown. Do not make all secondary
        # branches cross back through the original leader.
        drift = (axis[-1]-line[-1])*[.78,0.,.78]
        b = base+lean+drift+aim*reach+UP*tip_y
        f = np.linspace(0.,1.,6)[:,None]
        arc = np.sin(f*math.pi)
        curve = a+(b-a)*f + arc*(rng.uniform(-.15,.15)*radius*side +
                (.14 if pale else -.12)*aim*reach + (.25 if pale else -.09)*UP)
        if turn := LEADER_CLEARANCE.get((label, k)):
            steer(curve, turn)
        branches.append(curve)
        # Lateral twigs support both hanging and upward-facing groups of leaves.
        for j in range(6):
            start_index = 2+j//2
            p = curve[start_index]+(curve[start_index+1]-curve[start_index])*rng.uniform(.02,.98)
            slope = rng.uniform(-.56,.31) if pale else rng.uniform(-.12,.73)
            transverse = (1 if j%2 else -1)*side*rng.uniform(.36,1.)
            direction = unit(transverse+aim*rng.uniform(-.05,.68)+UP*slope)
            extent = rng.uniform(.13,.29)*radius
            u = np.linspace(0,1,4)[:,None]
            shoot = p+u*extent*direction+UP*extent*(.23*u-droop*1.9*u*u)
            if turn := SHOOT_CLEARANCE.get((label, k, j)):
                steer(shoot, (turn,)*3)
            shoots.append(shoot)

    limbs = e3_fork(label, np.asarray(branches))
    tips = west_shoots(label, np.asarray(shoots))
    if label == "B3":
        tips = b3_tips.apply(tips)
    if label == "W4":
        from w4_clearance import apply as w4_clearance
        tips = w4_clearance(tips, limbs)
    wood, wood_ix = [], []
    for paths, scale, sides, rgb in (
            (limbs, [.22,.17,.116,.082,.048,.020], 6, [109,89,64]),
            (tips, [.034,.025,.016,.007], 3, [91,77,52])):
        widths = r*np.array(scale)*rng.uniform(.86,1.16,(len(paths),1))
        colors = rng.uniform(.84,1.12,(len(paths),1))*np.array(rgb)
        if label == "E4" and paths is tips:
            # Keep every centre, the entire distal segment and the spray roots.
            for (k, j), mm in E4_TWIG_BASE_MM.items():
                profile = widths[6*k+j]
                base_radius = mm*.001
                require(profile[2] < base_radius < profile[0], f"E4 twig taper {k}/{j}")
                profile[0] = base_radius
                profile[1] = (base_radius+profile[2])*.5
        v, faces = tubes(paths, widths, sides, colors)
        wood_ix.append(faces+sum(map(len,wood)))
        wood.append(v)
    if clipped:
        for i, (axis,sizes) in enumerate(zip(axes,leaders_radii,strict=True)):
            name = label+"-fork" if i else label
            v, faces = pollard(name, axis, sizes, limbs, tint*.97 if i else tint, LAYOUT)
            require(len(v), "missing cut on "+name)
            wood_ix.append(faces+sum(map(len,wood)))
            wood.append(v)
    wood = np.concatenate(wood)
    # Reuse the original four masked, folded leaf sprays and their UV roots.
    row = (0, base, min(2.55,radius), h, "foliage_"+palette)
    green, leaves = foliage(row,tips,rng)
    pos = green["pos"]-base
    sky = np.clip((pos[:,1]-fork)/(h-fork),0,1)
    rim = np.clip(np.linalg.norm(pos[:,[0,2]],axis=1)/radius,0,1)
    tint = np.array([.90,.99,.99] if pale else [.86,.97,1.0])
    light = .81+.13*sky+.11*rim
    green["color"][:,:3] = np.minimum(255,green["color"][:,:3]*tint*light[:,None])
    if clipped:
        roll_leaf_fans(green, limbs, habit[1])
    tint_leaf_sprays(green, base + lean + UP * (.5 * (fork + h)), radius, .5 * (h - fork))
    if label == "B2":
        import b2_fans
        b2_fans.apply(green)
    if label == "W2":
        import w2_depth
        w2_depth.apply(green, base)
    return np.concatenate((body,wood,green)), (stem_faces, np.concatenate(wood_ix)+len(body),
                                               leaves+len(body)+len(wood))


def records():
    rows = json.loads((HERE/"crowns.json").read_bytes())
    plants = rows["frontage"]+rows["alley"]
    require(len(HABIT)==len(plants) and {row[0] for row in plants}==set(HABIT), "tree profiles")
    park = Polygon(json.loads((HERE/"observations.json").read_bytes())["park_xz"])
    paths = [LineString(f["xz"]).buffer(f["width"]/2) for k in ("Q16","Q17")
             for f in PLAN[k] if "width" in f]
    buildings = [Polygon(f["xz"]) for k in ("Q16","Q17") for f in PLAN[k] if f["kind"]=="building"]
    floor = np.asarray(walk_mesh())
    for row in plants:
        label,x,z,radius,h,fork,r = row[:7]
        point = Point(x,z)
        require(park.contains(point)==(row in rows["alley"]), label+" park side")
        require(min(a.distance(point) for a in paths)>r*1.9, label+" on path")
        require(min(a.distance(point) for a in buildings)>radius+1., label+" at building")
        require(0 < r < radius < h and 0 < fork < h*.8, label+" dimensions")
        y = height(x,z,"Q16" if z>=-806 else "Q17")
        # Compare to the actual Unity welded floor, including its diagonal choice.
        mask = np.all(floor.min(1)[:,[0,2]] <= [x,z], axis=1) & np.all(floor.max(1)[:,[0,2]] >= [x,z], axis=1)
        hits = []
        for tri in floor[mask]:
            m = np.vstack((tri[:,0]-x,tri[:,2]-z,np.ones(3)))
            if abs(np.linalg.det(m)) < 1e-10:
                continue
            weights = np.linalg.solve(m, [0.,0.,1.])
            if min(weights) >= -1e-7:
                hits.append(weights @ tri[:,1])
        require(hits and max(abs(q-y) for q in hits)<.001, label+" ground")
        yield row, np.array([x,y,z])-ORIGIN


def check_faces(vertices, batches):
    for name, indices in zip(("bark", "shoots", "sprays"), batches, strict=True):
        abc = indices.reshape(-1,3)
        require(abc.max() < len(vertices), name+" index")
        a,b,c = vertices["pos"][abc].astype(float).transpose(1,0,2)
        front = np.cross(b-a,c-a)
        normal = vertices["normal"][abc].sum(axis=1)
        require(np.all(np.einsum("ij,ij->i",front,normal)>0), name+" winding")
        if name != "shoots":  # No texture on twig tubes.
            a,b,c = vertices["uv"][abc].astype(float).transpose(1,0,2)
            u,v = (b-a).T
            s,t = (c-a).T
            require(np.all(np.abs(u*t-v*s)>1e-12), name+" UV area")


def bake():
    require(hashlib.sha256((DATA/"Textures/N2-sprays.bytes").read_bytes()).hexdigest()==ATLAS,"leaf atlas")
    for name in bark_map.TEXTURES:
        require(hashlib.sha256((DATA/"Textures"/name).read_bytes()).hexdigest()[:24] == name[:24],
                "frontage bark texture")
    vertices, groups = [], [[],[],[]]
    offsets = []
    roots = []
    for row, base in records():
        v, parts = specimen(row,base)
        roots.extend(collars(row,base,v,ORIGIN,height))
        if row[0] in bark_map.ORIGINS:
            offsets.extend(sum(map(len,vertices))+221*i for i in range(len(bark_map.ORIGINS[row[0]])))
        require(v["pos"][:,1].min() < base[1]-.12, row[0]+" collar")
        for group,faces in zip(groups,parts,strict=True):
            group.append(faces+sum(map(len,vertices)))
        vertices.append(v)
    lobes, faces = tail(roots, sum(map(len,vertices)))
    vertices.append(np.array(lobes, dtype=LAYOUT))
    groups[0].append(np.array(faces))
    # This reversible study uses only areas classified as turf in the
    # packed Q16 floor. No individual blade is a surveyed point.
    turf, turf_ix = grass_tufts(ORIGIN,LAYOUT,model_preview=True)
    groups[1].append(turf_ix+sum(map(len,vertices)))
    vertices.append(turf)
    blades, blade_ix = root_fringe(roots, ORIGIN, LAYOUT)
    groups[1].append(blade_ix + sum(map(len, vertices)))
    vertices.append(blades)
    v = np.concatenate(vertices)
    indices = [np.concatenate(g).astype("<u4") for g in groups]
    check_faces(v, indices)
    # Split only the bark batch. Preserve all existing cap, wood, foliage and
    # grass faces. Never route by tint, which also varies with illumination.
    dark = np.zeros(len(v), dtype=bool)
    for first in offsets:
        dark[first:first+187] = True
    first = len(v) - len(blades) - len(turf) - len(lobes)
    for lobe in roots:
        dark[first:first+len(lobe.vertices)] = lobe.label in bark_map.ORIGINS
        first += len(lobe.vertices)
    bark_faces = indices[0].reshape(-1,3)
    mask = dark[bark_faces]
    require(not np.any(mask != mask[:, :1]) and not dark[indices[1]].any() and
            not dark[indices[2]].any(), "mixed bark routing")
    require(len(offsets)==13 and dark.sum()==4103 and mask[:,0].sum()==5744, "frontage coverage")
    indices[0] = bark_faces[~mask[:,0]]
    indices.append(bark_faces[mask[:,0]])
    raw = struct.pack("<4sIII",b"TVD1",len(v),sum(ix.size for ix in indices),len(indices))
    raw += v.tobytes()+b"".join(ix.tobytes() for ix in indices)
    materials = [dict(name="Park bark",albedo="N2-bark.bytes",normal="N2-normal.bytes",rough=.90),
                 dict(name="Park shoots",rough=.87),
                 dict(name="Park sprays",leaf=True,both=True,cutoff=.29,albedo="N2-sprays.bytes",rough=.76),
                 dict(name="Park frontage",albedo=bark_map.TEXTURES[0],normal=bark_map.TEXTURES[1],rough=.90)]
    defaults = dict(normal="",albedo="",metallic=0,both=False,leaf=False,cutoff=0)
    info = dict(file=NAME+".bytes",vertices=len(v),triangles=sum(map(len,indices)),
                low=v["pos"].min(0).tolist(),high=v["pos"].max(0).tolist(),
                sha256=hashlib.sha256(raw).hexdigest(),opposed=0,origin=ORIGIN.tolist(),
                materials=[defaults | m | dict(indices=ix.size) for m,ix in zip(materials,indices,strict=True)])
    return raw,info


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write",action="store_true")
    params = cli.parse_args()
    raw,shape = bake()
    for suffix,data in ((".bytes",raw),(".json",encode(shape))):
        filename = DATA/(NAME+suffix)
        if params.write:
            filename.write_bytes(data)
        else:
            require(filename.read_bytes()==data,"stale "+filename.name)
    print(NAME,shape["vertices"],shape["triangles"],len(raw),shape["sha256"])
