"""Command-line interface for the Caesar cipher toolkit."""

from __future__ import annotations

import argparse
import json
import math
import os
import stat
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path
from typing import TextIO

from . import __version__
from .alphabets import ALPHABETS, LANGUAGE_ALIASES, normalize_language
from .cipher import CaesarCipher
from .scoring import (
    chi_squared,
    index_of_coincidence,
    letter_counts,
    letter_frequencies,
    rank_candidates,
)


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


def _alphabet(value: str) -> str:
    try:
        return CaesarCipher(alphabet=value).alphabet
    except (TypeError, ValueError) as error:
        raise argparse.ArgumentTypeError(str(error)) from None


def _positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected a positive integer, got {value!r}") from None
    if number < 1:
        raise argparse.ArgumentTypeError("value must be at least 1")
    return number


def _add_language_options(parser: argparse.ArgumentParser) -> None:
    languages = parser.add_mutually_exclusive_group()
    languages.add_argument(
        "-l",
        "--lang",
        default="RU",
        type=_language,
        metavar="LANG",
        help="Alphabet language: RU, EN, or EU (EN and EU are aliases). Default: RU.",
    )
    languages.add_argument(
        "--alphabet",
        type=_alphabet,
        metavar="LETTERS",
        help=(
            "Use a custom alphabet instead of --lang: at least two unique letters, "
            "for example ABCDEF."
        ),
    )


def _add_io_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit a JSON object instead of plain text.",
    )
    parser.add_argument(
        "-i",
        "--input",
        dest="input_file",
        metavar="FILE",
        help="Read text from FILE instead of positional TEXT or standard input. Use - for standard input.",
    )
    parser.add_argument(
        "-o",
        "--output",
        dest="output_file",
        metavar="FILE",
        help="Write the result to FILE instead of standard output. Use - for standard output.",
    )


def _add_common_options(parser: argparse.ArgumentParser) -> None:
    _add_language_options(parser)
    _add_io_options(parser)


def _add_expected_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--expected",
        metavar="FILE",
        help=(
            "Read expected letter weights from a JSON object mapping letters to "
            "non-negative numbers; used to score and rank candidates."
        ),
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
        if name == "encrypt":
            command.add_argument(
                "-s",
                "--shift",
                type=int,
                required=True,
                help="Shift amount; any integer, reduced modulo the alphabet size.",
            )
        else:
            shift = command.add_mutually_exclusive_group()
            shift.add_argument(
                "-s",
                "--shift",
                type=int,
                help="Shift amount; any integer, reduced modulo the alphabet size.",
            )
            shift.add_argument(
                "--auto",
                action="store_true",
                help="Recover the shift with frequency analysis instead of --shift.",
            )
            _add_expected_option(command)
        _add_common_options(command)

    brute = subparsers.add_parser(
        "brute", help="Show every possible decryption of a ciphertext."
    )
    brute.add_argument(
        "text",
        nargs="?",
        help="Ciphertext to analyze; omit it or pass '-' to read standard input.",
    )
    brute.add_argument(
        "-n",
        "--best",
        type=_positive_int,
        metavar="N",
        help="Only show the N most likely candidates, ordered by frequency-analysis score.",
    )
    _add_expected_option(brute)
    _add_common_options(brute)

    detect = subparsers.add_parser(
        "detect", help="Guess the shift using frequency analysis."
    )
    detect.add_argument(
        "text",
        nargs="?",
        help="Ciphertext to analyze; omit it or pass '-' to read standard input.",
    )
    _add_expected_option(detect)
    _add_common_options(detect)

    analyze = subparsers.add_parser(
        "analyze",
        help="Show letter statistics and the most likely shift for a text.",
    )
    analyze.add_argument(
        "text",
        nargs="?",
        help="Text to analyze; omit it or pass '-' to read standard input.",
    )
    _add_expected_option(analyze)
    _add_common_options(analyze)

    alphabets = subparsers.add_parser(
        "alphabets", help="List supported alphabets and language aliases."
    )
    alphabets.add_argument(
        "--json",
        action="store_true",
        help="Emit a JSON object instead of plain text.",
    )

    rot13 = subparsers.add_parser(
        "rot13", help="Apply ROT13 to Latin letters; other characters are unchanged."
    )
    rot13.add_argument(
        "text",
        nargs="?",
        help="Text to process; omit it or pass '-' to read standard input.",
    )
    _add_io_options(rot13)

    return parser


def _read_stdin(stdin: TextIO) -> str:
    if stdin is sys.stdin:
        try:
            stdin.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError, OSError):
            pass
    return stdin.read()


def _cipher_for(args: argparse.Namespace) -> CaesarCipher:
    """Build the cipher selected by ``--lang`` or ``--alphabet``."""
    if args.alphabet is not None:
        cipher = CaesarCipher(alphabet=args.alphabet)
        args.lang = cipher.lang
        return cipher
    return CaesarCipher(args.lang)


def _with_custom_alphabet(payload: dict, cipher: CaesarCipher) -> dict:
    """Record the alphabet in a JSON payload when it is not a built-in language."""
    if cipher.lang == "CUSTOM":
        payload["alphabet"] = cipher.alphabet
    return payload


def _load_expected(path_text: str, cipher: CaesarCipher) -> dict[str, float]:
    """Read and validate a JSON frequency table for *cipher*'s alphabet.

    The file must contain a JSON object mapping single letters to finite,
    non-negative weights. Keys are case-insensitive and must belong to the
    cipher alphabet; weights do not need to sum to 100.
    """
    path = Path(path_text)
    try:
        raw = path.read_bytes()
    except OSError as error:
        raise CliError(
            f"cannot read expected frequencies {path_text!r}: {error.strerror or error}"
        ) from None
    try:
        document = json.loads(raw.decode("utf-8-sig"))
    except UnicodeDecodeError as error:
        raise CliError(
            f"expected frequencies {path_text!r} is not valid UTF-8: {error}"
        ) from None
    except json.JSONDecodeError as error:
        raise CliError(
            f"expected frequencies {path_text!r} is not valid JSON: {error}"
        ) from None
    if not isinstance(document, dict):
        raise CliError(
            "expected frequencies must be a JSON object mapping letters to weights"
        )
    if not document:
        raise CliError("expected frequencies must not be empty")

    table: dict[str, float] = {}
    for key, value in document.items():
        if not isinstance(key, str) or len(key) != 1 or not key.isalpha():
            raise CliError(f"expected frequencies key {key!r} must be a single letter")
        letter = key.upper()
        if letter not in cipher.alphabet:
            raise CliError(
                f"expected frequencies letter {key!r} is not part of the alphabet"
            )
        if letter in table:
            raise CliError(f"expected frequencies repeat the letter {letter!r}")
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise CliError(
                f"expected frequencies weight for {key!r} must be a number"
            )
        weight = float(value)
        if not math.isfinite(weight) or weight < 0:
            raise CliError(
                f"expected frequencies weight for {key!r} must be a finite "
                "non-negative number"
            )
        table[letter] = weight
    if sum(table.values()) <= 0:
        raise CliError(
            "expected frequencies must assign positive weight to at least one letter"
        )
    return table


def _read_text(args: argparse.Namespace, stdin: TextIO) -> str:
    if args.input_file is not None and args.text is not None:
        raise CliError("--input cannot be combined with positional TEXT", 2)
    if args.input_file is not None and args.input_file != "-":
        path = Path(args.input_file)
        try:
            raw = path.read_bytes()
        except OSError as error:
            raise CliError(
                f"cannot read input file {args.input_file!r}: {error.strerror or error}"
            ) from None
        try:
            return raw.decode("utf-8-sig")
        except UnicodeDecodeError as error:
            raise CliError(
                f"input file {args.input_file!r} is not valid UTF-8: {error}"
            ) from None
    if args.text is not None and args.text != "-":
        return args.text
    return _read_stdin(stdin)


def _default_output_mode() -> int:
    """Return the mode a regular file created by ``open`` would receive."""
    current_umask = os.umask(0)
    os.umask(current_umask)
    return 0o666 & ~current_umask


def _apply_output_mode(temp_name: str, target: Path) -> None:
    """Give the replacement file the permissions it should have.

    ``tempfile.mkstemp`` creates its file with mode ``0600``. Replacing an
    existing output with it would silently drop the original permissions, and
    a brand new output would ignore the process umask. The chmod is best
    effort: failing to adjust permissions must not discard a written result.
    """
    try:
        mode = stat.S_IMODE(target.stat().st_mode)
    except OSError:
        mode = _default_output_mode()
    try:
        os.chmod(temp_name, mode)
    except OSError:
        pass


def _write_output(text: str, output_file: str | None, stdout: TextIO) -> None:
    if output_file is None or output_file == "-":
        stdout.write(text)
        stdout.flush()
        return
    target = Path(output_file)
    directory = str(target.parent) if str(target.parent) else "."
    try:
        handle, temp_name = tempfile.mkstemp(
            prefix=f".{target.name}.", suffix=".tmp", dir=directory
        )
    except OSError as error:
        raise CliError(
            f"cannot write output file {output_file!r}: {error.strerror or error}"
        ) from None
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="") as stream:
            stream.write(text)
        _apply_output_mode(temp_name, target)
        os.replace(temp_name, target)
    except BaseException as error:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        if isinstance(error, OSError):
            raise CliError(
                f"cannot write output file {output_file!r}: {error.strerror or error}"
            ) from None
        raise


def _dispatch(args: argparse.Namespace, stdin: TextIO, stdout: TextIO) -> int:
    if args.command == "alphabets":
        if args.json:
            payload = {
                "languages": dict(ALPHABETS),
                "aliases": dict(LANGUAGE_ALIASES),
            }
            output = json.dumps(payload, ensure_ascii=False) + "\n"
        else:
            lines = [
                f"{name}: {alphabet}" for name, alphabet in ALPHABETS.items()
            ]
            aliases = ", ".join(
                f"{alias} -> {canonical}"
                for alias, canonical in LANGUAGE_ALIASES.items()
            )
            lines.append(f"aliases: {aliases}")
            output = "\n".join(lines) + "\n"
        stdout.write(output)
        stdout.flush()
        return 0

    if args.command == "decrypt" and args.shift is None and not args.auto:
        raise CliError("decrypt requires --shift or --auto", 2)
    if (
        args.command == "decrypt"
        and args.expected is not None
        and not args.auto
    ):
        raise CliError("--expected requires --auto for decrypt", 2)

    text = _read_text(args, stdin)
    if args.command == "rot13":
        result = CaesarCipher("EU").encrypt(text, 13)
        if args.json:
            payload = {
                "command": "rot13",
                "language": "EU",
                "shift": 13,
                "text": result,
            }
            _write_output(
                json.dumps(payload, ensure_ascii=False) + "\n",
                args.output_file,
                stdout,
            )
        else:
            _write_output(result, args.output_file, stdout)
        return 0

    cipher = _cipher_for(args)
    expected = None
    expected_path = getattr(args, "expected", None)
    if expected_path is not None:
        expected = _load_expected(expected_path, cipher)

    if args.command == "analyze":
        counts = letter_counts(text, cipher.alphabet)
        frequencies = letter_frequencies(text, cipher.alphabet)
        letters = sum(counts.values())
        coincidence = index_of_coincidence(text, cipher.alphabet)
        score = chi_squared(text, cipher.alphabet, expected)
        shift, _, best_score = rank_candidates(cipher, text, expected)[0]
        if args.json:
            payload = {
                "command": "analyze",
                "language": args.lang,
                "alphabet": cipher.alphabet,
                "letters": letters,
                "counts": counts,
                "frequencies": frequencies,
                "index_of_coincidence": coincidence,
                "chi_squared": score,
                "best_shift": shift,
                "best_score": best_score,
            }
            _write_output(
                json.dumps(payload, ensure_ascii=False) + "\n",
                args.output_file,
                stdout,
            )
        else:
            lines = [
                f"alphabet: {cipher.alphabet}",
                f"language: {args.lang}",
                f"letters: {letters}",
                f"index of coincidence: {coincidence:.4f}",
                f"chi-squared: {score:.3f}",
                f"best shift: {shift}",
            ]
            lines.extend(
                f"{letter}: {counts[letter]} ({frequencies[letter]:.2f}%)"
                for letter in cipher.alphabet
            )
            _write_output("\n".join(lines) + "\n", args.output_file, stdout)
        return 0

    if args.command == "decrypt" and args.auto:
        shift, result, score = rank_candidates(cipher, text, expected)[0]
        if args.json:
            payload = _with_custom_alphabet(
                {
                    "command": "decrypt",
                    "language": args.lang,
                    "shift": shift,
                    "score": score,
                    "auto": True,
                    "text": result,
                },
                cipher,
            )
            _write_output(
                json.dumps(payload, ensure_ascii=False) + "\n",
                args.output_file,
                stdout,
            )
        else:
            _write_output(result, args.output_file, stdout)
        return 0

    if args.command == "brute":
        ranked = rank_candidates(cipher, text, expected)
        if args.best is None:
            ordered = sorted(ranked, key=lambda item: item[0])
        else:
            ordered = ranked[: args.best]
        if args.json:
            payload = _with_custom_alphabet(
                {
                    "command": "brute",
                    "language": args.lang,
                    "candidates": [
                        {"shift": shift, "score": score, "text": candidate}
                        for shift, candidate, score in ordered
                    ],
                },
                cipher,
            )
            _write_output(
                json.dumps(payload, ensure_ascii=False) + "\n",
                args.output_file,
                stdout,
            )
        else:
            output = "".join(
                f"{shift:2d}: {candidate}\n" for shift, candidate, _ in ordered
            )
            _write_output(output, args.output_file, stdout)
        return 0

    if args.command == "detect":
        shift, plaintext, score = rank_candidates(cipher, text, expected)[0]
        if args.json:
            payload = _with_custom_alphabet(
                {
                    "command": "detect",
                    "language": args.lang,
                    "shift": shift,
                    "score": score,
                    "text": plaintext,
                },
                cipher,
            )
            _write_output(
                json.dumps(payload, ensure_ascii=False) + "\n",
                args.output_file,
                stdout,
            )
        else:
            output = f"shift: {shift}\nscore: {score:.3f}\ntext: {plaintext}\n"
            _write_output(output, args.output_file, stdout)
        return 0

    if args.command == "encrypt":
        result = cipher.encrypt(text, args.shift)
    else:
        result = cipher.decrypt(text, args.shift)

    if args.json:
        payload = _with_custom_alphabet(
            {
                "command": args.command,
                "language": args.lang,
                "shift": args.shift % cipher.n,
                "text": result,
            },
            cipher,
        )
        _write_output(
            json.dumps(payload, ensure_ascii=False) + "\n", args.output_file, stdout
        )
    else:
        _write_output(result, args.output_file, stdout)
    return 0


def _redirect_stdout_to_devnull() -> None:
    """Send the process standard output to the null device.

    This is the recommended way to finish after a broken pipe: the
    interpreter flushes ``sys.stdout`` again at shutdown, and without the
    redirect that final flush would print an ignored ``BrokenPipeError``.
    """
    try:
        null_fd = os.open(os.devnull, os.O_WRONLY)
    except OSError:
        return
    try:
        os.dup2(null_fd, sys.stdout.fileno())
    except (AttributeError, OSError, ValueError):
        pass
    finally:
        os.close(null_fd)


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
    except BrokenPipeError:
        # A closed reading end (for example ``caesar brute ... | head``) is a
        # normal way for a consumer to stop reading, not a failure.
        if stdout is sys.stdout:
            _redirect_stdout_to_devnull()
        return 0
    except KeyboardInterrupt:
        try:
            stderr.write("error: interrupted\n")
            stderr.flush()
        except (OSError, ValueError):
            pass
        return 130
    except CliError as error:
        stderr.write(f"error: {error}\n")
        stderr.flush()
        return error.exit_code
    except (OSError, UnicodeError) as error:
        stderr.write(f"error: {error}\n")
        stderr.flush()
        return 1
