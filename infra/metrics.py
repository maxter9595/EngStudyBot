"""Prometheus-метрики приложения."""

import os

from prometheus_client import Counter, Gauge, Histogram

METRICS_PORT = int(os.getenv("METRICS_PORT", "8001"))

BOT_MESSAGES_TOTAL = Counter(
    "bot_messages_total",
    "Число обработанных сообщений бота.",
    ["handler"],
)

CELERY_TASKS_TOTAL = Counter(
    "celery_tasks_total",
    "Число выполненных Celery-задач.",
    ["task", "status"],
)

PARSING_REQUESTS_TOTAL = Counter(
    "parsing_requests_total",
    "Число запросов к онлайн-словарям.",
    ["source", "status"],
)

PARSING_REQUEST_DURATION = Histogram(
    "parsing_request_duration_seconds",
    "Длительность запросов к онлайн-словарям.",
    ["source"],
)

BOT_HANDLER_DURATION = Histogram(
    "bot_handler_duration_seconds",
    "Длительность обработки сообщения ботом.",
    ["handler"],
)

ACTIVE_USERS = Gauge("active_users", "Число активных пользователей.")


def record_bot_message(handler: str) -> None:
    """Инкрементирует счётчик обработанных сообщений бота."""
    BOT_MESSAGES_TOTAL.labels(handler=handler).inc()


def record_celery_task(task: str, status: str) -> None:
    """Инкрементирует счётчик Celery-задач."""
    CELERY_TASKS_TOTAL.labels(task=task, status=status).inc()


def record_parsing_request(source: str, status: str, duration: float) -> None:
    """Фиксирует запрос к онлайн-словарю (счётчик + длительность)."""
    PARSING_REQUESTS_TOTAL.labels(source=source, status=status).inc()
    PARSING_REQUEST_DURATION.labels(source=source).observe(duration)


def start_metrics_server(port: int | None = None) -> None:
    """
    Запускает HTTP-endpoint /metrics в daemon-потоке.

    У pyTelegramBotAPI нет встроенного HTTP-сервера, поэтому
    prometheus_client.start_http_server поднимает отдельный сервер на
    заданном порту (по умолчанию 8001) в фоновом потоке.
    """
    from prometheus_client import start_http_server

    start_http_server(port or METRICS_PORT)
