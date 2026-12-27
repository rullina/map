"""Offline regression checks. All variants stay in memory."""
import io
import json
from contextlib import redirect_stdout
from copy import deepcopy
from pathlib import Path

from check_pair import Fraction, audit, unique

source = Path(__file__).with_name("synthetic.json")
original = source.read_bytes()
pair = json.loads(original, parse_float=Fraction, object_pairs_hook=unique)


def check(name, cells, expected, *markers):
    out = io.StringIO()
    with redirect_stdout(out):
        code = audit(cells)
    assert code == expected and all(m in out.getvalue() for m in markers), (name, out.getvalue())
    print("PASS", name)


check("mixed", pair, 2, "at Z 3 mm 12", "spur 10 8 matches 0", "UNKNOWN outer edge",
      "duplicate ID", "duplicate placement")
a, b = deepcopy(pair)
a["roads"] = a["roads"][:1]
b["curbs"]["north-top"][1][1] = Fraction("1.01")
b["objects"] = [["lamp-2", "lamp", 12, 1, 4]]
clean = [a, b]
check("1 mm inclusive, interior end, separate lamps", clean, 0, "max_mm 1", "shared exits 1 1")
check("reversed", [b, a], 0)
for layer in ("roads", "curbs", "objects"):
    x, y = deepcopy(clean)
    del y[layer]
    check("missing " + layer, [x, y], 2, "UNKNOWN " + layer)
x, y = deepcopy(clean)
y["roads"][0][3] = Fraction("5.00101")
check("over 1 mm", [x, y], 1, "TestWest main", "TestEast main")
y["roads"] = []
check("known empty neighbor exits", [x, y], 1, "matches 0")
x["roads"][0][3] = 10
check("corner", [x, y], 2, "UNKNOWN outer edge")
x, y = deepcopy(clean)
y["roads"].append(y["roads"][0])
check("ambiguous", [x, y], 2, "matches 2")
x, y = deepcopy(clean)
y["curbs"]["north-top"].pop()
check("partial profile", [x, y], 2, "different coverage")
y["curbs"]["south-top"][0][1] = None
check("missing Y", [x, y], 2, "invalid profile")
x, y = deepcopy(clean)
for cell in (x, y):
    u, v, w, h = cell["bounds"]
    cell["bounds"] = [v, u, h, w]
    for row in cell["roads"]:
        row[2], row[3] = row[3], row[2]
check("north-south", [x, y], 0, "shared Z 10")
y["bounds"] = [10, 10, 20, 20]
try:
    audit([x, y])
except ValueError as error:
    assert "full shared edge" in str(error)
    print("PASS corner-only adjacency rejected")
else:
    raise AssertionError("accepted corner-only contact")
assert original == source.read_bytes()
print("PASS fixture unchanged")
