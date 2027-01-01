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


class BruteCommandTests(unittest.TestCase):
    def test_brute_prints_every_shift_in_key_order(self):
        code, out, err = run_cli(["brute", "KHOOR ZRUOG", "--lang", "en"])

        self.assertEqual((code, err), (0, ""))
        lines = out.splitlines()
        self.assertEqual(len(lines), 26)
        self.assertEqual(lines[3], " 3: HELLO WORLD")
        self.assertTrue(lines[0].startswith(" 0: "))

    def test_brute_uses_russian_alphabet_by_default(self):
        cipher = CaesarCipher("RU")
        ciphertext = cipher.encrypt("ПРИВЕТ", 5)

        code, out, _ = run_cli(["brute", ciphertext])

        lines = out.splitlines()
        self.assertEqual(code, 0)
        self.assertEqual(len(lines), 33)
        self.assertEqual(lines[5], f" 5: ПРИВЕТ")

    def test_brute_reads_standard_input(self):
        cipher = CaesarCipher("EU")
        code, out, _ = run_cli(
            ["brute", "--lang", "en"], stdin_text=cipher.encrypt("HELLO", 2)
        )
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[2], " 2: HELLO")

    def test_brute_json_payload(self):
        cipher = CaesarCipher("EU")
        ciphertext = cipher.encrypt("HELLO", 4)

        code, out, _ = run_cli(["brute", ciphertext, "--lang", "en", "--json"])

        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["command"], "brute")
        self.assertEqual(payload["language"], "EU")
        candidates = payload["candidates"]
        self.assertEqual(len(candidates), 26)
        self.assertEqual([entry["shift"] for entry in candidates], list(range(26)))
        self.assertEqual(candidates[4]["text"], "HELLO")
        self.assertIn("score", candidates[4])

    def test_brute_accepts_input_and_output_files(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "cipher.txt"
            target = Path(directory) / "candidates.txt"
            source.write_text(CaesarCipher("EU").encrypt("HELLO", 6), encoding="utf-8")

            code, out, err = run_cli(
                ["brute", "--lang", "en", "--input", str(source), "--output", str(target)]
            )

            self.assertEqual((code, out, err), (0, "", ""))
            lines = target.read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[6], " 6: HELLO")


class DetectCommandTests(unittest.TestCase):
    def test_detect_finds_english_shift(self):
        ciphertext = CaesarCipher("EU").encrypt(ENGLISH_SAMPLE, 7)

        code, out, err = run_cli(["detect", ciphertext, "--lang", "en"])

        self.assertEqual((code, err), (0, ""))
        lines = out.splitlines()
        self.assertEqual(lines[0], "shift: 7")
        self.assertTrue(lines[1].startswith("score: "))
        self.assertEqual(lines[2], f"text: {ENGLISH_SAMPLE}")

    def test_detect_finds_russian_shift_by_default(self):
        ciphertext = CaesarCipher("RU").encrypt(RUSSIAN_SAMPLE, 19)

        code, out, _ = run_cli(["detect", ciphertext])

        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[0], "shift: 19")
        self.assertEqual(out.splitlines()[2], f"text: {RUSSIAN_SAMPLE}")

    def test_detect_json_payload(self):
        ciphertext = CaesarCipher("EU").encrypt(ENGLISH_SAMPLE, 12)

        code, out, _ = run_cli(["detect", ciphertext, "--lang", "en", "--json"])

        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(payload["command"], "detect")
        self.assertEqual(payload["language"], "EU")
        self.assertEqual(payload["shift"], 12)
        self.assertEqual(payload["text"], ENGLISH_SAMPLE)
        self.assertGreaterEqual(payload["score"], 0.0)

    def test_detect_reads_ciphertext_from_file(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "cipher.txt"
            target = Path(directory) / "result.json"
            source.write_text(
                CaesarCipher("EU").encrypt(ENGLISH_SAMPLE, 5), encoding="utf-8"
            )

            code, out, _ = run_cli(
                ["detect", "--lang", "eu", "--input", str(source),
                 "--output", str(target), "--json"]
            )

            self.assertEqual((code, out), (0, ""))
            payload = json.loads(target.read_text(encoding="utf-8"))
            self.assertEqual(payload["shift"], 5)

    def test_detect_reads_standard_input_when_text_is_omitted(self):
        ciphertext = CaesarCipher("EU").encrypt(ENGLISH_SAMPLE, 3)

        code, out, _ = run_cli(["detect", "--lang", "en", "--json"], stdin_text=ciphertext)

        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["shift"], 3)


if __name__ == "__main__":
    unittest.main()
