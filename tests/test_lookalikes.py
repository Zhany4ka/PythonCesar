import unittest

from caesar import ALPHABET_EU, CaesarCipher
from caesar.scoring import index_of_coincidence, letter_counts


class LookalikeCharacterTests(unittest.TestCase):
    """Characters that share an uppercase mapping with a letter but are not it.

    ``"ı".upper() == "I"`` and ``"ſ".upper() == "S"``, yet the dotless i and
    the long s are not English letters. They must be copied unchanged, just
    like any other character outside the alphabet.
    """

    def setUp(self):
        self.cipher = CaesarCipher("EU")

    def test_dotless_i_is_not_treated_as_english_i(self):
        self.assertEqual(self.cipher.encrypt("ı", 1), "ı")
        self.assertEqual(self.cipher.encrypt("I", 1), "J")
        self.assertEqual(self.cipher.encrypt("i", 1), "j")

    def test_long_s_is_not_treated_as_english_s(self):
        self.assertEqual(self.cipher.encrypt("ſ", 1), "ſ")
        self.assertEqual(self.cipher.encrypt("S", 1), "T")

    def test_kelvin_sign_and_other_lookalikes_are_untouched(self):
        for character in ("K", "Å", "É", "ı", "ſ", "µ", "ﬀ"):
            with self.subTest(character=character):
                self.assertEqual(self.cipher.encrypt(character, 7), character)
                self.assertEqual(self.cipher.decrypt(character, 7), character)

    def test_mixed_message_shifts_real_letters_only(self):
        message = "İstanbul ışık ſun"
        self.assertEqual(self.cipher.encrypt(message, 3), "İvwdqexo ışın ſxq")
        self.assertEqual(self.cipher.decrypt("İvwdqexo ışın ſxq", 3), message)

    def test_custom_alphabet_ignores_lookalikes(self):
        cipher = CaesarCipher.from_alphabet("ABCDEF")
        self.assertEqual(cipher.encrypt("ıſKa", 1), "ıſKb")

    def test_canonical_forms_still_round_trip(self):
        for lang, message in (("EU", "The Quick Brown Fox"), ("RU", "Съешь ещё этих булок")):
            cipher = CaesarCipher(lang)
            with self.subTest(lang=lang):
                self.assertEqual(cipher.decrypt(cipher.encrypt(message, 9), 9), message)

    def test_upper_and_lower_forms_are_the_only_transformed_characters(self):
        cipher = CaesarCipher("EU")
        alphabet_forms = set(cipher.alphabet) | set(cipher.alphabet.lower())
        sample = "".join(chr(code) for code in range(32, 0x250))
        encrypted = cipher.encrypt(sample, 5)
        for original, transformed in zip(sample, encrypted):
            with self.subTest(character=original):
                if original in alphabet_forms:
                    self.assertIn(transformed, alphabet_forms)
                else:
                    self.assertEqual(transformed, original)


class AlphabetLookupTests(unittest.TestCase):
    def test_lower_index_covers_every_alphabet_letter(self):
        for lang in ("EU", "RU"):
            cipher = CaesarCipher(lang)
            with self.subTest(lang=lang):
                self.assertEqual(len(cipher._lower_index), cipher.n)
                for index, letter in enumerate(cipher.alphabet):
                    self.assertEqual(cipher._lower_index[letter.lower()], index)

    def test_uncased_custom_alphabet_letters_are_shifted(self):
        cipher = CaesarCipher.from_alphabet("あいう")
        self.assertEqual(cipher.n, 3)
        self.assertEqual(cipher.encrypt("あい", 1), "いう")
        self.assertEqual(cipher.decrypt("いう", 1), "あい")


class LookalikeCountingTests(unittest.TestCase):
    def test_dotless_i_is_not_counted_as_english_i(self):
        counts = letter_counts("Iiı", ALPHABET_EU)
        self.assertEqual(counts["I"], 2)

    def test_long_s_and_sharp_s_do_not_add_s_counts(self):
        counts = letter_counts("Ssſß", ALPHABET_EU)
        self.assertEqual(counts["S"], 2)

    def test_statistics_are_unchanged_by_encryption(self):
        cipher = CaesarCipher("EU")
        message = "Iı Sſ ß ẞ straße"
        before = letter_counts(message, cipher.alphabet)
        after = letter_counts(cipher.encrypt(message, 5), cipher.alphabet)
        self.assertEqual(sum(before.values()), sum(after.values()))
        self.assertEqual(
            index_of_coincidence(message, cipher.alphabet),
            index_of_coincidence(cipher.encrypt(message, 5), cipher.alphabet),
        )

    def test_canonical_lowercase_letters_are_still_counted(self):
        self.assertEqual(letter_counts("Hello, World!", ALPHABET_EU)["O"], 2)
        self.assertEqual(letter_counts("Привет, мир!", "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ")["Р"], 2)


if __name__ == "__main__":
    unittest.main()
