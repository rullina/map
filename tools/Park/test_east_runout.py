"""Offline Q16 east runout. Metres along the kerb from CURB, positive east.

Two narrow rigid casters on one track. Radius and centre spacing are test
dimensions. Clearance is vertical to the line joining the centres. No body,
suspension, dynamics or inference about street measurements.
"""
import json

import numpy as np

from check_routes import walk_mesh
from entrance import CURB, DATA, NAME, ROAD, require, unit
from test_wheel import centre, section

RADIUS, SPAN = .050, .400


def east_cut():
    doc = json.loads((DATA / (NAME + '.json')).read_bytes())
    xyz = [[p[k] for k in 'xyz'] for p in doc['kerbVertices']]
    vertices = np.asarray(xyz, 'f4').astype(float) + doc['origin']
    faces = vertices[np.asarray(doc['kerbFaces']).reshape(-1, 3)]
    east = unit(ROAD[3] - ROAD[2])
    inward = np.array([east[1], -east[0]])
    # Recenter section's +/-1 m window on the ramp, midway between bevels.
    origin = CURB + 2.9*east + .081*inward

    def cut(triangles):
        return sorted((a+2.9, b+2.9, h, m)
                      for a, b, h, m in section(triangles, origin, inward, east))

    floor, = cut(np.asarray(walk_mesh()))
    require(floor[0] <= 1.9 and floor[1] >= 3.9, 'Missing district floor')
    # As in SupportedHeight, exclude the buried base and near-vertical cap.
    a, b, c = faces.transpose(1, 0, 2)
    n = np.cross(b-a, c-a)
    return floor, cut(faces[n[:, 1] > .87*np.linalg.norm(n, axis=1)])


def check_grades(floor, top):
    x, end, y, grade = np.asarray(top).T
    require(end[-1] >= 3.9, 'Short high kerb')
    np.testing.assert_allclose(x[1:], end[:-1], atol=1e-8, rtol=0, err_msg='Missing tread')
    np.testing.assert_allclose(y[1:], (y + grade*(end-x))[:-1], atol=1e-8, rtol=0,
                               err_msg='Interior tread step')
    a, _, h, m = floor
    above_floor = y - (h + m*(x-a))
    crest = abs(x-3.4).argmin()
    # The low cap is a step. Measure one-sided changes of angle on the roof only.
    turn = np.diff(np.degrees(np.arctan(grade)))
    up, down = turn.argmax(), turn.argmin()
    np.testing.assert_allclose([x[0], end[up], end[down], x[crest]], [2.4, 2.525, 3.275, 3.4],
                               atol=3e-6, rtol=0)
    np.testing.assert_allclose([m, grade.max(), grade[-1]], [.01443113, .21418516, .014431],
                               atol=2e-5, rtol=0)
    np.testing.assert_allclose(1000*above_floor[[0, crest]], [7.8194, 143.8192], atol=.01, rtol=0)
    np.testing.assert_allclose(turn[[up, down]], [4.3380, -4.3384], atol=.002, rtol=0)
    print(f'East toe/crest above walk {above_floor[0]*1000:.3f}/{above_floor[crest]*1000:.3f} mm, '
          f'max grade {grade.max()*100:.4f}%')
    print(f'Breaks {turn[up]:+.4f} deg at {end[up]:.3f} m, {turn[down]:+.4f} deg at {end[down]:.3f} m')


def sweep(profile, rear):
    """Solve the fixed-length link at each rear station, then clip every facet to it."""
    rear_y = centre(profile, rear, RADIUS)
    front = rear + SPAN
    # Iterate the horizontal projection. Check the actual centre distance below.
    for _ in range(12):
        rise = centre(profile, front, RADIUS) - rear_y
        front = rear + np.sqrt(SPAN**2 - rise**2)
    front_y = centre(profile, front, RADIUS)
    run, rise = front-rear, front_y-rear_y
    require(np.all(np.isfinite(rise) & (run > 0)), 'Missing caster support')
    np.testing.assert_allclose(np.hypot(run, rise), SPAN, atol=1e-10, rtol=0)
    pitch = np.degrees(np.arctan2(rise, run))

    # The gap is affine on each overlap, including cuts at triangle diagonals.
    slope = rise/run
    gap = np.full_like(rear, np.inf)
    where = np.full_like(rear, np.nan)
    for a, b, h, grade in profile:
        lo, hi = np.maximum(a, rear), np.minimum(b, front)
        t = np.where(slope >= grade, lo, hi)
        distance = rear_y + (t-rear)*slope - (h + (t-a)*grade)
        closer = (lo <= hi) & (distance < gap)
        gap[closer], where[closer] = distance[closer], t[closer]
    require(np.isfinite(gap).all(), 'Missing ground below link')
    return front, rear_y, front_y, pitch, gap, where


def check_clearance(gap):
    require(abs(gap.min()*1000 - 39.206) < .02,
            f'Runout clearance changed to {gap.min()*1000:.3f} mm')


def test_east_runout():
    floor, top = east_cut()
    check_grades(floor, top)
    # Include one radius beyond each extreme centre in the section window.
    rear = np.arange(1950, 3451)/1000
    knots = np.searchsorted(rear, np.arange(2400, 3401, 125)/1000)
    m = floor[3]
    _, _, _, base_pitch, base_gap, _ = sweep([floor], rear)
    np.testing.assert_allclose(base_pitch, np.degrees(np.arctan(m)), atol=1e-10, rtol=0)
    np.testing.assert_allclose(base_gap, RADIUS*np.hypot(1, m), atol=1e-10, rtol=0)

    profile = [floor] + top
    front, rear_y, front_y, pitch, gap, where = sweep(profile, rear)
    peak, low = pitch.argmax(), gap.argmin()
    require(np.all(np.diff(front) > 0), 'Front caster reversed')
    check_clearance(gap)
    # The peak is nearly flat over 0.1 m. Pin the signed sequence at each ramp knot.
    np.testing.assert_allclose(pitch[knots], [7.7662, 10.3957, 11.5823, 11.3661, 9.7448,
                                             6.8755, 3.8047, 1.6510, .8268], atol=.002, rtol=0)
    np.testing.assert_allclose([pitch[0], pitch[peak], pitch[-1]], [.8268, 11.5825, .8268],
                               atol=.002, rtol=0)
    np.testing.assert_allclose([rear[low], front[low]], [3.073, 3.471042], atol=.001, rtol=0)
    np.testing.assert_allclose(where[low], 3.275, atol=3e-6, rtol=0)

    # Descend toward the opening at the same poses, leading with the other caster.
    reverse = [(-b, -a, h + (b-a)*m, -m) for a, b, h, m in profile]
    west, _, _, downhill, west_gap, _ = sweep(reverse, -front)
    np.testing.assert_allclose(west, -rear, atol=1e-10, rtol=0)
    np.testing.assert_allclose(downhill, -pitch, atol=1e-9, rtol=0)
    np.testing.assert_allclose(west_gap, gap, atol=1e-10, rtol=0)
    print(f'Static probe radius {RADIUS*1000:g} mm, centre spacing {SPAN*1000:g} mm')
    print('rear_m front_m east_pitch_deg clearance_mm')
    for i in sorted({0, peak, low, len(rear)-1, *knots}):
        print(f'{rear[i]:.3f} {front[i]:.6f} {pitch[i]:+.6f} {gap[i]*1000:.6f}')
    print(f'Peak pitch east/west {pitch[peak]:+.4f}/{downhill.min():+.4f} deg, '
          f'min clearance {gap[low]*1000:.3f} mm '
          f'at ground station {where[low]:.6f} m')

    # Add a synthetic shelf with both edges off the 1 mm grid. Wheel centres
    # at the endpoints and nine knots, and even peak pitch, stay unchanged.
    lo, hi = 3.24025, 3.24575
    a, _, h, grade = next(row for row in top if row[0] < lo < hi < row[1])
    step = (lo, hi, h + (lo-a)*grade + .006, grade)
    f, ry, fy, p, bad, location = sweep(profile + [step], rear)
    hit = bad.argmin()
    unchanged = [0, *knots, hit, -1]
    for clean, changed in zip((front, rear_y, front_y, pitch), (f, ry, fy, p)):
        np.testing.assert_array_equal(changed[unchanged], clean[unchanged])
    require(p.max() == pitch.max() and abs(p-pitch).max() > .8, 'Unexpected pitch response')
    require(location[hit] == hi and bad[hit] < gap.min()-.004, 'Missed interior shelf')
    with np.testing.assert_raises_regex(ValueError, 'Runout clearance changed'):
        check_clearance(bad)
    print(f'PASS {len(rear)} poses, +6 mm synthetic step rejected at {location[hit]:.5f} m, '
          f'clearance {bad[hit]*1000:.3f} mm')


if __name__ == '__main__':
    test_east_runout()
