# Шифр Цезаря на Python

Учебный, но аккуратно оформленный инструмент для шифра Цезаря: библиотека,
командная строка и интерактивное меню. Поддерживаются русский и английский
алфавиты, произвольные алфавиты, сохранение регистра, частотный анализ для
взлома перебором и JSON-вывод для автоматизации. В командной строке есть
шифрование и расшифровка, ROT13, перебор, автоопределение сдвига, разбор
частот и работа с собственными таблицами частот.

> Шифр Цезаря — классический учебный шифр. Он не подходит для защиты реальных
> секретов: стойкость обеспечивается только неизвестностью сдвига, а полный
> перебор занимает доли секунды. Подробнее — в
> [docs/SECURITY.md](docs/SECURITY.md).

## Возможности

- Шифрование и расшифровка с любым целым сдвигом (отрицательным и большим тоже).
- Алфавиты: русский (33 буквы, включая `Ё`) и английский (26 букв; `EU` и `EN` —
  синонимы). Регистр и символы вне алфавита сохраняются.
- Пользовательский алфавит: `CaesarCipher.from_alphabet("ABCDEF")`.
- Модульный API: `encrypt`, `decrypt`, `rot13`, `detect`, `rank_candidates`.
- Частотный анализ: `chi_squared`, `index_of_coincidence`, `letter_frequencies`;
  ранжирование всех сдвигов и автоматическое определение ключа.
- CLI `caesar` с командами `encrypt`, `decrypt`, `rot13`, `brute`, `detect`,
  `analyze`, `alphabets`; пользовательский алфавит `--alphabet`, автоопределение
  сдвига `--auto`, своя таблица частот `--expected`, чтение из файла/stdin,
  атомарная запись в файл, JSON-вывод и коды возврата.
- Интерактивное меню `main.py` с обработкой неверного ввода, EOF и Ctrl+C;
  пункт «Определить сдвиг» использует частотный анализ.
- 350+ тестов `unittest`, включая сквозные проверки CLI, воспроизводимые
  property-тесты и интерактивное меню.
- Скрипты `scripts/check.py` (компиляция, тесты, smoke-проверка CLI) и
  `scripts/benchmark.py` (замеры шифрования и ранжирования).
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
| `decrypt` | Расшифровать текст; нужен `--shift` или `--auto`. |
| `rot13` | Применить ROT13 к латинским буквам; остальные символы не меняются. |
| `brute` | Показать все возможные расшифровки; `--best N` оставит N самых правдоподобных. |
| `detect` | Определить сдвиг частотным анализом и показать расшифровку. |
| `analyze` | Показать статистику букв, индекс совпадений, хи-квадрат и лучший сдвиг. |
| `alphabets` | Показать алфавиты и синонимы языков. |

Опции команд `encrypt`, `decrypt`, `brute`, `detect`, `analyze`
(`rot13` принимает только `TEXT`, `--input`, `--output`, `--json`;
`alphabets` — только `--json`):

| Опция | Описание |
| --- | --- |
| `-s`, `--shift N` | Сдвиг (целое число; приводится по модулю размера алфавита). Обязателен для `encrypt`; для `decrypt` — один из `--shift`/`--auto`. |
| `--auto` | Только для `decrypt`: определить сдвиг частотным анализом и вывести расшифровку. Взаимоисключим с `--shift`. |
| `-l`, `--lang LANG` | `RU`, `EN`, `EU`; регистр не важен. По умолчанию `RU`. Нельзя сочетать с `--alphabet`. |
| `--alphabet LETTERS` | Пользовательский алфавит (минимум две уникальные буквы, например `ABCDEF`); регистр приводится к верхнему. Язык в JSON становится `CUSTOM`. |
| `--expected FILE` | Для `brute`, `detect`, `analyze`, `decrypt --auto`: JSON-объект «буква → неотрицательный вес» для оценки кандидатов. |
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

# Расшифровка без ключа: сдвиг подбирается частотным анализом
python -m caesar decrypt --input message.enc --output message.txt --lang ru --auto

# ROT13 (латиница; кириллица и знаки не меняются)
python -m caesar rot13 "Hello, World!"
# Uryyb, Jbeyq!

# Статистика текста: счётчики, частоты, индекс совпадений, лучший сдвиг
python -m caesar analyze --input message.txt --lang ru

# Свой алфавит и своя таблица частот (ключи JSON — буквы алфавита)
python -m caesar encrypt "face" --alphabet ABCDEF --shift 1
# abdf
python -m caesar decrypt "BBBB" --alphabet ABCD --auto --expected freq.json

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
- `decrypt --auto` выводит ровно расшифровку; в JSON добавляются поля `auto`,
  `score` и фактически найденный `shift`.
- `analyze` печатает строки `alphabet:`, `language:`, `letters:`,
  `index of coincidence:`, `chi-squared:`, `best shift:`, а затем по строке на
  каждую букву алфавита: `БУКВА: количество (процент%)`. В JSON — те же данные
  плюс `counts`, `frequencies`, `best_score`, `alphabet`.
- `rot13` выводит ровно результат; в JSON — `command`, `language` (`EU`),
  `shift` (`13`), `text`.
- Для пользовательского алфавита в JSON всех команд добавляется поле
  `alphabet`, а `language` равно `"CUSTOM"`.
- `--output` пишет через временный файл в том же каталоге и `os.replace`,
  поэтому при ошибке существующий файл не повреждается, а новый не создаётся.
  Права существующего файла сохраняются; новый файл на POSIX получает режим с
  учётом `umask`.
- `--expected` читает JSON вида `{"A": 90, "B": 5, "C": 3, "D": 2}`. Веса не
  обязаны суммироваться к 100; ключи — буквы алфавита (регистр не важен).
  Битый JSON, чужие буквы, отрицательные веса и пустой объект дают ошибку с
  кодом `1`.
- Коды возврата: `0` — успех (включая закрытый конец канала вывода), `1` —
  ошибка ввода-вывода/данных, `2` — ошибка аргументов командной строки,
  `130` — прерывание с клавиатуры (Ctrl+C).
- Для пользовательского алфавита без `--expected` скоринг использует
  равномерное распределение, поэтому `detect`, `brute --best` и
  `decrypt --auto` неинформативны: математически все сдвиги равноправны, и
  выбранный сдвиг произволен (часто `0`, но может зависеть от погрешности
  вычислений с плавающей точкой).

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

Своя таблица частот передаётся параметром `expected`:

```python
from caesar import CaesarCipher, rank_candidates

custom = CaesarCipher.from_alphabet("ABCD")
expected = {"A": 90.0, "B": 5.0, "C": 3.0, "D": 2.0}
rank_candidates(custom, "BBBB", expected)[0]   # (1, 'AAAA', 0.44...)
```

Шифруются только канонические заглавная и строчная формы букв алфавита.
Похожие символы из других письменностей (`ı`, `ſ`, `ß`) остаются как есть и
не учитываются в частотных счётчиках:

```python
CaesarCipher("EU").encrypt("ıſ I", 1)          # 'ıſ J'
```

Полное описание API — в [docs/API.md](docs/API.md), устройство оценки и
частотных таблиц — в [docs/ALGORITHM.md](docs/ALGORITHM.md), внутреннее
устройство — в [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), вопросы
безопасности — в [docs/SECURITY.md](docs/SECURITY.md).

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

# Компиляция, полный набор тестов и smoke-проверка CLI одной командой
python scripts/check.py

# Замеры шифрования, расшифровки и ранжирования
python scripts/benchmark.py --size 200000 --repeat 3
```

Тесты используют только стандартную библиотеку (`unittest`) и не требуют
установки пакета. Покрыты: шифрование/расшифровка, регистр и неалфавитные
символы, Unicode-двойники, astral-символы, CRLF и BOM, границы алфавита и `Ё`,
пользовательские алфавиты, валидация, частотный анализ, ранжирование, CLI
(stdin/stdout, файлы, JSON, `--alphabet`, `--auto`, `--expected`, `rot13`,
`analyze`, ошибки и коды возврата), интерактивное меню, сквозные запуски через
подпроцессы, скрипты и воспроизводимые property-тесты с фиксированным seed.
POSIX-проверки прав файлов пропускаются на Windows.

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
scripts/
  check.py         локальная проверка: компиляция, тесты, smoke CLI
  benchmark.py     замеры производительности
tests/             unittest-тесты
docs/
  API.md           справочник API и CLI
  ALGORITHM.md     шифр, частотный анализ, формулы
  ARCHITECTURE.md  устройство пакета и проектные решения
  SECURITY.md      границы применимости и безопасность
CHANGELOG.md       история версий
```

## Ограничения

- Шифр Цезаря тривиально взламывается перебором; частотный анализ лишь
  автоматизирует выбор кандидата.
- `detect` и `--best` статистические: на коротком или нетипичном тексте
  лучший по оценке сдвиг может не совпадать с настоящим.
- Для пользовательских алфавитов без явно переданных частот используется
  равномерное распределение, поэтому ранжирование по умолчанию неинформативно;
  передайте `expected={...}` в `rank_candidates`/`chi_squared` или
  `--expected FILE` в CLI.
- `decrypt --auto` и `detect` ранжируют все сдвиги и потому медленнее обычного
  шифрования; для очень больших файлов разбивайте текст или используйте
  `--shift`/`brute --best`.
- CLI читает stdin как UTF-8; при перенаправлении из консоли с другой кодировкой
  задайте `PYTHONIOENCODING=utf-8`.
