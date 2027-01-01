"""Тесты миграций Alembic (upgrade/downgrade на чистой БД)."""

import os

import pytest
from alembic import command
from alembic.config import Config
from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect

from infra.db.migrations import upgrade_head

load_dotenv()

MIGRATE_DB = os.getenv("MIGRATE_TEST_DB_NAME", "TestEngStudyBotMigrate")


def _url(dbname: str):
    from sqlalchemy.engine import URL

    return URL.create(
        "postgresql",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("HOST", "localhost"),
        port=int(os.getenv("PORT", "5432")),
        database=dbname,
    )


@pytest.fixture
def migrate_db(monkeypatch):
    from sqlalchemy_utils import create_database, database_exists, drop_database

    url = _url(MIGRATE_DB)
    if database_exists(url):
        drop_database(url)
    create_database(url)

    monkeypatch.setenv("DB_NAME", MIGRATE_DB)
    yield url

    drop_database(url)


def test_upgrade_creates_tables_and_downgrade_drops(migrate_db):
    upgrade_head()

    engine = create_engine(migrate_db)
    tables = set(inspect(engine).get_table_names())
    assert {"pos", "words", "users", "users_words"} <= tables

    command.downgrade(Config("alembic.ini"), "base")
    tables = set(inspect(engine).get_table_names())
    assert "pos" not in tables
    assert "words" not in tables


def test_upgrade_creates_hot_query_indexes(migrate_db):
    upgrade_head()

    inspector = inspect(create_engine(migrate_db))
    words_indexes = {ix["name"] for ix in inspector.get_indexes("words")}
    users_words_indexes = {ix["name"] for ix in inspector.get_indexes("users_words")}

    assert {"ix_words_en_word", "ix_words_id_pos"} <= words_indexes
    assert {
        "ix_users_words_user_id",
        "ix_users_words_word_id",
    } <= users_words_indexes
