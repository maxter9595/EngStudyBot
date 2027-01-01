"""Celery-задачи: асинхронная отправка сообщений в Telegram."""

import os

from celery import shared_task
from celery.utils.log import get_task_logger

from infra.metrics import record_celery_task

logger = get_task_logger(__name__)

# Размер батча для рассылки (rate limiting).
BATCH_SIZE = 10

_bot = None


def _get_bot():
    """Возвращает кэшированный экземпляр TeleBot (лениво)."""
    global _bot
    if _bot is None:
        from telebot import TeleBot

        _bot = TeleBot(os.getenv("TG_TOKEN"))
    return _bot


@shared_task(bind=True, max_retries=3, acks_late=True, reject_on_worker_lost=True)
def send_message_task(self, chat_id, text, correlation_id=None):
    """
    Отправляет сообщение в Telegram.

    При неудаче — ретрай с экспоненциальным backoff (60 * 2**retries секунд),
    при исчерпании ретраев — сообщение уходит в DLQ (dead_letter_task).
    """
    try:
        _get_bot().send_message(chat_id=chat_id, text=text)
        record_celery_task("send_message", "success")
    except Exception as exc:
        logger.warning(
            "send_message_task failed (retry %s/%s): %s",
            self.request.retries,
            self.max_retries,
            exc,
        )
        if self.request.retries < self.max_retries:
            record_celery_task("send_message", "retry")
            raise self.retry(exc=exc, countdown=60 * 2**self.request.retries)
        record_celery_task("send_message", "failed")
        dead_letter_task.delay(
            chat_id=chat_id,
            text=text,
            error=str(exc),
            correlation_id=correlation_id,
        )


@shared_task
def dead_letter_task(chat_id, text, error, correlation_id=None):
    """DLQ-заглушка: фиксирует сообщение, которое не удалось отправить."""
    logger.error(
        "Dead letter: chat_id=%s text=%r error=%s correlation_id=%s",
        chat_id,
        text,
        error,
        correlation_id,
    )


@shared_task
def broadcast_message_task(chat_ids, text, correlation_id=None):
    """Рассылает сообщение списку чатов батчами (rate limiting)."""
    record_celery_task("broadcast", "success")
    for i in range(0, len(chat_ids), BATCH_SIZE):
        batch = chat_ids[i : i + BATCH_SIZE]
        for chat_id in batch:
            send_message_task.apply_async(
                args=[chat_id, text],
                kwargs={"correlation_id": correlation_id},
                countdown=60 * (i // BATCH_SIZE),
            )
