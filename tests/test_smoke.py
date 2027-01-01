"""
Smoke-тесты: проверяют, что проект импортируется без ошибок,
базовая логика работает без БД/сети, а конфиг читается и валидируется.

Не требуют ни PostgreSQL, ни доступа в сеть.
"""

import importlib

import pytest

from core.game import get_random_words

# Модули, которые должны импортироваться без побочных эффектов
# (подключения к БД или сети на этапе импорта быть не должно).
IMPORTABLE_MODULES = [
    "app.main",
    "app.config",
    "core.game",
    "core.word_validator",
    "infra.storage",
    "infra.logging",
    "infra.db.models",
    "infra.db.creation",
    "infra.db.repository",
    "services.bot.connection",
    "services.bot.messages",
    "services.parsing.parser",
    "services.dictionary",
]


def test_import_all_modules():
    for name in IMPORTABLE_MODULES:
        importlib.import_module(name)


def test_load_config_success(monkeypatch):
    monkeypatch.setenv("DB_NAME", "engstudybot")
    monkeypatch.setenv("DB_USER", "postgres")
    monkeypatch.setenv("DB_PASSWORD", "secret")
    monkeypatch.setenv("TG_TOKEN", "123:abc")
    monkeypatch.delenv("HOST", raising=False)
    monkeypatch.delenv("PORT", raising=False)

    from app.config import load_config

    cfg = load_config()
    assert cfg["dbname"] == "engstudybot"
    assert cfg["user"] == "postgres"
    assert cfg["password"] == "secret"
    assert cfg["token"] == "123:abc"
    assert cfg["host"] == "localhost"
    assert cfg["port"] == "5432"


def test_load_config_missing_required(monkeypatch):
    for name in ("DB_NAME", "DB_USER", "DB_PASSWORD", "TG_TOKEN"):
        monkeypatch.delenv(name, raising=False)

    from app.config import load_config

    with pytest.raises(ValueError):
        load_config()


def _word_db(count: int) -> list:
    return [
        {
            "en_word": f"word{i}",
            "ru_word": f"слово{i}",
            "en_trans": f"[word{i}]",
            "en_example": f"Example {i}",
            "ru_example": f"Пример {i}",
        }
        for i in range(count)
    ]


def test_get_random_words_empty():
    assert get_random_words([]) is None


def test_get_random_words_single():
    result = get_random_words(_word_db(1))
    assert result is not None
    assert len(result) == 6
    target_word, translate, others, transcription, en_example, ru_example = result
    assert target_word == "word0"
    assert len(others) == 3


def test_get_random_words_three():
    result = get_random_words(_word_db(3))
    assert result is not None
    target_word, _, others, *_ = result
    assert len(others) == 3
    assert target_word not in others


def test_get_random_words_many():
    result = get_random_words(_word_db(5))
    assert result is not None
    target_word, _, others, *_ = result
    assert len(others) == 3
    assert target_word not in others
    assert len(set(others)) == 3


def test_json_logging_and_correlation_id():
    import json
    import logging

    from infra.logging import JsonFormatter, set_correlation_id

    set_correlation_id("user:123")
    record = logging.LogRecord(
        "test", logging.INFO, "path", 1, "hello %s", ("world",), None
    )
    payload = json.loads(JsonFormatter().format(record))

    assert payload["message"] == "hello world"
    assert payload["correlation_id"] == "user:123"
    assert payload["level"] == "INFO"
