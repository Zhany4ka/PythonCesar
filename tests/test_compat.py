import unittest

import alphabets
import caesar
import caesar_cipher


class BackwardCompatibilityTests(unittest.TestCase):
    def test_legacy_module_exports_the_same_cipher_class(self):
        self.assertIs(caesar_cipher.CaesarCipher, caesar.CaesarCipher)

    def test_legacy_module_cipher_works(self):
        from caesar_cipher import CaesarCipher

        cipher = CaesarCipher("EU")
        self.assertEqual(cipher.encrypt("HELLO", 3), "KHOOR")
        self.assertEqual(cipher.decrypt("KHOOR", 3), "HELLO")

    def test_legacy_alphabets_module_reexports_public_values(self):
        for name in (
            "ALPHABET_EU",
            "ALPHABET_EN",
            "ALPHABET_RU",
            "ALPHABETS",
            "DEFAULT_LANGUAGE",
            "LANGUAGE_ALIASES",
            "normalize_language",
            "resolve_alphabet",
        ):
            with self.subTest(name=name):
                self.assertIs(getattr(alphabets, name), getattr(caesar, name))

    def test_legacy_alphabets_module_public_list(self):
        for name in alphabets.__all__:
            self.assertTrue(hasattr(alphabets, name))

    def test_examples_module_exposes_demo(self):
        import examples

        self.assertTrue(callable(examples.demo_examples))

    def test_interactive_module_exposes_helpers(self):
        import main

        for name in ("run_interactive", "choose_cipher", "read_shift"):
            with self.subTest(name=name):
                self.assertTrue(callable(getattr(main, name)))


if __name__ == "__main__":
    unittest.main()
