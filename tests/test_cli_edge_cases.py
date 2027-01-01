import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from caesar import CaesarCipher

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


def run_caesar_bytes(*arguments, stdin_bytes=b""):
    environment = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run(
        [sys.executable, "-m", "caesar", *arguments],
        cwd=REPOSITORY_ROOT,
        input=stdin_bytes,
        capture_output=True,
        env=environment,
        timeout=30,
    )


def run_caesar(*arguments, stdin_text=""):
    result = run_caesar_bytes(*arguments, stdin_bytes=stdin_text.encode("utf-8"))
    return subprocess.CompletedProcess(
        result.args,
        result.returncode,
        result.stdout.decode("utf-8"),
        result.stderr.decode("utf-8"),
    )


class InputEdgeCaseTests(unittest.TestCase):
    def test_invalid_utf8_on_standard_input_is_reported_without_traceback(self):
        result = run_caesar_bytes("encrypt", "--shift", "3", "--lang", "en", stdin_bytes=b"\xff\xfeA")

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        stderr = result.stderr.decode("utf-8", "replace")
        self.assertIn("error:", stderr)
        self.assertIn("utf-8", stderr)
        self.assertNotIn("Traceback", stderr)

    def test_directory_as_input_file_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            result = run_caesar("encrypt", "--input", directory, "--shift", "3", "--lang", "en")

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("cannot read input file", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_empty_standard_input_yields_empty_output(self):
        result = run_caesar("encrypt", "--shift", "3", "--lang", "en")
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))

    def test_input_dash_with_output_file(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "out.txt"
            result = run_caesar(
                "encrypt", "--input", "-", "--output", str(target),
                "--shift", "1", "--lang", "en", stdin_text="ABC",
            )
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))
            self.assertEqual(target.read_text(encoding="utf-8"), "BCD")

    def test_plus_signed_shift_is_accepted(self):
        result = run_caesar("encrypt", "HELLO", "--shift", "+3", "--lang", "en")
        self.assertEqual((result.returncode, result.stdout), (0, "KHOOR"))


class LargeShiftTests(unittest.TestCase):
    HUGE_SHIFT = 10**30

    def test_huge_shift_is_reduced_modulo_the_alphabet_size(self):
        cipher = CaesarCipher("EU")
        result = run_caesar(
            "encrypt", "HELLO", "--shift", str(self.HUGE_SHIFT), "--lang", "en", "--json"
        )
        payload = json.loads(result.stdout)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(payload["shift"], self.HUGE_SHIFT % 26)
        self.assertEqual(payload["text"], cipher.encrypt("HELLO", self.HUGE_SHIFT))

    def test_huge_negative_shift_matches_manual_encryption(self):
        cipher = CaesarCipher("RU")
        shift = -(10**30) - 5
        result = run_caesar("encrypt", "Привет", "--shift", str(shift), "--json")
        payload = json.loads(result.stdout)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(payload["shift"], shift % 33)
        self.assertEqual(payload["text"], cipher.encrypt("Привет", shift))


class EmptyTextTests(unittest.TestCase):
    def test_detect_on_empty_text_reports_shift_zero(self):
        result = run_caesar("detect", "--lang", "en", "--json", stdin_text="")
        payload = json.loads(result.stdout)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(payload["shift"], 0)
        self.assertEqual(payload["text"], "")
        self.assertEqual(payload["score"], 0.0)

    def test_brute_on_empty_text_lists_every_shift_with_empty_candidates(self):
        result = run_caesar("brute", "--lang", "en", "--json", stdin_text="")
        payload = json.loads(result.stdout)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(payload["candidates"]), 26)
        self.assertEqual({entry["text"] for entry in payload["candidates"]}, {""})
        self.assertEqual({entry["score"] for entry in payload["candidates"]}, {0.0})

    def test_analyze_on_punctuation_only_text(self):
        result = run_caesar("analyze", "12345 !?", "--lang", "en", "--json")
        payload = json.loads(result.stdout)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(payload["letters"], 0)
        self.assertEqual(payload["index_of_coincidence"], 0.0)
        self.assertEqual(payload["chi_squared"], 0.0)
        self.assertEqual(set(payload["counts"].values()), {0})
        self.assertEqual(set(payload["frequencies"].values()), {0.0})


if __name__ == "__main__":
    unittest.main()
