import csv
from contextlib import contextmanager

import sqlalchemy as sq
from sqlalchemy import URL, Engine, create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy_utils import create_database, database_exists

from infra.db.models import Pos, Words, form_tables, get_table_list
from infra.storage import get_database_csv_path


class DBCreation:

    def __init__(
        self,
        dbname: str,
        user: str,
        password: str,
        host: str = "localhost",
        port: str = "5432",
    ):

        self.dbname = dbname
        self.user = user
        self.password = password
        self.host = host
        self.port = port
        self._engine: Engine | None = None

    def get_engine(self) -> Engine:
        """
        Возвращает (кэшированный) движок SQLAlchemy.

        DSN строится через URL.create — пароль корректно экранируется,
        даже если содержит спецсимволы.
        """
        if self._engine is None:
            url = URL.create(
                drivername="postgresql",
                username=self.user,
                password=self.password,
                host=self.host,
                port=int(self.port),
                database=self.dbname,
            )
            self._engine = create_engine(url)
        return self._engine

    @contextmanager
    def session_scope(self):
        """Контекстный менеджер сессии: автоматически commit/rollback/close."""
        session = sessionmaker(
            bind=self.get_engine(),
            expire_on_commit=False,
        )()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def exists_db(self) -> bool:
        return database_exists(self.get_engine().url)

    def create_db(self) -> None:
        engine = self.get_engine()
        if not self.exists_db():
            create_database(engine.url)

    def exists_tables(self) -> bool:
        engine = self.get_engine()
        for table_name in get_table_list():
            if not sq.inspect(engine).has_table(table_name):
                return False
        return True

    def create_tables(self) -> None:
        engine = self.get_engine()
        if not self.exists_tables():
            form_tables(engine)

    def prepare_pos(self) -> None:
        """Заполняет таблицу pos (идемпотентно)."""
        with self.session_scope() as session:
            if session.query(Pos).count() == 0:
                session.add_all(
                    [
                        Pos(pos_name="noun"),
                        Pos(pos_name="verb"),
                        Pos(pos_name="adjective"),
                        Pos(pos_name="unidentified"),
                    ]
                )

    def get_pos(self) -> list[dict]:
        with self.session_scope() as session:
            return [
                {"id": pos.id, "pos_name": pos.pos_name}
                for pos in session.query(Pos).all()
            ]

    def prepare_words(self) -> None:
        """Заполняет таблицу words словами из database.csv (идемпотентно)."""
        with self.session_scope() as session:
            if session.query(Words).filter_by(is_added_by_users=False).count() > 0:
                return

        csv_path = get_database_csv_path()
        with open(csv_path) as f:
            data = list(csv.reader(f))

        self.prepare_pos()
        pos_by_name = {p["pos_name"]: p["id"] for p in self.get_pos()}

        rows = []
        for word_dict in data[1:]:
            pos_name = word_dict[1]
            if pos_name not in pos_by_name:
                continue
            rows.append(
                {
                    "en_word": word_dict[0],
                    "en_trans": word_dict[5],
                    "mp_3_url": word_dict[3],
                    "id_pos": pos_by_name[pos_name],
                    "ru_word": word_dict[4],
                    "en_example": word_dict[6],
                    "ru_example": word_dict[7],
                    "is_added_by_users": False,
                }
            )

        if rows:
            with self.session_scope() as session:
                session.execute(sq.insert(Words), rows)
