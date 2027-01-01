# Шифр Цезаря на Python

Учебный, но аккуратно оформленный инструмент для шифра Цезаря: библиотека,
командная строка и интерактивное меню. Поддерживаются русский и английский
алфавиты, произвольные алфавиты, сохранение регистра, частотный анализ для
взлома перебором и JSON-вывод для автоматизации.

> Шифр Цезаря — классический учебный шифр. Он не подходит для защиты реальных
> секретов: стойкость обеспечивается только неизвестностью сдвига, а полный
> перебор занимает доли секунды.

## Возможности

- Шифрование и расшифровка с любым целым сдвигом (отрицательным и большим тоже).
- Алфавиты: русский (33 буквы, включая `Ё`) и английский (26 букв; `EU` и `EN` —
  синонимы). Регистр и символы вне алфавита сохраняются.
- Пользовательский алфавит: `CaesarCipher.from_alphabet("ABCDEF")`.
- Модульный API: `encrypt`, `decrypt`, `rot13`, `detect`, `rank_candidates`.
- Частотный анализ: `chi_squared`, `index_of_coincidence`, `letter_frequencies`;
  ранжирование всех сдвигов и автоматическое определение ключа.
- CLI `caesar` с командами `encrypt`, `decrypt`, `brute`, `detect`, `alphabets`,
  чтением из файла/stdin, атомарной записью в файл, JSON-выводом и кодами возврата.
- Интерактивное меню `main.py` с обработкой неверного ввода, EOF и Ctrl+C.
- 170+ тестов `unittest`, включая сквозные проверки CLI и интерактивного меню.
- Совместимость со старыми путями импорта `caesar_cipher` и `alphabets`.

## Требования

- Python 3.9 или новее (используется только стандартная библиотека).

## Быстрый старт

```sh
python -m caesar encrypt "HELLO" --shift 3 --lang en
# KHOOR

python -m caesar decrypt "KHOOR" --shift 3 --lang en
# HELLO

echo "KHOOR" | python -m caesar decrypt --shift 3 --lang en
# HELLO
```

Русский язык используется по умолчанию:

```sh
python -m caesar encrypt "Привет" --shift 3
# Тулезх
```

Интерактивное меню и демонстрационные примеры:

```sh
python main.py
python examples.py
```

## Командная строка

```
python -m caesar COMMAND [OPTIONS] [TEXT]
```

| Команда | Назначение |
| --- | --- |
| `encrypt` | Зашифровать текст; нужен `--shift`. |
| `decrypt` | Расшифровать текст; нужен `--shift`. |
| `brute` | Показать все возможные расшифровки; `--best N` оставит N самых правдоподобных. |
| `detect` | Определить сдвиг частотным анализом. |
| `alphabets` | Показать алфавиты и синонимы языков. |

Общие опции команд `encrypt`, `decrypt`, `brute`, `detect`:

| Опция | Описание |
| --- | --- |
| `-s`, `--shift N` | Сдвиг (целое число; приводится по модулю размера алфавита). Только для `encrypt`/`decrypt`. |
| `-l`, `--lang LANG` | `RU`, `EN`, `EU`; регистр не важен. По умолчанию `RU`. |
| `TEXT` | Текст аргументом. Если не указан или равен `-`, текст читается из stdin. |
| `-i`, `--input FILE` | Прочитать текст из файла (UTF-8, BOM допускается). Нельзя сочетать с `TEXT`. |
| `-o`, `--output FILE` | Записать результат в файл (UTF-8 без BOM, атомарно). `-` означает stdout. |
| `--json` | Вывести JSON вместо обычного текста. |
| `-n`, `--best N` | Для `brute`: только N наиболее вероятных кандидатов. |

Примеры:

```sh
# Файл → файл
python -m caesar encrypt --input message.txt --output message.enc --shift 7 --lang ru
python -m caesar decrypt --input message.enc --output message.txt --shift 7 --lang ru

# Перебор с ранжированием по частотам
python -m caesar brute --input message.enc --lang ru --best 5

# Определение ключа; при нехватке текста результат может быть неточным
python -m caesar detect --input message.enc --lang ru

# Машиночитаемый вывод
python -m caesar encrypt "HELLO" --shift 3 --lang en --json
# {"command": "encrypt", "language": "EU", "shift": 3, "text": "KHOOR"}

python -m caesar alphabets --json
```

Поведение и формат вывода:

- `encrypt` и `decrypt` выводят ровно результат: перевод строки не добавляется.
  Если во входном тексте он был, он сохранится (сдвиг не меняет не-буквы).
- `brute` печатает строки `сдвиг: кандидат` в порядке ключей; с `--best`
  кандидаты сортируются по возрастанию оценки хи-квадрат, в JSON для каждого
  кандидата есть поле `score`.
- `detect` печатает три строки `shift:`, `score:`, `text:`; в JSON — объект с
  полями `command`, `language`, `shift`, `score`, `text`.
- `--output` пишет через временный файл и `os.replace`, поэтому при ошибке
  существующий файл не повреждается, а новый не создаётся.
- Коды возврата: `0` — успех, `1` — ошибка ввода-вывода/данных, `2` — ошибка
  аргументов командной строки.

## Использование как библиотеки

```python
from caesar import CaesarCipher, decrypt, encrypt, rot13

cipher = CaesarCipher("EU")             # или "EN", "RU"; регистр не важен
cipher.encrypt("Hello, World!", 3)      # 'Khoor, Zruog!'
cipher.decrypt("Khoor, Zruog!", 3)      # 'Hello, World!'
cipher.transform("Hello", -3)           # то же, что encrypt("Hello", 23)
cipher.encode("Hello", 3)               # синоним encrypt
cipher.decode("Khoor", 3)               # синоним decrypt

encrypt("Привет", 3)                    # 'Тулезх' (язык по умолчанию — RU)
decrypt("Тулезх", 3)                    # 'Привет'
rot13("Hello, World!")                  # 'Uryyb, Jbeyq!'

cipher.brute_force("KHOOR")             # [(0, 'KHOOR'), (1, 'JGNNQ'), ...]
```

Пользовательский алфавит и проверка аргументов:

```python
from caesar import CaesarCipher

custom = CaesarCipher.from_alphabet("ABCDEF")
custom.encrypt("face", 1)               # 'abdf'

CaesarCipher("EU").encrypt("HELLO", "3")   # TypeError: shift must be an integer
CaesarCipher("DE")                          # ValueError со списком поддерживаемых языков
```

Частотный анализ и взлом:

```python
from caesar import CaesarCipher, detect, rank_candidates
from caesar.scoring import chi_squared, index_of_coincidence, letter_frequencies

cipher = CaesarCipher("EU")
ciphertext = cipher.encrypt("The old lighthouse keeper climbed the narrow stairs every evening.", 7)

ranked = rank_candidates(cipher, ciphertext)
# [(7, 'The old lighthouse ...', 41.2), ...] — лучший кандидат первым
shift, plaintext = detect(ciphertext, "EU")

chi_squared("THE OLD LIGHTHOUSE", cipher.alphabet)       # меньше — лучше
index_of_coincidence("AABBCC", cipher.alphabet)          # 0.2
letter_frequencies("AAAB", cipher.alphabet)["A"]         # 75.0
```

Полное описание API — в [docs/API.md](docs/API.md), устройство оценки и
частотных таблиц — в [docs/ALGORITHM.md](docs/ALGORITHM.md).

## Совместимость

Старые точки входа сохранены:

```python
from caesar_cipher import CaesarCipher      # то же, что caesar.CaesarCipher
from alphabets import ALPHABET_RU           # то же, что caesar.ALPHABET_RU
```

`python main.py` по-прежнему запускает интерактивное меню. Небольшие изменения
поведения: `CaesarCipher("en")` теперь нормализует язык к `"EU"`, а нечисловые
сдвиги и нестроковые сообщения отклоняются с `TypeError`.

## Тесты

```sh
python -m unittest discover -s tests -v
```

Тесты используют только стандартную библиотеку (`unittest`) и не требуют
установки пакета. Покрыты: шифрование/расшифровка, регистр и неалфавитные
символы, границы алфавита и `Ё`, пользовательские алфавиты, валидация,
частотный анализ, ранжирование, CLI (stdin/stdout, файлы, JSON, ошибки),
интерактивное меню и сквозные запуски через подпроцессы.

## Структура проекта

```
caesar/
  __init__.py      публичный API и версия
  __main__.py      точка входа `python -m caesar`
  alphabets.py     алфавиты, синонимы языков, нормализация
  cipher.py        CaesarCipher, encrypt/decrypt/rot13
  scoring.py       частоты, хи-квадрат, индекс совпадений, ранжирование
  cli.py           командная строка
caesar_cipher.py   совместимый импорт старого пути
alphabets.py       совместимый импорт старого пути
main.py            интерактивное меню
examples.py        демонстрационные примеры
tests/             unittest-тесты
docs/              описание API и алгоритмов
```

## Ограничения

- Шифр Цезаря тривиально взламывается перебором; частотный анализ лишь
  автоматизирует выбор кандидата.
- `detect` и `--best` статистические: на коротком или нетипичном тексте
  лучший по оценке сдвиг может не совпадать с настоящим.
- Для пользовательских алфавитов без явно переданных частот используется
  равномерное распределение, поэтому ранжирование по умолчанию неинформативно;
  передайте `expected={...}` в `rank_candidates`/`chi_squared`.
- CLI читает stdin как UTF-8; при перенаправлении из консоли с другой кодировкой
  задайте `PYTHONIOENCODING=utf-8`.
