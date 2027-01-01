"""Smoke-тесты Prometheus-метрик (без HTTP)."""

from prometheus_client import REGISTRY

from infra import metrics


def test_metrics_registered_and_increment():
    metrics.record_bot_message("smoke_handler")
    metrics.record_celery_task("smoke_task", "success")
    metrics.record_parsing_request("smoke_source", "ok", 0.123)

    assert (
        REGISTRY.get_sample_value("bot_messages_total", {"handler": "smoke_handler"})
        == 1.0
    )
    assert (
        REGISTRY.get_sample_value(
            "celery_tasks_total", {"task": "smoke_task", "status": "success"}
        )
        == 1.0
    )
    assert (
        REGISTRY.get_sample_value(
            "parsing_requests_total", {"source": "smoke_source", "status": "ok"}
        )
        == 1.0
    )


def test_parsing_duration_histogram():
    metrics.record_parsing_request("smoke_hist", "ok", 0.5)

    # Histogram собирает наблюдения в buckets; достаточно проверить, что
    # счётчик buckets/суммы увеличился (метрика зарегистрирована).
    sample = REGISTRY.get_sample_value(
        "parsing_request_duration_seconds_sum", {"source": "smoke_hist"}
    )
    assert sample is not None
    assert sample >= 0.5
