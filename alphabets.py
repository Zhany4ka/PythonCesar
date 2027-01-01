"""Backward-compatible import path for :mod:`caesar.alphabets`."""

from caesar.alphabets import (
    ALPHABET_EN,
    ALPHABET_EU,
    ALPHABET_RU,
    ALPHABETS,
    DEFAULT_LANGUAGE,
    LANGUAGE_ALIASES,
    normalize_language,
    resolve_alphabet,
)

__all__ = [
    "ALPHABET_EN",
    "ALPHABET_EU",
    "ALPHABET_RU",
    "ALPHABETS",
    "DEFAULT_LANGUAGE",
    "LANGUAGE_ALIASES",
    "normalize_language",
    "resolve_alphabet",
]
