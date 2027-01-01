import unittest

from caesar import CaesarCipher
from caesar.alphabets import normalize_language, resolve_alphabet


class MessageAndShiftValidationTests(unittest.TestCase):
    def setUp(self):
        self.cipher = CaesarCipher("EU")

    def test_non_string_messages_are_rejected(self):
        for message in (None, 123, b"bytes", ["H", "i"]):
            for method_name in ("encrypt", "decrypt"):
                with self.subTest(message=message, method=method_name):
                    method = getattr(self.cipher, method_name)
                    with self.assertRaises(TypeError):
                        method(message, 3)

    def test_non_string_ciphertext_is_rejected_by_brute_force(self):
        for message in (None, 123, b"KHOOR"):
            with self.subTest(message=message):
                with self.assertRaises(TypeError):
                    self.cipher.brute_force(message)

    def test_non_integer_shifts_are_rejected(self):
        for shift in (3.0, "3", None, 1.5):
            for method_name in ("encrypt", "decrypt"):
                with self.subTest(shift=shift, method=method_name):
                    method = getattr(self.cipher, method_name)
                    with self.assertRaises(TypeError):
                        method("HELLO", shift)

    def test_boolean_shifts_are_rejected(self):
        for shift in (True, False):
            with self.subTest(shift=shift):
                with self.assertRaises(TypeError):
                    self.cipher.encrypt("HELLO", shift)

    def test_integer_like_objects_are_not_accepted_as_shifts(self):
        with self.assertRaises(TypeError):
            self.cipher.encrypt("HELLO", 3j)


class LanguageValidationTests(unittest.TestCase):
    def test_language_matching_is_case_insensitive(self):
        self.assertEqual(normalize_language("ru"), "RU")
        self.assertEqual(normalize_language("En"), "EU")
        self.assertEqual(normalize_language(" eu "), "EU")

    def test_unsupported_language_is_rejected(self):
        for lang in ("DE", "FR", "", "english"):
            with self.subTest(lang=lang):
                with self.assertRaises(ValueError) as context:
                    normalize_language(lang)
                message = str(context.exception)
                self.assertIn("EU", message)
                self.assertIn("RU", message)

    def test_non_string_language_is_rejected(self):
        for lang in (None, 1, b"RU"):
            with self.subTest(lang=lang):
                with self.assertRaises(TypeError):
                    normalize_language(lang)

    def test_resolve_alphabet_returns_canonical_alphabets(self):
        self.assertEqual(len(resolve_alphabet("en")), 26)
        self.assertEqual(len(resolve_alphabet("RU")), 33)

    def test_cipher_exposes_canonical_language(self):
        self.assertEqual(CaesarCipher("en").lang, "EU")
        self.assertEqual(CaesarCipher("eu").lang, "EU")
        self.assertEqual(CaesarCipher("ru").lang, "RU")
        self.assertEqual(CaesarCipher().lang, "RU")


if __name__ == "__main__":
    unittest.main()
