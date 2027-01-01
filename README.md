# EngStudyBot — Telegram-бот для изучения английского языка

Бот-викторина: показывает перевод слова и предлагает выбрать правильное
английское слово из четырёх вариантов. Пользователь может добавлять и удалять
слова из личного словаря. Перевод, транскрипция и примеры подтягиваются из
[Promt](https://www.online-translator.com), а произношение (mp3) — из
[Oxford Learner's Dictionaries](https://www.oxfordlearnersdictionaries.com).

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE.txt)
[![CI](https://github.com/maxter9595/eng-study-bot/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/maxter9595/eng-study-bot/actions/workflows/ci.yml)

## Стек

| Слой | Технология | Версия |
|---|---|---|
| Язык | Python | 3.10+ |
| Бот | pyTelegramBotAPI | 4.26.0 |
| БД | PostgreSQL | 13 |
| ORM | SQLAlchemy + SQLAlchemy-Utils | 2.0.36 / 0.41.2 |
| Драйвер БД | psycopg2-binary | 2.9.9 |
| HTTP | requests | 2.32.5 |
| Парсинг | BeautifulSoup4 + lxml | 4.12.3 / 5.1.0 |
| Конфиг | python-dotenv | 1.0.1 |
| Тесты | pytest + pytest-cov | 8.2.0 / 7.1.0 |
| Линтеры | ruff / mypy / black | 0.17 / 2.5 / 24.10 |

## Архитектура

```mermaid
flowchart TD
    User[Пользователь Telegram] -->|сообщения| Bot[services.bot<br/>connection + messages]
    Bot -->|логика викторины| Core[core<br/>game + word_validator]
    Bot -->|поиск слова| Dict[services.dictionary]
    Dict --> Parsing[services.parsing<br/>Promt + Oxford]
    Parsing --> Promt[(Promt API)]
    Parsing --> Oxford[(Oxford API)]
    Bot --> Repo[infra.db<br/>repository]
    Repo --> DB[(PostgreSQL)]
    Repo --> Storage[infra.storage]
    Storage --> Files[(data/<br/>database.csv + mp3)]
```

Основной флоу (добавление слова):

```mermaid
sequenceDiagram
    actor U as Пользователь
    participant B as Bot<br/>(services.bot)
    participant D as Dictionary
    participant P as Parsing
    participant Promt as Promt
    participant Oxford as Oxford
    participant DB as PostgreSQL
    participant C as Celery

    U->>B: «Добавить слово»
    B->>D: lookup_word(en_word)
    D->>P: receive_promt_data
    P->>Promt: GET .../english-russian/{word}
    Promt-->>P: перевод, транскрипция, примеры
    D->>P: receive_oxford_data
    P->>Oxford: GET .../definition/english/{word}
    Oxford-->>P: mp3_url
    P-->>D: word info
    D-->>B: word info
    B->>DB: add_user_word
    B->>C: send_message_task.delay (async)
    C-->>B: (ответ — асинхронно)
```

Слои:

- **app/** — точка входа (`app.main`) и конфигурация (`app.config`, чтение и
  валидация переменных окружения через `os.getenv`).
- **core/** — чистая бизнес-логика без ввода-вывода: викторина (`core.game`) и
  валидация слов (`core.word_validator`).
- **services/** — прикладной слой: Telegram-бот (`services.bot`), парсинг
  словарей (`services.parsing`), поиск слова (`services.dictionary`).
- **infra/** — инфраструктура: БД (`infra.db`) и доступ к файлам данных
  (`infra.storage`).
- **data/** — словарь (`database_csv/database.csv`) и mp3-произношения
  (`eng_audio_files_mp3/`).

## Структура проекта

```
eng-study-bot/
├── app/                 # точка входа + конфиг
│   ├── main.py
│   └── config.py
├── core/                # бизнес-логика
│   ├── game.py
│   └── word_validator.py
├── services/            # прикладной слой
│   ├── bot/             #   обработчики Telegram + задачи Celery
│   ├── parsing/         #   парсинг словарей
│   └── dictionary.py    #   поиск слова
├── infra/               # инфраструктура
│   ├── db/              #   модели + репозиторий + миграции
│   ├── logging.py       #   JSON-логирование
│   ├── metrics.py       #   Prometheus-метрики
│   ├── celery_app.py    #   Celery-приложение
│   └── storage.py       #   пути к файлам данных
├── migrations/          # миграции Alembic
├── docker/              # prometheus.yml + grafana provisioning
├── data/                # словарь + mp3 (mp3 не в git)
├── tests/               # тесты
├── alembic.ini
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
├── poetry.lock
├── .pre-commit-config.yaml
└── .env_example
```

## Быстрый старт

### 1. Переменные окружения

```bash
cp .env_example .env
```

Заполните в `.env`:

- `DB_NAME`, `DB_USER`, `DB_PASSWORD` — доступ к PostgreSQL;
- `TG_TOKEN` — токен Telegram-бота (получается у [@BotFather](https://t.me/BotFather)).

### 2. Установка Poetry и зависимостей

Установите [Poetry](https://python-poetry.org/docs/#installation) (2.x), затем:

```bash
poetry install --with dev
```

### 3. Запуск через Docker (рекомендуется)

```bash
docker compose up -d db pgadmin app
```

Поднимаются PostgreSQL, pgAdmin (http://localhost:5050) и сам бот.

### 4. Локальный запуск (без Docker)

При наличии локального PostgreSQL:

```bash
poetry run python -m app.main
```

## Тесты

```bash
poetry run pytest
poetry run pytest --cov=. --cov-report=term
```

Тесты требуют доступный PostgreSQL (переменная `TEST_DB_NAME`). Сетевые вызовы
(Promt/Oxford) замоканы, БД изолируется очисткой таблиц перед каждым тестом.

- Покрытие: **≥ 70%** (`--cov-fail-under=70` в `pyproject.toml`), на последнем прогоне — **75.28%** (63 теста).
- Фабрики для фикстур — `factory_boy` (`tests/factories.py`: `PosFactory`, `WordsFactory`, `UsersFactory`, `UsersWordsFactory`).

## Линтеры и типизация

```bash
poetry run ruff check .
poetry run black --check .
poetry run mypy app core services infra
```

Pre-commit хуки (`ruff`, `black`, `mypy`) описаны в `.pre-commit-config.yaml`:

```bash
poetry run pre-commit install
poetry run pre-commit run --all-files
```

## Логирование

Логи пишутся в **JSON** в stdout с **correlation id** (`<user_id>:<message_id>`),
позволяющим проследить цепочку обработки одного сообщения Telegram.

## Celery / Redis (асинхронная отправка)

Сообщения Telegram отправляются асинхронно через **Celery + Redis**
(worker-сервис в compose). Задачи `services.bot.tasks`:

- `send_message_task` — ретраи с экспоненциальным backoff
  (`60 * 2**retries` сек) и DLQ при исчерпании попыток;
- `broadcast_message_task` — рассылка батчами (rate limiting);
- `dead_letter_task` — очередь неуспешных сообщений.

Если Celery/Redis недоступен — `send_message` в `connection.py` делает
**синхронный fallback** на `bot.send_message`.

## Observability (Prometheus + Grafana)

Метрики (`infra/metrics.py`, `prometheus-client`) экспортируются на
`/metrics` через отдельный HTTP-endpoint на порту **8001** (у
pyTelegramBotAPI нет встроенного HTTP-сервера — используется
`start_http_server` в daemon-потоке). Метрики задач (`celery_tasks_total`)
считаются в **worker**-процессе и экспортируются на порту **8002**.

Счётчики/гистограммы:

- `bot_messages_total` — сообщения бота;
- `celery_tasks_total` — задачи Celery (success/retry/failed);
- `parsing_requests_total` + `parsing_request_duration_seconds` — запросы к Promt/Oxford.

В compose — сервисы **Prometheus** (`:9090`) и **Grafana** (`:3000`, логин
из `GRAFANA_ADMIN_USER`/`GRAFANA_ADMIN_PASSWORD`). Дашборд `EngStudyBot`
провижинится автоматически (`docker/grafana/`).

## Миграции (Alembic)

Схема БД управляется **Alembic** (`migrations/`). Первая миграция —
`initial schema` (таблицы `pos`, `words`, `users`, `users_words`).

```bash
poetry run alembic upgrade head      # применить миграции
poetry run alembic revision --autogenerate -m "..."  # новая миграция
poetry run alembic downgrade base    # откатить
```

- `sqlalchemy.url` не хардкодится — URL строится из переменных окружения
  (`app.config.build_database_url`).
- В prod схема накатывается через `alembic upgrade head` (в `app.main`,
  сервис `migrate` в compose); `create_all` остался только для тестов.
- Для существующей БД, созданной до Alembic, выполните `alembic stamp head`.

## Docker

- **multi-stage** сборка (builder → runtime);
- запуск от **непривилегированного** пользователя `appuser` (uid 1000);
- **healthcheck** — проверка импорта приложения;
- mp3-произношения **не хранятся в git**: они скачиваются на лету при добавлении
  слова или монтируются как volume (`audio_files`).

## CI/CD

GitHub Actions (`.github/workflows/ci.yml`):

- **test** — прогон тестов на PostgreSQL (ruff/black/mypy, alembic, pytest);
- **deploy** — отключён (закомментирован) до настройки SSH-доступа к серверу.

Также в CI:
- матрица Python **3.10 / 3.11 / 3.12**;
- `pip-audit` (аудит зависимостей; `continue-on-error` — транзитивные CVE в `filelock`/`soupsieve` требуют Python 3.11+);
- `bandit` (статический анализ безопасности);
- сборка Docker-образа (`docker build`).

## Лимиты и ограничения

- Бот работает только с существительными (`noun`), глаголами (`verb`) и
  прилагательными (`adjective`); остальное помечается как `unidentified`.
- Аудио-произношение доступно не для всех слов.
- Частый парсинг онлайн-словарей может привести к блокировке IP.
