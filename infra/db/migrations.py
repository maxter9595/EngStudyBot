"""Запуск миграций Alembic."""

from alembic import command
from alembic.config import Config


def upgrade_head() -> None:
    """Применяет все миграции БД до head."""
    command.upgrade(Config("alembic.ini"), "head")
