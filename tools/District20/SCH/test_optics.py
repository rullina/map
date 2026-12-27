"""Offline positive and in-memory rejection controls for the frozen G1 cache."""
import argparse
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import struct

from check_finish import PREFIX, check, read, require


def controls(before, after):
    vertices, ids, _ = read(after)
    for key, reason in (("wall_s1_white", "collision"),
                        ("sign_bordeaux", "collision"),
                        ("metal_fence_dark", "collision"),
                        ("trim_window_white", "changed trim_window_white"),
                        (PREFIX+"chalk", "changed "+PREFIX+"chalk"),
                        (PREFIX+"sky", "glass setback"),
                        (PREFIX+"lining", "missing reveal projection")):
        # Move an existing vertex 8 mm, retaining a readable Q01M file.
        modified = bytearray(after)
        # The first chalk corner is shared with the wash. Select the field.
        index = int(ids[key][0, int(key == PREFIX+"chalk")])
        axis = 2 if key in (PREFIX+"sky", PREFIX+"lining") else 0
        struct.pack_into("<f", modified, 16+index*24+4*axis, float(vertices[index, axis])+.008)
        try:
            with redirect_stdout(StringIO()):
                check(before, modified)
        except ValueError as err:
            require(reason in str(err), f"{key} unexpected rejection {err}")
            print(f"Rejected {key} displacement")
        else:
            raise ValueError(f"Accepted {key} displacement")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    before = args.baseline.read_bytes()
    after = args.candidate.read_bytes()
    check(before, after)
    controls(before, after)
