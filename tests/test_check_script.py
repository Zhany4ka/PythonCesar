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


class CheckScriptTests(unittest.TestCase):
    def test_help_lists_the_skippable_steps(self):
        result = run_script("check.py", "--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        for option in ("--skip-compile", "--skip-tests", "--skip-smoke"):
            with self.subTest(option=option):
                self.assertIn(option, result.stdout)

    def test_compile_and_smoke_steps_pass(self):
        result = run_script("check.py", "--skip-tests")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PASS compile", result.stdout)
        self.assertIn("PASS smoke", result.stdout)
        self.assertIn("All 2 checks passed.", result.stdout)

    def test_skipping_every_step_is_not_an_error(self):
        result = run_script("check.py", "--skip-compile", "--skip-tests", "--skip-smoke")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Nothing to do", result.stdout)

    def test_unknown_option_is_a_usage_error(self):
        result = run_script("check.py", "--unknown")
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
