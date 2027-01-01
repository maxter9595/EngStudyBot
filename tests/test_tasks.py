"""Тесты Celery-задач (eager-режим, без Redis)."""

from unittest import mock

import pytest
from celery.exceptions import Retry

from services.bot import tasks


class FakeBot:
    def __init__(self):
        self.sent = []
        self.error = None

    def send_message(self, chat_id, text):
        if self.error is not None:
            raise self.error
        self.sent.append((chat_id, text))


@pytest.fixture(autouse=True)
def _eager():
    from infra.celery_app import celery_app

    celery_app.conf.task_always_eager = True
    celery_app.conf.task_eager_propagates = True


@pytest.fixture
def fake_bot(monkeypatch):
    bot = FakeBot()
    monkeypatch.setattr(tasks, "_get_bot", lambda: bot)
    return bot


def _run(task, fake_self, *args, **kwargs):
    """Вызывает тело задачи с подменённым self (для retry/DLQ-логики)."""
    return task.run.__func__(fake_self, *args, **kwargs)


def test_send_message_success(fake_bot):
    tasks.send_message_task.delay(chat_id=1, text="hello")
    assert fake_bot.sent == [(1, "hello")]


def test_send_message_retry_backoff(fake_bot, monkeypatch):
    fake_bot.error = RuntimeError("boom")
    dlq = []
    monkeypatch.setattr(tasks.dead_letter_task, "delay", lambda **kw: dlq.append(kw))

    fake_self = mock.Mock()
    fake_self.request.retries = 0
    fake_self.max_retries = 3
    fake_self.retry = mock.Mock(side_effect=Retry("retry"))

    with pytest.raises(Retry):
        _run(tasks.send_message_task, fake_self, 1, "hello")

    fake_self.retry.assert_called_once()
    assert fake_self.retry.call_args.kwargs["countdown"] == 60  # 60 * 2**0
    assert dlq == []


def test_send_message_dlq_after_exhaustion(fake_bot, monkeypatch):
    fake_bot.error = RuntimeError("boom")
    dlq = []
    monkeypatch.setattr(tasks.dead_letter_task, "delay", lambda **kw: dlq.append(kw))

    fake_self = mock.Mock()
    fake_self.request.retries = 3  # ретраи исчерпаны
    fake_self.max_retries = 3

    _run(tasks.send_message_task, fake_self, 1, "hello")

    assert len(dlq) == 1
    assert dlq[0]["chat_id"] == 1
    assert dlq[0]["text"] == "hello"
    assert dlq[0]["error"] == "boom"


def test_broadcast_message_batches(monkeypatch):
    calls = []
    monkeypatch.setattr(
        tasks.send_message_task,
        "apply_async",
        lambda args, kwargs=None, countdown=None: calls.append(
            (args, kwargs, countdown)
        ),
    )

    chat_ids = list(range(1, 23))  # 22 чата -> 3 батча по 10
    tasks.broadcast_message_task.delay(chat_ids=chat_ids, text="hi")

    assert len(calls) == 22
    assert [c[0][0] for c in calls] == chat_ids
    # первый батч — без задержки, второй — 60с, третий — 120с
    assert calls[0][2] == 0
    assert calls[10][2] == 60
    assert calls[20][2] == 120


def test_send_message_task_smoke(fake_bot):
    """Smoke: .delay() в eager-режиме не падает."""
    result = tasks.send_message_task.delay(chat_id=42, text="smoke")
    assert result is not None
    assert fake_bot.sent == [(42, "smoke")]
