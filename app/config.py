"""Конфигурация приложения: чтение и валидация переменных окружения."""

import os

REQUIRED_ENV_VARS = ('DB_NAME', 'DB_USER', 'DB_PASSWORD', 'TG_TOKEN')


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
            'Отсутствуют обязательные переменные окружения: '
            + ', '.join(missing)
        )

    return {
        'dbname': os.getenv(key='DB_NAME'),
        'user': os.getenv(key='DB_USER'),
        'password': os.getenv(key='DB_PASSWORD'),
        'host': os.getenv(key='HOST', default='localhost'),
        'port': os.getenv(key='PORT', default='5432'),
        'token': os.getenv(key='TG_TOKEN'),
    }
