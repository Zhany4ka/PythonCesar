import unittest

from caesar import ALPHABET_EN, ALPHABET_RU, CaesarCipher
from caesar.scoring import index_of_coincidence


class IndexOfCoincidenceTests(unittest.TestCase):
    def test_single_repeated_letter_is_one(self):
        self.assertEqual(index_of_coincidence("AAAAAA", ALPHABET_EN), 1.0)

    def test_two_different_letters_is_zero(self):
        self.assertEqual(index_of_coincidence("AB", ALPHABET_EN), 0.0)

    def test_balanced_pair_counts(self):
        self.assertAlmostEqual(index_of_coincidence("AABB", ALPHABET_EN), 1 / 3)

    def test_fewer_than_two_letters_scores_zero(self):
        self.assertEqual(index_of_coincidence("", ALPHABET_EN), 0.0)
        self.assertEqual(index_of_coincidence("A", ALPHABET_EN), 0.0)
        self.assertEqual(index_of_coincidence("12345 !", ALPHABET_EN), 0.0)

    def test_case_is_ignored(self):
        self.assertEqual(
            index_of_coincidence("aAbBcC", ALPHABET_EN),
            index_of_coincidence("AABBCC", ALPHABET_EN),
        )

    def test_letters_outside_the_alphabet_are_ignored(self):
        self.assertEqual(
            index_of_coincidence("AA!!BB", ALPHABET_EN),
            index_of_coincidence("AABB", ALPHABET_EN),
        )

    def test_natural_language_text_is_near_six_percent(self):
        english = (
            "The old lighthouse keeper climbed the narrow stairs every evening and lit the lamp. "
            "Ships passing near the rocky coast depended on that steady beam to find their way "
            "safely into the harbour before the storm arrived."
        )
        self.assertAlmostEqual(index_of_coincidence(english, ALPHABET_EN), 0.065, delta=0.02)

    def test_shift_does_not_change_the_index_of_coincidence(self):
        cipher = CaesarCipher("RU")
        russian = (
            "Каждое утро старый мастер открывал маленькую лавку на углу площади. "
            "Он чинил часы, которые приносили жители соседних домов."
        )
        encrypted = cipher.encrypt(russian, 17)
        self.assertAlmostEqual(
            index_of_coincidence(russian, ALPHABET_RU),
            index_of_coincidence(encrypted, ALPHABET_RU),
        )

    def test_invalid_types_are_rejected(self):
        with self.assertRaises(TypeError):
            index_of_coincidence(None, ALPHABET_EN)
        with self.assertRaises(TypeError):
            index_of_coincidence("ABC", None)


if __name__ == "__main__":
    unittest.main()
