"""Точка входа приложения."""

from dotenv import load_dotenv

from app.config import load_config
from infra.db.creation import DBCreation
from infra.db.repository import DBRepository
from services.bot.connection import connect_telebot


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
