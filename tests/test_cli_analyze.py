import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from caesar import ALPHABET_EU, CaesarCipher
from caesar.cli import main
from caesar.scoring import chi_squared, index_of_coincidence, rank_candidates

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


class AnalyzePlainOutputTests(unittest.TestCase):
    def test_summary_lines(self):
        code, out, err = run_cli(["analyze", "AABBCC", "--lang", "en"])
        self.assertEqual((code, err), (0, ""))
        lines = out.splitlines()
        self.assertEqual(lines[0], f"alphabet: {ALPHABET_EU}")
        self.assertEqual(lines[1], "language: EU")
        self.assertEqual(lines[2], "letters: 6")
        self.assertEqual(lines[3], "index of coincidence: 0.2000")
        self.assertTrue(lines[4].startswith("chi-squared: "))
        # Short text is noisy: the best-scoring shift is not the original one.
        self.assertEqual(lines[5], "best shift: 9")

    def test_letter_table_lists_every_alphabet_letter(self):
        _, out, _ = run_cli(["analyze", "AABBCC", "--lang", "en"])
        table = out.splitlines()[6:]
        self.assertEqual(len(table), 26)
        self.assertEqual(table[0], "A: 2 (33.33%)")
        self.assertEqual(table[1], "B: 2 (33.33%)")
        self.assertEqual(table[2], "C: 2 (33.33%)")
        self.assertEqual(table[3], "D: 0 (0.00%)")
        self.assertEqual(table[25], "Z: 0 (0.00%)")

    def test_english_ciphertext_best_shift_is_recovered(self):
        ciphertext = CaesarCipher("EU").encrypt(ENGLISH_SAMPLE, 7)
        code, out, _ = run_cli(["analyze", ciphertext, "--lang", "en"])
        self.assertEqual(code, 0)
        self.assertIn("best shift: 7", out.splitlines())

    def test_empty_text_reports_zeros(self):
        code, out, _ = run_cli(["analyze", "", "--lang", "en"])
        lines = out.splitlines()
        self.assertEqual(code, 0)
        self.assertEqual(lines[2], "letters: 0")
        self.assertEqual(lines[3], "index of coincidence: 0.0000")
        self.assertEqual(lines[4], "chi-squared: 0.000")
        self.assertEqual(lines[5], "best shift: 0")
        self.assertTrue(all(line.endswith("(0.00%)") for line in lines[6:]))


class AnalyzeJsonTests(unittest.TestCase):
    def test_payload_matches_the_library_functions(self):
        text = "AABBCC"
        code, out, _ = run_cli(["analyze", text, "--lang", "en", "--json"])
        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(payload["command"], "analyze")
        self.assertEqual(payload["language"], "EU")
        self.assertEqual(payload["alphabet"], ALPHABET_EU)
        self.assertEqual(payload["letters"], 6)
        self.assertEqual(payload["counts"]["A"], 2)
        self.assertEqual(len(payload["counts"]), 26)
        self.assertEqual(len(payload["frequencies"]), 26)
        self.assertAlmostEqual(payload["frequencies"]["A"], 100.0 / 3, places=6)
        self.assertAlmostEqual(
            payload["index_of_coincidence"], index_of_coincidence(text, ALPHABET_EU)
        )
        self.assertAlmostEqual(payload["chi_squared"], chi_squared(text, ALPHABET_EU))

    def test_best_shift_and_score_match_ranking(self):
        ciphertext = CaesarCipher("EU").encrypt(ENGLISH_SAMPLE, 11)
        cipher = CaesarCipher("EU")
        best = rank_candidates(cipher, ciphertext)[0]

        code, out, _ = run_cli(["analyze", ciphertext, "--lang", "en", "--json"])
        payload = json.loads(out)

        self.assertEqual(code, 0)
        self.assertEqual(payload["best_shift"], 11)
        self.assertEqual(payload["best_shift"], best[0])
        self.assertAlmostEqual(payload["best_score"], best[2])

    def test_custom_alphabet_statistics(self):
        code, out, _ = run_cli(["analyze", "AABB", "--alphabet", "AB", "--json"])
        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(payload["language"], "CUSTOM")
        self.assertEqual(payload["alphabet"], "AB")
        self.assertEqual(payload["counts"], {"A": 2, "B": 2})
        self.assertEqual(payload["frequencies"], {"A": 50.0, "B": 50.0})
        self.assertAlmostEqual(payload["index_of_coincidence"], 1 / 3)
        self.assertAlmostEqual(payload["chi_squared"], 0.0)
        self.assertEqual(payload["best_shift"], 0)
        self.assertAlmostEqual(payload["best_score"], 0.0)

    def test_russian_is_the_default_language(self):
        code, out, _ = run_cli(["analyze", "Привет", "--json"])
        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(payload["language"], "RU")
        self.assertEqual(len(payload["counts"]), 33)
        self.assertEqual(payload["letters"], 6)


class AnalyzeIoAndUsageTests(unittest.TestCase):
    def test_reads_standard_input(self):
        code, out, _ = run_cli(["analyze", "--lang", "en", "--json"], stdin_text="AABBCC")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["letters"], 6)

    def test_input_and_output_files(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "in.txt"
            target = Path(directory) / "report.json"
            source.write_text("AABBCC", encoding="utf-8")

            code, out, err = run_cli(
                ["analyze", "--lang", "en", "--json", "--input", str(source),
                 "--output", str(target)]
            )

            self.assertEqual((code, out, err), (0, "", ""))
            payload = json.loads(target.read_text(encoding="utf-8"))
            self.assertEqual(payload["command"], "analyze")
            self.assertEqual(payload["letters"], 6)

    def test_help_lists_the_command(self):
        code, out, _ = run_cli_capturing_process_streams(["--help"])
        self.assertEqual(code, 0)
        self.assertIn("analyze", out)

        code, out, _ = run_cli_capturing_process_streams(["analyze", "--help"])
        self.assertEqual(code, 0)
        self.assertIn("--lang", out)
        self.assertIn("--alphabet", out)


if __name__ == "__main__":
    unittest.main()
