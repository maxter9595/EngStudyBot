import os

from dotenv import load_dotenv

from database.creation import DBCreation
from database.repository import DBRepository
from tgbot.connection import connect_telebot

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


def main_function(
    dbname: str,
    user: str,
    password: str,
    host: str,
    port: str,
    token: str
) -> None:

    print('ПОДКЛЮЧЕНИЕ К БАЗЕ ДАННЫХ...')

    database = DBCreation(
        dbname=dbname,
        user=user,
        password=password,
        host=host,
        port=port
    )

    if not database.exists_db():
        database.create_db()

    if not database.exists_tables():
        database.create_tables()
        database.prepare_pos()
        database.prepare_words()

    repository = DBRepository(
        dbname=dbname,
        user=user,
        password=password,
        host=host,
        port=port
    )

    print('ПОДКЛЮЧЕНИЕ К ЧАТ-БОТУ...')

    connect_telebot(
        repository=repository,
        token=token
    )


if __name__ == '__main__':
    load_dotenv()
    main_function(**load_config())
