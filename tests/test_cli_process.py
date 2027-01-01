import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from caesar import CaesarCipher

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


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


class ModuleEntryPointTests(unittest.TestCase):
    def test_encrypt_reads_stdin_and_writes_stdout(self):
        result = run_caesar("encrypt", "--shift", "3", "--lang", "en", stdin_text="HELLO\n")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "KHOOR\n")
        self.assertEqual(result.stderr, "")

    def test_decrypt_round_trip_in_russian(self):
        message = "Секретное донесение"
        encrypted = run_caesar("encrypt", message, "--shift", "7")
        self.assertEqual(encrypted.returncode, 0, encrypted.stderr)
        decrypted = run_caesar("decrypt", encrypted.stdout, "--shift", "7")
        self.assertEqual(decrypted.returncode, 0, decrypted.stderr)
        self.assertEqual(decrypted.stdout, message)

    def test_json_output_is_parseable(self):
        result = run_caesar("encrypt", "Привет", "--shift", "3", "--json")
        payload = json.loads(result.stdout)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(payload["text"], "Тулезх")
        self.assertEqual(payload["language"], "RU")

    def test_version_option(self):
        result = run_caesar("--version")
        self.assertEqual(result.returncode, 0)
        self.assertRegex(result.stdout.strip(), r"^caesar \d+\.\d+\.\d+$")

    def test_help_option(self):
        result = run_caesar("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("encrypt", result.stdout)
        self.assertIn("brute", result.stdout)
        self.assertIn("detect", result.stdout)

    def test_missing_command_is_a_usage_error(self):
        result = run_caesar()
        self.assertEqual(result.returncode, 2)
        self.assertIn("COMMAND", result.stderr)

    def test_invalid_shift_is_a_usage_error(self):
        result = run_caesar("encrypt", "HELLO", "--shift", "three")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--shift", result.stderr)

    def test_invalid_language_is_a_usage_error(self):
        result = run_caesar("encrypt", "HELLO", "--shift", "3", "--lang", "DE")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Unsupported language", result.stderr)

    def test_missing_input_file_is_a_runtime_error(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "missing.txt"
            result = run_caesar("encrypt", "--input", str(missing), "--shift", "3")
        self.assertEqual(result.returncode, 1)
        self.assertIn("error:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


class EndToEndCommandTests(unittest.TestCase):
    def setUp(self):
        self._tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tempdir.cleanup)
        self.directory = Path(self._tempdir.name)

    def test_file_based_encrypt_decrypt(self):
        source = self.directory / "plain.txt"
        encrypted = self.directory / "cipher.txt"
        restored = self.directory / "restored.txt"
        source.write_text("Line one\nLine two\n", encoding="utf-8")

        first = run_caesar(
            "encrypt", "--input", str(source), "--output", str(encrypted),
            "--shift", "5", "--lang", "en",
        )
        second = run_caesar(
            "decrypt", "--input", str(encrypted), "--output", str(restored),
            "--shift", "5", "--lang", "en",
        )

        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(first.stdout, "")
        self.assertEqual(restored.read_text(encoding="utf-8"), "Line one\nLine two\n")

    def test_brute_best_output(self):
        ciphertext = CaesarCipher("EU").encrypt("The old lighthouse keeper climbed the narrow stairs every evening and lit the lamp.", 7)
        result = run_caesar("brute", ciphertext, "--lang", "en", "--best", "3")

        self.assertEqual(result.returncode, 0, result.stderr)
        lines = result.stdout.splitlines()
        self.assertEqual(len(lines), 3)
        self.assertTrue(lines[0].startswith(" 7: The old lighthouse keeper"))

    def test_detect_json_output(self):
        ciphertext = CaesarCipher("EU").encrypt(
            "The old lighthouse keeper climbed the narrow stairs every evening and lit the lamp. "
            "Ships passing near the rocky coast depended on that steady beam to find their way "
            "safely into the harbour before the storm arrived.",
            11,
        )
        result = run_caesar("detect", ciphertext, "--lang", "en", "--json")
        payload = json.loads(result.stdout)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(payload["shift"], 11)
        self.assertEqual(payload["command"], "detect")

    def test_alphabets_json_output(self):
        result = run_caesar("alphabets", "--json")
        payload = json.loads(result.stdout)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(set(payload["languages"]), {"EU", "RU"})
        self.assertEqual(payload["aliases"]["EN"], "EU")


if __name__ == "__main__":
    unittest.main()
