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

__version__ = "1.0.0"

__all__ = [
    "ALPHABET_EN",
    "ALPHABET_EU",
    "ALPHABET_RU",
    "ALPHABETS",
    "DEFAULT_LANGUAGE",
    "LANGUAGE_ALIASES",
    "CaesarCipher",
    "__version__",
    "decrypt",
    "encrypt",
    "normalize_language",
    "resolve_alphabet",
    "rot13",
]
