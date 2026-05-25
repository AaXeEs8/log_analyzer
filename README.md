# Log File Analyzer

Консольный инструмент для анализа лог-файлов: подсчёт ошибок по уровням и источникам, обнаружение всплесков, экспорт графиков и CSV.

**Автор:** Салтыков  
**Тема 16:** Анализатор лог-файлов  
**Технологии:** `re`, `collections`, `pandas`, `matplotlib`

---

## Структура проекта

```
log_analyzer/
├── src/
│   ├── main.py        # точка входа, CLI
│   ├── parser.py      # разбор строк лога через re
│   ├── analyzer.py    # аналитика: collections + pandas
│   └── reporter.py    # вывод в консоль и сохранение графиков
├── tests/
│   ├── test_parser.py
│   └── test_analyzer.py
├── data/
│   └── sample.log     # пример лог-файла
├── requirements.txt
└── README.md
```

---

## Формат лог-файла

Программа понимает стандартный формат Python-логирования:

```
2024-03-10 08:05:12,034 - ERROR - app.net - Connection timeout after 30s
2024-03-10 08:06:45,100 - INFO  - app.main - Request handled: GET /api/users
2024-03-10 08:07:01,500 - CRITICAL - app.db - Database connection pool exhausted
```

---

## Установка

```bash
# Создать виртуальное окружение (рекомендуется)
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux / macOS

# Установить зависимости
pip install -r requirements.txt
```

---

## Использование

### Базовый анализ

```bash
python src/main.py data/sample.log
```

### Показать топ-5 ошибок

```bash
python src/main.py data/sample.log --top 5
```

### Оповещение: более 5 ошибок за 30 минут

```bash
python src/main.py data/sample.log --threshold 5 --window 30
```

### Сохранить график ошибок по часам

```bash
python src/main.py data/sample.log --chart report/errors.png
```

### Экспорт в CSV

```bash
python src/main.py data/sample.log --csv report/log.csv
```

### Всё вместе

```bash
python src/main.py data/sample.log --top 5 --threshold 5 --window 30 --chart report/errors.png --csv report/log.csv
```

---

## Аргументы CLI

| Аргумент | Описание | По умолчанию |
|---|---|---|
| `logfile` | Путь к лог-файлу (обязательный) | — |
| `--top N` | Вывести топ N сообщений об ошибках | 10 |
| `--threshold N` | Порог ошибок для оповещения | 0 (выкл) |
| `--window MIN` | Ширина окна в минутах для порога | 60 |
| `--chart FILE` | Сохранить график ошибок по часам | — |
| `--csv FILE` | Экспортировать записи в CSV | — |

---

## Запуск тестов

```bash
pytest tests/ -v
```

---

## Архитектура

```
main.py
  └─► parser.py      parse_file() / parse_line()   (re)
  └─► analyzer.py    entries_to_dataframe()         (pandas)
                     count_by_level()               (collections.Counter)
                     check_threshold()              (pandas + sliding window)
  └─► reporter.py    print_summary() / save_error_chart()
```

- **parser.py** — только разбор строк через регулярные выражения, без зависимостей.  
- **analyzer.py** — вся аналитика; принимает DataFrame, возвращает Counter / Series / list.  
- **reporter.py** — только I/O: консольный вывод и сохранение PNG.  
- **main.py** — склеивает все модули, обрабатывает аргументы CLI.