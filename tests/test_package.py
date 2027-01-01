import unittest

import caesar


class PackageTests(unittest.TestCase):
    def test_version_is_semantic(self):
        self.assertRegex(caesar.__version__, r"^\d+\.\d+\.\d+$")

    def test_public_names_are_exported(self):
        for name in (
            "ALPHABET_EN",
            "ALPHABET_EU",
            "ALPHABET_RU",
            "ALPHABETS",
            "DEFAULT_LANGUAGE",
            "LANGUAGE_ALIASES",
            "CaesarCipher",
            "normalize_language",
            "resolve_alphabet",
        ):
            with self.subTest(name=name):
                self.assertIn(name, caesar.__all__)
                self.assertTrue(hasattr(caesar, name))

    def test_alphabet_aliases_match(self):
        self.assertEqual(caesar.ALPHABET_EN, caesar.ALPHABET_EU)
        self.assertEqual(caesar.ALPHABETS["EU"], caesar.ALPHABET_EU)
        self.assertEqual(caesar.ALPHABETS["RU"], caesar.ALPHABET_RU)

    def test_star_import_matches_public_list(self):
        namespace = {}
        exec("from caesar import *", namespace)
        exported = {name for name in namespace if not name.startswith("__")}
        self.assertEqual(exported, set(caesar.__all__) - {"__version__"})

    def test_letter_counts(self):
        self.assertEqual(len(caesar.ALPHABET_EU), 26)
        self.assertEqual(len(caesar.ALPHABET_RU), 33)


if __name__ == "__main__":
    unittest.main()
