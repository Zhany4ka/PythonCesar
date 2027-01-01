"""Frequency analysis helpers for ranking Caesar cipher candidates."""

from __future__ import annotations

from collections.abc import Mapping

from .alphabets import ALPHABET_EN, ALPHABET_RU, ALPHABETS, LANGUAGE_ALIASES
from .cipher import CaesarCipher

#: Letter frequencies in percent for English (sums to about 100).
ENGLISH_FREQUENCIES: dict[str, float] = {
    "A": 8.17, "B": 1.49, "C": 2.78, "D": 4.25, "E": 12.70, "F": 2.23,
    "G": 2.02, "H": 6.09, "I": 6.97, "J": 0.15, "K": 0.77, "L": 4.03,
    "M": 2.41, "N": 6.75, "O": 7.51, "P": 1.93, "Q": 0.10, "R": 5.99,
    "S": 6.33, "T": 9.06, "U": 2.76, "V": 0.98, "W": 2.36, "X": 0.15,
    "Y": 1.97, "Z": 0.07,
}

#: Letter frequencies in percent for Russian (sums to about 100).
RUSSIAN_FREQUENCIES: dict[str, float] = {
    "А": 8.01, "Б": 1.59, "В": 4.54, "Г": 1.70, "Д": 2.98, "Е": 8.45,
    "Ё": 0.04, "Ж": 0.94, "З": 1.65, "И": 7.35, "Й": 1.21, "К": 3.49,
    "Л": 4.40, "М": 3.21, "Н": 6.70, "О": 10.97, "П": 2.81, "Р": 4.73,
    "С": 5.47, "Т": 6.26, "У": 2.62, "Ф": 0.26, "Х": 0.97, "Ц": 0.48,
    "Ч": 1.44, "Ш": 0.73, "Щ": 0.36, "Ъ": 0.04, "Ы": 1.90, "Ь": 1.74,
    "Э": 0.32, "Ю": 0.64, "Я": 2.01,
}

FREQUENCIES_BY_ALPHABET: dict[str, dict[str, float]] = {
    ALPHABET_EN: ENGLISH_FREQUENCIES,
    ALPHABET_RU: RUSSIAN_FREQUENCIES,
}


def _require_text(text: str) -> None:
    if not isinstance(text, str):
        raise TypeError(f"text must be a string, got {type(text).__name__}")


def _require_alphabet(alphabet: str) -> str:
    if not isinstance(alphabet, str):
        raise TypeError(f"alphabet must be a string, got {type(alphabet).__name__}")
    if not alphabet:
        raise ValueError("alphabet must not be empty")
    return alphabet.upper()


def letter_counts(text: str, alphabet: str) -> dict[str, int]:
    """Count letters of *alphabet* in *text*, ignoring case.

    Only the alphabet's own upper- and lower-case forms are counted, matching
    :class:`~caesar.cipher.CaesarCipher`: a character such as the dotless
    ``ı`` or the sharp ``ß`` is not counted as ``I`` or as two ``S`` letters
    just because of its Unicode uppercase mapping. Characters outside the
    alphabet are not counted.
    """
    _require_text(text)
    alphabet = _require_alphabet(alphabet)
    counts = {letter: 0 for letter in alphabet}
    lower_to_upper = {letter.lower(): letter for letter in alphabet}
    for ch in text:
        if ch in counts:
            counts[ch] += 1
            continue
        letter = lower_to_upper.get(ch)
        if letter is not None:
            counts[letter] += 1
    return counts


def letter_frequencies(text: str, alphabet: str) -> dict[str, float]:
    """Return observed letter frequencies in percent for *alphabet*.

    Returns zero for every letter when *text* contains no letters from the
    alphabet.
    """
    counts = letter_counts(text, alphabet)
    total = sum(counts.values())
    if total == 0:
        return {letter: 0.0 for letter in alphabet}
    return {letter: count * 100.0 / total for letter, count in counts.items()}


def default_frequencies(alphabet: str) -> dict[str, float] | None:
    """Return reference frequencies for a known alphabet or language key."""
    key = _require_alphabet(alphabet)
    if key in FREQUENCIES_BY_ALPHABET:
        return FREQUENCIES_BY_ALPHABET[key]
    language = LANGUAGE_ALIASES.get(key)
    if language is not None:
        return FREQUENCIES_BY_ALPHABET.get(ALPHABETS[language])
    return None


def _resolve_weights(
    alphabet: str,
    expected: Mapping[str, float] | None,
) -> tuple[dict[str, float], float]:
    """Normalize *expected* into one non-negative weight per alphabet letter."""
    weights = expected if expected is not None else default_frequencies(alphabet)
    if weights is None:
        weights = {letter: 1.0 for letter in alphabet}
    if not isinstance(weights, Mapping):
        raise TypeError("expected must be a mapping of letters to weights")

    numeric = {}
    for letter in alphabet:
        value = float(weights.get(letter, 0.0))
        if value < 0:
            raise ValueError("expected weights must not be negative")
        numeric[letter] = value
    weight_sum = sum(numeric.values())
    if weight_sum <= 0:
        raise ValueError("expected frequencies must assign weight to the alphabet")
    return numeric, weight_sum


def _chi_squared_from_counts(
    counts: Mapping[str, int],
    total: int,
    alphabet: str,
    numeric: Mapping[str, float],
    weight_sum: float,
) -> float:
    """Score letter *counts* against the pre-normalized weight table."""
    score = 0.0
    for letter in alphabet:
        weight = numeric[letter]
        if weight == 0:
            continue
        expected_count = total * weight / weight_sum
        difference = counts[letter] - expected_count
        score += difference * difference / expected_count
    return score


def chi_squared(
    text: str,
    alphabet: str,
    expected: Mapping[str, float] | None = None,
) -> float:
    """Measure how well *text* fits the expected letter distribution.

    Lower values mean a better fit. If *expected* is omitted, reference
    frequencies are used for the English and Russian alphabets and a uniform
    distribution for any other alphabet. Expected weights need not sum to
    100; they are normalized internally. Text with no letters of the alphabet
    scores ``0.0``.
    """
    _require_text(text)
    alphabet = _require_alphabet(alphabet)
    counts = letter_counts(text, alphabet)
    total = sum(counts.values())
    if total == 0:
        return 0.0

    numeric, weight_sum = _resolve_weights(alphabet, expected)
    return _chi_squared_from_counts(counts, total, alphabet, numeric, weight_sum)


def index_of_coincidence(text: str, alphabet: str) -> float:
    """Return the index of coincidence of the letters of *alphabet* in *text*.

    The index of coincidence is the probability that two randomly chosen
    letters of the text are equal:
    ``sum(f * (f - 1)) / (N * (N - 1))``. It is ``0.0`` when fewer than two
    alphabet letters are present. Natural English or Russian text is close to
    0.06-0.07, while text with a uniform letter distribution is lower.
    """
    counts = letter_counts(text, alphabet)
    total = sum(counts.values())
    if total < 2:
        return 0.0
    pairs = sum(count * (count - 1) for count in counts.values())
    return pairs / (total * (total - 1))


def rank_candidates(
    cipher: CaesarCipher,
    text: str,
    expected: Mapping[str, float] | None = None,
) -> list[tuple[int, str, float]]:
    """Rank every decryption of *text* by fit, best candidate first.

    Returns ``(shift, plaintext, chi_squared_score)`` tuples. Ties keep the
    ascending shift order because the sort is stable.

    The ciphertext is counted once; each shift is scored by rotating those
    counts, which gives the same scores as calling :func:`chi_squared` on
    every candidate without recounting the whole text for each shift.
    """
    alphabet = _require_alphabet(cipher.alphabet)
    counts = letter_counts(text, alphabet)
    total = sum(counts.values())
    if total == 0:
        # Match chi_squared(): without alphabet letters every shift scores 0.0
        # and invalid expectations are not inspected.
        scored = [
            (shift, candidate, 0.0)
            for shift, candidate in cipher.brute_force(text)
        ]
    else:
        numeric, weight_sum = _resolve_weights(alphabet, expected)
        size = len(alphabet)
        ciphertext_counts = [counts[letter] for letter in alphabet]
        scored = []
        for shift, candidate in cipher.brute_force(text):
            # Decrypting by *shift* moves the letter at index k to index
            # (k - shift) % size, so the candidate count for index i is the
            # ciphertext count at index (i + shift) % size.
            rotated = {
                letter: ciphertext_counts[(index + shift) % size]
                for index, letter in enumerate(alphabet)
            }
            score = _chi_squared_from_counts(
                rotated, total, alphabet, numeric, weight_sum
            )
            scored.append((shift, candidate, score))
    scored.sort(key=lambda item: item[2])
    return scored


def best_shift(
    cipher: CaesarCipher,
    text: str,
    expected: Mapping[str, float] | None = None,
) -> int:
    """Return the shift of the most likely decryption of *text*."""
    return rank_candidates(cipher, text, expected)[0][0]


def detect(
    text: str,
    lang: str = "RU",
    expected: Mapping[str, float] | None = None,
) -> tuple[int, str]:
    """Guess the shift of *text* and return ``(shift, plaintext)``."""
    cipher = CaesarCipher(lang)
    shift, plaintext, _ = rank_candidates(cipher, text, expected)[0]
    return shift, plaintext
