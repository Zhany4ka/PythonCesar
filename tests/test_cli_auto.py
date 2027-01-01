import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from caesar import CaesarCipher
from caesar.cli import main

ENGLISH_SAMPLE = (
    "The old lighthouse keeper climbed the narrow stairs every evening and lit the lamp. "
    "Ships passing near the rocky coast depended on that steady beam to find their way "
    "safely into the harbour before the storm arrived."
)

RUSSIAN_SAMPLE = (
    "Каждое утро старый мастер открывал маленькую лавку на углу площади. "
    "Он чинил часы, которые приносили жители соседних домов, и любил "
    "рассказывать истории о далёких городах и странах, где ему так и не "
    "довелось побывать."
)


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


class AutoDecryptTests(unittest.TestCase):
    def test_auto_decrypts_english_text(self):
        ciphertext = CaesarCipher("EU").encrypt(ENGLISH_SAMPLE, 7)

        code, out, err = run_cli(["decrypt", ciphertext, "--lang", "en", "--auto"])

        self.assertEqual((code, out, err), (0, ENGLISH_SAMPLE, ""))

    def test_auto_uses_russian_by_default(self):
        ciphertext = CaesarCipher("RU").encrypt(RUSSIAN_SAMPLE, 19)

        code, out, _ = run_cli(["decrypt", ciphertext, "--auto"])

        self.assertEqual((code, out), (0, RUSSIAN_SAMPLE))

    def test_auto_reads_standard_input(self):
        ciphertext = CaesarCipher("EU").encrypt(ENGLISH_SAMPLE, 3)

        code, out, _ = run_cli(["decrypt", "--lang", "en", "--auto"], stdin_text=ciphertext)

        self.assertEqual((code, out), (0, ENGLISH_SAMPLE))

    def test_auto_json_payload(self):
        ciphertext = CaesarCipher("EU").encrypt(ENGLISH_SAMPLE, 12)

        code, out, _ = run_cli(["decrypt", ciphertext, "--lang", "en", "--auto", "--json"])

        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(payload["command"], "decrypt")
        self.assertEqual(payload["language"], "EU")
        self.assertEqual(payload["shift"], 12)
        self.assertEqual(payload["text"], ENGLISH_SAMPLE)
        self.assertTrue(payload["auto"])
        self.assertGreaterEqual(payload["score"], 0.0)

    def test_auto_works_with_input_and_output_files(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "cipher.txt"
            target = Path(directory) / "plain.txt"
            source.write_text(
                CaesarCipher("EU").encrypt(ENGLISH_SAMPLE, 5), encoding="utf-8"
            )

            code, out, err = run_cli(
                ["decrypt", "--auto", "--lang", "en", "--input", str(source),
                 "--output", str(target)]
            )

            self.assertEqual((code, out, err), (0, "", ""))
            self.assertEqual(target.read_text(encoding="utf-8"), ENGLISH_SAMPLE)

    def test_auto_with_custom_alphabet_falls_back_to_shift_zero(self):
        # Without a custom frequency table all shifts are mathematically equal;
        # for this input the stable ranking keeps shift 0 first.
        code, out, _ = run_cli(["decrypt", "bcde", "--alphabet", "ABCDEF", "--auto", "--json"])
        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(payload["language"], "CUSTOM")
        self.assertEqual(payload["alphabet"], "ABCDEF")
        self.assertEqual(payload["shift"], 0)
        self.assertEqual(payload["text"], "bcde")


class AutoDecryptUsageTests(unittest.TestCase):
    def test_shift_and_auto_are_mutually_exclusive(self):
        code, _, err = run_cli_capturing_process_streams(
            ["decrypt", "KHOOR", "--lang", "en", "--shift", "3", "--auto"]
        )
        self.assertEqual(code, 2)
        self.assertIn("not allowed with argument", err)

    def test_decrypt_without_shift_or_auto_is_a_usage_error(self):
        stdout = io.StringIO()
        stderr = io.StringIO()
        code = main(
            ["decrypt", "KHOOR", "--lang", "en"],
            stdin=ExplodingStdin(),
            stdout=stdout,
            stderr=stderr,
        )
        self.assertEqual(code, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("--shift", stderr.getvalue())
        self.assertIn("--auto", stderr.getvalue())

    def test_encrypt_still_requires_a_shift(self):
        code, _, err = run_cli_capturing_process_streams(["encrypt", "HELLO", "--lang", "en"])
        self.assertEqual(code, 2)
        self.assertIn("--shift", err)

    def test_encrypt_does_not_accept_auto(self):
        code, _, err = run_cli_capturing_process_streams(
            ["encrypt", "HELLO", "--lang", "en", "--shift", "3", "--auto"]
        )
        self.assertEqual(code, 2)
        self.assertIn("unrecognized arguments", err)

    def test_help_mentions_auto(self):
        code, out, _ = run_cli_capturing_process_streams(["decrypt", "--help"])
        self.assertEqual(code, 0)
        self.assertIn("--auto", out)


if __name__ == "__main__":
    unittest.main()
