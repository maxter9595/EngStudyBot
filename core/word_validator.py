"""Валидация вводимых слов (алфавит, язык)."""

import re
from string import ascii_letters


def check_word_letters(word: str, eng_bool: bool = True) -> bool:
    """
    Проверяет, состоит ли слово только из букв заданного алфавита.

    Вводные параметры:
    - word: проверяемое слово
    - eng_bool: True — только английские буквы, False — только русские.

    Выводной параметр:
    - bool: True, если все буквы соответствуют выбранному алфавиту.
    """

    def is_english(letter: str) -> bool:
        return letter in ascii_letters

    def is_russian(letter: str) -> bool:
        return bool(re.match("[а-яА-ЯёЁ]", letter))

    letter_condition = is_english if eng_bool else is_russian

    for letter in word:
        if letter.isalpha() and letter_condition(letter):
            continue
        return False
    return True
