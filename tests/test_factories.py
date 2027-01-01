"""Тесты factory-boy фабрик."""

from tests.factories import (
    PosFactory,
    UsersFactory,
    UsersWordsFactory,
    WordsFactory,
)


def test_factories_build_models():
    user = UsersFactory()
    assert user.user_id >= 1000
    assert user.username.startswith("user_")

    word = WordsFactory()
    assert word.en_word.startswith("word_")
    assert word.is_added_by_users is False

    pos = PosFactory()
    assert pos.pos_name.startswith("pos_")

    link = UsersWordsFactory()
    assert link.is_added is True
    assert link.is_user_word is True
    assert link.date_deleted is None


def test_factories_sequences_are_unique():
    users = UsersFactory.create_batch(3)
    usernames = {u.username for u in users}
    assert len(usernames) == 3

    words = WordsFactory.create_batch(3)
    en_words = {w.en_word for w in words}
    assert len(en_words) == 3
