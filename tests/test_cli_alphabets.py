import io
import json
import unittest

from caesar import ALPHABET_EU, ALPHABET_RU, LANGUAGE_ALIASES
from caesar.cli import main


class ExplodingStdin(io.StringIO):
    def read(self, *args, **kwargs):
        raise AssertionError("alphabets command must not read standard input")


def run_alphabets(args, stdin=None):
    stdout = io.StringIO()
    stderr = io.StringIO()
    code = main(
        ["alphabets", *args],
        stdin=ExplodingStdin() if stdin is None else stdin,
        stdout=stdout,
        stderr=stderr,
    )
    return code, stdout.getvalue(), stderr.getvalue()


class AlphabetsCommandTests(unittest.TestCase):
    def test_lists_both_alphabets(self):
        code, out, err = run_alphabets([])

        self.assertEqual((code, err), (0, ""))
        lines = out.splitlines()
        self.assertIn(f"EU: {ALPHABET_EU}", lines)
        self.assertIn(f"RU: {ALPHABET_RU}", lines)

    def test_lists_aliases(self):
        _, out, _ = run_alphabets([])
        aliases_line = [line for line in out.splitlines() if line.startswith("aliases: ")]
        self.assertEqual(len(aliases_line), 1)
        self.assertIn("EN -> EU", aliases_line[0])

    def test_json_payload(self):
        code, out, _ = run_alphabets(["--json"])

        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(payload["languages"], {"EU": ALPHABET_EU, "RU": ALPHABET_RU})
        self.assertEqual(payload["aliases"], LANGUAGE_ALIASES)

    def test_json_keeps_cyrillic_readable(self):
        _, out, _ = run_alphabets(["--json"])
        self.assertIn("Ё", out)
        self.assertNotIn("\\u0401", out)

    def test_alphabets_does_not_read_standard_input(self):
        code, out, _ = run_alphabets(["--json"], stdin=ExplodingStdin())
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["languages"]["RU"], ALPHABET_RU)

    def test_unknown_option_is_a_usage_error(self):
        import contextlib

        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = main(
                ["alphabets", "--shift", "3"],
                stdin=io.StringIO(""),
                stdout=io.StringIO(),
                stderr=io.StringIO(),
            )
        self.assertEqual(code, 2)
        self.assertIn("unrecognized arguments", err.getvalue())


if __name__ == "__main__":
    unittest.main()
