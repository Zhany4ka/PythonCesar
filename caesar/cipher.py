"""Alphabet-aware implementation of the classic Caesar cipher."""

from __future__ import annotations

from .alphabets import ALPHABETS, normalize_language


class CaesarCipher:
    """Shift letters of a selected alphabet while preserving their case.

    Characters that are not part of the alphabet (digits, punctuation,
    whitespace, letters of other scripts) are copied unchanged. The shift can
    be any integer; it is reduced modulo the alphabet size.

    Only the alphabet's own upper- and lower-case forms are shifted. Letters
    from other scripts that merely share a Unicode uppercase mapping with an
    alphabet letter, such as the dotless ``ı`` or the long ``ſ``, are treated
    as foreign characters and copied unchanged.
    """

    def __init__(self, lang: str = "RU", *, alphabet: str | None = None) -> None:
        if alphabet is None:
            self.lang = normalize_language(lang)
            self.alphabet = ALPHABETS[self.lang]
        else:
            self.lang = "CUSTOM"
            self.alphabet = self._validate_alphabet(alphabet)
        self.n = len(self.alphabet)
        self._index = {letter: index for index, letter in enumerate(self.alphabet)}
        #: Lookup for the canonical lower-case form of every alphabet letter.
        self._lower_index = {
            letter.lower(): index for index, letter in enumerate(self.alphabet)
        }

    @staticmethod
    def _validate_alphabet(alphabet: str) -> str:
        if not isinstance(alphabet, str):
            raise TypeError(f"alphabet must be a string, got {type(alphabet).__name__}")
        normalized = alphabet.upper()
        if len(normalized) < 2:
            raise ValueError("alphabet must contain at least two letters")
        if len(set(normalized)) != len(normalized):
            raise ValueError("alphabet must not contain duplicate letters")
        if not all(ch.isalpha() for ch in normalized):
            raise ValueError("alphabet must contain letters only")
        return normalized

    @classmethod
    def from_alphabet(cls, alphabet: str) -> "CaesarCipher":
        """Create a cipher that works over a custom *alphabet*."""
        return cls(alphabet=alphabet)

    @staticmethod
    def _validate_message(message: str) -> None:
        if not isinstance(message, str):
            raise TypeError(f"message must be a string, got {type(message).__name__}")

    @staticmethod
    def _validate_shift(shift: int) -> None:
        if isinstance(shift, bool) or not isinstance(shift, int):
            raise TypeError(f"shift must be an integer, got {type(shift).__name__}")

    def _transform_char(self, ch: str, shift: int) -> str:
        index = self._index.get(ch)
        if index is not None:
            return self.alphabet[(index + shift) % self.n]
        index = self._lower_index.get(ch)
        if index is None:
            return ch
        return self.alphabet[(index + shift) % self.n].lower()

    def transform(self, message: str, shift: int) -> str:
        """Move every letter of *message* *shift* positions forward.

        A negative shift moves letters backwards. The shift is reduced modulo
        the alphabet size, so any integer is accepted.
        """
        self._validate_message(message)
        self._validate_shift(shift)
        return "".join(self._transform_char(ch, shift) for ch in message)

    def encrypt(self, message: str, shift: int) -> str:
        """Encrypt *message* by moving every letter *shift* positions forward."""
        return self.transform(message, shift)

    def decrypt(self, message: str, shift: int) -> str:
        """Decrypt *message* by moving every letter *shift* positions back."""
        return self.transform(message, -shift)

    def encode(self, message: str, shift: int) -> str:
        """Alias for :meth:`encrypt`."""
        return self.encrypt(message, shift)

    def decode(self, message: str, shift: int) -> str:
        """Alias for :meth:`decrypt`."""
        return self.decrypt(message, shift)

    def brute_force(self, cipher: str) -> list[tuple[int, str]]:
        """Return ``(shift, candidate)`` for every possible shift."""
        self._validate_message(cipher)
        return [(s, self.decrypt(cipher, s)) for s in range(self.n)]


def encrypt(message: str, shift: int, lang: str = "RU") -> str:
    """Encrypt *message* with the cipher selected by *lang*."""
    return CaesarCipher(lang).encrypt(message, shift)


def decrypt(message: str, shift: int, lang: str = "RU") -> str:
    """Decrypt *message* with the cipher selected by *lang*."""
    return CaesarCipher(lang).decrypt(message, shift)


def rot13(message: str) -> str:
    """Apply ROT13 to Latin letters; other characters are unchanged.

    ROT13 is its own inverse and only affects the 26 letters of the English
    alphabet.
    """
    return CaesarCipher("EU").encrypt(message, 13)
