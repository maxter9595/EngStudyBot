"""Точка входа приложения."""

from dotenv import load_dotenv

from app.config import load_config
from infra.db.creation import DBCreation
from infra.db.migrations import upgrade_head
from infra.db.repository import DBRepository
from infra.logging import get_logger, setup_logging
from infra.metrics import start_metrics_server
from services.bot.connection import connect_telebot

logger = get_logger("app.main")


def main_function(
    dbname: str, user: str, password: str, host: str, port: str, token: str
) -> None:

    logger.info("Подключение к базе данных...")

    database = DBCreation(
        dbname=dbname, user=user, password=password, host=host, port=port
    )

    if not database.exists_db():
        database.create_db()

    # В prod схема накатывается через Alembic (вместо create_all).
    upgrade_head()
    database.prepare_pos()
    database.prepare_words()

    repository = DBRepository(
        dbname=dbname, user=user, password=password, host=host, port=port
    )

    logger.info("Подключение к чат-боту...")

    connect_telebot(repository=repository, token=token)


if __name__ == "__main__":
    load_dotenv()
    setup_logging()
    start_metrics_server()
    main_function(**load_config())
