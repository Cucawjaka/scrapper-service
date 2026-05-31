import time
from collections.abc import Callable, Coroutine
from functools import wraps
from typing import Any, ParamSpec, TypeVar

from prometheus_client import Counter, Gauge, Histogram

P = ParamSpec("P")
R = TypeVar("R")

LINKS_ON_TRACK_COUNT = Gauge(
    name="links_on_track_total",
    documentation="Количество ссылок в БД, поставленных на мониторинг",
    labelnames=["tracked_source"],
    multiprocess_mode="livemostrecent",
)

REQUEST_DURATION_MS = Histogram(
    name="request_duration_ms_total",
    documentation="Длительность одной операции в миллисекундах",
    labelnames=["scope", "scope_type"],
    buckets=[5, 10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 30000],
)

API_REQUESTS_COUNT = Counter(
    name="api_requests_total",
    documentation="Счетчик пришедших к API запросов",
    labelnames=["source"],
)


def observe_request_duration(
    scope: str, scope_type: str
) -> Callable[
    [Callable[P, Coroutine[Any, Any, R]]], Callable[P, Coroutine[Any, Any, R]]
]:
    """Рассчитывает время запроса к scrapper service."""

    def decorator(
        func: Callable[P, Coroutine[Any, Any, R]],
    ) -> Callable[P, Coroutine[Any, Any, R]]:
        @wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            start_time = time.monotonic()

            try:
                return await func(*args, **kwargs)
            finally:
                REQUEST_DURATION_MS.labels(scope=scope, scope_type=scope_type).observe(
                    (time.monotonic() - start_time) * 1000
                )

        return wrapper

    return decorator
