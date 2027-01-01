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


class CliFileTests(unittest.TestCase):
    def setUp(self):
        self._tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tempdir.cleanup)
        self.directory = Path(self._tempdir.name)

    def _write(self, relative_path, content, *, encoding="utf-8"):
        path = self.directory / relative_path
        path.write_text(content, encoding=encoding, newline="")
        return path

    def test_input_file_is_encrypted(self):
        source = self._write("message.txt", "HELLO\n")

        code, out, err = run_cli(
            ["encrypt", "--input", str(source), "--shift", "3", "--lang", "en"]
        )

        self.assertEqual((code, out, err), (0, "KHOOR\n", ""))

    def test_input_file_with_byte_order_mark_is_decoded(self):
        source = self.directory / "bom.txt"
        source.write_bytes(b"\xef\xbb\xbfHELLO")

        code, out, _ = run_cli(
            ["encrypt", "--input", str(source), "--shift", "1", "--lang", "en"]
        )

        self.assertEqual((code, out), (0, "IFMMP"))

    def test_input_dash_reads_standard_input(self):
        code, out, _ = run_cli(
            ["encrypt", "--input", "-", "--shift", "1", "--lang", "en"], stdin_text="ABC"
        )
        self.assertEqual((code, out), (0, "BCD"))

    def test_output_file_contains_exact_result(self):
        target = self.directory / "out.txt"

        code, out, err = run_cli(
            ["encrypt", "HELLO", "--shift", "3", "--lang", "en", "--output", str(target)]
        )

        self.assertEqual((code, out, err), (0, "", ""))
        self.assertEqual(target.read_text(encoding="utf-8"), "KHOOR")

    def test_decrypt_from_file_to_file_preserves_text(self):
        original = "First line\nSecond line\n\n"
        source = self._write("plain.txt", original)
        encrypted = self.directory / "cipher.txt"
        decrypted = self.directory / "roundtrip.txt"

        code, _, _ = run_cli(
            ["encrypt", "--input", str(source), "--output", str(encrypted),
             "--shift", "5", "--lang", "en"]
        )
        self.assertEqual(code, 0)
        code, _, _ = run_cli(
            ["decrypt", "--input", str(encrypted), "--output", str(decrypted),
             "--shift", "5", "--lang", "en"]
        )

        self.assertEqual(code, 0)
        self.assertEqual(decrypted.read_text(encoding="utf-8"), original)

    def test_output_dash_writes_to_stdout(self):
        code, out, _ = run_cli(
            ["encrypt", "HELLO", "--shift", "1", "--lang", "en", "--output", "-"]
        )
        self.assertEqual((code, out), (0, "IFMMP"))

    def test_json_output_can_be_written_to_a_file(self):
        target = self.directory / "result.json"

        code, out, _ = run_cli(
            ["encrypt", "HELLO", "--shift", "3", "--lang", "en", "--json",
             "--output", str(target)]
        )

        self.assertEqual((code, out), (0, ""))
        payload = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual(payload["text"], "KHOOR")

    def test_input_and_positional_text_cannot_be_combined(self):
        source = self._write("message.txt", "HELLO")

        code, out, err = run_cli(
            ["encrypt", "HELLO", "--input", str(source), "--shift", "3", "--lang", "en"]
        )

        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("--input", err)
        self.assertIn("error:", err)

    def test_missing_input_file_reports_an_error(self):
        missing = self.directory / "missing.txt"

        code, out, err = run_cli(["encrypt", "--input", str(missing), "--shift", "3"])

        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("cannot read input file", err)

    def test_invalid_utf8_input_file_reports_an_error(self):
        source = self.directory / "broken.txt"
        source.write_bytes(b"HELLO\xff\xfe")

        code, out, err = run_cli(
            ["encrypt", "--input", str(source), "--shift", "3", "--lang", "en"]
        )

        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("not valid UTF-8", err)

    def test_output_to_missing_directory_reports_an_error(self):
        target = self.directory / "missing" / "out.txt"

        code, out, err = run_cli(
            ["encrypt", "HELLO", "--shift", "3", "--lang", "en", "--output", str(target)]
        )

        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("cannot write output file", err)

    def test_no_temporary_files_are_left_behind(self):
        target = self.directory / "out.txt"

        code, _, _ = run_cli(
            ["encrypt", "HELLO", "--shift", "3", "--lang", "en", "--output", str(target)]
        )

        self.assertEqual(code, 0)
        self.assertEqual(sorted(path.name for path in self.directory.iterdir()), ["out.txt"])


class FailedRunKeepsOutputTests(unittest.TestCase):
    def setUp(self):
        self._tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tempdir.cleanup)
        self.directory = Path(self._tempdir.name)

    def test_output_that_is_a_directory_reports_an_error_and_leaves_no_temp_files(self):
        target = self.directory / "taken"
        target.mkdir()

        code, out, err = run_cli(
            ["encrypt", "HELLO", "--shift", "3", "--lang", "en", "--output", str(target)]
        )

        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("cannot write output file", err)
        self.assertTrue(target.is_dir())
        self.assertEqual(sorted(path.name for path in self.directory.iterdir()), ["taken"])

    def test_output_is_not_created_when_input_is_missing(self):
        target = self.directory / "output.txt"

        code, _, _ = run_cli(
            ["encrypt", "--input", str(self.directory / "missing.txt"),
             "--shift", "3", "--output", str(target)]
        )

        self.assertEqual(code, 1)
        self.assertFalse(target.exists())
        self.assertEqual(list(self.directory.iterdir()), [])

    def test_existing_output_is_preserved_when_input_is_missing(self):
        target = self.directory / "existing.txt"
        target.write_text("keep me", encoding="utf-8")

        code, _, err = run_cli(
            ["encrypt", "--input", str(self.directory / "missing.txt"),
             "--shift", "3", "--output", str(target)]
        )

        self.assertEqual(code, 1)
        self.assertIn("cannot read input file", err)
        self.assertEqual(target.read_text(encoding="utf-8"), "keep me")

    def test_existing_output_is_replaced_on_success(self):
        target = self.directory / "existing.txt"
        target.write_text("old content", encoding="utf-8")

        code, _, _ = run_cli(
            ["encrypt", "HELLO", "--shift", "1", "--lang", "en", "--output", str(target)]
        )

        self.assertEqual(code, 0)
        self.assertEqual(target.read_text(encoding="utf-8"), "IFMMP")

    def test_same_file_can_be_used_for_input_and_output(self):
        path = self.directory / "data.txt"
        path.write_text("HELLO WORLD", encoding="utf-8")

        code, _, _ = run_cli(
            ["encrypt", "--input", str(path), "--output", str(path),
             "--shift", "4", "--lang", "en"]
        )
        self.assertEqual(code, 0)
        self.assertEqual(path.read_text(encoding="utf-8"), "LIPPS ASVPH")

        code, _, _ = run_cli(
            ["decrypt", "--input", str(path), "--output", str(path),
             "--shift", "4", "--lang", "en"]
        )
        self.assertEqual(code, 0)
        self.assertEqual(path.read_text(encoding="utf-8"), "HELLO WORLD")


if __name__ == "__main__":
    unittest.main()
