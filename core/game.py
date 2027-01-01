"""Логика викторины: выбор слов и форматирование подсказок.

Примечание: `random` используется только для случайного выбора слов
викторины (не для криптографии), поэтому bandit B311 помечен `# nosec`.
"""

import random
from typing import Optional


def get_random_words(pos_database: list) -> Optional[tuple]:
    """
    Выбирает целевое английское слово и три неверных варианта ответа.

    Выводные параметры:
    - tuple: (target_word, translate, other_words, transcription,
              en_example, ru_example), либо None, если слов недостаточно.
    """

    total_words = len(pos_database)

    if total_words < 1:
        return None

    if total_words < 4:
        target_idx = random.randint(0, total_words - 1)  # nosec B311
        target_dict = pos_database[target_idx]
        target_word = target_dict.get("en_word")

        other_words = []
        for idx in range(total_words):
            if idx != target_idx:
                other_words.append(pos_database[idx].get("en_word"))

        while len(other_words) < 3:
            other_words.append("")

    else:
        target_idx = random.randint(0, total_words - 1)  # nosec B311
        target_dict = pos_database[target_idx]
        target_word = target_dict.get("en_word")

        other_words = []
        while len(other_words) < 3:
            other_idx = random.randint(0, total_words - 1)  # nosec B311
            if other_idx != target_idx:
                other_word = pos_database[other_idx].get("en_word")
                if other_word != target_word and other_word not in other_words:
                    other_words.append(other_word)

    ru_translation = target_dict.get("ru_word")
    transcription = target_dict.get("en_trans", "")
    en_example = target_dict.get("en_example", "No example")
    ru_example = target_dict.get("ru_example", "Пример отсутствует")

    return (
        target_word,
        ru_translation,
        other_words,
        transcription,
        en_example,
        ru_example,
    )


def show_target(data: dict) -> str:
    """Форматирует строку «целевое слово [транскрипция] → перевод»."""
    target_word = data["target_word"]
    transcription = data["transcription"]
    translate_word = data["translate_word"]

    if transcription and transcription.strip():
        return f"{target_word} {transcription} → {translate_word}"
    return f"{target_word} → {translate_word}"


def show_hint(*lines: str) -> str:
    """Соединяет строки подсказки в одно сообщение."""
    return "\n".join(lines)
