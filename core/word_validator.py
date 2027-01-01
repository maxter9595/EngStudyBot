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

    if eng_bool:
        letter_condition = lambda letter: letter in ascii_letters
    else:
        letter_condition = lambda letter: re.match('[а-яА-ЯёЁ]', letter)

    for letter in word:
        if letter.isalpha() and letter_condition(letter):
            continue
        return False
    return True
