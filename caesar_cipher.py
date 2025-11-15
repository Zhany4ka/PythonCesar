from typing import Optional
from alphabets import ALPHABET_EU, ALPHABET_RU


class CaesarCipher:
    """Класс, реализующий шифр Цезаря для заданного языка (RU/EU).

    Поддерживает шифрование и дешифровку, сохранение регистра и
    игнорирование символов, отсутствующих в алфавите.
    """

    def __init__(self, lang: str = 'RU') -> None:
        lang = lang.upper()
        if lang not in ('RU', 'EU'):
            raise ValueError("lang must be 'RU' or 'EU'")
        self.lang = lang
        if self.lang == 'RU':
            self.alphabet = ALPHABET_RU
        else:
            self.alphabet = ALPHABET_EU
        self.n = len(self.alphabet)

    def _transform_char(self, ch: str, shift: int) -> str:
        """Преобразует один символ с учётом регистра и алфавита.
        Если символ не в алфавите — возвращает его без изменений.
        """
        if not ch.isalpha():
            return ch
        up = ch.upper()
        if up not in self.alphabet:
            # символ не в выбранном алфавите (например цифра или знак)
            return ch
        idx = self.alphabet.index(up)
        new_idx = (idx + shift) % self.n
        new_char = self.alphabet[new_idx]
        return new_char.lower() if ch.islower() else new_char

    def encrypt(self, message: str, shift: int) -> str:
        """Шифрует сообщение с положительным сдвигом вправо."""
        return ''.join(self._transform_char(ch, shift) for ch in message)

    def decrypt(self, message: str, shift: int) -> str:
        """Дешифрует сообщение, применяя обратный сдвиг."""
        return ''.join(self._transform_char(ch, -shift) for ch in message)

    def brute_force(self, cipher: str) -> list:
        """Перебор всех возможных ключей — возвращает список кортежей (shift, candidate)."""
        results = []
        for s in range(self.n):
            results.append((s, self.decrypt(cipher, s)))
        return results