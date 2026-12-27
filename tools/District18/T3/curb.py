"""Tavda T3. Python 3 standard library only. No project files or network needed."""
from itertools import groupby
from pathlib import Path
import csv

OUT = Path(__file__).resolve().parent
WIDTH, HEIGHT = 120, 64
START, STOP = 40, 80
MIN_STEP, ALERT_LENGTH = 48, 20


def fixture(left=0, length=0):
    """Plan view. Move only a rectangle of packed snow across the curb face."""
    if not 0 <= left <= left + length <= WIDTH:
        raise ValueError("Mask outside fixture")
    frame = [bytearray([200] * WIDTH) for _ in range(HEIGHT)]
    for row in frame[32:40]:
        row[:] = bytes([80]) * WIDTH
        row[left:left+length] = bytes([200]) * length
    return frame


def measure(frame):
    """Compare aligned 8-bit grayscale bands, excluding all diagram labels."""
    if len(frame) != HEIGHT or any(len(row) != WIDTH for row in frame):
        raise ValueError("Expected an aligned 120 x 64 grayscale crop")
    def band(x, y):
        return sum(row[x] for row in frame[y:y+8]) / 8

    steps = [abs(band(x, 40) - band(x, 32)) for x in range(WIDTH)]
    weak = (step < MIN_STEP for step in steps[START:STOP])
    gap = max((len(list(run)) for value, run in groupby(weak) if value), default=0)
    return sum(steps) / WIDTH, gap, gap >= ALERT_LENGTH


def check():
    # Values computed independently from the fixed 120-level step.
    cases = [
        ("Clear", 0, 0, (120, 0, False)),
        ("Left margin", 0, 30, (90, 0, False)),
        ("Route centre", 45, 30, (90, 30, True)),
        ("Below limit", 50, 19, (101, 19, False)),
        ("At limit", 50, 20, (100, 20, True)),
        ("Above limit", 50, 21, (99, 21, True)),
        ("Full cover", 0, 120, (0, 40, True)),
    ]
    rows, panels = [], []
    for name, left, length, expected in cases:
        frame = fixture(left, length)
        result = measure(frame)
        if result != expected:
            raise AssertionError((name, result, expected))
        rows.append((name, left, length, *result))
        panels.append((name, frame, result))
    for step, expected_gap in [(47, 40), (48, 0)]:
        frame = fixture()
        for row in frame[32:40]:
            row[:] = bytes([200 - step]) * WIDTH
        if measure(frame) != (step, expected_gap, expected_gap >= ALERT_LENGTH):
            raise AssertionError(f"Step boundary failed at {step}")
    split = fixture(40, 15)
    for row in split[32:40]:
        row[65:80] = bytes([200]) * 15
    if measure(split) != (90, 15, False):
        raise AssertionError("Separated gaps must stay separate")
    for start in range(91):
        overlap = max(0, min(start + 30, 80) - max(start, 40))
        if measure(fixture(start, 30)) != (90, overlap, overlap >= 20):
            raise AssertionError(f"Mask sweep failed at {start}")
    return rows, panels[:3]


def diagram(panels):
    paper, ink, teal, rust = "#f5f6f3", "#142d3c", "#00695f", "#a23a17"
    sheet = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1248 540" '
             'width="1248" height="540" font-family="Segoe UI, Arial, sans-serif">',
             '<title>Contrast along a schematic approach to the gate at 57 Kirova</title>',
             f'<rect width="1248" height="540" fill="{paper}"/>']
    def label(x, y, message, size=18, color=ink, bold=False, anchor="start"):
        sheet.append(f'<text x="{x}" y="{y+size}" font-size="{size}" fill="{color}" '
                     f'font-weight="{700 if bold else 400}" text-anchor="{anchor}">{message}</text>')

    label(40, 26, "TAVDA   /   57 KIROVA      •      PLAN SCHEMATIC      /      SYNTHETIC CURB", 16, teal, True)
    label(40, 60, "Equal snow cover can hide different parts of the curb", 34, ink, True)
    label(40, 114, "Approach from below toward the gate. Brackets mark the middle 40 of 120 columns.", 20)
    for i, (name, frame, (mean, gap, flag)) in enumerate(panels):
        x = 40 + 404 * i
        color = rust if flag else teal
        label(x, 168, name, 23, ink, True)
        sheet.append(f'<g transform="translate({x} 208) scale(3)">')
        y = 0
        for row, lines in groupby(frame):
            h = len(list(lines))
            col = 0
            for level, pixels in groupby(row):
                w = len(list(pixels))
                sheet.append(f'<rect x="{col}" y="{y}" width="{w}" height="{h}" '
                             f'fill="#{level:02x}{level:02x}{level:02x}"/>')
                col += w
            y += h
        sheet.append(f'<path d="M40 8V4H80V8 M60 60V50" stroke="{ink}" fill="none"/>'
                     f'<path d="M60 48l-4 4h8Z" fill="{ink}"/></g>')
        label(x, 417, f"Mean step   {mean:g} / 255", 19)
        label(x, 449, f"Longest gap   {gap} / 40 px", 20, color, True)
        label(x+360, 450, "FLAG" if flag else "NO FLAG", 17, color, True, "end")
    label(40, 502, "Test rule only     •     Flag a run of 20 or more columns with a brightness step below 48 gray levels.", 17)
    return "\n".join(sheet + ["</svg>"])


if __name__ == "__main__":
    rows, panels = check()
    (OUT / "comparison.svg").write_text(diagram(panels), encoding="utf-8")
    with (OUT / "measurements.csv").open("w", newline="", encoding="utf-8") as target:
        writer = csv.writer(target)
        writer.writerow(["case", "mask_start_px", "mask_width_px", "mean_step_levels",
                         "longest_weak_run_px", "flag"])
        writer.writerows(rows)
    print("10 cases and 91 mask positions passed. Mean alone missed the centre gap.")
