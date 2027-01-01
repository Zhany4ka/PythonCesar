"""Caesar cipher toolkit: alphabets, cipher, frequency analysis, and CLI."""

from .alphabets import (
    ALPHABET_EN,
    ALPHABET_EU,
    ALPHABET_RU,
    ALPHABETS,
    DEFAULT_LANGUAGE,
    LANGUAGE_ALIASES,
    normalize_language,
    resolve_alphabet,
)
from .cipher import CaesarCipher, decrypt, encrypt, rot13
from .scoring import (
    ENGLISH_FREQUENCIES,
    RUSSIAN_FREQUENCIES,
    chi_squared,
    best_shift,
    default_frequencies,
    detect,
    index_of_coincidence,
    letter_counts,
    letter_frequencies,
    rank_candidates,
)

__version__ = "1.0.0"

__all__ = [
    "ALPHABET_EN",
    "ALPHABET_EU",
    "ALPHABET_RU",
    "ALPHABETS",
    "DEFAULT_LANGUAGE",
    "ENGLISH_FREQUENCIES",
    "LANGUAGE_ALIASES",
    "RUSSIAN_FREQUENCIES",
    "CaesarCipher",
    "__version__",
    "best_shift",
    "chi_squared",
    "default_frequencies",
    "decrypt",
    "detect",
    "encrypt",
    "index_of_coincidence",
    "letter_counts",
    "letter_frequencies",
    "normalize_language",
    "rank_candidates",
    "resolve_alphabet",
    "rot13",
]
