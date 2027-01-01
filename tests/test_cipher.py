import unittest

from caesar import CaesarCipher


class CipherRoundTripTests(unittest.TestCase):
    def test_english_round_trip(self):
        cipher = CaesarCipher("EU")
        encrypted = cipher.encrypt("Hello, World!", 3)
        self.assertEqual(encrypted, "Khoor, Zruog!")
        self.assertEqual(cipher.decrypt(encrypted, 3), "Hello, World!")

    def test_russian_round_trip(self):
        cipher = CaesarCipher("RU")
        encrypted = cipher.encrypt("Привет, мир!", 3)
        self.assertEqual(encrypted, "Тулезх, плу!")
        self.assertEqual(cipher.decrypt(encrypted, 3), "Привет, мир!")

    def test_empty_message_round_trips(self):
        for lang in ("EU", "RU"):
            cipher = CaesarCipher(lang)
            self.assertEqual(cipher.encrypt("", 5), "")
            self.assertEqual(cipher.decrypt("", 5), "")

    def test_encrypt_and_decrypt_are_inverses_for_every_shift(self):
        samples = {
            "EU": "Attack at dawn! The quick brown fox jumps over the lazy dog.",
            "RU": "Съешь же ещё этих мягких французских булок, да выпей чаю.",
        }
        for lang, sample in samples.items():
            cipher = CaesarCipher(lang)
            for shift in range(cipher.n):
                with self.subTest(lang=lang, shift=shift):
                    self.assertEqual(cipher.decrypt(cipher.encrypt(sample, shift), shift), sample)

    def test_shift_zero_is_identity(self):
        self.assertEqual(CaesarCipher("EU").encrypt("Hello, World!", 0), "Hello, World!")

    def test_shift_equal_to_alphabet_size_is_identity(self):
        self.assertEqual(CaesarCipher("EU").encrypt("Hello", 26), "Hello")
        self.assertEqual(CaesarCipher("RU").encrypt("Привет", 33), "Привет")

    def test_negative_shift_matches_positive_equivalent(self):
        cipher = CaesarCipher("EU")
        self.assertEqual(cipher.encrypt("Hello", -3), cipher.encrypt("Hello", 23))
        self.assertEqual(cipher.decrypt("Hello", -3), cipher.encrypt("Hello", 3))

    def test_large_shift_is_reduced_modulo_alphabet_size(self):
        cipher = CaesarCipher("EU")
        self.assertEqual(cipher.encrypt("Hello", 26 + 3), cipher.encrypt("Hello", 3))
        self.assertEqual(cipher.encrypt("Hello", -26 - 3), cipher.encrypt("Hello", -3))
        self.assertEqual(cipher.encrypt("Hello", 10**9), cipher.encrypt("Hello", 10**9 % 26))


class CharacterPreservationTests(unittest.TestCase):
    def test_case_is_preserved(self):
        cipher = CaesarCipher("EU")
        self.assertEqual(cipher.encrypt("HeLLo WoRLd", 3), "KhOOr ZrUOg")

    def test_non_letters_are_preserved(self):
        cipher = CaesarCipher("EU")
        message = "Hello, World! 123 + 456 = 579? \t\n"
        encrypted = cipher.encrypt(message, 7)
        self.assertEqual(encrypted, "Olssv, Dvysk! 123 + 456 = 579? \t\n")

    def test_letters_of_the_other_alphabet_are_preserved(self):
        self.assertEqual(CaesarCipher("EU").encrypt("Привет", 3), "Привет")
        self.assertEqual(CaesarCipher("RU").encrypt("Hello", 3), "Hello")

    def test_cyrillic_yo_and_boundary_letters(self):
        cipher = CaesarCipher("RU")
        self.assertEqual(cipher.encrypt("ЁЖ", 1), "ЖЗ")
        self.assertEqual(cipher.encrypt("Яя", 1), "Аа")
        self.assertEqual(cipher.decrypt("Аа", 1), "Яя")

    def test_digits_and_punctuation_inside_words(self):
        self.assertEqual(CaesarCipher("EU").encrypt("A1B-2C", 1), "B1C-2D")


class BruteForceTests(unittest.TestCase):
    def test_returns_one_candidate_per_shift(self):
        for lang, n in (("EU", 26), ("RU", 33)):
            with self.subTest(lang=lang):
                results = CaesarCipher(lang).brute_force("KHOOR")
                self.assertEqual(len(results), n)
                self.assertEqual([shift for shift, _ in results], list(range(n)))

    def test_original_message_is_among_the_candidates(self):
        cipher = CaesarCipher("EU")
        original = "Meet me at the old bridge at midnight."
        encrypted = cipher.encrypt(original, 9)
        candidates = dict(cipher.brute_force(encrypted))
        self.assertEqual(candidates[9], original)

    def test_shift_zero_candidate_equals_input(self):
        cipher = CaesarCipher("RU")
        results = dict(cipher.brute_force("Привет"))
        self.assertEqual(results[0], "Привет")


if __name__ == "__main__":
    unittest.main()
