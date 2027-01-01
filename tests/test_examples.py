import os
import subprocess
import sys
import unittest
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


def run_script(*arguments):
    environment = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run(
        [sys.executable, *arguments],
        cwd=REPOSITORY_ROOT,
        capture_output=True,
        encoding="utf-8",
        env=environment,
        timeout=30,
    )


class ExamplesScriptTests(unittest.TestCase):
    def test_demo_runs_and_prints_every_section(self):
        result = run_script("examples.py")

        self.assertEqual(result.returncode, 0, result.stderr)
        for expected in (
            "Шифротекст: KHOOR",
            "ROT13:",
            "Uryyb, Jbeyq!",
            "Пользовательский алфавит ABCDEF:",
            "face +1 -> abdf",
            "Определённый сдвиг: 7",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, result.stdout)
        self.assertNotIn("Traceback", result.stderr)

    def test_demo_round_trips_every_listed_example(self):
        result = run_script("examples.py")
        for line in result.stdout.splitlines():
            if "Оригинал: " not in line:
                continue
            original = line.split("Оригинал: ", 1)[1]
            self.assertIn(f"Дешифровка: {original}", result.stdout)


if __name__ == "__main__":
    unittest.main()
