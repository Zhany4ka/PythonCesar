import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

import main as interactive
from caesar import CaesarCipher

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


class ReadShiftTests(unittest.TestCase):
    def test_valid_shift_is_returned(self):
        with mock.patch("builtins.input", return_value=" 7 "):
            self.assertEqual(interactive.read_shift(), 7)

    def test_negative_shift_is_returned(self):
        with mock.patch("builtins.input", return_value="-3"):
            self.assertEqual(interactive.read_shift(), -3)

    def test_invalid_shift_prints_a_message(self):
        with mock.patch("builtins.input", return_value="abc"), \
                mock.patch("builtins.print") as printed:
            self.assertIsNone(interactive.read_shift())
        printed.assert_called_once_with("Сдвиг должен быть целым числом.")

    def test_empty_shift_is_rejected(self):
        with mock.patch("builtins.input", return_value=""), \
                mock.patch("builtins.print"):
            self.assertIsNone(interactive.read_shift())


class ChooseCipherTests(unittest.TestCase):
    def test_english_alias_is_accepted(self):
        with mock.patch("builtins.input", return_value="eu"):
            cipher = interactive.choose_cipher()
        self.assertEqual(cipher.lang, "EU")

    def test_russian_is_the_default_when_blank(self):
        with mock.patch("builtins.input", return_value=""):
            cipher = interactive.choose_cipher()
            self.assertEqual(cipher.lang, "RU")

    def test_invalid_language_prints_an_error(self):
        with mock.patch("builtins.input", return_value="XX"), \
                mock.patch("builtins.print") as printed:
            self.assertIsNone(interactive.choose_cipher())
        printed.assert_called_once()
        self.assertEqual(printed.call_args.args[0], "Ошибка:")


class InteractiveSessionTests(unittest.TestCase):
    def _run(self, user_input):
        with mock.patch("builtins.input", side_effect=user_input), \
                mock.patch("builtins.print") as printed:
            code = interactive.run_interactive()
        output = "\n".join(
            " ".join(str(argument) for argument in call.args)
            for call in printed.call_args_list
        )
        return code, output

    def test_zero_exits_cleanly(self):
        code, output = self._run(["0"])
        self.assertEqual(code, 0)
        self.assertIn("Выход.", output)

    def test_encrypts_english_text(self):
        code, output = self._run(["1", "EU", "HELLO", "3", "0"])
        self.assertEqual(code, 0)
        self.assertIn("Шифротекст: KHOOR", output)

    def test_decrypts_russian_text(self):
        code, output = self._run(["2", "RU", "Тулезх", "3", "0"])
        self.assertEqual(code, 0)
        self.assertIn("Дешифровка: Привет", output)

    def test_unknown_choice_reprompts(self):
        code, output = self._run(["9", "0"])
        self.assertEqual(code, 0)
        self.assertIn("Неверный выбор, повторите.", output)

    def test_invalid_shift_returns_to_the_menu(self):
        code, output = self._run(["1", "EU", "HELLO", "abc", "0"])
        self.assertEqual(code, 0)
        self.assertIn("Сдвиг должен быть целым числом.", output)
        self.assertNotIn("Шифротекст:", output)

    def test_invalid_language_returns_to_the_menu(self):
        code, output = self._run(["1", "XX", "0"])
        self.assertEqual(code, 0)
        self.assertIn("Ошибка:", output)
        self.assertNotIn("Шифротекст:", output)

    def test_brute_force_lists_candidates(self):
        code, output = self._run(["3", "EU", "KHOOR", "0"])
        self.assertEqual(code, 0)
        self.assertIn("Ключ= 3 -> HELLO", output)

    def test_menu_lists_frequency_analysis(self):
        code, output = self._run(["0"])
        self.assertEqual(code, 0)
        self.assertIn("Определить сдвиг", output)

    def test_frequency_analysis_detects_english_shift(self):
        ciphertext = CaesarCipher("EU").encrypt(ENGLISH_SAMPLE, 7)
        code, output = self._run(["4", "EU", ciphertext, "0"])
        self.assertEqual(code, 0)
        self.assertIn("Определённый сдвиг: 7", output)
        self.assertIn(f"Расшифровка: {ENGLISH_SAMPLE}", output)

    def test_frequency_analysis_detects_russian_shift_by_default(self):
        ciphertext = CaesarCipher("RU").encrypt(RUSSIAN_SAMPLE, 19)
        code, output = self._run(["4", "", ciphertext, "0"])
        self.assertEqual(code, 0)
        self.assertIn("Определённый сдвиг: 19", output)
        self.assertIn(f"Расшифровка: {RUSSIAN_SAMPLE}", output)

    def test_invalid_language_for_analysis_returns_to_the_menu(self):
        code, output = self._run(["4", "XX", "0"])
        self.assertEqual(code, 0)
        self.assertIn("Ошибка:", output)
        self.assertNotIn("Определённый сдвиг:", output)

    def test_end_of_file_exits_cleanly(self):
        code, output = self._run([EOFError()])
        self.assertEqual(code, 0)
        self.assertIn("Выход.", output)

    def test_keyboard_interrupt_exits_cleanly(self):
        code, output = self._run(["1", KeyboardInterrupt()])
        self.assertEqual(code, 0)
        self.assertIn("Выход.", output)


class InteractiveSubprocessTests(unittest.TestCase):
    def test_scripted_session_via_process(self):
        repository_root = Path(__file__).resolve().parents[1]
        environment = dict(os.environ, PYTHONIOENCODING="utf-8")
        result = subprocess.run(
            [sys.executable, "main.py"],
            cwd=repository_root,
            input="1\nEU\nHELLO\n3\n0\n",
            capture_output=True,
            encoding="utf-8",
            env=environment,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Шифротекст: KHOOR", result.stdout)
        self.assertIn("Выход.", result.stdout)
        self.assertEqual(result.stderr, "")

    def test_closed_standard_input_exits_without_a_traceback(self):
        repository_root = Path(__file__).resolve().parents[1]
        environment = dict(os.environ, PYTHONIOENCODING="utf-8")
        result = subprocess.run(
            [sys.executable, "main.py"],
            cwd=repository_root,
            input="",
            capture_output=True,
            encoding="utf-8",
            env=environment,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Выход.", result.stdout)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
