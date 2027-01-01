import datetime
from contextlib import contextmanager

from sqlalchemy import URL, Engine, create_engine
from sqlalchemy.orm import sessionmaker

from infra.db.models import Pos, Users, UsersWords, Words


class DBRepository:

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

    def _get_pos_id(self, pos_name: str | None) -> int | None:
        if pos_name is None:
            return None
        for pos_dict in self.get_pos():
            if pos_dict.get("pos_name") == pos_name:
                return pos_dict.get("id")
        return None

    def add_pos(self, pos_name: str) -> None:
        """Добавляет новую часть речи (если её ещё нет)."""
        with self.session_scope() as session:
            existing_pos = session.query(Pos).filter_by(pos_name=pos_name).first()
            if not existing_pos:
                session.add(Pos(pos_name=pos_name))

    def update_pos(self, existing_pos_name: str, new_pos_name: str) -> None:
        """Переименовывает часть речи."""
        with self.session_scope() as session:
            existing_pos = (
                session.query(Pos).filter_by(pos_name=existing_pos_name).first()
            )
            new_pos = session.query(Pos).filter_by(pos_name=new_pos_name).first()
            if existing_pos and not new_pos:
                existing_pos.pos_name = new_pos_name

    def delete_pos(self, pos_name: str) -> None:
        """Удаляет часть речи."""
        with self.session_scope() as session:
            existing_pos = session.query(Pos).filter_by(pos_name=pos_name).first()
            if existing_pos:
                session.delete(existing_pos)

    def get_pos(self) -> list[dict]:
        with self.session_scope() as session:
            return [
                {"id": pos.id, "pos_name": pos.pos_name}
                for pos in session.query(Pos).all()
            ]

    def add_word(self, data_dict: dict, is_added_by_users: bool) -> None:
        """Добавляет слово в таблицу words (или обновляет существующее)."""
        id_pos = self._get_pos_id(data_dict.get("pos_name"))
        if id_pos is None:
            return

        en_word = data_dict.get("en_word")
        en_trans = data_dict.get("en_trans")
        mp_3_url = data_dict.get("mp_3_url")
        ru_word = data_dict.get("ru_word")
        en_example = data_dict.get("en_example")
        ru_example = data_dict.get("ru_example")

        with self.session_scope() as session:
            existing_word = (
                session.query(Words).filter_by(en_word=en_word, id_pos=id_pos).first()
            )

            if not existing_word:
                session.add(
                    Words(
                        en_word=en_word,
                        en_trans=en_trans,
                        mp_3_url=mp_3_url,
                        id_pos=id_pos,
                        ru_word=ru_word,
                        en_example=en_example,
                        ru_example=ru_example,
                        is_added_by_users=is_added_by_users,
                    )
                )
            else:
                existing_word.en_trans = en_trans
                existing_word.mp_3_url = mp_3_url
                existing_word.ru_word = ru_word
                existing_word.en_example = en_example
                existing_word.ru_example = ru_example
                existing_word.is_added_by_users = is_added_by_users

    def delete_word(self, data_dict: dict) -> None:
        """Удаляет слово из таблицы words."""
        id_pos = self._get_pos_id(data_dict.get("pos_name"))
        en_word = data_dict.get("en_word")
        if id_pos is None:
            return

        with self.session_scope() as session:
            existing_word = (
                session.query(Words).filter_by(en_word=en_word, id_pos=id_pos).first()
            )
            if existing_word:
                session.delete(existing_word)

    def get_words(
        self, en_word: str | None = None, is_added_by_users: bool = False
    ) -> list[dict]:
        """Возвращает слова из таблицы words (опционально с фильтром)."""
        with self.session_scope() as session:
            query = session.query(Words).filter_by(is_added_by_users=is_added_by_users)
            if en_word:
                query = query.filter_by(en_word=en_word)
            existing_words = query.all()

        return [
            {
                "id": word.id,
                "en_word": word.en_word,
                "en_trans": word.en_trans,
                "mp_3_url": word.mp_3_url,
                "id_pos": word.id_pos,
                "ru_word": word.ru_word,
                "en_example": word.en_example,
                "ru_example": word.ru_example,
                "is_added_by_users": word.is_added_by_users,
            }
            for word in existing_words
        ]

    def add_user(self, user_dict: dict) -> None:
        """Добавляет пользователя (или обновляет его данные)."""
        user_id = user_dict.get("user_id")
        first_name = user_dict.get("first_name")
        last_name = user_dict.get("last_name")
        username = user_dict.get("username")

        with self.session_scope() as session:
            existing_user = session.query(Users).filter_by(user_id=user_id).first()
            if not existing_user:
                session.add(
                    Users(
                        user_id=user_id,
                        first_name=first_name,
                        last_name=last_name,
                        username=username,
                    )
                )
            else:
                existing_user.first_name = first_name
                existing_user.last_name = last_name
                existing_user.username = username

    def delete_user(self, user_id: int) -> None:
        """Удаляет пользователя."""
        with self.session_scope() as session:
            existing_user = session.query(Users).filter_by(user_id=user_id).first()
            if existing_user:
                session.delete(existing_user)

    def get_users(self, user_id: int | None = None) -> list[dict]:
        """Возвращает пользователей (опционально — конкретного)."""
        with self.session_scope() as session:
            if user_id is None:
                existing_users = session.query(Users).all()
            else:
                existing_users = session.query(Users).filter_by(user_id=user_id).all()

        return [
            {
                "user_id": user.user_id,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "username": user.username,
            }
            for user in existing_users
        ]

    def prepare_user_word_pairs(self, user_id: int) -> None:
        """Связывает пользователя со всеми словами из database.csv."""
        word_data = self.get_words()
        user_data = self.get_users(user_id=user_id)

        if not user_data:
            raise ValueError(f"Пользователь {user_id} не найден в базе данных")

        actual_user_id = user_data[0].get("user_id")
        words_id = [w.get("id") for w in word_data]

        if not words_id:
            return

        with self.session_scope() as session:
            existing = (
                session.query(UsersWords).filter_by(user_id=actual_user_id).first()
            )
            if existing:
                return

            now = datetime.datetime.now()
            session.add_all(
                [
                    UsersWords(
                        user_id=actual_user_id,
                        word_id=word_id,
                        is_added=True,
                        is_user_word=False,
                        date_added=now,
                        date_deleted=None,
                    )
                    for word_id in words_id
                ]
            )

    def add_user_word(self, user_id: int, data_dict: dict) -> None:
        """Добавляет слово в личную БД пользователя."""
        word_data = self.get_words(en_word=data_dict.get("en_word"))
        user_data = self.get_users(user_id=user_id)

        if not user_data:
            return

        if not word_data:
            self.add_word(data_dict, is_added_by_users=True)
            word_data = self.get_words(
                en_word=data_dict.get("en_word"),
                is_added_by_users=True,
            )

        words_id = [w.get("id") for w in word_data]
        if not words_id:
            return

        now = datetime.datetime.now()
        with self.session_scope() as session:
            for word_id in words_id:
                existing = (
                    session.query(UsersWords)
                    .filter_by(user_id=user_id, word_id=word_id)
                    .first()
                )

                if not existing:
                    session.add(
                        UsersWords(
                            user_id=user_id,
                            word_id=word_id,
                            is_added=True,
                            is_user_word=True,
                            date_added=now,
                            date_deleted=None,
                        )
                    )
                elif not existing.is_added:
                    existing.is_added = True
                    existing.date_added = now
                    existing.date_deleted = None

    def remove_user_word(self, user_id: int, en_word: str) -> None:
        """Помечает слово как удалённое из личной БД пользователя."""
        word_data = self.get_words(en_word, is_added_by_users=False) + self.get_words(
            en_word, is_added_by_users=True
        )
        if not word_data:
            return

        now = datetime.datetime.now()
        with self.session_scope() as session:
            for dict_data in word_data:
                word_id = dict_data.get("id")
                existing = (
                    session.query(UsersWords)
                    .filter_by(user_id=user_id, word_id=word_id, is_added=True)
                    .first()
                )
                if existing:
                    existing.is_added = False
                    existing.date_added = None
                    existing.date_deleted = now

    def delete_user_word_pair(self, user_id: int, en_word: str) -> None:
        """Удаляет пару «пользователь-слово» из таблицы users_words."""
        word_data = self.get_words(en_word, is_added_by_users=False) + self.get_words(
            en_word, is_added_by_users=True
        )
        if not word_data:
            return

        with self.session_scope() as session:
            for dict_data in word_data:
                word_id = dict_data.get("id")
                existing = (
                    session.query(UsersWords)
                    .filter_by(user_id=user_id, word_id=word_id)
                    .first()
                )
                if existing:
                    session.delete(existing)

    def get_user_words(self, user_id: int, pos_name: str | None = None) -> list[dict]:
        """Возвращает активные слова пользователя (опционально по части речи)."""
        with self.session_scope() as session:
            query = (
                session.query(Words, Pos, UsersWords)
                .join(Pos, Pos.id == Words.id_pos)
                .join(UsersWords, UsersWords.word_id == Words.id)
                .filter(UsersWords.user_id == user_id, UsersWords.is_added.is_(True))
            )
            if pos_name is not None:
                query = query.filter(Pos.pos_name == pos_name)
            query_result = query.all()

        return [
            {
                "en_word": word.en_word,
                "en_trans": word.en_trans,
                "mp_3_url": word.mp_3_url,
                "pos_name": pos.pos_name,
                "ru_word": word.ru_word,
                "en_example": word.en_example,
                "ru_example": word.ru_example,
            }
            for word, pos, _ in query_result
        ]

    def get_unique_user_words(self, user_id: int) -> list:
        """Возвращает уникальные английские слова пользователя."""
        with self.session_scope() as session:
            unique_english_words = (
                session.query(Words.en_word)
                .join(UsersWords, UsersWords.word_id == Words.id)
                .filter(UsersWords.user_id == user_id, UsersWords.is_added.is_(True))
                .distinct()
                .all()
            )
        return [word.en_word for word in unique_english_words]
