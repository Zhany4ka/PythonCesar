"""Alphabet-aware implementation of the classic Caesar cipher."""

from __future__ import annotations

from .alphabets import ALPHABETS, normalize_language


class CaesarCipher:
    """Shift letters of a selected alphabet while preserving their case.

    Characters that are not part of the alphabet (digits, punctuation,
    whitespace, letters of other scripts) are copied unchanged. The shift can
    be any integer; it is reduced modulo the alphabet size.
    """

    def __init__(self, lang: str = "RU") -> None:
        self.lang = normalize_language(lang)
        self.alphabet = ALPHABETS[self.lang]
        self.n = len(self.alphabet)

    def _transform_char(self, ch: str, shift: int) -> str:
        if not ch.isalpha():
            return ch
        up = ch.upper()
        if up not in self.alphabet:
            return ch
        idx = self.alphabet.index(up)
        new_idx = (idx + shift) % self.n
        new_char = self.alphabet[new_idx]
        return new_char.lower() if ch.islower() else new_char

    def encrypt(self, message: str, shift: int) -> str:
        """Encrypt *message* by moving every letter *shift* positions forward."""
        return "".join(self._transform_char(ch, shift) for ch in message)

    def decrypt(self, message: str, shift: int) -> str:
        """Decrypt *message* by moving every letter *shift* positions back."""
        return "".join(self._transform_char(ch, -shift) for ch in message)

    def brute_force(self, cipher: str) -> list[tuple[int, str]]:
        """Return ``(shift, candidate)`` for every possible shift."""
        return [(s, self.decrypt(cipher, s)) for s in range(self.n)]
