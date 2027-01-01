import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from caesar.cli import main
from caesar.scoring import chi_squared

EXPECTED = {"A": 90, "B": 5, "C": 3, "D": 2}


class ExplodingStdin(io.StringIO):
    def read(self, *args, **kwargs):
        raise AssertionError("standard input must not be read for this invocation")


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


class ExpectedTableMixin:
    def setUp(self):
        self._tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tempdir.cleanup)
        self.directory = Path(self._tempdir.name)

    def write_table(self, content, name="expected.json"):
        path = self.directory / name
        if isinstance(content, (dict, list)):
            path.write_text(json.dumps(content), encoding="utf-8")
        elif isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")
        return path


class ExpectedTableSolvingTests(ExpectedTableMixin, unittest.TestCase):
    def test_detect_uses_the_custom_table(self):
        table = self.write_table(EXPECTED)
        code, out, err = run_cli(
            ["detect", "BBBB", "--alphabet", "ABCD", "--expected", str(table), "--json"]
        )
        payload = json.loads(out)
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(payload["shift"], 1)
        self.assertEqual(payload["text"], "AAAA")
        self.assertEqual(payload["language"], "CUSTOM")
        self.assertEqual(payload["alphabet"], "ABCD")

    def test_brute_best_uses_the_custom_table(self):
        table = self.write_table(EXPECTED)
        code, out, _ = run_cli(
            ["brute", "BBBB", "--alphabet", "ABCD", "--expected", str(table),
             "--best", "2", "--json"]
        )
        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual([entry["shift"] for entry in payload["candidates"]], [1, 0])
        self.assertEqual(payload["candidates"][0]["text"], "AAAA")

    def test_decrypt_auto_uses_the_custom_table(self):
        table = self.write_table(EXPECTED)
        code, out, err = run_cli(
            ["decrypt", "BBBB", "--alphabet", "ABCD", "--auto", "--expected", str(table)]
        )
        self.assertEqual((code, out, err), (0, "AAAA", ""))

    def test_decrypt_auto_json_reports_the_custom_shift(self):
        table = self.write_table(EXPECTED)
        code, out, _ = run_cli(
            ["decrypt", "BBBB", "--alphabet", "ABCD", "--auto", "--expected", str(table),
             "--json"]
        )
        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(payload["shift"], 1)
        self.assertEqual(payload["text"], "AAAA")
        self.assertTrue(payload["auto"])
        self.assertEqual(payload["alphabet"], "ABCD")
        self.assertAlmostEqual(
            payload["score"], chi_squared("AAAA", "ABCD", EXPECTED)
        )

    def test_analyze_reports_scores_for_the_custom_table(self):
        table = self.write_table(EXPECTED)
        code, out, _ = run_cli(
            ["analyze", "BBBB", "--alphabet", "ABCD", "--expected", str(table), "--json"]
        )
        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(payload["best_shift"], 1)
        self.assertAlmostEqual(payload["chi_squared"], chi_squared("BBBB", "ABCD", EXPECTED))
        self.assertAlmostEqual(payload["best_score"], chi_squared("AAAA", "ABCD", EXPECTED))
        self.assertLess(payload["best_score"], payload["chi_squared"])

    def test_lowercase_keys_and_un_normalized_weights_are_accepted(self):
        table = self.write_table({"a": 90, "b": 5, "c": 3, "d": 2})
        code, out, _ = run_cli(
            ["detect", "BBBB", "--alphabet", "ABCD", "--expected", str(table), "--json"]
        )
        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(payload["shift"], 1)
        self.assertEqual(payload["text"], "AAAA")

    def test_language_alphabet_and_default_russian_work_together(self):
        table = self.write_table({"Я": 100.0})
        code, out, _ = run_cli(
            ["detect", "ААА", "--expected", str(table), "--json"]
        )
        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(payload["language"], "RU")
        self.assertEqual(payload["text"], "ЯЯЯ")
        self.assertEqual(payload["shift"], 1)

    def test_table_FILE_is_read_from_input_file_independent_of_text_source(self):
        table = self.write_table(EXPECTED)
        source = self.directory / "cipher.txt"
        source.write_text("BBBB", encoding="utf-8")
        code, out, _ = run_cli(
            ["detect", "--alphabet", "ABCD", "--expected", str(table),
             "--input", str(source), "--json"]
        )
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["shift"], 1)


class ExpectedTableErrorTests(ExpectedTableMixin, unittest.TestCase):
    def assert_table_error(self, content, message):
        table = self.write_table(content)
        code, out, err = run_cli(
            ["detect", "BBBB", "--alphabet", "ABCD", "--expected", str(table)]
        )
        self.assertEqual((code, out), (1, ""))
        self.assertIn("error:", err)
        self.assertIn(message, err)

    def test_missing_file(self):
        missing = self.directory / "missing.json"
        code, out, err = run_cli(
            ["detect", "BBBB", "--alphabet", "ABCD", "--expected", str(missing)]
        )
        self.assertEqual((code, out), (1, ""))
        self.assertIn("cannot read expected frequencies", err)

    def test_invalid_json(self):
        self.assert_table_error("{not json", "not valid JSON")

    def test_invalid_utf8(self):
        self.assert_table_error(b'{"A": 1}\xff', "not valid UTF-8")

    def test_non_object_document(self):
        self.assert_table_error([1, 2, 3], "must be a JSON object")

    def test_empty_object(self):
        self.assert_table_error({}, "must not be empty")

    def test_multi_character_key(self):
        self.assert_table_error({"AB": 1}, "must be a single letter")

    def test_letter_outside_the_alphabet(self):
        self.assert_table_error({"Z": 1}, "not part of the alphabet")

    def test_non_numeric_weight(self):
        self.assert_table_error({"A": "heavy"}, "must be a number")

    def test_boolean_weight(self):
        self.assert_table_error({"A": True}, "must be a number")

    def test_negative_weight(self):
        self.assert_table_error({"A": -1}, "finite non-negative")

    def test_all_zero_weights(self):
        self.assert_table_error({"A": 0, "B": 0}, "positive weight")

    def test_duplicate_letters_after_case_folding(self):
        self.assert_table_error('{"A": 1, "a": 2}', "repeat the letter")


class ExpectedTableUsageTests(ExpectedTableMixin, unittest.TestCase):
    def test_expected_without_auto_is_rejected_for_decrypt(self):
        table = self.write_table(EXPECTED)
        stdout = io.StringIO()
        stderr = io.StringIO()
        code = main(
            ["decrypt", "BBBB", "--alphabet", "ABCD", "--shift", "1",
             "--expected", str(table)],
            stdin=ExplodingStdin(),
            stdout=stdout,
            stderr=stderr,
        )
        self.assertEqual(code, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("--expected", stderr.getvalue())
        self.assertIn("--auto", stderr.getvalue())

    def test_encrypt_does_not_accept_expected(self):
        table = self.write_table(EXPECTED)
        code, _, err = run_cli_capturing_process_streams(
            ["encrypt", "HELLO", "--shift", "3", "--expected", str(table)]
        )
        self.assertEqual(code, 2)
        self.assertIn("unrecognized arguments", err)

    def test_rot13_does_not_accept_expected(self):
        table = self.write_table(EXPECTED)
        code, _, err = run_cli_capturing_process_streams(
            ["rot13", "HELLO", "--expected", str(table)]
        )
        self.assertEqual(code, 2)
        self.assertIn("unrecognized arguments", err)

    def test_help_documents_expected(self):
        for command in ("brute", "detect", "analyze", "decrypt"):
            with self.subTest(command=command):
                code, out, _ = run_cli_capturing_process_streams([command, "--help"])
                self.assertEqual(code, 0)
                self.assertIn("--expected", out)


if __name__ == "__main__":
    unittest.main()
