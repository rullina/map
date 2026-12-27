#!/usr/bin/env python3
"""Exercise the attribution checker through its command-line entry point."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).with_name("check_source_attribution.py").resolve()
HEADER = "source_id,provider,terms_url,checked_on,credit"
URL = "https://example.invalid/terms"
# Exercise Cyrillic in both free-text fields, including the quoted comma.
PROVIDER = "Fictional provider (Тавда)"
GOOD = f'base-01,{PROVIDER},{URL},2020-02-29,"Credit for Тавда, as required by the terms"'
MARKER = "UNPRINTABLE_INPUT_MARKER"


class AttributionCheck(unittest.TestCase):
    def run_csv(self, data, expected, *, env=None):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root, MARKER + ".csv")
            if data is not None:
                path.write_bytes(data.encode("utf-8") if isinstance(data, str) else data)
            result = subprocess.run(
                [sys.executable, str(TOOL), str(path)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
                env=env,
            )
        self.assertEqual(result.returncode, expected, (result.stdout, result.stderr))
        self.assertNotIn(MARKER, result.stdout + result.stderr)
        self.assertNotIn(URL, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result

    def test_valid_cyrillic_quoted_csv_bom_and_crlf(self):
        self.run_csv("\ufeff" + HEADER + "\r\n" + GOOD + "\r\n", 0)

    def test_empty_catalog_wrong_header_and_extra_column(self):
        for data in (HEADER + "\n", "name,author\n", HEADER + "\n" + GOOD + ",extra\n"):
            with self.subTest(data=data):
                self.run_csv(data, 1)

    def test_duplicate_ids_case_insensitive(self):
        self.run_csv(HEADER + "\n" + GOOD + "\n" + GOOD.replace("base-01", "BASE-01") + "\n", 1)

    def test_missing_attribution_and_provider(self):
        for row in (f"id,Provider,{URL},2020-11-11,", f"id,,{URL},2020-11-11,Credit"):
            with self.subTest(row=row):
                self.run_csv(HEADER + "\n" + row + "\n", 1)

    def test_invalid_or_future_dates(self):
        for day in ("2021-02-29", "2020-2-1", "9999-01-01"):
            with self.subTest(day=day):
                self.run_csv(HEADER + "\n" + GOOD.replace("2020-02-29", day) + "\n", 1)

    def test_bad_url_or_embedded_credentials_never_echoed(self):
        for url in (
            "http://example.invalid/",
            "https:///example.invalid",
            f"https://{MARKER}:secret@example.invalid",
            "https://example.invalid/terms here",
            "https://example.invalid:abc",
            "https://[",
        ):
            with self.subTest(url=url):
                self.run_csv(HEADER + "\n" + GOOD.replace(URL, url) + "\n", 1)


    def test_malformed_https_authorities_are_rejected(self):
        for authority in (
            "example..invalid", "-example.invalid", "example_.invalid",
            "example.invalid:", "[::1]suffix", "%ZZ.invalid",
        ):
            with self.subTest(authority=authority):
                url = f"https://{authority}/terms"
                result = self.run_csv(HEADER + "\n" + GOOD.replace(URL, url) + "\n", 1)
                self.assertNotIn(authority, result.stdout + result.stderr)
                self.assertIn("Row 2: terms_url", result.stderr)

    def test_supported_https_authorities_are_preserved(self):
        for authority in ("пример.invalid", "example.invalid.", "[2001:db8::1]:8443"):
            with self.subTest(authority=authority):
                url = f"https://{authority}/terms"
                self.run_csv(HEADER + "\n" + GOOD.replace(URL, url) + "\n", 0)

    def test_invalid_id_and_control_character_never_echoed(self):
        self.run_csv(HEADER + "\n" + GOOD.replace("base-01", MARKER + " invalid") + "\n", 1)
        self.run_csv(HEADER + "\n" + GOOD.replace("Credit", MARKER + "\nline") + "\n", 1)

    def test_c1_controls_are_rejected_without_echoing_input(self):
        for original, replacement, field in (
            (PROVIDER, MARKER + "\u0080", "provider"),
            ("Credit", MARKER + "\u009f", "credit"),
            (URL, URL + "/" + MARKER + "\u0080", "terms_url"),
        ):
            with self.subTest(field=field):
                result = self.run_csv(HEADER + "\n" + GOOD.replace(original, replacement) + "\n", 1)
                self.assertIn(f"Row 2: {field}:", result.stderr)

    def test_legacy_stream_encoding_does_not_change_cli_results(self):
        env = dict(os.environ, PYTHONIOENCODING="cp1252")
        result = self.run_csv(HEADER + "\n" + GOOD + "\n", 0, env=env)
        self.assertIn("Attribution fields checked", result.stdout)
        result = self.run_csv(HEADER + "\n", 1, env=env)
        self.assertIn("CSV contains no sources", result.stderr)
        result = self.run_csv(None, 2, env=env)
        self.assertIn("Cannot read", result.stderr)
        result = subprocess.run(
            [sys.executable, str(TOOL), "--help"], capture_output=True,
            text=True, encoding="utf-8", env=env, check=False,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Usage:", result.stdout)
        self.assertEqual(result.stderr, "")


    def test_missing_file_invalid_utf8_and_unclosed_quotes(self):
        for blob in (None, b"\xff\xff", HEADER + '\n"unterminated'):
            with self.subTest(blob=blob):
                self.run_csv(blob, 2)


if __name__ == "__main__":
    unittest.main()
