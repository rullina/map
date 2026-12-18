"""Export a standalone, provisional Q02 DSM mesh and preview; no Unity or seam fitting."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Callable


ROOT = Path(__file__).resolve().parents[2]
STEP_M = 30
OBJECT_FILE = "Q02-terrain-draft.obj"
PREVIEW_FILE = "Q02-terrain-draft.svg"
REPORT_FILE = "Q02-terrain-draft.json"
ATTRIBUTION = (
    "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus "
    "Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European "
    "Union and ESA; all rights reserved."
)
SOURCE_INFO = (
    "https://dataspace.copernicus.eu/explore-data/data-collections/"
    "copernicus-contributing-missions/collections-description/COP-DEM"
)


@dataclass(frozen=True)
class HeightMesh:
    vertices: tuple[tuple[float, float, float], ...]
    faces: tuple[tuple[int, int, int], ...]
    columns: int
    rows: int
    step_m: int
    height_base_m: float

    def north_curve(self) -> list[tuple[float, float]]:
        """The north boundary of the actual exported mesh, at its own breakpoints."""
        return [(x, y) for x, y, _ in self.vertices[:self.columns]]


def build_height_mesh(
    xmin: float, zmin: float, width: float, depth: float,
    sample: Callable[[float, float], float], *, height_base_m: float, step_m: int = STEP_M,
) -> HeightMesh:
    values = (xmin, zmin, width, depth, step_m, height_base_m)
    if not all(math.isfinite(value) for value in values) or min(width, depth, step_m) <= 0:
        raise ValueError("Mesh extent and step must be positive and finite")
    if width % step_m or depth % step_m:
        raise ValueError("Mesh extent must be an exact multiple of the sample step")
    columns, rows = int(width // step_m) + 1, int(depth // step_m) + 1
    vertices = []
    for row in range(rows):
        for column in range(columns):
            x, z = column * step_m, row * step_m
            y = float(sample(xmin + x, zmin + z)) - height_base_m
            if not math.isfinite(y):
                raise ValueError("Non-finite elevation in draft input")
            vertices.append((x, round(y, 6), z))
    faces = []
    for row in range(rows - 1):
        for column in range(columns - 1):
            nw = row * columns + column
            sw = nw + columns
            # X east, Y up, Z south. These wind counterclockwise from above (+Y).
            faces.extend(((nw, sw, nw + 1), (nw + 1, sw, sw + 1)))
    return HeightMesh(tuple(vertices), tuple(faces), columns, rows, step_m, height_base_m)


def obj_text(mesh: HeightMesh) -> str:
    lines = ["# Q02 provisional DSM; local unreferenced X east, Y up, Z south (metres).",
             "# Height only. Not fitted to Q01 and not accepted as a seam.",
             f"# {ATTRIBUTION}", "o Q02_draft_surface"]
    lines.extend(f"v {x:.6f} {y:.6f} {z:.6f}" for x, y, z in mesh.vertices)
    lines.extend(f"f {a+1} {b+1} {c+1}" for a, b, c in mesh.faces)
    return "\n".join(lines) + "\n"


def svg_text(mesh: HeightMesh) -> str:
    low = min(y for _, y, _ in mesh.vertices)
    high = max(y for _, y, _ in mesh.vertices)
    vertical_span = high - low
    width, depth = (mesh.columns - 1) * mesh.step_m, (mesh.rows - 1) * mesh.step_m
    # Orthographic projection; the whole model is scaled once, never stretched vertically.
    scale = min(488 / ((width + depth) / math.sqrt(2)),
                220 / ((width + depth) / math.sqrt(6) + vertical_span * math.sqrt(2 / 3)))
    center = 360 - (width - depth) * scale / (2 * math.sqrt(2))

    def project(x: float, y: float, z: float) -> tuple[float, float]:
        return (center + scale * (x - z) / math.sqrt(2),
                140 + scale * ((x + z) / math.sqrt(6) - (y - low) * math.sqrt(2 / 3)))

    def point(index: int) -> str:
        x, y = project(*mesh.vertices[index])
        return f"{x:.2f},{y:.2f}"

    def color(t: float) -> str:
        a, b = (36, 90, 104), (220, 232, 168)
        channels = (round(lo + t * (hi - lo)) for lo, hi in zip(a, b))
        return "#" + "".join(f"{channel:02x}" for channel in channels)

    faces = sorted(mesh.faces, key=lambda tri: sum(
        mesh.vertices[i][0] + mesh.vertices[i][2] + mesh.vertices[i][1] for i in tri))
    polygons = []
    for face in faces:
        average = sum(mesh.vertices[i][1] for i in face) / 3
        t = min(1.0, max(0.0, (average - low) / vertical_span)) if vertical_span else 0.5
        polygons.append(f'<polygon points="{" ".join(point(i) for i in face)}" fill="{color(t)}"/>')

    perimeter = (list(range(mesh.columns))
                 + [i * mesh.columns + mesh.columns - 1 for i in range(1, mesh.rows)]
                 + [(mesh.rows - 1) * mesh.columns + i for i in range(mesh.columns - 2, -1, -1)]
                 + [i * mesh.columns for i in range(mesh.rows - 2, 0, -1)])
    rim = " ".join(point(i) for i in perimeter)
    stops = "".join(f'<stop offset="{i/8}" stop-color="{color(i/8)}"/>' for i in range(9))
    credit_top, credit_bottom = ATTRIBUTION.split(" provided under ", 1)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="720" height="491" viewBox="0 0 720 491"
     role="img" aria-labelledby="heading description">
  <title id="heading">Q02 · Черновой рельеф</title>
  <desc id="description">Самостоятельная схема поверхности Copernicus. Стык не подтверждён.</desc>
  <metadata>{ATTRIBUTION}</metadata>
  <defs><linearGradient id="height">{stops}</linearGradient></defs>
  <rect width="720" height="491" rx="18" fill="#f3f6f1"/>
  <g font-family="system-ui, sans-serif" fill="#193634">
    <text x="32" y="46" font-size="29" font-weight="700">Q02 · Черновой рельеф</text>
    <text x="32" y="72" font-size="14">Copernicus GLO-30 · {width:g} × {depth:g} м · шаг {mesh.step_m:g} м</text>
    <text x="32" y="98" font-size="13" fill="#8a481d">Пробная поверхность · стык с Q01 не подтверждён</text>
  </g>
  <g stroke="#193634" stroke-opacity=".22" stroke-width=".65">
    {"".join(polygons)}
  </g>
  <polygon points="{rim}" fill="none" stroke="#193634" stroke-width="1.25" opacity=".8"/>
  <g font-family="system-ui, sans-serif" fill="#193634" font-size="13">
    <text x="32" y="396">Высота исходной поверхности, м (EGM2008)</text>
    <rect x="32" y="407" width="330" height="9" rx="4" fill="url(#height)"/>
    <text x="32" y="437">{low+mesh.height_base_m:.2f}</text>
    <text x="362" y="437" text-anchor="end">{high+mesh.height_base_m:.2f}</text>
    <text x="688" y="412" text-anchor="end">Только высоты · без привязки</text>
    <text x="688" y="436" text-anchor="end">Без вертикального преувеличения</text>
  </g>
  <g font-family="system-ui, sans-serif" fill="#435b55" font-size="9">
    <text x="32" y="458">{credit_top}</text>
    <text x="32" y="473">provided under {credit_bottom}</text>
  </g>
</svg>
'''


def verify_source(path: Path, expected_digest: str) -> str:
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected_digest:
        raise ValueError("Copernicus raster SHA-256 differs from the documented source")
    return actual


def report_data(mesh: HeightMesh, digest: str, seam_knots: int, seam_error: float) -> dict:
    heights = [y + mesh.height_base_m for _, y, _ in mesh.vertices]
    return {
        "tile": "Q02",
        "status": "provisional_dsm_not_accepted",
        "source": {"name": "Copernicus DEM GLO-30 (DSM)", "sha256": digest,
                   "vertical_reference": "EGM2008", "info": SOURCE_INFO,
                   "attribution": ATTRIBUTION},
        "grid": {"sample_step_m": mesh.step_m, "columns": mesh.columns, "rows": mesh.rows,
                 "vertices": len(mesh.vertices), "triangles": len(mesh.faces),
                 "horizontal_size_m": [(mesh.columns-1)*mesh.step_m, (mesh.rows-1)*mesh.step_m],
                 "source_elevation_range_m": [round(min(heights), 6), round(max(heights), 6)]},
        "frame": {"unit": "metre", "axis_order": ["east", "up", "south"],
                  "is_georeferenced": False, "horizontal_origin": "northwest corner of mesh",
                  "source_height_offset_subtracted_m": mesh.height_base_m,
                  "datum_transformed": False, "snap_or_fit": False},
        "north_edge_diagnostic": {
            "reference": "published Q01 south profile",
            "mesh_knots": mesh.columns,
            "combined_knots": seam_knots,
            "max_abs_delta_m": round(seam_error, 6),
            "accepted": False,
            "note": "Numeric only; between draft vertices the height is linear interpolation.",
        },
    }


def readme_text(mesh: HeightMesh, seam_error: float) -> str:
    return f"""Q02 · Черновой рельеф вне Unity

Откройте {PREVIEW_FILE} в браузере или загрузите {OBJECT_FILE} в 3D-просмотрщик.
В OBJ метры, X на восток, Y вверх, Z на юг. Начало X/Z в северо-западном углу листа.
Географической привязки в файле нет. Схема не преувеличивает вертикальный масштаб.

Источник: Copernicus DEM GLO-30, модель отражающей поверхности, не чистого грунта.
Высоты взяты билинейной интерполяцией с шагом {mesh.step_m:g} м, Y = H − {mesh.height_base_m:g} м;
преобразования вертикального датума, подгонки к Q01 и изменения исходных данных нет.
В модели только высоты: без зданий, дорог и других объектов.

Численное расхождение северной кромки этой сетки с опубликованной южной кромкой Q01:
максимум {seam_error:.3f} м. Значения между вершинами сетки интерполированы.
Стык не принят. Совпадение многих точек Terrarium из предыдущей диагностики
не является независимым геодезическим контролем из-за вероятного общего источника.
Q02 не добавлен в Unity. Подробности и SHA-256 исходника в {REPORT_FILE}.

{ATTRIBUTION}
{SOURCE_INFO}
"""


def write_bundle(directory: Path, mesh: HeightMesh, digest: str, seam_knots: int,
                 seam_error: float) -> None:
    if directory.resolve().is_relative_to(ROOT):
        raise ValueError("Choose a new output directory outside the repository")
    files = {
        OBJECT_FILE: obj_text(mesh),
        PREVIEW_FILE: svg_text(mesh),
        REPORT_FILE: json.dumps(report_data(mesh, digest, seam_knots, seam_error),
                                ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        "README.txt": readme_text(mesh, seam_error),
    }
    directory.mkdir()
    for name, contents in files.items():
        (directory / name).write_bytes(contents.encode("utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--copernicus", type=Path, required=True, help="Pinned GLO-30 raster")
    parser.add_argument("--output-dir", type=Path, required=True,
                        help="New directory outside the repository, with an existing parent")
    args = parser.parse_args()
    try:
        # Keep the synthetic mesh tests independent of GDAL. Reuse the diagnostic's pinned
        # input, centre-of-pixel sampler and numeric height convention for the real draft.
        from diagnostic_sources import HEIGHT_BASE, HASHES, copernicus, gate, gdal

        digest = verify_source(args.copernicus, HASHES[0])
        gdal.UseExceptions()
        cells = gate.load_bounds(ROOT / "map/cells.csv")
        q1, q2 = cells["Q01"], cells["Q02"]
        if gate.shared_sides(q1, q2) != ("S", "N"):
            raise ValueError("Nominal Q01 / Q02 edge is not as expected")
        if (q2.xmax - q2.xmin, q2.zmax - q2.zmin) != (300, 300):
            raise ValueError("Nominal Q02 size is not 300 × 300 m")
        dataset = gdal.Open(str(args.copernicus))
        sample, _ = copernicus(dataset)
        mesh = build_height_mesh(q2.xmin, q2.zmin, q2.xmax-q2.xmin, q2.zmax-q2.zmin,
                                 sample, height_base_m=HEIGHT_BASE)
        # Read the reference only after building the shape. It never feeds the sampler.
        published = gate.reference_curves(ROOT / "docs/Q01/border_heights.csv", q1)["S"]
        seam_knots, seam_error = gate.compare_curves(published, mesh.north_curve())
        write_bundle(args.output_dir, mesh, digest, seam_knots, seam_error)
    except ImportError:
        parser.exit(1, "Error: the draft CLI requires GDAL Python bindings and NumPy.\n")
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(f"Draft exported: {len(mesh.vertices)} vertices, {len(mesh.faces)} triangles."
          f" North-edge diagnostic: {seam_error:.3f} m maximum; seam not accepted.")


if __name__ == "__main__":
    main()
