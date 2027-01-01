import unittest

from caesar import ALPHABET_EU, ALPHABET_RU, CaesarCipher, decrypt, encrypt, rot13


class KnownVectorTests(unittest.TestCase):
    def test_english_vectors(self):
        cases = [
            ("HELLO", 3, "KHOOR"),
            ("HELLO WORLD", 3, "KHOOR ZRUOG"),
            ("ABCXYZ", 3, "DEFABC"),
            ("HELLO", 0, "HELLO"),
            ("HELLO", 26, "HELLO"),
            ("HELLO", -3, "EBIIL"),
            ("Hello, World!", 3, "Khoor, Zruog!"),
            ("AbC", 1, "BcD"),
        ]
        cipher = CaesarCipher("EU")
        for message, shift, expected in cases:
            with self.subTest(message=message, shift=shift):
                self.assertEqual(cipher.encrypt(message, shift), expected)
                self.assertEqual(cipher.decrypt(expected, shift), message)

    def test_russian_vectors(self):
        cases = [
            ("ПРИВЕТ", 3, "ТУЛЕЗХ"),
            ("Я", 1, "А"),
            ("А", -1, "Я"),
            ("Ё", 1, "Ж"),
            ("Ж", -1, "Ё"),
            ("ЪЫЬ", 1, "ЫЬЭ"),
            ("АБВ", -1, "ЯАБ"),
            ("Привет, мир!", 3, "Тулезх, плу!"),
        ]
        cipher = CaesarCipher("RU")
        for message, shift, expected in cases:
            with self.subTest(message=message, shift=shift):
                self.assertEqual(cipher.encrypt(message, shift), expected)
                self.assertEqual(cipher.decrypt(expected, shift), message)

    def test_rot13_vector(self):
        self.assertEqual(rot13("The Quick Brown Fox!"), "Gur Dhvpx Oebja Sbk!")

    def test_module_helpers_match_vectors(self):
        self.assertEqual(encrypt("HELLO", 3, "EU"), "KHOOR")
        self.assertEqual(decrypt("KHOOR", 3, "EU"), "HELLO")


class AlgebraicPropertyTests(unittest.TestCase):
    SAMPLES = {
        "EU": "Attack at dawn! Meet me by the old bridge.",
        "RU": "Съешь же ещё этих мягких французских булок, да выпей чаю.",
    }

    def test_composing_two_shifts_equals_one_shift(self):
        for lang, sample in self.SAMPLES.items():
            cipher = CaesarCipher(lang)
            for first in (0, 1, 5, 12, cipher.n - 1):
                for second in (0, 2, 7, 13, cipher.n - 2):
                    with self.subTest(lang=lang, first=first, second=second):
                        self.assertEqual(
                            cipher.encrypt(cipher.encrypt(sample, first), second),
                            cipher.encrypt(sample, (first + second) % cipher.n),
                        )

    def test_encrypting_with_complementary_shift_is_decryption(self):
        for lang, sample in self.SAMPLES.items():
            cipher = CaesarCipher(lang)
            for shift in range(1, cipher.n):
                with self.subTest(lang=lang, shift=shift):
                    self.assertEqual(
                        cipher.encrypt(sample, cipher.n - shift),
                        cipher.decrypt(sample, shift),
                    )

    def test_transformation_keeps_length_and_non_alphabet_characters(self):
        for lang, sample in self.SAMPLES.items():
            cipher = CaesarCipher(lang)
            encrypted = cipher.encrypt(sample, 9)
            self.assertEqual(len(encrypted), len(sample))
            for original_char, encrypted_char in zip(sample, encrypted):
                if original_char.upper() not in cipher.alphabet:
                    self.assertEqual(original_char, encrypted_char)

    def test_custom_alphabet_obeys_the_same_group_law(self):
        cipher = CaesarCipher.from_alphabet("QWERTYUIOPASDFGHJKLZXCVBNM")
        sample = "The quick brown fox jumps over the lazy dog."
        for first, second in ((1, 2), (7, 9), (3, 25), (0, 11)):
            with self.subTest(first=first, second=second):
                self.assertEqual(
                    cipher.encrypt(cipher.encrypt(sample, first), second),
                    cipher.encrypt(sample, first + second),
                )
                self.assertEqual(
                    cipher.decrypt(cipher.encrypt(sample, first), first),
                    sample,
                )

    def test_brute_force_candidates_are_consistent_with_decrypt(self):
        for lang, sample in self.SAMPLES.items():
            cipher = CaesarCipher(lang)
            ciphertext = cipher.encrypt(sample, 8)
            for shift, candidate in cipher.brute_force(ciphertext):
                with self.subTest(lang=lang, shift=shift):
                    self.assertEqual(candidate, cipher.decrypt(ciphertext, shift))
            self.assertEqual(dict(cipher.brute_force(ciphertext))[8], sample)

    def test_alphabets_are_uppercase_and_unique(self):
        for name, alphabet in (("EU", ALPHABET_EU), ("RU", ALPHABET_RU)):
            with self.subTest(name=name):
                self.assertEqual(alphabet, alphabet.upper())
                self.assertEqual(len(alphabet), len(set(alphabet)))


if __name__ == "__main__":
    unittest.main()
