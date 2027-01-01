"""Seeded randomized property tests for the cipher and the scoring helpers."""

import random
import unittest

from caesar import ALPHABET_EU, ALPHABET_RU, CaesarCipher
from caesar.scoring import chi_squared, index_of_coincidence, rank_candidates

#: Characters from which random custom alphabets are built.
ALPHABET_POOL = ALPHABET_EU + ALPHABET_RU

#: Characters that never belong to a generated alphabet and must pass through.
NOISE = (
    " ", "\n", "\t", "0", "7", "!", "?", "-", "_", ".", ",", ":",
    "😀", "🚀", "𐐀", "𝄞", "ß", "ı", "ſ", "é", "Ω", "中",
    "\u0301", "\u200b", "\u00a0", "\ufeff",
)

SEED = 20270101


def random_alphabet(rng):
    size = rng.randint(2, 12)
    return "".join(rng.sample(ALPHABET_POOL, size))


def random_message(rng, alphabet, length):
    parts = []
    for _ in range(length):
        if rng.random() < 0.7:
            letter = rng.choice(alphabet)
            parts.append(letter.lower() if rng.random() < 0.5 else letter)
        else:
            parts.append(rng.choice(NOISE))
    return "".join(parts)


class RandomizedCipherTests(unittest.TestCase):
    def setUp(self):
        self.rng = random.Random(SEED)

    def test_round_trip_for_random_alphabets_and_shifts(self):
        for case in range(40):
            alphabet = random_alphabet(self.rng)
            cipher = CaesarCipher.from_alphabet(alphabet)
            shift = self.rng.choice(
                [
                    self.rng.randint(-cipher.n, cipher.n),
                    self.rng.randint(-10**6, 10**6),
                    self.rng.randint(-10**18, 10**18),
                ]
            )
            message = random_message(self.rng, alphabet, self.rng.randint(0, 80))
            with self.subTest(case=case, alphabet=alphabet, shift=shift):
                encrypted = cipher.encrypt(message, shift)
                self.assertEqual(len(encrypted), len(message))
                self.assertEqual(cipher.decrypt(encrypted, shift), message)
                self.assertEqual(
                    encrypted,
                    cipher.encrypt(message, shift % cipher.n),
                )
                self.assertEqual(
                    cipher.decrypt(encrypted, shift + 3 * cipher.n),
                    message,
                )

    def test_only_alphabet_forms_change_and_case_is_kept(self):
        for case in range(40):
            alphabet = random_alphabet(self.rng)
            cipher = CaesarCipher.from_alphabet(alphabet)
            upper = set(alphabet)
            lower = set(alphabet.lower())
            message = random_message(self.rng, alphabet, self.rng.randint(0, 80))
            shift = self.rng.randint(1, cipher.n - 1)
            encrypted = cipher.encrypt(message, shift)
            with self.subTest(case=case, alphabet=alphabet, shift=shift):
                for original, transformed in zip(message, encrypted):
                    if original in upper:
                        self.assertIn(transformed, upper)
                    elif original in lower:
                        self.assertIn(transformed, lower)
                    else:
                        self.assertEqual(transformed, original)

    def test_brute_force_enumerates_every_shift_for_random_alphabets(self):
        for case in range(25):
            alphabet = random_alphabet(self.rng)
            cipher = CaesarCipher.from_alphabet(alphabet)
            shift = self.rng.randint(0, cipher.n - 1)
            message = random_message(self.rng, alphabet, self.rng.randint(0, 40))
            ciphertext = cipher.encrypt(message, shift)
            with self.subTest(case=case, alphabet=alphabet, shift=shift):
                candidates = cipher.brute_force(ciphertext)
                self.assertEqual(len(candidates), cipher.n)
                self.assertEqual([value for value, _ in candidates], list(range(cipher.n)))
                for value, candidate in candidates:
                    self.assertEqual(candidate, cipher.decrypt(ciphertext, value))
                self.assertEqual(dict(candidates)[shift], message)

    def test_index_of_coincidence_is_invariant_under_any_shift(self):
        for case in range(25):
            alphabet = random_alphabet(self.rng)
            cipher = CaesarCipher.from_alphabet(alphabet)
            message = random_message(self.rng, alphabet, self.rng.randint(0, 60))
            shift = self.rng.randint(-100, 100)
            with self.subTest(case=case, alphabet=alphabet, shift=shift):
                self.assertAlmostEqual(
                    index_of_coincidence(message, alphabet),
                    index_of_coincidence(cipher.encrypt(message, shift), alphabet),
                )


class RandomizedRankingTests(unittest.TestCase):
    def setUp(self):
        self.rng = random.Random(SEED + 1)

    def test_candidate_scores_match_chi_squared_for_random_expectations(self):
        for case in range(25):
            alphabet = random_alphabet(self.rng)
            cipher = CaesarCipher.from_alphabet(alphabet)
            message = random_message(self.rng, alphabet, self.rng.randint(0, 50))
            ciphertext = cipher.encrypt(message, self.rng.randint(0, cipher.n - 1))
            expected = {
                letter: self.rng.randint(0, 20) / 10.0 for letter in alphabet
            }
            if sum(expected.values()) == 0:
                expected[alphabet[0]] = 1.0
            with self.subTest(case=case, alphabet=alphabet):
                ranked = rank_candidates(cipher, ciphertext, expected)
                self.assertEqual(
                    sorted(shift for shift, _, _ in ranked), list(range(cipher.n))
                )
                self.assertEqual(
                    [score for _, _, score in ranked],
                    sorted(score for _, _, score in ranked),
                )
                for shift, candidate, score in ranked:
                    self.assertAlmostEqual(
                        score, chi_squared(candidate, cipher.alphabet, expected)
                    )

    def test_uniform_expectations_score_every_shift_equally(self):
        for case in range(15):
            alphabet = random_alphabet(self.rng)
            cipher = CaesarCipher.from_alphabet(alphabet)
            text = random_message(self.rng, alphabet, self.rng.randint(0, 40))
            uniform = {letter: 1.0 for letter in alphabet}
            with self.subTest(case=case, alphabet=alphabet):
                ranked = rank_candidates(cipher, text, uniform)
                self.assertEqual(
                    sorted(shift for shift, _, _ in ranked), list(range(cipher.n))
                )
                scores = [score for _, _, score in ranked]
                # Rotating the counts permutes identical terms, so the scores
                # are equal up to floating-point rounding.
                self.assertAlmostEqual(max(scores), min(scores), delta=1e-9)

    def test_empty_text_ranks_all_shifts_with_zero_score(self):
        for case in range(10):
            alphabet = random_alphabet(self.rng)
            cipher = CaesarCipher.from_alphabet(alphabet)
            with self.subTest(case=case, alphabet=alphabet):
                ranked = rank_candidates(cipher, "")
                self.assertEqual([shift for shift, _, _ in ranked], list(range(cipher.n)))
                self.assertEqual({score for _, _, score in ranked}, {0.0})
                self.assertEqual({candidate for _, candidate, _ in ranked}, {""})


if __name__ == "__main__":
    unittest.main()
