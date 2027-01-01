import contextlib
import io
import json
import unittest

from caesar import __version__
from caesar.cli import build_parser, main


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


class EncryptDecryptCommandTests(unittest.TestCase):
    def test_encrypts_positional_text(self):
        code, out, err = run_cli(["encrypt", "HELLO", "--shift", "3", "--lang", "en"])
        self.assertEqual((code, out, err), (0, "KHOOR", ""))

    def test_decrypts_text_from_standard_input(self):
        code, out, err = run_cli(["decrypt", "--shift", "3", "--lang", "en"], stdin_text="KHOOR")
        self.assertEqual((code, out, err), (0, "HELLO", ""))

    def test_dash_reads_standard_input(self):
        code, out, _ = run_cli(["encrypt", "-", "--shift", "1", "--lang", "en"], stdin_text="ABC")
        self.assertEqual((code, out), (0, "BCD"))

    def test_default_language_is_russian(self):
        code, out, _ = run_cli(["encrypt", "Привет", "--shift", "3"])
        self.assertEqual((code, out), (0, "Тулезх"))

    def test_language_aliases_and_case_are_accepted(self):
        for lang in ("en", "EN", "eu", "EU", " Eu "):
            with self.subTest(lang=lang):
                code, out, _ = run_cli(["encrypt", "HELLO", "--shift", "3", "--lang", lang])
                self.assertEqual((code, out), (0, "KHOOR"))

    def test_negative_and_large_shifts(self):
        self.assertEqual(run_cli(["encrypt", "HELLO", "--shift", "-3", "--lang", "en"])[1], "EBIIL")
        self.assertEqual(run_cli(["encrypt", "HELLO", "--shift", "29", "--lang", "en"])[1], "KHOOR")
        self.assertEqual(run_cli(["encrypt", "HELLO", "--shift", "0", "--lang", "en"])[1], "HELLO")

    def test_encrypting_empty_text_outputs_nothing(self):
        code, out, err = run_cli(["encrypt", "", "--shift", "3", "--lang", "en"])
        self.assertEqual((code, out, err), (0, "", ""))

    def test_round_trip_through_the_cli(self):
        message = "Съешь же ещё этих мягких французских булок, да выпей чаю."
        code, encrypted, _ = run_cli(["encrypt", message, "--shift", "11"])
        self.assertEqual(code, 0)
        self.assertNotEqual(encrypted, message)
        code, decrypted, _ = run_cli(["decrypt", encrypted, "--shift", "11"])
        self.assertEqual((code, decrypted), (0, message))

    def test_plaintext_output_has_no_added_newline(self):
        code, out, _ = run_cli(["encrypt", "HELLO", "--shift", "1", "--lang", "en"])
        self.assertEqual(out, "IFMMP")

    def test_parser_defaults(self):
        args = build_parser().parse_args(["encrypt", "HELLO", "--shift", "3"])
        self.assertEqual(args.command, "encrypt")
        self.assertEqual(args.lang, "RU")
        self.assertFalse(args.json)
        self.assertEqual(args.text, "HELLO")


class JsonOutputTests(unittest.TestCase):
    def test_json_encrypt_payload(self):
        code, out, err = run_cli(
            ["encrypt", "HELLO", "--shift", "3", "--lang", "en", "--json"]
        )
        self.assertEqual((code, err), (0, ""))
        payload = json.loads(out)
        self.assertEqual(
            payload,
            {"command": "encrypt", "language": "EU", "shift": 3, "text": "KHOOR"},
        )

    def test_json_decrypt_payload_normalizes_shift(self):
        code, out, _ = run_cli(
            ["decrypt", "KHOOR", "--shift", "-23", "--lang", "en", "--json"]
        )
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["text"], "HELLO")
        self.assertEqual(payload["shift"], 3)
        self.assertEqual(payload["command"], "decrypt")

    def test_json_keeps_cyrillic_readable(self):
        _, out, _ = run_cli(["encrypt", "Привет", "--shift", "3", "--json"])
        self.assertIn("Тулезх", out)
        self.assertEqual(json.loads(out)["text"], "Тулезх")


class UsageErrorTests(unittest.TestCase):
    def test_unknown_command_exits_with_code_two(self):
        code, _, err = run_cli_capturing_process_streams(["encode", "HELLO"])
        self.assertEqual(code, 2)
        self.assertIn("invalid choice", err)

    def test_missing_command_exits_with_code_two(self):
        code, _, err = run_cli_capturing_process_streams([])
        self.assertEqual(code, 2)
        self.assertIn("COMMAND", err)

    def test_missing_shift_exits_with_code_two(self):
        code, _, err = run_cli_capturing_process_streams(["encrypt", "HELLO"])
        self.assertEqual(code, 2)
        self.assertIn("--shift", err)

    def test_non_integer_shift_exits_with_code_two(self):
        code, _, err = run_cli_capturing_process_streams(["encrypt", "HELLO", "--shift", "three"])
        self.assertEqual(code, 2)
        self.assertIn("invalid int value", err)

    def test_unsupported_language_exits_with_code_two(self):
        code, _, err = run_cli_capturing_process_streams(
            ["encrypt", "HELLO", "--shift", "3", "--lang", "DE"]
        )
        self.assertEqual(code, 2)
        self.assertIn("RU", err)
        self.assertIn("EU", err)


class HelpAndVersionTests(unittest.TestCase):
    def test_version_prints_package_version(self):
        code, out, _ = run_cli_capturing_process_streams(["--version"])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), f"caesar {__version__}")

    def test_help_lists_commands_and_options(self):
        code, out, _ = run_cli_capturing_process_streams(["--help"])
        self.assertEqual(code, 0)
        self.assertIn("encrypt", out)
        self.assertIn("decrypt", out)
        self.assertIn("usage:", out)
        self.assertIn("COMMAND", out)

    def test_subcommand_help_mentions_shift_and_language(self):
        code, out, _ = run_cli_capturing_process_streams(["encrypt", "--help"])
        self.assertEqual(code, 0)
        self.assertIn("--shift", out)
        self.assertIn("--lang", out)


if __name__ == "__main__":
    unittest.main()
