import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from caesar import CaesarCipher

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]

ENGLISH_SAMPLE = (
    "The old lighthouse keeper climbed the narrow stairs every evening and lit the lamp. "
    "Ships passing near the rocky coast depended on that steady beam to find their way "
    "safely into the harbour before the storm arrived."
)


def run_caesar(*arguments, stdin_text=""):
    environment = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run(
        [sys.executable, "-m", "caesar", *arguments],
        cwd=REPOSITORY_ROOT,
        input=stdin_text,
        capture_output=True,
        encoding="utf-8",
        env=environment,
        timeout=30,
    )


class NewCommandProcessTests(unittest.TestCase):
    def test_rot13_round_trip(self):
        first = run_caesar("rot13", "Hello, World!")
        self.assertEqual((first.returncode, first.stdout, first.stderr), (0, "Uryyb, Jbeyq!", ""))
        second = run_caesar("rot13", "Hello, World!", "--json")
        self.assertEqual(second.returncode, 0)
        self.assertEqual(json.loads(second.stdout)["text"], "Uryyb, Jbeyq!")

    def test_rot13_reads_standard_input(self):
        result = run_caesar("rot13", stdin_text="KHOOR\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "XUBBE\n")

    def test_analyze_json_output(self):
        result = run_caesar("analyze", "AABBCC", "--lang", "en", "--json")
        payload = json.loads(result.stdout)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(payload["command"], "analyze")
        self.assertEqual(payload["letters"], 6)
        self.assertEqual(payload["counts"]["A"], 2)
        self.assertAlmostEqual(payload["index_of_coincidence"], 0.2)

    def test_analyze_plain_output(self):
        result = run_caesar("analyze", "AABBCC", "--lang", "en")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.startswith("alphabet: ABCDEFGHIJKLMNOPQRSTUVWXYZ\n"))
        self.assertIn("index of coincidence: 0.2000\n", result.stdout)

    def test_decrypt_auto_recovers_the_shift(self):
        ciphertext = CaesarCipher("EU").encrypt(ENGLISH_SAMPLE, 9)
        result = run_caesar("decrypt", ciphertext, "--lang", "en", "--auto")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, ENGLISH_SAMPLE)

    def test_decrypt_auto_json_output(self):
        ciphertext = CaesarCipher("EU").encrypt(ENGLISH_SAMPLE, 4)
        result = run_caesar("decrypt", ciphertext, "--lang", "en", "--auto", "--json")
        payload = json.loads(result.stdout)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(payload["shift"], 4)
        self.assertTrue(payload["auto"])
        self.assertEqual(payload["text"], ENGLISH_SAMPLE)

    def test_decrypt_without_shift_or_auto_is_a_usage_error(self):
        result = run_caesar("decrypt", "KHOOR", "--lang", "en")
        self.assertEqual(result.returncode, 2)
        self.assertIn("error:", result.stderr)
        self.assertIn("--auto", result.stderr)

    def test_custom_alphabet_through_the_module_entry_point(self):
        result = run_caesar("encrypt", "face", "--alphabet", "ABCDEF", "--shift", "1", "--json")
        payload = json.loads(result.stdout)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(payload["text"], "abdf")
        self.assertEqual(payload["language"], "CUSTOM")
        self.assertEqual(payload["alphabet"], "ABCDEF")

    def test_custom_alphabet_and_expected_table(self):
        with tempfile.TemporaryDirectory() as directory:
            table = Path(directory) / "freq.json"
            table.write_text('{"a": 90, "b": 5, "c": 3, "d": 2}', encoding="utf-8")
            result = run_caesar(
                "decrypt", "BBBB", "--alphabet", "ABCD", "--auto",
                "--expected", str(table),
            )
        self.assertEqual((result.returncode, result.stdout), (0, "AAAA"), result.stderr)

    def test_invalid_alphabet_is_a_usage_error(self):
        result = run_caesar("encrypt", "HELLO", "--alphabet", "ABCA", "--shift", "1")
        self.assertEqual(result.returncode, 2)
        self.assertIn("duplicate letters", result.stderr)

    def test_broken_expected_table_is_reported_without_a_traceback(self):
        with tempfile.TemporaryDirectory() as directory:
            table = Path(directory) / "freq.json"
            table.write_text("{not json", encoding="utf-8")
            result = run_caesar("detect", "KHOOR", "--lang", "en", "--expected", str(table))
        self.assertEqual(result.returncode, 1)
        self.assertIn("not valid JSON", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_help_lists_the_new_commands_and_options(self):
        result = run_caesar("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in ("rot13", "analyze", "encrypt", "decrypt", "brute", "detect", "alphabets"):
            with self.subTest(name=name):
                self.assertIn(name, result.stdout)

        for command, option in (
            ("decrypt", "--auto"),
            ("decrypt", "--expected"),
            ("brute", "--expected"),
            ("analyze", "--alphabet"),
        ):
            with self.subTest(command=command, option=option):
                result = run_caesar(command, "--help")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(option, result.stdout)


if __name__ == "__main__":
    unittest.main()
