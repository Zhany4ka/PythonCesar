import unittest

from caesar import CaesarCipher, best_shift, detect
from caesar.scoring import rank_candidates


ENGLISH_SAMPLE = (
    "The old lighthouse keeper climbed the narrow stairs every evening and lit the lamp. "
    "Ships passing near the rocky coast depended on that steady beam to find their way "
    "safely into the harbour before the storm arrived."
)

RUSSIAN_SAMPLE = (
    "Каждое утро старый мастер открывал маленькую лавку на углу площади. "
    "Он чинил часы, которые приносили жители соседних домов, и любил "
    "рассказывать истории о далёких городах и странах, где ему так и не "
    "довелось побывать."
)


class RankingTests(unittest.TestCase):
    def test_ranks_every_shift_of_the_alphabet(self):
        cipher = CaesarCipher("EU")
        encrypted = cipher.encrypt(ENGLISH_SAMPLE, 7)

        ranked = rank_candidates(cipher, encrypted)

        self.assertEqual(len(ranked), 26)
        self.assertEqual(sorted(shift for shift, _, _ in ranked), list(range(26)))

    def test_english_ciphertext_is_broken_by_ranking(self):
        cipher = CaesarCipher("EU")
        encrypted = cipher.encrypt(ENGLISH_SAMPLE, 7)

        ranked = rank_candidates(cipher, encrypted)

        self.assertEqual(ranked[0][0], 7)
        self.assertEqual(ranked[0][1], ENGLISH_SAMPLE)

    def test_russian_ciphertext_is_broken_by_ranking(self):
        cipher = CaesarCipher("RU")
        encrypted = cipher.encrypt(RUSSIAN_SAMPLE, 19)

        ranked = rank_candidates(cipher, encrypted)

        self.assertEqual(ranked[0][0], 19)
        self.assertEqual(ranked[0][1], RUSSIAN_SAMPLE)

    def test_scores_are_sorted_ascending(self):
        cipher = CaesarCipher("RU")
        ranked = rank_candidates(cipher, cipher.encrypt(RUSSIAN_SAMPLE, 3))
        scores = [score for _, _, score in ranked]
        self.assertEqual(scores, sorted(scores))

    def test_best_shift_matches_first_ranked_candidate(self):
        cipher = CaesarCipher("EU")
        encrypted = cipher.encrypt(ENGLISH_SAMPLE, 12)
        self.assertEqual(best_shift(cipher, encrypted), rank_candidates(cipher, encrypted)[0][0])
        self.assertEqual(best_shift(cipher, encrypted), 12)

    def test_detect_returns_shift_and_plaintext(self):
        cipher = CaesarCipher("RU")
        encrypted = cipher.encrypt(RUSSIAN_SAMPLE, 5)

        shift, plaintext = detect(encrypted, "RU")

        self.assertEqual(shift, 5)
        self.assertEqual(plaintext, RUSSIAN_SAMPLE)

    def test_ties_keep_ascending_shift_order(self):
        cipher = CaesarCipher("EU")
        ranked = rank_candidates(cipher, "12345")
        self.assertEqual([shift for shift, _, _ in ranked], list(range(26)))
        self.assertEqual({score for _, _, score in ranked}, {0.0})

    def test_explicit_expected_distribution_is_used(self):
        cipher = CaesarCipher.from_alphabet("ABCD")
        expected = {"A": 90.0, "B": 5.0, "C": 3.0, "D": 2.0}

        ranked = rank_candidates(cipher, "BBBB", expected)

        self.assertEqual(ranked[0][0], 1)
        self.assertEqual(ranked[0][1], "AAAA")

    def test_ranking_validates_ciphertext_type(self):
        with self.assertRaises(TypeError):
            rank_candidates(CaesarCipher("EU"), None)

    def test_best_shift_on_empty_text_is_zero(self):
        self.assertEqual(best_shift(CaesarCipher("EU"), ""), 0)


if __name__ == "__main__":
    unittest.main()
