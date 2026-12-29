"""Generate the offline ГПКиО plan and profiles from the same inputs as the playable ground."""
from argparse import ArgumentParser
import json
import math
import re

import shapely as geo
from shapely import LineString, Point, Polygon, box

import ground as g
import entrance as e

OUT = g.ROOT/'docs/Park/index.html'
CLIP = box(-769, -970, -469, -678)
FRAME = box(-650, -766, -608, -731)
SURVEY = json.loads((g.HERE/'survey.json').read_bytes())
OBS = json.loads((g.HERE/'observations.json').read_bytes())


def require(value, message):
    if not value:
        raise ValueError(message)


def points(seq):
    return ' '.join(f'{x:.3f},{z:.3f}' for x, z in seq)


def path(shape, clip=CLIP):
    commands = []
    for part in geo.get_parts(shape & clip):
        if part.geom_type != 'Polygon':
            continue
        for ring in [part.exterior, *part.interiors]:
            commands.append('M' + points(list(ring.coords)[:-1]) + 'Z')
    return ''.join(commands)


def surface(css, shape):
    return f'<path class="{css}" d="{path(shape)}"/>'


def profile(line, mark):
    length = line.length
    distances = {line.project(Point(p)) for p in line.coords}
    for triangle in g.native(line):
        for x, z in geo.get_coordinates(triangle.boundary & line):
            distances.add(line.project(Point(x,z)))
    distances.update([line.project(mark), length, *range(math.ceil(length))])
    samples = []
    for s in sorted(distances):
        if samples and round(s,4)==samples[-1][0]:
            continue
        p = line.interpolate(s)
        samples.append([round(s,4),round(p.x,4),round(p.y,4),round(g.height(p.x,p.y),4)])
    return dict(points=points(line.coords), samples=samples, length=round(length,4),
                seam=round(line.project(mark),4))


def street_profile():
    axes = {w['id']: w for w in g.PLAN['Q16']}
    coords = []
    for way in (129297456,172869995,172869996):
        part = axes[way]
        require(part['material']=='paving_asphalt' and part['width']==7.5, 'Road profile changed')
        require(not coords or coords[-1]==part['xz'][0], 'Disconnected road')
        coords.extend(part['xz'][1:] if coords else part['xz'])
    line = LineString(coords) & g.BOUNDS['Q16']
    crossing = Point(axes[275868778]['xz'][1])
    require(line.is_simple and line.covered_by(CLIP) and line.covers(crossing), 'Road intersection')
    result = profile(line, crossing)
    require(abs(result['length']-313.532718)<.001 and abs(result['seam']-142.050087)<.001, 'Road extent')
    return result


def routes(sidewalk):
    paths = {w['id']: w['xz'] for w in g.PLAN['Q16']}
    northern = {w['id']: w['xz'] for w in g.PLAN['Q17']}
    require(paths[142907021] == northern[142907021], 'Different axes along the main alley')
    street = LineString(northern[129088224])
    routes = []
    require(len(SURVEY['approaches']) == len(SURVEY['gates']) == 2, 'Two gates required')
    for legs, node in zip(SURVEY['approaches'], ['1583891180', '1585601520']):
        coords = []
        for key, start, end in legs:
            step = 1 if end > start else -1
            leg = [paths[key][i] for i in range(start, end+step, step)]
            require(not coords or coords[-1] == leg[0], f'Broken join at {key}')
            coords.extend(leg[1:] if coords else leg)
        line = LineString(coords)
        require(coords[0] in paths[219023124] and coords[1] == SURVEY['gates'][node], 'Entrance mismatch')
        require(line.is_simple and sidewalk.covers(line), 'Lost mapped footway')
        seam = line & g.BOUNDS['Q16'].boundary
        require(seam.geom_type == 'Point', 'Unexpected crossing')
        require(abs(seam.x+611.55202452) < .0001 and seam.y == -806, 'Shifted crossing')
        gap = street.distance(Point(coords[-1]))
        require(abs(gap-32.443691) < .001, 'Check the unverified north end')
        routes.append(profile(line,seam))
    return routes


def check_cameras(routes):
    code = (g.ROOT/'Assets/Scripts/Tavda/TavdaWorldBootstrap.cs').read_text(encoding='utf-8-sig')
    cameras = re.findall(r'Survey\("[^"]*ГПКиО[^"]*",new Vector3\(([^)]+)\),new Vector3\(([^)]+)\),(\d+)(,true)?\)', code)
    require(len(cameras) == 3, 'Expected three park presets')
    for i, (position, target, fov, follow) in enumerate(cameras):
        require(bool(follow) == (i < 2), 'Park ground mode')
        x, y, z = [float(v.rstrip('f')) for v in position.split(',')]
        if i == 2:
            require((x, y, z, fov) == (-645, 223, -840, '62'), 'Survey frame')
            continue
        sample = min(routes[0]['samples'], key=lambda s: abs(s[0]-(0 if i == 0 else routes[0]['seam'])))
        require(math.dist((x, z), sample[1:3]) < .001 and abs(y-g.height(x,z)-1.72) < .001, 'Eye height')
        tx, ty, tz = [float(v.rstrip('f')) for v in target.split(',')]
        require(tx > x and tz < z and abs(ty-y) < .001 and fov == '58', 'Camera aim')


def detail(park, ground, study):
    """North-up plan of the visual model, in the same world XZ metres."""
    out = []

    def area(css, shape):
        out.append(f'<path class="{css}" d="{path(shape, FRAME)}"/>')

    def line(css, coords):
        out.append(f'<polyline class="{css}" points="{points(coords)}"/>')

    def dot(css, p, r):
        out.append(f'<circle class="{css}" cx="{p[0]:.3f}" cy="{p[1]:.3f}" r="{r}"/>')

    area('garden', park)
    area('road', ground['paving_asphalt'])
    area('foot', ground['sidewalk_grey'])
    plaza = e.Mesh()
    e.apron(plaza)
    xyz = plaza.parts[0]['pos'].astype(float) + e.ORIGIN
    floor = geo.coverage_union_all(geo.polygons(xyz[:, ::2].reshape(-1, 3, 2)))
    require(floor.is_valid and FRAME.contains(floor), 'Check entrance plaza bounds')
    area('plaza', floor)
    # Draw the contact strips from the same knots as the static physics mesh.
    for sign, count in e.kerb.RUNS:
        _, strip = e.kerb._profile(e, sign, count, False)
        line('kerb', strip[:,1,::2])
    for _, x, z, radius, *_ in study['frontage']:
        if FRAME.intersects(Point(x, z).buffer(radius)):
            dot('crown', (x, z), radius)
            dot('stem', (x, z), .13)

    # Merge only the triangles of each paint colour. Simplify within 2 cm on the plan.
    vertices, rgb, indices = e.paint()
    yellow = rgb[:, 0].astype(int) - rgb[:, 2] > 30
    require((yellow[indices] == yellow[indices[:, :1]]).all(), 'Mixed paint triangle')
    bars = []
    for k in (0, 1):
        faces = indices[yellow[indices[:, 0]] == k]
        paint = geo.coverage_union_all(geo.polygons(vertices[faces][:, :, ::2]))
        bars.extend((p.centroid.y, k, p) for p in paint.geoms)
    bars.sort()
    require([k for _, k, _ in bars] == [0, 1]*7+[0], 'Check zebra colours')
    require(bars[7][2].contains(Point(e.WALK[1])), 'Crossing centre moved')
    for _, k, stripe in bars:
        area('yellow' if k else 'white', geo.normalize(stripe.simplify(.02)))

    # Follow the standing posts on each side, including both returns.
    fence = e.Mesh()
    e.entrance(fence)
    posts = [a[::2] for a, b, *_ in fence.bars if b[1]-a[1] > 2]
    for sign, corner in ((-1, 14), (1, 19)):
        side = sorted((p for p in posts if sign*((p-e.MID) @ e.ALONG) > 0),
                      key=lambda p: sign*((p-e.MID) @ e.ALONG))
        require(len(side) >= 3 and math.dist(side[2], e.RING[corner]) < .001, 'Check fence return')
        line('fence', side)
        for j, p in enumerate(side):
            if FRAME.contains(Point(p)):
                dot('post', p, .29 if j == 0 else .15)
    for t, color in e.BENCHES:
        bench = e.Mesh()
        e.bench(bench, t, color)
        seat = geo.MultiPoint([p[::2] for a, b, *_ in bench.bars for p in (a, b)]).convex_hull
        require(FRAME.contains(seat), 'Check bench position')
        area('seat', seat)
        fence.bars.extend(bench.bars)
    ways = {w['id']: w['xz'] for w in g.PLAN['Q16']}
    for legs in SURVEY['approaches']:
        key, start, end = legs[0]
        branch = [e.WALK[0], *ways[key][start:end+1]]
        require(ground['sidewalk_grey'].covers(LineString(branch)), 'Check entrance branch')
        line('branch', branch)
    line('approach', [e.CURB, e.WALK[0]])
    # Read the sign's supporting pole before its panel and trim.
    sign = e.Mesh()
    e.crossing_sign(sign)
    pole = sign.bars[0][0][::2]
    require(FRAME.contains(Point(pole)), 'Check crossing sign')
    dot('sign', pole, .46)
    line('leader', [pole, (-626.7, -742.8), (-626, -742.8)])
    fence.bars.extend(sign.bars)
    first_rail = len(fence.bars)
    e.verge(fence)
    for p, q, width, _, _, _, mat, _ in fence.bars[first_rail:]:
        if mat == e.LIGHT and q[1]-p[1] > .8:
            require(floor.distance(Point(p[::2])) > width, 'Rail over the apron')
    e.check_clearance(fence)
    return ''.join(out)


def build():
    base, changes, buildings = [], [], []
    sidewalks, sport = [], []
    areas = {k: 0. for k in ('stadium_grass', 'unpaved_estimate', 'sand_road')}
    park = Polygon(OBS['park_xz'])
    for tile, generator in [('Q16',g.south), ('Q17',g.north)]:
        old = generator()
        updated = g.add_park(old.copy(), tile)
        if tile == 'Q16':
            closeup = updated
        sidewalks.append(updated['sidewalk_grey'])
        for key, shape in old.items():
            if key != 'terrain_grass':
                base.append(surface(key, shape))
                require((shape-updated[key]).area < 1e-6, f'Lost {tile} {key}')
        for key in areas:
            delta = updated.get(key, Polygon()) - old.get(key, Polygon())
            require((delta - old['terrain_grass']).area < 1e-6, 'Existing surface overwritten')
            if delta.area:
                changes.append(surface('new-'+key, delta))
                areas[key] += delta.area
        sport.append(updated['stadium_grass'])
        window = g.BOUNDS[tile]
        buildings += [Polygon(w['xz']) & window for w in g.PLAN[tile] if w['kind']=='building']
    require(len(OBS['surfaces']) == 7 and len(SURVEY['vegetation_2024']) == 7, 'Check inventory')
    require(abs((sport[0] & sport[1]).length - 42.793267) < .001, 'Pitch border')
    require(geo.union_all(sport).symmetric_difference(Polygon(g.PLAN['pitch']['xz'])).area < 1e-6, 'Pitch split')
    require(abs(sum(areas.values()) - 3736.733) < .005, 'Review measured areas')
    vegetation = []
    for key, ring in SURVEY['vegetation_2024'].items():
        shape = Polygon(ring)
        require(shape.is_valid and ring[0] == ring[-1], f'Invalid canopy study {key}')
        vegetation.append(surface('vegetation', shape))
    paths = routes(geo.union_all(sidewalks))
    check_cameras(paths)
    paths.append(street_profile())
    study = json.loads((g.HERE/'crowns.json').read_bytes())
    crowns = []
    for zone in ('frontage','alley'):
        for tag, x, z, radius, *_ in study[zone]:
            require(CLIP.contains(geo.Point(x,z)) and 0 < radius < 6, f'Check crown {tag}')
            group = 'Улица' if zone == 'frontage' else 'Парк'
            crowns.append(f'<circle class="{zone}" cx="{x}" cy="{z}" r="{radius}">'
                          f'<title>{group} · {tag} · радиус модели {str(radius).replace(".",",")} м</title></circle>')
    require((len(study["frontage"]),len(study["alley"])) == (14,4), 'Update the tree legend')
    x, z, x2, z2 = FRAME.bounds
    html = (g.HERE/'template.html').read_text(encoding='utf-8')
    for key, value in dict(BASE=''.join(base), PARK=surface('park', park), CHANGES=''.join(changes),
                           BUILDINGS=surface('buildings',geo.union_all(buildings)),
                           TREES=''.join(crowns), DETAIL=detail(park, closeup, study),
                           FRAME=f'{x:g} {z:g} {x2-x:g} {z2-z:g}', BOUNDS=path(FRAME),
                           GREEN=''.join(vegetation), ROUTES=json.dumps(paths,separators=(',',':'))).items():
        require(html.count('@@'+key+'@@') == 1, 'Missing template slot '+key)
        html = html.replace('@@'+key+'@@', value)
    print('Park', round(park.area,2), 'm²', {k: round(v,3) for k,v in areas.items()},
          'routes', [a['length'] for a in paths])
    return html.encode()


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    data = build()
    if args.check:
        if OUT.read_bytes() != data:
            raise SystemExit('Stale park review. Run python tools/Park/review.py')
    else:
        OUT.parent.mkdir(exist_ok=True)
        OUT.write_bytes(data)
