"""Run the project's local checks: byte-compilation, unit tests, and a CLI smoke test.

Usage (from any directory)::

    python scripts/check.py

Each step can be skipped with its ``--skip-...`` flag. The script exits with 0
only when every executed step succeeds.
"""

from __future__ import annotations

import argparse
import compileall
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ("caesar", "tests")


def run_compile() -> bool:
    """Byte-compile the package and the tests."""
    ok = True
    for name in SOURCES:
        target = ROOT / name
        if not compileall.compile_dir(str(target), quiet=1):
            ok = False
    return ok


def run_tests() -> bool:
    """Run the unittest suite in a child interpreter."""
    completed = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
        cwd=str(ROOT),
    )
    return completed.returncode == 0


def run_smoke() -> bool:
    """Check that the module entry point still encrypts a known vector."""
    environment = dict(os.environ, PYTHONIOENCODING="utf-8")
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "caesar",
            "encrypt",
            "HELLO",
            "--shift",
            "3",
            "--lang",
            "en",
        ],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=environment,
    )
    return completed.returncode == 0 and completed.stdout == "KHOOR"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run the local checks for the Caesar cipher toolkit.",
    )
    parser.add_argument(
        "--skip-compile",
        action="store_true",
        help="Skip byte-compiling the package and tests.",
    )
    parser.add_argument(
        "--skip-tests",
        action="store_true",
        help="Skip the unittest suite.",
    )
    parser.add_argument(
        "--skip-smoke",
        action="store_true",
        help="Skip the command-line smoke test.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    steps = []
    if not args.skip_compile:
        steps.append(("compile", run_compile))
    if not args.skip_tests:
        steps.append(("unittest", run_tests))
    if not args.skip_smoke:
        steps.append(("smoke", run_smoke))

    failures = []
    for name, step in steps:
        print(f"==> {name}", flush=True)
        try:
            passed = step()
        except OSError as error:
            print(f"FAIL {name}: {error}", flush=True)
            failures.append(name)
            continue
        if passed:
            print(f"PASS {name}", flush=True)
        else:
            print(f"FAIL {name}", flush=True)
            failures.append(name)

    if failures:
        print("Failed steps: " + ", ".join(failures), flush=True)
        return 1
    if not steps:
        print("Nothing to do: every step was skipped.", flush=True)
        return 0
    print(f"All {len(steps)} checks passed.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
