"""Demonstration of the caesar package API."""

from caesar import CaesarCipher, detect, rot13


def demo_examples():
    examples = [
        # Русский корректный
        ("RU", "ПРИВЕТ МИР", 3),
        ("RU", "СЕКРЕТ", 5),
        # Русский с цифрами и знаками
        ("RU", "ПРИВЕТ123!", 4),
        # Английский корректный
        ("EU", "HELLO WORLD", 3),
        ("EU", "SECRET", 5),
        # Английский со спецсимволами
        ("EU", "HELLO-123", 7),
    ]

    for lang, msg, shift in examples:
        cipher = CaesarCipher(lang)
        enc = cipher.encrypt(msg, shift)
        dec = cipher.decrypt(enc, shift)
        print(f"Язык: {lang} | Сдвиг: {shift} | Оригинал: {msg}")
        print(f"  -> Шифротекст: {enc}")
        print(f"  -> Дешифровка: {dec}")

    print("\nROT13:")
    print(f"  {rot13('Hello, World!')}")

    print("\nПользовательский алфавит ABCDEF:")
    custom = CaesarCipher.from_alphabet("ABCDEF")
    print(f"  face +1 -> {custom.encrypt('face', 1)}")

    print("\nОпределение сдвига частотным анализом:")
    sample = (
        "The old lighthouse keeper climbed the narrow stairs every evening and lit the lamp. "
        "Ships passing near the rocky coast depended on that steady beam to find their way "
        "safely into the harbour before the storm arrived."
    )
    cipher = CaesarCipher("EU")
    ciphertext = cipher.encrypt(sample, 7)
    shift, plaintext = detect(ciphertext, "EU")
    print(f"  Шифротекст: {ciphertext}")
    print(f"  Определённый сдвиг: {shift}")
    print(f"  Расшифровка: {plaintext}")


if __name__ == "__main__":
    demo_examples()
