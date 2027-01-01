"""Interactive Russian-language menu for the Caesar cipher."""

from __future__ import annotations

from caesar import CaesarCipher, rank_candidates

MENU = (
    "Меню:",
    "  1 - Шифровать",
    "  2 - Дешифровать",
    "  3 - Перебор ключей (brute-force)",
    "  4 - Определить сдвиг (частотный анализ)",
    "  0 - Выход",
)


def choose_cipher() -> CaesarCipher | None:
    """Ask for a language and return the matching cipher, or ``None``."""
    lang = input("Выберите язык (RU/EU): ").strip().upper()
    if not lang:
        lang = "RU"
    try:
        return CaesarCipher(lang)
    except ValueError as error:
        print("Ошибка:", error)
        return None


def read_shift() -> int | None:
    """Ask for an integer shift, or return ``None`` after reporting an error."""
    shift_input = input("Шаг (целое число): ").strip()
    try:
        return int(shift_input)
    except ValueError:
        print("Сдвиг должен быть целым числом.")
        return None


def run_interactive() -> int:
    """Run the menu until the user exits, end-of-file, or Ctrl+C."""
    print("=== Шифр Цезаря ===")
    try:
        while True:
            for line in MENU:
                print(line)
            choice = input("> ").strip()
            if choice == "0":
                print("Выход.")
                return 0
            if choice not in ("1", "2", "3", "4"):
                print("Неверный выбор, повторите.")
                continue

            cipher = choose_cipher()
            if cipher is None:
                continue

            if choice == "4":
                text = input("Введите шифротекст для анализа: ")
                shift, plaintext, _ = rank_candidates(cipher, text)[0]
                print(f"Определённый сдвиг: {shift}")
                print(f"Расшифровка: {plaintext}")
                continue

            if choice in ("1", "2"):
                text = input("Введите текст: ")
                shift = read_shift()
                if shift is None:
                    continue
                if choice == "1":
                    print("Шифротекст:", cipher.encrypt(text, shift))
                else:
                    print("Дешифровка:", cipher.decrypt(text, shift))
            else:
                text = input("Введите шифротекст для перебора: ")
                print("Возможные варианты:")
                for shift, candidate in cipher.brute_force(text):
                    print(f"Ключ={shift:2d} -> {candidate}")
    except (EOFError, KeyboardInterrupt):
        print("\nВыход.")
        return 0


if __name__ == "__main__":
    raise SystemExit(run_interactive())
