import unittest

import caesar
from caesar import decrypt, encrypt, rot13


class ModuleHelperTests(unittest.TestCase):
    def test_encrypt_uses_russian_alphabet_by_default(self):
        self.assertEqual(encrypt("Привет", 3), "Тулезх")

    def test_decrypt_reverses_encrypt(self):
        self.assertEqual(decrypt(encrypt("Привет", 3), 3), "Привет")

    def test_helpers_accept_language_argument(self):
        self.assertEqual(encrypt("Hello", 3, "en"), "Khoor")
        self.assertEqual(decrypt("Khoor", 3, lang="EU"), "Hello")

    def test_helpers_match_the_class_api(self):
        cipher = caesar.CaesarCipher("RU")
        self.assertEqual(encrypt("Текст", 7), cipher.encrypt("Текст", 7))
        self.assertEqual(decrypt("Текст", 7), cipher.decrypt("Текст", 7))

    def test_rot13_known_vector(self):
        self.assertEqual(rot13("Hello, World!"), "Uryyb, Jbeyq!")

    def test_rot13_is_self_inverse(self):
        for message in ("The Quick Brown Fox", "ROT13 works", "abcXYZ"):
            with self.subTest(message=message):
                self.assertEqual(rot13(rot13(message)), message)

    def test_rot13_leaves_non_latin_letters_alone(self):
        self.assertEqual(rot13("Привет, 123!"), "Привет, 123!")

    def test_rot13_matches_shift_thirteen(self):
        self.assertEqual(rot13("Attack at dawn"), encrypt("Attack at dawn", 13, "EU"))
        self.assertEqual(rot13("Attack at dawn"), decrypt("Attack at dawn", 13, "EU"))


if __name__ == "__main__":
    unittest.main()
