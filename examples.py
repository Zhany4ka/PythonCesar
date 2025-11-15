from caesar_cipher import CaesarCipher


def demo_examples():
    examples = [
        # Русский корректный
        ('RU', 'ПРИВЕТ МИР', 3),
        ('RU', 'СЕКРЕТ', 5),
        # Русский с ошибками (цифры/знаки)
        ('RU', 'ПРИВЕТ123!', 4),
        # Английский корректный
        ('EU', 'HELLO WORLD', 3),
        ('EU', 'SECRET', 5),
        # Английский со спецсимволами
        ('EU', 'HELLO-123', 7),
    ]

    for lang, msg, shift in examples:
        cipher = CaesarCipher(lang)
        enc = cipher.encrypt(msg, shift)
        dec = cipher.decrypt(enc, shift)
        print(f"Язык: {lang} | Сдвиг: {shift} | Оригинал: {msg}")
        print(f"  -> Шифротекст: {enc}")
        print(f"  -> Дешифровка: {dec}")


if __name__ == '__main__':
    demo_examples()