"""Alphabet definitions and language aliases for the Caesar cipher."""

from __future__ import annotations

ALPHABET_EU = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ALPHABET_EN = ALPHABET_EU
ALPHABET_RU = "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"

DEFAULT_LANGUAGE = "RU"

#: Canonical language keys mapped to their uppercase alphabets.
ALPHABETS: dict[str, str] = {
    "EU": ALPHABET_EU,
    "RU": ALPHABET_RU,
}

#: Accepted spellings mapped to the canonical language key.
LANGUAGE_ALIASES: dict[str, str] = {
    "EN": "EU",
    "EU": "EU",
    "RU": "RU",
}


def normalize_language(lang: str) -> str:
    """Return the canonical language key for *lang*.

    ``EU`` and ``EN`` are aliases for the Latin alphabet; ``RU`` selects the
    Russian alphabet. Matching is case-insensitive and ignores surrounding
    whitespace.

    Raises:
        TypeError: if *lang* is not a string.
        ValueError: if *lang* is not a supported language.
    """
    if not isinstance(lang, str):
        raise TypeError("lang must be a string")
    key = lang.strip().upper()
    try:
        return LANGUAGE_ALIASES[key]
    except KeyError:
        supported = ", ".join(sorted(LANGUAGE_ALIASES))
        raise ValueError(
            f"Unsupported language {lang!r}; expected one of: {supported}"
        ) from None


def resolve_alphabet(lang: str) -> str:
    """Return the uppercase alphabet for a language key or alias."""
    return ALPHABETS[normalize_language(lang)]
