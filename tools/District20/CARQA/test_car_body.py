"""Synthetic TVD1 controls with one position/normal/color/UV record per corner."""

from hashlib import sha256
import unittest

import numpy as np

from check_car_body import HEADER, VERTEX, check_body


BODY = "V01_pale"
WINDOW = "V01_glazing"
EXCLUDED_TRIM = "V01_unresolved_disc"
TETRA = [
    ((0, 0, 0), (0, 1, 0), (1, 0, 0)),
    ((0, 0, 0), (1, 0, 0), (0, 0, 1)),
    ((0, 0, 0), (0, 0, 1), (0, 1, 0)),
    ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
]


def tvd1(batches, alpha=255):
    material_ranges = []
    all_triangles = []
    for name, triangles, overrides in batches:
        all_triangles.extend(triangles)
        material_ranges.append(dict(name=name, indices=3 * len(triangles),
                                    cutoff=0, both=False, leaf=False) | overrides)
    triangles = np.array(all_triangles, dtype=float)
    a, b, c = triangles.transpose(1, 0, 2)
    normal = np.cross(b - a, c - a)
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    n = triangles.size // 3
    vertices = np.zeros(n, dtype=VERTEX)
    vertices["position"] = triangles.reshape(-1, 3)
    vertices["normal"] = np.repeat(normal, 3, axis=0)
    vertices["color"] = [255, 255, 255, alpha]
    indices = np.arange(n, dtype="<u4")
    data = (HEADER.pack(b"TVD1", n, n, len(material_ranges))
            + vertices.tobytes() + indices.tobytes())
    return data, dict(vertices=n, triangles=len(triangles), materials=material_ranges,
                      sha256=sha256(data).hexdigest())


def shell(triangles=TETRA, **window_flags):
    return [(BODY, triangles[:3], {}), (WINDOW, triangles[3:], window_flags)]


def codes(batches, **options):
    return check_body(*tvd1(batches, **options))["issues"]


class CarBodyFixtures(unittest.TestCase):
    def test_closed_outward_shell_with_material_seam(self):
        result = check_body(*tvd1(shell()))
        self.assertEqual(result["issues"], [])
        self.assertEqual(result["components"], [4])
        self.assertEqual(result["glazing_triangles"], 1)
        self.assertAlmostEqual(result["signed_volumes_m3"][0], 1 / 6)

    def test_uncompensated_reflection_is_inside_out_even_with_rebaked_normals(self):
        reflected = np.asarray(TETRA) * [-1, 1, 1]
        result = check_body(*tvd1(shell(reflected)))
        self.assertEqual(result["issues"], ["inward_shell"])
        self.assertAlmostEqual(result["signed_volumes_m3"][0], -1 / 6)
        self.assertEqual(codes(shell(reflected[:, [0, 2, 1]])), [])

    def test_a_single_flipped_window_with_rebaked_normals(self):
        triangles = TETRA[:3] + [TETRA[3][::-1]]
        result = check_body(*tvd1(shell(triangles)))
        self.assertEqual(result["issues"], ["inconsistent_winding"])
        self.assertEqual(result["winding_conflicts"], 3)
        self.assertEqual(result["opposed_faces"], 0)

    def test_inward_normal_on_glazing_with_unchanged_winding(self):
        data, mesh = tvd1(shell())
        raw = bytearray(data)
        vertices = np.frombuffer(raw, VERTEX, mesh["vertices"], HEADER.size)
        vertices["normal"][-3:] *= -1
        mesh["sha256"] = sha256(raw).hexdigest()
        result = check_body(raw, mesh)
        self.assertEqual(result["issues"], ["opposed_normal"])
        self.assertEqual(result["glazing_opposed_faces"], 1)

    def test_disconnected_closed_shell_even_with_corner_contact(self):
        extra = -np.asarray(TETRA)[:, [0, 2, 1]]
        batches = shell() + [("body_fragment", extra, {})]
        result = check_body(*tvd1(batches))
        self.assertEqual(result["issues"], ["disconnected_shell"])
        self.assertEqual(result["components"], [4, 4])
        self.assertTrue(all(volume > 0 for volume in result["signed_volumes_m3"]))

    def test_excluded_trim_is_outside_body_scope(self):
        extra = np.asarray(TETRA) + [2, 0, 0]
        self.assertEqual(codes(shell() + [(EXCLUDED_TRIM, extra, {})]), [])

    def test_missing_window_leaves_open_shell(self):
        self.assertEqual(codes([(BODY, TETRA[:3], {})]),
                         ["missing_glazing_material", "open_shell"])

    def test_paint_replacing_all_glazing_fails_material_contract(self):
        self.assertEqual(codes([(BODY, TETRA, {})]), ["missing_glazing_material"])

    def test_glazing_cannot_use_cutout_or_mask_bad_winding_with_two_sides(self):
        self.assertEqual(codes(shell(cutoff=0.5)), ["glazing_cutout"])
        self.assertEqual(codes(shell(both=True)), ["glazing_surface_flags"])
        self.assertEqual(codes(shell(leaf=True)), ["glazing_surface_flags"])

    def test_vertex_alpha_does_not_control_field_surface_visibility(self):
        self.assertEqual(codes(shell(), alpha=0), [])

    def test_duplicated_window_has_nonmanifold_edges(self):
        self.assertEqual(codes(shell() + [("duplicate", TETRA[3:], {})]),
                         ["duplicate_face", "nonmanifold_edge"])

    def test_bad_runtime_index_ranges_and_bytes(self):
        data, mesh = tvd1(shell())
        with self.assertRaisesRegex(ValueError, "byte count"):
            check_body(data[:-1], mesh)
        with self.assertRaisesRegex(ValueError, "digest"):
            check_body(data[:-1] + bytes([1]), mesh)
        mesh["materials"][0]["indices"] -= 3
        with self.assertRaisesRegex(ValueError, "material index ranges"):
            check_body(data, mesh)


if __name__ == "__main__":
    unittest.main()
