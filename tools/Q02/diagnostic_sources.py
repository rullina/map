"""Build two *diagnostic*, non-Unity profiles from the named Q02 source rasters.

Does not download, fit, or modify any source, and does not accept a seam.
Requires Python bindings for GDAL and NumPy. See docs/Q02/T06_SOURCE_CHECK.md.
"""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
from osgeo import gdal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import check_border_profile as gate

LON0, LAT0 = 65.274283, 58.043420
SX, SZ, HEIGHT_BASE = 58918.784086, 111319.490793, 44
TERRARIUM_X, TERRARIUM_Y, TERRARIUM_ZOOM = 2790, 1232, 12
HASHES = (
    'b09fa348085217e9b8c04465c5752cabfed0a3f4749538660c02329872740076',
    '7a16d7d97a5a1283d4c8b64280572edab25f9e6c89542f6fd2224e0903e0a946',
)


def bilinear(a, px, py):
    c, r = math.floor(px), math.floor(py)
    if not (0 <= r < a.shape[0] - 1 and 0 <= c < a.shape[1] - 1):
        raise ValueError('sampling point outside source raster')
    u, v = px - c, py - r
    q = a[r:r+2, c:c+2]
    if not np.isfinite(q).all() or abs(q).max() > 10000:
        raise ValueError('invalid elevation in source raster')
    return float((1-v)*((1-u)*q[0, 0]+u*q[0, 1])+v*((1-u)*q[1, 0]+u*q[1, 1]))


def copernicus(dataset):
    ox, dx, skewx, oz, skewz, dz = dataset.GetGeoTransform()
    if skewx or skewz or dx <= 0 or dz >= 0 or dataset.GetMetadataItem('AREA_OR_POINT') != 'Point':
        raise ValueError('unexpected Copernicus grid')
    values = dataset.ReadAsArray()

    def sample(x, z):
        lon, lat = LON0 + x / SX, LAT0 - z / SZ
        return bilinear(values, (lon-ox)/dx-.5, (lat-oz)/dz-.5)

    return sample, [(ox+(i+.5)*dx-LON0)*SX for i in range(dataset.RasterXSize)]


def terrarium(dataset):
    rgb = dataset.ReadAsArray().astype(float)
    if rgb.shape != (3, 256, 256):
        raise ValueError('unexpected Terrarium RGB tile')
    values = rgb[0]*256 + rgb[1] + rgb[2]/256 - 32768
    world = 256 * 2**TERRARIUM_ZOOM

    def sample(x, z):
        lon, lat = LON0 + x / SX, LAT0 - z / SZ
        px = world*(lon+180)/360-256*TERRARIUM_X-.5
        py = world*(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2-256*TERRARIUM_Y-.5
        return bilinear(values, px, py)

    columns = [(((256*TERRARIUM_X+i+.5)/world)*360-180-LON0)*SX for i in range(256)]
    return sample, columns


def output_profile(path, box, sample, cols):
    length = box.xmax - box.xmin
    native = [x-box.xmin for x in cols if box.xmin < x < box.xmax]
    offsets = {float(i) for i in range(math.floor(length)+1)} | {length}
    offsets |= {round(x, 7) for x in native if abs(x-round(x)) > gate.POSITION_TOLERANCE_M}
    with path.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(gate.HEADER)
        for off in sorted(offsets):
            x, z = box.xmin + off, box.zmin
            writer.writerow(('N', f'{off:.7f}', f'{x:.7f}', f'{z:.7f}', f'{sample(x,z)-HEIGHT_BASE:.7f}'))
    return len(native)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--copernicus', type=Path, required=True)
    cli.add_argument('--terrarium', type=Path, required=True)
    cli.add_argument('--output-dir', type=Path, required=True)
    args = cli.parse_args()
    for path, digest in zip((args.copernicus, args.terrarium), HASHES):
        with path.open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != digest:
                raise SystemExit(f'Source hash differs: {path.name}. Check the documented source.')
    gdal.UseExceptions()
    cells = gate.load_bounds(ROOT/'map/cells.csv')
    q1, q2 = cells['Q01'], cells['Q02']
    if gate.shared_sides(q1, q2) != ('S', 'N'):
        raise SystemExit('Nominal edge is no longer Q01:S / Q02:N')
    reference = gate.reference_curves(ROOT/'docs/Q01/border_heights.csv', q1)['S']
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, path, make in (('copernicus', args.copernicus, copernicus), ('terrarium', args.terrarium, terrarium)):
        dataset = gdal.Open(str(path))
        sample, columns = make(dataset)
        output = args.output_dir/f'Q02-north-{name}-diagnostic.csv'
        source_cols = output_profile(output, q2, sample, columns)
        candidate = gate.edge_curve(gate.load_profiles(output, 'Diagnostic')['N'], q2, 'N', 'Diagnostic')
        a, b = [v[0] for v in reference], [v[0] for v in candidate]
        knots, maximum = gate.compare_curves(reference, candidate)
        residuals = [gate.curve_height(candidate, b, x)-gate.curve_height(reference, a, x) for x in sorted(set(a)|set(b))]
        summary = dict(source_columns=source_cols, profile_points=len(candidate), combined_knots=knots,
                       min_m=min(residuals), max_m=max(residuals), max_abs_m=maximum,
                       median_m=float(np.median(residuals)), preflight_pass=not gate.height_mismatches(maximum))
        print(name, json.dumps(summary, sort_keys=True))


if __name__ == '__main__':
    main()
