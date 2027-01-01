"""Celery-приложение для асинхронных задач (отправка сообщений в Telegram)."""

import os

from celery import Celery
from celery.signals import worker_process_init
from prometheus_client import start_http_server

from app.config import get_celery_broker_url, get_celery_result_backend

celery_app = Celery(
    "engstudybot",
    broker=get_celery_broker_url(),
    backend=get_celery_result_backend(),
)

celery_app.conf.task_default_queue = "default"
celery_app.conf.task_serializer = "json"
celery_app.conf.result_serializer = "json"
celery_app.conf.accept_content = ["json"]

celery_app.conf.task_routes = {
    "services.bot.tasks.broadcast_message_task": {"queue": "broadcast"},
    "services.bot.tasks.dead_letter_task": {"queue": "dlq"},
}

celery_app.autodiscover_tasks(["services.bot"])

WORKER_METRICS_PORT = int(os.getenv("WORKER_METRICS_PORT", "8002"))


@worker_process_init.connect
def _start_worker_metrics(**kwargs):
    """
    Запускает /metrics в worker-процессе, чтобы Prometheus скрейпил
    celery_tasks_total (метрики задач считаются в воркере, а не в app).
    """
    try:
        start_http_server(WORKER_METRICS_PORT)
    except OSError:
        # порт уже занят (несколько worker-процессов) — не критично
        pass
