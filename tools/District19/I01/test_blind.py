"""Hotel No. 1 F6 sightlines. Run from the repository root with Python 3."""
import json
import runpy
import unittest

VENUE = "stay-lenina-28a"
SHADE, PANE = "Timber blind", "White window"


def bounds(part):
    center, size = part["center"], part["size"]
    return tuple(tuple(center[a] + sign * size[a] / 2 for a in "xyz") for sign in (-1, 1))


def first_hit(boxes, eye, target):
    """Intersect the forward ray with each room-local box, including side faces."""
    ray = tuple(t - e for t, e in zip(target, eye))
    hits = []
    for label, (lo, hi) in boxes.items():
        near, far = 0, float("inf")
        for e, d, a, b in zip(eye, ray, lo, hi):
            if d == 0:
                if not a <= e <= b:
                    break
                continue
            u, v = (a - e) / d, (b - e) / d
            near, far = max(near, min(u, v)), min(far, max(u, v))
            if near > far:
                break
        else:
            hits.append((near, label))
    return min(hits)[1] if hits else None


class HotelBlind(unittest.TestCase):
    def test_visibility(self):
        build = runpy.run_path("tools/Interiors/build.py")
        venues = json.loads(build["SOURCE"].read_bytes())
        hotel, = [v for v in venues if v["id"] == VENUE]
        view = build["compile_views"]([hotel])[0]
        views = json.loads(build["TARGET"].read_bytes())["views"]
        cached, = [v for v in views if v["id"] == VENUE + "-01"]
        self.assertEqual(view, cached, "Recompile interiors.json")

        eye = tuple(view["eye"][a] for a in "xyz")
        self.assertEqual((eye, view["yaw"], view["pitch"], view["fov"]), ((.06, 1.48, 0), 0, 8, 57))
        parts = {p["label"]: p for p in view["parts"]}
        self.assertEqual(len(parts), len(view["parts"]))
        self.assertTrue(all(p["yaw"] == 0 and p["finish"] != "clear" for p in parts.values()))
        # Cylinder envelopes conservatively block rays. Only boxes can be accepted hits.
        boxes = {name: bounds(p) for name, p in parts.items()}

        def expect(point, name):
            self.assertEqual(first_hit(boxes, eye, point), name, point)
            self.assertEqual(parts[name]["shape"], "box")

        front, rear = boxes[SHADE]
        pane_z = boxes[PANE][0][2]
        # Project the blind's lower edge to the pane and straddle it by 1 mm.
        edge = eye[1] + (front[1] - eye[1]) * (pane_z - eye[2]) / (front[2] - eye[2])
        expect((0, edge - .001, pane_z), PANE)
        expect((0, edge + .001, pane_z), SHADE)
        self.assertLess(rear[2], pane_z)

        for i in range(27):
            name = f"Blind slat {i}"
            lo, hi = boxes[name]
            self.assertAlmostEqual(hi[2], front[2], msg=name)
            for x in (-.55, 0, .55):
                expect((x, (lo[1] + hi[1]) / 2, lo[2]), name)
                if i < 26:
                    next_bottom = boxes[f"Blind slat {i + 1}"][0][1]
                    expect((x, (hi[1] + next_bottom) / 2, front[2]), SHADE)


if __name__ == "__main__":
    unittest.main()
