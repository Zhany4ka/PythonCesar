
from caesar_cipher import CaesarCipher


def run_interactive():
    print('=== Шифр Цезаря ===')
    while True:
        print('Меню:')
        print('  1 - Шифровать')
        print('  2 - Дешифровать')
        print('  3 - Перебор ключей (brute-force)')
        print('  0 - Выход')
        choice = input('> ').strip()
        if choice == '0':
            print('Выход.')
            break
        if choice not in ('1', '2', '3'):
            print('Неверный выбор, повторите.')
            continue

        lang = input("Выберите язык (RU/EU): ").strip().upper()
        try:
            cipher = CaesarCipher(lang)
        except ValueError as e:
            print('Ошибка:', e)
            continue

        if choice in ('1', '2'):
            text = input('Введите текст: ')
            shift_input = input('Шаг (целое число): ').strip()
            try:
                shift = int(shift_input)
            except ValueError:
                print('Сдвиг должен быть целым числом.')
                continue

            if choice == '1':
                out = cipher.encrypt(text, shift)
                print('Шифротекст:', out)
            else:
                out = cipher.decrypt(text, shift)
                print('Дешифровка:', out)

        else:
            text = input('Введите шифротекст для перебора: ')
            results = cipher.brute_force(text)
            print('Возможные варианты:')
            for s, candidate in results:
                print(f'Ключ={s:2d} -> {candidate}')


if __name__ == '__main__':
    run_interactive()

