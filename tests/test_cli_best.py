import contextlib
import io
import json
import unittest

from caesar import CaesarCipher
from caesar.cli import main


ENGLISH_SAMPLE = (
    "The old lighthouse keeper climbed the narrow stairs every evening and lit the lamp. "
    "Ships passing near the rocky coast depended on that steady beam to find their way "
    "safely into the harbour before the storm arrived."
)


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


class BestCandidatesTests(unittest.TestCase):
    def setUp(self):
        self.ciphertext = CaesarCipher("EU").encrypt(ENGLISH_SAMPLE, 7)

    def test_best_limits_output_and_puts_most_likely_first(self):
        code, out, err = run_cli(
            ["brute", self.ciphertext, "--lang", "en", "--best", "3"]
        )

        self.assertEqual((code, err), (0, ""))
        lines = out.splitlines()
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[0], f" 7: {ENGLISH_SAMPLE}")

    def test_best_greater_than_alphabet_size_returns_all_candidates(self):
        code, out, _ = run_cli(
            ["brute", "KHOOR", "--lang", "en", "--best", "100"]
        )
        self.assertEqual(code, 0)
        self.assertEqual(len(out.splitlines()), 26)

    def test_best_json_is_sorted_by_score(self):
        code, out, _ = run_cli(
            ["brute", self.ciphertext, "--lang", "en", "--best", "4", "--json"]
        )

        payload = json.loads(out)
        candidates = payload["candidates"]
        self.assertEqual(code, 0)
        self.assertEqual(len(candidates), 4)
        self.assertEqual(candidates[0]["shift"], 7)
        self.assertEqual(candidates[0]["text"], ENGLISH_SAMPLE)
        self.assertEqual(
            [entry["score"] for entry in candidates],
            sorted(entry["score"] for entry in candidates),
        )

    def test_best_one_shows_only_the_top_candidate(self):
        code, out, _ = run_cli(
            ["brute", self.ciphertext, "--lang", "en", "--best", "1"]
        )
        self.assertEqual(code, 0)
        self.assertEqual(len(out.splitlines()), 1)
        self.assertTrue(out.startswith(" 7: "))

    def test_best_accepts_short_option(self):
        code, out, _ = run_cli(
            ["brute", self.ciphertext, "--lang", "en", "-n", "2"]
        )
        self.assertEqual(code, 0)
        self.assertEqual(len(out.splitlines()), 2)

    def test_best_rejects_non_positive_values(self):
        for value in ("0", "-1", "two"):
            with self.subTest(value=value):
                code, _, err = run_cli_capturing_process_streams(
                    ["brute", "KHOOR", "--lang", "en", "--best", value]
                )
                self.assertEqual(code, 2)
                self.assertIn("--best", err)

    def test_best_does_not_affect_encrypt_command(self):
        code, _, err = run_cli_capturing_process_streams(
            ["encrypt", "HELLO", "--shift", "3", "--lang", "en", "--best", "2"]
        )
        self.assertEqual(code, 2)
        self.assertIn("unrecognized arguments", err)


if __name__ == "__main__":
    unittest.main()
