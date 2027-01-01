"""Конфигурация приложения: чтение и валидация переменных окружения."""

import os

from sqlalchemy import URL

REQUIRED_ENV_VARS = ("DB_NAME", "DB_USER", "DB_PASSWORD", "TG_TOKEN")

DEFAULT_REDIS_URL = "redis://redis:6379/0"


def load_config() -> dict:
    """
    Читает и валидирует переменные окружения.

    Выводной параметр:
    - словарь с настройками подключения к БД и Telegram.

    Исключения:
    - ValueError: если одна из обязательных переменных окружения не задана.
    """

    missing = [name for name in REQUIRED_ENV_VARS if not os.getenv(name)]
    if missing:
        raise ValueError(
            "Отсутствуют обязательные переменные окружения: " + ", ".join(missing)
        )

    return {
        "dbname": os.getenv(key="DB_NAME"),
        "user": os.getenv(key="DB_USER"),
        "password": os.getenv(key="DB_PASSWORD"),
        "host": os.getenv(key="HOST", default="localhost"),
        "port": os.getenv(key="PORT", default="5432"),
        "token": os.getenv(key="TG_TOKEN"),
    }


def get_tg_token() -> str:
    """Возвращает Telegram-токен (для задач Celery)."""
    return os.getenv("TG_TOKEN", "")


def get_redis_url() -> str:
    """Возвращает URL Redis (для broker/backend Celery)."""
    return os.getenv("REDIS_URL", DEFAULT_REDIS_URL)


def get_celery_broker_url() -> str:
    return os.getenv("CELERY_BROKER_URL", get_redis_url())


def get_celery_result_backend() -> str:
    return os.getenv("CELERY_RESULT_BACKEND", get_redis_url())


def build_database_url() -> URL:
    """
    Собирает URL подключения к БД из переменных окружения (с экранированием
    пароля через URL.create — как в infra.db).
    """
    return URL.create(
        drivername="postgresql",
        username=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
        host=os.getenv("HOST", "localhost"),
        port=int(os.getenv("PORT", "5432")),
        database=os.getenv("DB_NAME", "EngStudyBot"),
    )
