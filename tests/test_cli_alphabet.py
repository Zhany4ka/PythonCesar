import contextlib
import io
import json
import unittest

from caesar.cli import main


def run_cli(args, stdin_text=""):
    stdin = io.StringIO(stdin_text)
    stdout = io.StringIO()
    stderr = io.StringIO()
    code = main(args, stdin=stdin, stdout=stdout, stderr=stderr)
    return code, stdout.getvalue(), stderr.getvalue()


def run_cli_capturing_process_streams(args):
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(args, stdin=io.StringIO(""), stdout=io.StringIO(), stderr=io.StringIO())
    return code, out.getvalue(), err.getvalue()


class CustomAlphabetEncryptTests(unittest.TestCase):
    def test_encrypts_with_a_custom_alphabet(self):
        code, out, err = run_cli(
            ["encrypt", "face", "--alphabet", "ABCDEF", "--shift", "1"]
        )
        self.assertEqual((code, out, err), (0, "abdf", ""))

    def test_alphabet_is_normalized_to_uppercase(self):
        code, out, _ = run_cli(
            ["encrypt", "face", "--alphabet", "abcdef", "--shift", "1"]
        )
        self.assertEqual((code, out), (0, "abdf"))

    def test_letters_outside_the_custom_alphabet_are_kept(self):
        code, out, _ = run_cli(
            ["encrypt", "Hello, face! 123", "--alphabet", "ABCDEF", "--shift", "2"]
        )
        self.assertEqual((code, out), (0, "Hallo, bcea! 123"))

    def test_round_trip_with_a_non_latin_alphabet(self):
        code, encrypted, _ = run_cli(
            ["encrypt", "абвгд", "--alphabet", "АБВГД", "--shift", "4"]
        )
        self.assertEqual(code, 0)
        code, decrypted, _ = run_cli(
            ["decrypt", encrypted, "--alphabet", "абвгд", "--shift", "4"]
        )
        self.assertEqual((code, decrypted), (0, "абвгд"))

    def test_reads_text_from_standard_input(self):
        code, out, _ = run_cli(
            ["encrypt", "--alphabet", "ABCDEF", "--shift", "1"], stdin_text="face"
        )
        self.assertEqual((code, out), (0, "abdf"))

    def test_json_payload_records_the_custom_alphabet(self):
        code, out, _ = run_cli(
            ["encrypt", "face", "--alphabet", "ABCDEF", "--shift", "1", "--json"]
        )
        self.assertEqual(code, 0)
        self.assertEqual(
            json.loads(out),
            {
                "command": "encrypt",
                "language": "CUSTOM",
                "shift": 1,
                "text": "abdf",
                "alphabet": "ABCDEF",
            },
        )

    def test_json_payload_for_builtin_language_has_no_alphabet_key(self):
        code, out, _ = run_cli(
            ["encrypt", "HELLO", "--shift", "3", "--lang", "en", "--json"]
        )
        self.assertEqual(code, 0)
        self.assertNotIn("alphabet", json.loads(out))


class CustomAlphabetAnalysisTests(unittest.TestCase):
    def test_brute_force_uses_custom_alphabet_size(self):
        code, out, _ = run_cli(["brute", "cde", "--alphabet", "ABCDEF"])
        lines = out.splitlines()
        self.assertEqual(code, 0)
        self.assertEqual(len(lines), 6)
        self.assertEqual(lines[2], " 2: abc")

    def test_brute_json_marks_the_custom_alphabet(self):
        code, out, _ = run_cli(
            ["brute", "cde", "--alphabet", "ABCDEF", "--json"]
        )
        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(payload["language"], "CUSTOM")
        self.assertEqual(payload["alphabet"], "ABCDEF")
        self.assertEqual(len(payload["candidates"]), 6)

    def test_detect_json_marks_the_custom_alphabet(self):
        code, out, _ = run_cli(
            ["detect", "abc", "--alphabet", "ABCDEF", "--json"]
        )
        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(payload["language"], "CUSTOM")
        self.assertEqual(payload["alphabet"], "ABCDEF")
        # Without a custom frequency table every shift scores the same, so the
        # ranking carries no information; for this input the stable order keeps
        # shift 0 first.
        self.assertEqual(payload["shift"], 0)

    def test_builtin_payloads_still_report_the_canonical_language(self):
        code, out, _ = run_cli(["detect", "KHOOR", "--lang", "en", "--json"])
        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(payload["language"], "EU")
        self.assertNotIn("alphabet", payload)


class CustomAlphabetUsageTests(unittest.TestCase):
    def test_lang_and_alphabet_are_mutually_exclusive(self):
        code, _, err = run_cli_capturing_process_streams(
            ["encrypt", "HELLO", "--shift", "3", "--lang", "en", "--alphabet", "ABCDEF"]
        )
        self.assertEqual(code, 2)
        self.assertIn("not allowed with argument", err)

    def test_alphabet_validation_errors_are_usage_errors(self):
        cases = {
            "A": "at least two letters",
            "ABCA": "duplicate letters",
            "AB1": "letters only",
        }
        for alphabet, message in cases.items():
            with self.subTest(alphabet=alphabet):
                code, _, err = run_cli_capturing_process_streams(
                    ["encrypt", "HELLO", "--alphabet", alphabet, "--shift", "1"]
                )
                self.assertEqual(code, 2)
                self.assertIn(message, err)

    def test_help_documents_the_alphabet_option(self):
        code, out, _ = run_cli_capturing_process_streams(["encrypt", "--help"])
        self.assertEqual(code, 0)
        self.assertIn("--alphabet", out)

    def test_alphabet_can_be_used_with_input_files(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "in.txt"
            target = Path(directory) / "out.txt"
            source.write_text("cde", encoding="utf-8")
            code, out, err = run_cli(
                ["decrypt", "--alphabet", "ABCDEF", "--input", str(source),
                 "--output", str(target), "--shift", "2"]
            )
            self.assertEqual((code, out, err), (0, "", ""))
            self.assertEqual(target.read_text(encoding="utf-8"), "abc")


if __name__ == "__main__":
    unittest.main()
