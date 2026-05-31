from collections.abc import Awaitable, Callable
from time import monotonic
from uuid import uuid4

import structlog
from fastapi import Request, Response
from structlog.contextvars import bind_contextvars, clear_contextvars

from infrastructure.metrics.metrics import API_REQUESTS_COUNT
from logger_config import SOURCE_SERVICE_HEADER_NAME, TRACE_HEADER_NAME

logger = structlog.getLogger(__name__)


async def log_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    """Функция для логирования входящих запросов.

        Также измеряет время обработки сообщения и логирует его после отправки ответа.

    Args:
        request (Request): входящий запрос
        call_next (Callable[[Request], Awaitable[Response]]): обработчик события

    Returns:
        Response: результат выполнения хэндлера

    """
    trace_id = request.headers.get(TRACE_HEADER_NAME)
    if not trace_id:
        trace_id = str(uuid4())

    clear_contextvars()
    bind_contextvars(service_name="scrapper-service", trace_id=trace_id)
    request.state.trace_id = trace_id

    start_time = monotonic()

    result = await call_next(request)

    source = request.headers.get(SOURCE_SERVICE_HEADER_NAME, "unknown")
    API_REQUESTS_COUNT.labels(source=source).inc()

    result.headers[TRACE_HEADER_NAME] = trace_id

    duration_ms = int((monotonic() - start_time) * 1000)
    logger.info("Ответ отправлен", duration=duration_ms)

    return result
