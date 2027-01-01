# API

Все публичные имена доступны из пакета `caesar`; полный список — в
`caesar.__all__`. Пакет не имеет внешних зависимостей и требует Python 3.9+.

## Алфавиты

| Имя | Значение |
| --- | --- |
| `ALPHABET_EU`, `ALPHABET_EN` | `ABCDEFGHIJKLMNOPQRSTUVWXYZ` (синонимы). |
| `ALPHABET_RU` | `АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ` (33 буквы). |
| `ALPHABETS` | `{"EU": ALPHABET_EU, "RU": ALPHABET_RU}` — канонические языки. |
| `LANGUAGE_ALIASES` | `{"EN": "EU", "EU": "EU", "RU": "RU"}`. |
| `DEFAULT_LANGUAGE` | `"RU"`. |

### `normalize_language(lang) -> str`

Приводит язык к каноническому ключу (`"EU"` или `"RU"`). Пробелы по краям
игнорируются, регистр не важен; `EN` — синоним `EU`. Бросает `TypeError` для
нестроковых значений и `ValueError` для неподдерживаемых языков (в сообщении
перечислены допустимые варианты).

### `resolve_alphabet(lang) -> str`

Возвращает алфавит для языка или его синонима.

## Шифр

### `CaesarCipher(lang="RU", *, alphabet=None)`

Создаёт шифр для выбранного языка. Если передан `alphabet`, он используется
вместо языка, а `lang` устанавливается в `"CUSTOM"`.

Атрибуты:

- `lang` — канонический ключ языка или `"CUSTOM"`;
- `alphabet` — строка заглавных букв алфавита;
- `n` — размер алфавита.

Правила преобразования: буква ищется в алфавите без учёта регистра, сдвигается
по модулю `n`; регистр исходной буквы сохраняется. Символы вне алфавита
(цифры, знаки, пробелы, буквы другого алфавита) возвращаются без изменений.

Пользовательский алфавит проверяется: непустая строка, минимум две буквы, только
буквы, без дубликатов после приведения к верхнему регистру. Иначе `ValueError`
(нестроковое значение — `TypeError`).

Методы:

| Метод | Описание |
| --- | --- |
| `transform(message, shift)` | Сдвинуть буквы вперёд на `shift` (отрицательный сдвиг — назад). |
| `encrypt(message, shift)` | То же, что `transform(message, shift)`. |
| `decrypt(message, shift)` | `transform(message, -shift)`. |
| `encode(message, shift)` | Синоним `encrypt`. |
| `decode(message, shift)` | Синоним `decrypt`. |
| `brute_force(cipher)` | Список `(shift, candidate)` для всех `shift` от `0` до `n - 1`; кандидат — результат `decrypt(cipher, shift)`. |

`message`/`cipher` должны быть `str`, `shift` — целым `int` (не `bool`). Иначе
`TypeError`.

### `CaesarCipher.from_alphabet(alphabet) -> CaesarCipher`

Альтернативный конструктор для пользовательского алфавита:
`CaesarCipher.from_alphabet("ABCDEF")`.

### Модульные функции

- `encrypt(message, shift, lang="RU") -> str`
- `decrypt(message, shift, lang="RU") -> str`
- `rot13(message) -> str` — сдвиг 13 по английскому алфавиту; ROT13 обратен
  сам себе, нелатинские символы не меняются.

## Частотный анализ

Константы `ENGLISH_FREQUENCIES` и `RUSSIAN_FREQUENCIES` содержат частоты букв в
процентах (см. [ALGORITHM.md](ALGORITHM.md)), `FREQUENCIES_BY_ALPHABET` —
отображение алфавит → таблица.

### `letter_counts(text, alphabet) -> dict[str, int]`

Считает буквы алфавита в тексте без учёта регистра; остальные символы
игнорируются. Возвращает словарь со всеми буквами алфавита (нули включены).

### `letter_frequencies(text, alphabet) -> dict[str, float]`

Наблюдаемые частоты в процентах. Если букв алфавита в тексте нет, все значения
равны `0.0`.

### `default_frequencies(alphabet) -> dict[str, float] | None`

Справочные частоты для английского/русского алфавита или языка (`"EN"`, `"RU"`,
...); для неизвестного алфавита — `None`.

### `chi_squared(text, alphabet, expected=None) -> float`

Статистика хи-квадрат: меньше — лучше соответствие. `expected` — отображение
буква → вес (веса не обязаны суммироваться к 100, они нормализуются; буквы с
нулевым весом пропускаются). Без `expected` берутся справочные частоты для
английского/русского алфавита, для остальных — равномерное распределение. Текст
без букв алфавита даёт `0.0`. Отрицательные веса или нулевая сумма — `ValueError`;
неотображение — `TypeError`.

### `index_of_coincidence(text, alphabet) -> float`

Индекс совпадений: вероятность, что две случайные буквы текста равны.
`sum(f * (f - 1)) / (N * (N - 1))`; при `N < 2` равно `0.0`. Естественный
английский/русский текст даёт примерно 0.06–0.07; сдвиг шифра Цезаря это
значение не меняет.

### `rank_candidates(cipher, text, expected=None) -> list[tuple[int, str, float]]`

Для каждого сдвига возвращает `(shift, plaintext, chi_squared_score)`,
отсортированный по возрастанию оценки (лучший первым). Сортировка устойчивая:
при равных оценках сохраняется порядок сдвигов `0, 1, ...`. Ключи
`cipher.alphabet` и переданный `expected` используются для оценки.

### `best_shift(cipher, text, expected=None) -> int`

Сдвиг лучшего кандидата (первый в `rank_candidates`).

### `detect(text, lang="RU", expected=None) -> tuple[int, str]`

Создаёт шифр для языка и возвращает `(shift, plaintext)` лучшего кандидата.

## Командная строка

### `caesar.cli.main(argv=None, *, stdin=None, stdout=None, stderr=None) -> int`

Запускает CLI и возвращает код выхода (`0` успех, `1` ошибка данных/ввода-вывода,
`2` ошибка аргументов). `argv` по умолчанию — `sys.argv[1:]`; потоки можно
подменить для тестов. Справка и ошибки разбора аргументов выводятся через
стандартные потоки процесса (`argparse`).

### `caesar.cli.build_parser() -> argparse.ArgumentParser`

Собирает парсер аргументов (используется в тестах и для документации).

### `caesar.cli.CliError`

Исключение с атрибутом `exit_code`; `main` печатает его сообщение в `stderr`
в виде `error: <сообщение>` без трассировки.

## Исключения

| Ситуация | Исключение |
| --- | --- |
| Неверный тип языка, сообщения, сдвига, алфавита, текста | `TypeError` |
| Неизвестный язык, некорректный алфавит, отрицательные веса | `ValueError` |
| Нет файла, ошибка записи, неверный UTF-8 | `CliError` в CLI; `OSError`/`UnicodeDecodeError` в API |

## Пример

```python
from caesar import CaesarCipher, rank_candidates

cipher = CaesarCipher("en")
ciphertext = cipher.encrypt("Meet me at the old bridge at midnight.", 9)

shift, plaintext, score = rank_candidates(cipher, ciphertext)[0]
assert shift == 9
assert plaintext == "Meet me at the old bridge at midnight."
```
