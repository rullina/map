"""Synthetic regression tests for validate_drive.py. No game files required."""

import contextlib
import io
import math
from pathlib import Path
import tempfile
import unittest

import validate_drive as validator


HEADER = "route,step,x,y,z,speed_mps,front_N,drop_m,slip_mps,support,stuck"


def synthetic():
    """Make five independent sample blocks. Physical eligibility begins at tick 321."""
    blocks = []
    for run, route in enumerate((0, 1, 2, 3, 2), 1):
        block = []
        end = 920 if route == 2 else 620
        x = 1.85 if route == 3 else -1.28
        for t in range(5, end + 1, 5):
            z = -7 + .019 * (t - 5)
            speed, front, slip = 1.9, 6200, .1
            drop = 0
            if route == 1:
                drop = {300: .008, 325: -.009}.get(t, 0)
            if route == 2:
                z = -7 + (5.725 if run == 3 else 5.735) * min((t - 5) / 315, 1)
            held = route == 2 and t >= 325
            if held:
                speed, front, drop, slip = .01, 200, .08, 2.5
            block.append([str(route), str(t), f"{x:.5f}", "0.00000", f"{z:.5f}",
                          f"{speed:.5f}", f"{front:.2f}", f"{drop:.5f}", f"{slip:.3f}",
                          str(held), str(held and t >= 620)])
        blocks.append(block)
    return blocks


def encode(blocks):
    lines = [HEADER] + [",".join(row) for block in blocks for row in block]
    return "\r\n".join(lines) + "\r\n"


def check(text):
    return validator.validate(io.StringIO(text, newline=""))


class DriveTests(unittest.TestCase):
    def setUp(self):
        self.blocks = synthetic()

    def row(self, run, step):
        return self.blocks[run - 1][step // 5 - 1]

    def reject(self, reason):
        with self.assertRaisesRegex(ValueError, reason):
            check(encode(self.blocks))

    def change(self, run, step, column, value, reason):
        row = self.row(run, step)
        saved = row[column]
        with self.subTest(run=run, step=step, field=HEADER.split(",")[column], value=value):
            row[column] = value
            try:
                self.reject(reason)
            finally:
                row[column] = saved

    def test_valid(self):
        report = check(encode(self.blocks))
        self.assertIn("runs=5 samples=740 traps=2 controls=3", report)
        self.assertEqual(report.count("hold_samples=120 stuck_from=620"), 2)
        self.assertNotIn("identical", report)

    def test_deterministic_repeat_after_bypass(self):
        self.blocks[4] = [row[:] for row in self.blocks[2]]
        self.assertIn("identical sampled repeat", check(encode(self.blocks)))

    def test_structure(self):
        ok = encode(self.blocks)
        for bad in ("", HEADER, ok.replace("front_N", "front", 1), ok + "\r\n",
                    ok + ok, ok.replace("0,5,", "0,5,,", 1), ok.replace("0,5,", "0,", 1),
                    ok.rsplit("\r\n", 2)[0], ok.replace("0,10,", "\r\n0,10,", 1)):
            with self.subTest(length=len(bad)), self.assertRaises(ValueError):
                check(bad)

    def test_no_sorting_merging_or_extra_runs(self):
        a, b, c, d, e = self.blocks
        for blocks in ((b, a, c, d, e), (a, b, c, e, d), (a, b, c, d),
                       (a, b, c + e, d), (a, b, c, d, e, e),
                       (a, b, c[:50] + e[50:], d, e[:50])):
            with self.subTest(count=len(blocks)), self.assertRaises(ValueError):
                check(encode(blocks))

    def test_missing_duplicate_reordered_and_reset_steps(self):
        block = self.blocks[2]
        for part in ([], [block[48], block[48]], [block[49], block[48]]):
            with self.subTest(length=len(part)):
                self.blocks[2] = block[:48] + part + block[50:]
                self.reject("step")
        self.blocks[2] = block
        for key in ("5", "0", "246", "245.0", "0245", "NaN"):
            self.change(3, 245, 1, key, "step")
        self.change(5, 5, 0, "2.0", "route")

    def test_numeric_and_boolean_tokens(self):
        for column in range(2, 9):
            for token in ("NaN", "Infinity", "-inf", "1e999", "9" * 320, "", "1_0"):
                self.change(1, 10, column, token, "finite")
        for column in (9, 10):
            for token in ("TRUE", "false", "1", "", " False"):
                self.change(1, 10, column, token, "True or False")
        for column, value in ((5, "-0.1"), (6, "-1"), (6, "22401"), (7, "0.09001"), (8, "-1")):
            self.change(2, 20, column, value, "impossible")

    def test_restart_and_teleport(self):
        self.change(5, 5, 4, "-1.275", "fresh start")
        self.change(4, 5, 2, "-1.28", "fresh start")
        self.change(3, 5, 9, "True", "fresh start")
        self.change(4, 325, 3, "3.0", "jump")

    def test_no_false_positives_even_on_one_sample(self):
        for run in (1, 2, 4):
            for column in (9, 10):
                self.change(run, 365, column, "True", "false support or stuck")
            self.change(run, 620, 5, "0.99999", "control needs")
        self.change(2, 300, 7, "0.00599", "bowl response")
        self.row(2, 300)[7] = "0.00600"
        self.change(2, 325, 7, "-0.00599", "bowl response")
        self.row(2, 620)[5] = "1.00000"
        check(encode(self.blocks))

    def test_acceleration_is_not_a_bowl(self):
        self.row(2, 55)[7] = "0.01302"
        self.row(2, 300)[7] = "0.00000"
        self.reject("bowl response")

    def test_wrong_bypass_origin(self):
        self.change(4, 5, 2, "1.68", "fresh start")

    def test_bypass_detour_returns_to_lane(self):
        # Divert towards the washout and back at the same distance per sample.
        x, z = 1.85, -7
        for row in self.blocks[3][1:]:
            previous_x = x
            phase = (int(row[1]) - 5) / 615
            x = 1.85 - 1.26 * math.sin(math.pi * phase) ** 2
            z += math.sqrt((.05 * float(row[5])) ** 2 - (x - previous_x) ** 2)
            row[2], row[4] = f"{x:.5f}", f"{z:.5f}"
        self.reject("run 4 route 3 step 50 - bypass x")

    def test_bypass_lateral_limits(self):
        # The corridor stays centred on the nominal lane even with a valid start offset.
        self.row(4, 5)[2] = "1.87000"
        self.row(4, 310)[2] = "1.79500"
        self.row(4, 490)[2] = "1.90500"
        check(encode(self.blocks))
        for step in (10, 310, 490, 620):
            for x in ("1.79499", "1.90501"):
                self.change(4, step, 2, x, f"run 4 route 3 step {step} - bypass x")

    def test_wrong_control_destination(self):
        for final in (3, 8, 2.99999, 8.00001):
            with self.subTest(final=final):
                for row in self.blocks[3]:
                    row[4] = f"{-7 + (final + 7) * (int(row[1]) - 5) / 615:.5f}"
                if 3 <= final <= 8:
                    check(encode(self.blocks))
                else:
                    self.reject("control needs")

    def test_relabelled_control(self):
        self.blocks[0] = [["0"] + row[1:] for row in self.blocks[1]]
        self.reject("flat trace")

    def test_each_trap_needs_its_own_window_and_final_flag(self):
        for run in (3, 5):
            self.change(run, 920, 10, "False", "missing sustained")
            self.change(run, 615, 10, "True", "invalid support")
            self.change(run, 50, 10, "True", "premature")
            for step in (325, 465, 620, 855, 920):
                for col, bad in ((9, "False"), (5, "0.09000"), (6, "600.01"),
                                 (7, "0.06999"), (8, "0.999")):
                    self.change(run, step, col, bad, "invalid support")
            self.change(run, 905, 10, "False", "premature")

    def test_sixty_qualifying_samples_can_end_with_one_flag(self):
        for row in self.blocks[4]:
            t = int(row[1])
            if t >= 325:
                row[5:11] = ["0.08999", "600.00", "0.07000", "1.000",
                             str(t >= 625), str(t == 920)]
        self.assertIn("hold_samples=60 stuck_from=920", check(encode(self.blocks)))
        self.change(5, 625, 9, "False", "invalid support")

    def test_anchored_motion_in_three_dimensions(self):
        for col in (2, 3):
            for row in self.blocks[4]:
                fraction = max(0, int(row[1]) - 325) / 595
                row[col] = f"{(-1.28 if col == 2 else 0) + .06 * fraction:.5f}"
        self.reject("3D displacement")

    def test_one_diagonal_excursion_in_second_trap(self):
        # Hold starts at tick 621. Only the final sample can be flagged.
        for row in self.blocks[4]:
            t = int(row[1])
            if t >= 325:
                row[9:11] = [str(t >= 625), str(t == 920)]
            if t >= 625:
                i = (t - 625) // 5
                delta = .002 * min(i, 59 - i, 28)
                row[2:4] = [f"{-1.28 + delta:.5f}", f"{delta:.5f}"]
                row[5] = "0.07000"
        self.assertIn("max_displacement_m=0.07920", check(encode(self.blocks)))
        self.row(5, 770)[2:4] = ["-1.22200", "0.05800"]
        self.reject("run 5 route 2 step 770 .*0.082024")

    def test_motion_limit_and_transient_excursion(self):
        self.row(3, 475)[3] = "0.08000"
        check(encode(self.blocks))
        self.change(3, 475, 3, "0.08001", "3D displacement")
        self.change(5, 850, 3, "-0.09", "3D displacement")

    def test_trench_position(self):
        for stop in (-2.125, -.425, -2.12501, -.42499):
            with self.subTest(stop=stop):
                for row in self.blocks[2]:
                    row[4] = f"{-7 + (stop + 7) * min((int(row[1]) - 5) / 315, 1):.5f}"
                if -2.125 <= stop <= -.425:
                    check(encode(self.blocks))
                else:
                    self.reject("outside trench")

    def test_cli_read_only_bom_encoding_and_exit_codes(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as tmp:
            trace = Path(tmp) / "drive.csv"
            for data, code in ((None, 2), (b"\xff", 1), (b'"broken', 1),
                               (encode(self.blocks).encode("utf-8-sig"), 0)):
                with self.subTest(code=code):
                    if data is not None:
                        trace.write_bytes(data)
                    out, err = io.StringIO(), io.StringIO()
                    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                        self.assertEqual(validator.main([str(trace)]), code)
                    self.assertEqual(bool(err.getvalue()), code != 0)
                    self.assertEqual("PASS" in out.getvalue(), code == 0)
                    if data is not None:
                        self.assertEqual(trace.read_bytes(), data)
                        self.assertEqual(list(trace.parent.iterdir()), [trace])
                    else:
                        self.assertFalse(trace.exists())


if __name__ == "__main__":
    unittest.main()
