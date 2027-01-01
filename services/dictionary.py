"""Сервис поиска информации о слове (перевод + произношение)."""

from services.parsing.parser import Parsing


def lookup_word(en_word: str, pos_list: list) -> list[dict]:
    """
    Возвращает информацию о слове из онлайн-словарей (Promt + Oxford).

    Вводные параметры:
    - en_word: английское слово
    - pos_list: список учитываемых частей речи

    Выводной параметр:
    - список словарей с переводом, транскрипцией и mp3-ссылкой.
    """
    parsing = Parsing()
    return parsing.get_word_info(
        en_word=en_word,
        pos_list=pos_list,
        os_='win',
        browser='chrome',
    )
