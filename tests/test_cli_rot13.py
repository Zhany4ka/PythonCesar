import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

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


class Rot13CommandTests(unittest.TestCase):
    def test_rot13_of_positional_text(self):
        code, out, err = run_cli(["rot13", "Hello, World!"])
        self.assertEqual((code, out, err), (0, "Uryyb, Jbeyq!", ""))

    def test_rot13_is_its_own_inverse(self):
        code, encrypted, _ = run_cli(["rot13", "The Quick Brown Fox"])
        self.assertEqual(code, 0)
        self.assertEqual(encrypted, "Gur Dhvpx Oebja Sbk")
        code, decrypted, _ = run_cli(["rot13", encrypted])
        self.assertEqual((code, decrypted), (0, "The Quick Brown Fox"))

    def test_rot13_reads_standard_input(self):
        code, out, _ = run_cli(["rot13"], stdin_text="KHOOR")
        self.assertEqual((code, out), (0, "XUBBE"))

    def test_dash_reads_standard_input(self):
        code, out, _ = run_cli(["rot13", "-"], stdin_text="abc")
        self.assertEqual((code, out), (0, "nop"))

    def test_non_latin_text_is_unchanged(self):
        message = "Привет, мир! 123 — ☃"
        self.assertEqual(run_cli(["rot13", message])[:2], (0, message))

    def test_empty_text_produces_empty_output(self):
        code, out, err = run_cli(["rot13", ""])
        self.assertEqual((code, out, err), (0, "", ""))

    def test_json_payload(self):
        code, out, _ = run_cli(["rot13", "Hello", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(
            json.loads(out),
            {"command": "rot13", "language": "EU", "shift": 13, "text": "Uryyb"},
        )

    def test_input_and_output_files(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "in.txt"
            target = Path(directory) / "out.txt"
            source.write_text("Hello\nWorld\n", encoding="utf-8")

            code, out, err = run_cli(
                ["rot13", "--input", str(source), "--output", str(target)]
            )

            self.assertEqual((code, out, err), (0, "", ""))
            self.assertEqual(target.read_text(encoding="utf-8"), "Uryyb\nJbeyq\n")

    def test_language_options_are_not_accepted(self):
        for option in (["--lang", "en"], ["--alphabet", "ABCD"]):
            with self.subTest(option=option):
                code, _, err = run_cli_capturing_process_streams(["rot13", "abc", *option])
                self.assertEqual(code, 2)
                self.assertIn("unrecognized arguments", err)

    def test_help_mentions_rot13_and_io_options(self):
        code, out, _ = run_cli_capturing_process_streams(["--help"])
        self.assertEqual(code, 0)
        self.assertIn("rot13", out)

        code, out, _ = run_cli_capturing_process_streams(["rot13", "--help"])
        self.assertEqual(code, 0)
        self.assertIn("--input", out)
        self.assertIn("--output", out)
        self.assertIn("--json", out)


if __name__ == "__main__":
    unittest.main()
