import io
import json
import tempfile
import unittest
from pathlib import Path

from caesar import CaesarCipher
from caesar.cli import main


def run_cli(args, stdin_text=""):
    stdin = io.StringIO(stdin_text)
    stdout = io.StringIO()
    stderr = io.StringIO()
    code = main(args, stdin=stdin, stdout=stdout, stderr=stderr)
    return code, stdout.getvalue(), stderr.getvalue()


class AstralPlaneTests(unittest.TestCase):
    def test_deseret_custom_alphabet_round_trip(self):
        cipher = CaesarCipher.from_alphabet("𐐀𐐁𐐂")
        self.assertEqual(cipher.n, 3)
        self.assertEqual(cipher.encrypt("𐐀𐐨", 1), "𐐁𐐩")
        self.assertEqual(cipher.decrypt("𐐁𐐩", 1), "𐐀𐐨")
        self.assertEqual(cipher.decrypt(cipher.encrypt("𐐀𐐨𐐂", 2), 2), "𐐀𐐨𐐂")

    def test_astral_characters_outside_the_alphabet_are_preserved(self):
        cipher = CaesarCipher("EU")
        message = "A😀B🚀C𐐀D𝄞"
        encrypted = cipher.encrypt(message, 5)
        self.assertEqual(encrypted, "F😀G🚀H𐐀I𝄞")
        self.assertEqual(cipher.decrypt(encrypted, 5), message)

    def test_length_is_counted_in_code_points(self):
        cipher = CaesarCipher("EU")
        message = "𝄞A😀B"
        self.assertEqual(len(message), 4)
        self.assertEqual(len(cipher.encrypt(message, 1)), len(message))

    def test_russian_custom_alphabet_keeps_astral_neighbours(self):
        cipher = CaesarCipher.from_alphabet("АБВГД")
        self.assertEqual(cipher.encrypt("😀абвгд😀", 4), "😀дабвг😀")


class CombiningAndFormatTests(unittest.TestCase):
    def setUp(self):
        self.cipher = CaesarCipher("EU")

    def test_combining_marks_are_preserved(self):
        self.assertEqual(self.cipher.encrypt("e\u0301", 1), "f\u0301")
        self.assertEqual(self.cipher.decrypt("f\u0301", 1), "e\u0301")

    def test_zero_width_and_bom_inside_text_are_unchanged(self):
        message = "A\u200bB\ufeffC"
        self.assertEqual(self.cipher.encrypt(message, 1), "B\u200bC\ufeffD")

    def test_nul_and_control_characters_are_preserved(self):
        message = "A\x00B\t\n\r\x1bC"
        self.assertEqual(self.cipher.encrypt(message, 1), "B\x00C\t\n\r\x1bD")
        self.assertEqual(self.cipher.decrypt("B\x00C\t\n\r\x1bD", 1), message)

    def test_lone_surrogate_is_preserved_by_the_api(self):
        self.assertEqual(self.cipher.encrypt("A\ud800B", 1), "B\ud800C")

    def test_empty_and_whitespace_only_messages_round_trip(self):
        for message in ("", " ", "\n\r\t", "\u00a0"):
            with self.subTest(message=message):
                self.assertEqual(self.cipher.encrypt(message, 9), message)


class CliUnicodeTests(unittest.TestCase):
    def setUp(self):
        self._tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tempdir.cleanup)
        self.directory = Path(self._tempdir.name)

    def test_crlf_is_preserved_through_a_file_round_trip(self):
        source = self.directory / "plain.txt"
        encrypted = self.directory / "cipher.txt"
        restored = self.directory / "restored.txt"
        source.write_bytes(b"HELLO\r\nWORLD\r\n")

        code, _, err = run_cli(
            ["encrypt", "--input", str(source), "--output", str(encrypted),
             "--shift", "1", "--lang", "en"]
        )
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(encrypted.read_bytes(), b"IFMMP\r\nXPSME\r\n")

        code, _, err = run_cli(
            ["decrypt", "--input", str(encrypted), "--output", str(restored),
             "--shift", "1", "--lang", "en"]
        )
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(restored.read_bytes(), b"HELLO\r\nWORLD\r\n")

    def test_crlf_is_preserved_from_standard_input(self):
        code, out, err = run_cli(
            ["encrypt", "--shift", "1", "--lang", "en"], stdin_text="HELLO\r\nWORLD\r\n"
        )
        self.assertEqual((code, out, err), (0, "IFMMP\r\nXPSME\r\n", ""))

    def test_input_file_bom_is_removed_and_output_has_no_bom(self):
        source = self.directory / "bom.txt"
        target = self.directory / "out.txt"
        source.write_bytes(b"\xef\xbb\xbfHELLO")

        code, _, err = run_cli(
            ["encrypt", "--input", str(source), "--output", str(target),
             "--shift", "3", "--lang", "en"]
        )

        self.assertEqual((code, err), (0, ""))
        self.assertEqual(target.read_bytes(), b"KHOOR")

    def test_bom_in_positional_text_is_kept_as_a_character(self):
        code, out, _ = run_cli(["encrypt", "\ufeffHELLO", "--shift", "3", "--lang", "en"])
        self.assertEqual((code, out), (0, "\ufeffKHOOR"))

    def test_emoji_and_cyrillic_pass_through_json(self):
        message = "😀 Привет"
        code, out, err = run_cli(["encrypt", message, "--shift", "3", "--json"])
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out)["text"], "😀 Тулезх")
        self.assertIn("😀", out)

    def test_empty_input_file_produces_empty_output(self):
        source = self.directory / "empty.txt"
        target = self.directory / "out.txt"
        source.write_bytes(b"")

        code, _, err = run_cli(
            ["encrypt", "--input", str(source), "--output", str(target),
             "--shift", "3", "--lang", "en"]
        )

        self.assertEqual((code, err), (0, ""))
        self.assertEqual(target.read_bytes(), b"")


if __name__ == "__main__":
    unittest.main()
