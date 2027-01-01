"""Клавиатура, состояния и сообщения Telegram-бота."""

import os
import random
import re

import telebot
from telebot import TeleBot, types
from telebot.asyncio_handler_backends import State, StatesGroup

from core.game import show_hint
from infra.logging import get_logger
from infra.storage import get_audio_dir
from services.parsing.parser import Parsing

logger = get_logger("services.bot.messages")


class Command:
    ADD_WORD = "Добавить слово ➕"
    DELETE_WORD = "Удалить слово🔙"
    NEXT = "Дальше ⏭"


class States(StatesGroup):
    target_word = State()
    translate_word = State()
    another_words = State()


def setup_buttons(target_word: str, others: list) -> tuple:
    """
    Формирует клавиатуру: целевое слово + три варианта + команды.

    Выводные параметры:
    - (buttons, markup): список кнопок и разметка клавиатуры.
    """
    target_word_btn = [types.KeyboardButton(target_word)]

    other_words_btns = [types.KeyboardButton(word) for word in others]

    buttons = target_word_btn + other_words_btns
    random.shuffle(buttons)

    buttons.extend(
        [
            types.KeyboardButton(Command.NEXT),
            types.KeyboardButton(Command.ADD_WORD),
            types.KeyboardButton(Command.DELETE_WORD),
        ]
    )

    markup = types.ReplyKeyboardMarkup(row_width=2)
    markup.add(*buttons)

    return buttons, markup


def get_cmd_names() -> tuple:
    """Возвращает кортеж названий кнопочных команд в нижнем регистре."""
    return (
        Command.ADD_WORD.lower(),
        Command.DELETE_WORD.lower(),
        Command.NEXT.lower(),
    )


def get_example(
    bot: TeleBot,
    message: telebot.types.Message,
    markup: telebot.types.ReplyKeyboardMarkup,
    data: dict,
    hint: str,
) -> None:
    """
    Выводит пример предложения с использованием выбранного слова.
    """
    if "Допущена ошибка!" not in hint:
        if (
            data["en_example"] != "No example"
            and data["ru_example"] != "Пример отсутствует"
        ):
            en_example = data["en_example"]
            ru_example = data["ru_example"]

            example_text = show_hint(
                "*Пример предложения:*", f'"{en_example}"', f'"{ru_example}"'
            )

            bot.send_message(
                chat_id=message.chat.id,
                text=example_text,
                reply_markup=markup,
                parse_mode="Markdown",
            )


def get_mp3_audio(
    bot: TeleBot, data: dict, hint: str, message: telebot.types.Message
) -> None:
    """Отправляет MP3-файл с произношением слова (при наличии)."""
    if "Допущена ошибка!" not in hint:
        word = data["target_word"]
        transcription = data["transcription"]

        safe_word = re.sub(r'[<>:"/\\|?*]', "", word)
        safe_transcription = (
            re.sub(r'[<>:"/\\|?*]', "", transcription) if transcription else ""
        )

        if safe_transcription:
            mp3_name = f"{safe_word} {safe_transcription}.mp3"
        else:
            mp3_name = f"{safe_word}.mp3"

        mp3_path = os.path.join(get_audio_dir(), mp3_name)

        if not os.path.exists(mp3_path):
            parsing = Parsing()

            oxford_data = parsing.receive_oxford_data(
                en_word=word, os_="win", browser="chrome"
            )

            if oxford_data.get("mp_3_url"):
                parsing.write_user_mp3(
                    en_word=word,
                    mp_3_url=oxford_data.get("mp_3_url"),
                    transcription=transcription,
                    os_="win",
                    browser="chrome",
                )

        try:
            if os.path.exists(mp3_path):
                bot.send_audio(
                    chat_id=message.chat.id,
                    audio=open(mp3_path, "rb"),
                    title=f"{word}",
                    performer="Oxford Dictionary",
                )
                logger.info("MP3 файл отправлен: %s", mp3_path)
            else:
                logger.warning("Аудиофайл не найден: %s", mp3_path)
        except Exception as e:
            logger.error("Ошибка при отправке аудиофайла: %s", e)


def hello_text() -> str:
    """Приветственный текст для нового пользователя."""
    text = """
    Привет 👋 Давай попрактикуемся в английском языке.

    Тренировки можешь проходить в удобном для себя темпе.

    Для этого воспользуйся следующимим инструментами:
    дальше ⏭
    добавить слово ➕,
    удалить слово 🔙.

    Ну что, начнём ⬇️
    """

    return "\n".join(line.lstrip() for line in text.splitlines())
