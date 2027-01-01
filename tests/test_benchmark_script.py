import os
import subprocess
import sys
import unittest
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = REPOSITORY_ROOT / "scripts"


def run_script(name, *arguments):
    environment = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run(
        [sys.executable, str(SCRIPTS / name), *arguments],
        cwd=REPOSITORY_ROOT,
        capture_output=True,
        encoding="utf-8",
        env=environment,
        timeout=120,
    )


class BenchmarkScriptTests(unittest.TestCase):
    def test_small_benchmark_reports_all_operations(self):
        result = run_script("benchmark.py", "--size", "200", "--repeat", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertIn("Benchmark: 200 characters, best of 1 run(s)", result.stdout)
        for expected in (
            "encrypt (EU, 200 chars)",
            "decrypt (EU, 200 chars)",
            "rank_candidates (EU, 26 shifts)",
            "encrypt (RU, 200 chars)",
            "decrypt (RU, 200 chars)",
            "rank_candidates (RU, 33 shifts)",
            "Mchars/s",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, result.stdout)

    def test_size_controls_the_generated_text_length(self):
        result = run_script("benchmark.py", "--size", "15", "--repeat", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("(EU, 15 chars)", result.stdout)
        self.assertIn("(RU, 15 chars)", result.stdout)

    def test_rejects_non_positive_values(self):
        for option in ("--size", "--repeat"):
            for value in ("0", "-1", "many"):
                with self.subTest(option=option, value=value):
                    result = run_script("benchmark.py", option, value)
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(option, result.stderr)

    def test_help_documents_the_options(self):
        result = run_script("benchmark.py", "--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--size", result.stdout)
        self.assertIn("--repeat", result.stdout)


if __name__ == "__main__":
    unittest.main()
