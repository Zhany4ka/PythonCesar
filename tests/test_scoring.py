import unittest

from caesar import ALPHABET_EN, ALPHABET_RU
from caesar.scoring import (
    ENGLISH_FREQUENCIES,
    RUSSIAN_FREQUENCIES,
    chi_squared,
    default_frequencies,
    letter_counts,
    letter_frequencies,
)


class LetterStatisticsTests(unittest.TestCase):
    def test_counts_ignore_case_and_foreign_characters(self):
        counts = letter_counts("Abc, abc! 123 Привет", ALPHABET_EN)
        self.assertEqual(counts["A"], 2)
        self.assertEqual(counts["B"], 2)
        self.assertEqual(counts["C"], 2)
        self.assertEqual(sum(counts.values()), 6)
        self.assertEqual(set(counts), set(ALPHABET_EN))

    def test_russian_counts_include_yo(self):
        counts = letter_counts("Ёжик и ёлка", ALPHABET_RU)
        self.assertEqual(counts["Ё"], 2)
        self.assertEqual(counts["И"], 2)

    def test_counts_are_zero_for_text_without_letters(self):
        counts = letter_counts("12345 !?", ALPHABET_EN)
        self.assertEqual(set(counts.values()), {0})

    def test_frequencies_sum_to_one_hundred(self):
        frequencies = letter_frequencies("AAABBC", ALPHABET_EN)
        self.assertAlmostEqual(frequencies["A"], 50.0)
        self.assertAlmostEqual(frequencies["B"], 33.333333, places=5)
        self.assertAlmostEqual(frequencies["C"], 16.666667, places=5)
        self.assertAlmostEqual(sum(frequencies.values()), 100.0)

    def test_frequencies_are_zero_when_no_letters_are_present(self):
        self.assertEqual(set(letter_frequencies("", ALPHABET_RU).values()), {0.0})

    def test_invalid_text_type_is_rejected(self):
        with self.assertRaises(TypeError):
            letter_counts(None, ALPHABET_EN)
        with self.assertRaises(TypeError):
            letter_frequencies(123, ALPHABET_EN)

    def test_empty_alphabet_is_rejected(self):
        with self.assertRaises(ValueError):
            letter_counts("text", "")


class ReferenceFrequencyTests(unittest.TestCase):
    def test_english_frequencies_cover_the_whole_alphabet(self):
        self.assertEqual(set(ENGLISH_FREQUENCIES), set(ALPHABET_EN))
        self.assertAlmostEqual(sum(ENGLISH_FREQUENCIES.values()), 100.0, delta=0.1)

    def test_russian_frequencies_cover_the_whole_alphabet(self):
        self.assertEqual(set(RUSSIAN_FREQUENCIES), set(ALPHABET_RU))
        self.assertAlmostEqual(sum(RUSSIAN_FREQUENCIES.values()), 100.0, delta=0.1)

    def test_default_frequencies_are_language_specific(self):
        self.assertIs(default_frequencies("EN"), ENGLISH_FREQUENCIES)
        self.assertIs(default_frequencies("EU"), ENGLISH_FREQUENCIES)
        self.assertIs(default_frequencies("ru"), RUSSIAN_FREQUENCIES)
        self.assertIsNone(default_frequencies("QWERTY"))


class ChiSquaredTests(unittest.TestCase):
    ENGLISH_SAMPLE = (
        "The old lighthouse keeper climbed the narrow stairs every evening and lit the lamp. "
        "Ships passing near the rocky coast depended on that steady beam to find their way "
        "safely into the harbour before the storm arrived."
    )

    def test_text_without_letters_scores_zero(self):
        self.assertEqual(chi_squared("12345 !?", ALPHABET_EN), 0.0)
        self.assertEqual(chi_squared("", ALPHABET_RU), 0.0)

    def test_natural_text_fits_better_than_shifted_text(self):
        from caesar import CaesarCipher

        encrypted = CaesarCipher("EU").encrypt(self.ENGLISH_SAMPLE, 7)
        self.assertLess(
            chi_squared(self.ENGLISH_SAMPLE, ALPHABET_EN),
            chi_squared(encrypted, ALPHABET_EN),
        )

    def test_expected_weights_are_normalized(self):
        text = "AAABBC"
        flat = {"A": 1.0, "B": 1.0, "C": 1.0}
        scaled = {"A": 10.0, "B": 10.0, "C": 10.0}
        self.assertAlmostEqual(
            chi_squared(text, "ABC", flat),
            chi_squared(text, "ABC", scaled),
        )

    def test_custom_expected_distribution_can_be_preferred(self):
        text = "A" * 10
        a_heavy = {"A": 0.9, "B": 0.1}
        b_heavy = {"A": 0.1, "B": 0.9}
        self.assertLess(
            chi_squared(text, "AB", a_heavy),
            chi_squared(text, "AB", b_heavy),
        )

    def test_uniform_distribution_is_used_for_unknown_alphabets(self):
        uniform_a = chi_squared("AAAA", "ABCD")
        uniform_b = chi_squared("AAAA", "ABCD", {"A": 1.0, "B": 1.0, "C": 1.0, "D": 1.0})
        self.assertAlmostEqual(uniform_a, uniform_b)

    def test_negative_weights_are_rejected(self):
        with self.assertRaises(ValueError):
            chi_squared("ABC", "ABC", {"A": -1.0, "B": 1.0, "C": 1.0})

    def test_zero_total_weight_is_rejected(self):
        with self.assertRaises(ValueError):
            chi_squared("ABC", "ABC", {"A": 0.0, "B": 0.0, "C": 0.0})

    def test_non_mapping_expected_is_rejected(self):
        with self.assertRaises(TypeError):
            chi_squared("ABC", "ABC", [1.0, 2.0, 3.0])

    def test_invalid_text_is_rejected(self):
        with self.assertRaises(TypeError):
            chi_squared(None, ALPHABET_EN)


if __name__ == "__main__":
    unittest.main()
