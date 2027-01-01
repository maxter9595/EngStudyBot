"""Factory-boy фабрики для генерации тестовых данных."""

import datetime

import factory

from infra.db.models import Pos, Users, UsersWords, Words


class PosFactory(factory.Factory):
    class Meta:
        model = Pos

    id = factory.Sequence(lambda n: n + 1)
    pos_name = factory.Sequence(lambda n: f"pos_{n}")


class WordsFactory(factory.Factory):
    class Meta:
        model = Words

    id = factory.Sequence(lambda n: n + 1)
    en_word = factory.Sequence(lambda n: f"word_{n}")
    en_trans = ""
    mp_3_url = ""
    id_pos = 1
    ru_word = factory.Sequence(lambda n: f"слово_{n}")
    en_example = "Example sentence"
    ru_example = "Пример предложения"
    is_added_by_users = False


class UsersFactory(factory.Factory):
    class Meta:
        model = Users

    user_id = factory.Sequence(lambda n: 1000 + n)
    first_name = "Тестовый"
    last_name = "Пользователь"
    username = factory.Sequence(lambda n: f"user_{n}")


class UsersWordsFactory(factory.Factory):
    class Meta:
        model = UsersWords

    id = factory.Sequence(lambda n: n + 1)
    user_id = factory.Sequence(lambda n: 1000 + n)
    word_id = factory.Sequence(lambda n: n + 1)
    is_added = True
    is_user_word = True
    date_added = factory.LazyFunction(datetime.datetime.now)
    date_deleted = None
