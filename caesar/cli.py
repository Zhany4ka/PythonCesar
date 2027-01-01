"""Command-line interface for the Caesar cipher toolkit."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from typing import TextIO

from . import __version__
from .alphabets import normalize_language
from .cipher import CaesarCipher


class CliError(Exception):
    """An error that should be reported to the user without a traceback."""

    def __init__(self, message: str, exit_code: int = 1) -> None:
        super().__init__(message)
        self.exit_code = exit_code


def _language(value: str) -> str:
    try:
        return normalize_language(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from None


def _add_common_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "-l",
        "--lang",
        default="RU",
        type=_language,
        metavar="LANG",
        help="Alphabet language: RU, EN, or EU (EN and EU are aliases). Default: RU.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit a JSON object instead of plain text.",
    )


def build_parser() -> argparse.ArgumentParser:
    """Create the argument parser used by :func:`main`."""
    parser = argparse.ArgumentParser(
        prog="caesar",
        description="Encrypt and decrypt text with a Caesar cipher.",
        epilog=(
            "Examples:\n"
            "  caesar encrypt 'HELLO' --shift 3 --lang en\n"
            "  echo 'KHOOR' | caesar decrypt --shift 3 --lang en\n"
            "  caesar encrypt 'Привет' --shift 5"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
        metavar="COMMAND",
    )

    for name, help_text in (
        ("encrypt", "Encrypt text using a Caesar shift."),
        ("decrypt", "Decrypt text using a Caesar shift."),
    ):
        command = subparsers.add_parser(name, help=help_text)
        command.add_argument(
            "text",
            nargs="?",
            help="Text to process; omit it or pass '-' to read standard input.",
        )
        command.add_argument(
            "-s",
            "--shift",
            type=int,
            required=True,
            help="Shift amount; any integer, reduced modulo the alphabet size.",
        )
        _add_common_options(command)

    return parser


def _read_stdin(stdin: TextIO) -> str:
    if stdin is sys.stdin:
        try:
            stdin.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError, OSError):
            pass
    return stdin.read()


def _read_text(args: argparse.Namespace, stdin: TextIO) -> str:
    if args.text is not None and args.text != "-":
        return args.text
    return _read_stdin(stdin)


def _dispatch(args: argparse.Namespace, stdin: TextIO, stdout: TextIO) -> int:
    text = _read_text(args, stdin)
    cipher = CaesarCipher(args.lang)
    if args.command == "encrypt":
        result = cipher.encrypt(text, args.shift)
    else:
        result = cipher.decrypt(text, args.shift)

    if args.json:
        payload = {
            "command": args.command,
            "language": args.lang,
            "shift": args.shift % cipher.n,
            "text": result,
        }
        stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    else:
        stdout.write(result)
    stdout.flush()
    return 0


def main(
    argv: Sequence[str] | None = None,
    *,
    stdin: TextIO | None = None,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
) -> int:
    """Run the command-line interface and return the process exit code.

    ``argv`` defaults to ``sys.argv[1:]``. The streams can be replaced for
    testing; the standard ``argparse`` help and parse errors always use the
    process streams.
    """
    stdin = sys.stdin if stdin is None else stdin
    stdout = sys.stdout if stdout is None else stdout
    stderr = sys.stderr if stderr is None else stderr
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as error:
        code = error.code
        if code is None:
            return 0
        return code if isinstance(code, int) else 1

    try:
        return _dispatch(args, stdin, stdout)
    except CliError as error:
        stderr.write(f"error: {error}\n")
        stderr.flush()
        return error.exit_code
    except (OSError, UnicodeError) as error:
        stderr.write(f"error: {error}\n")
        stderr.flush()
        return 1
