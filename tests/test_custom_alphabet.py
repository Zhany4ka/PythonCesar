import unittest

from caesar import CaesarCipher


class CustomAlphabetTests(unittest.TestCase):
    def test_custom_alphabet_is_used_for_shifting(self):
        cipher = CaesarCipher.from_alphabet("ABCDEF")
        self.assertEqual(cipher.lang, "CUSTOM")
        self.assertEqual(cipher.n, 6)
        self.assertEqual(cipher.encrypt("face", 1), "abdf")
        self.assertEqual(cipher.decrypt("abdf", 1), "face")

    def test_lowercase_alphabet_is_normalized_to_uppercase(self):
        cipher = CaesarCipher(alphabet="abcdef")
        self.assertEqual(cipher.alphabet, "ABCDEF")
        self.assertEqual(cipher.encrypt("AbCd", 1), "BcDe")

    def test_letters_outside_custom_alphabet_are_kept(self):
        cipher = CaesarCipher.from_alphabet("ABCDEF")
        self.assertEqual(cipher.encrypt("Hello, abc!", 2), "Hallo, cde!")

    def test_non_latin_custom_alphabet(self):
        cipher = CaesarCipher.from_alphabet("АБВГД")
        self.assertEqual(cipher.encrypt("абвгд", 1), "бвгда")
        self.assertEqual(cipher.decrypt(cipher.encrypt("Абвгд", 4), 4), "Абвгд")

    def test_alphabet_shorter_than_two_letters_is_rejected(self):
        for alphabet in ("", "A"):
            with self.subTest(alphabet=alphabet):
                with self.assertRaises(ValueError):
                    CaesarCipher.from_alphabet(alphabet)

    def test_duplicate_letters_are_rejected(self):
        with self.assertRaises(ValueError):
            CaesarCipher.from_alphabet("ABCADE")

    def test_case_folded_duplicates_are_rejected(self):
        with self.assertRaises(ValueError):
            CaesarCipher.from_alphabet("AaB")

    def test_non_letters_are_rejected(self):
        for alphabet in ("ABC1", "AB C", "AB!"):
            with self.subTest(alphabet=alphabet):
                with self.assertRaises(ValueError):
                    CaesarCipher.from_alphabet(alphabet)

    def test_non_string_alphabet_is_rejected(self):
        for alphabet in (123, ["A", "B"]):
            with self.subTest(alphabet=alphabet):
                with self.assertRaises(TypeError):
                    CaesarCipher(alphabet=alphabet)

    def test_brute_force_uses_custom_alphabet_size(self):
        cipher = CaesarCipher.from_alphabet("ABCDEF")
        results = cipher.brute_force("cde")
        self.assertEqual(len(results), 6)
        self.assertEqual(dict(results)[2], "abc")


if __name__ == "__main__":
    unittest.main()
