import structlog

TRACE_HEADER_NAME = "X-Trace-ID"
SOURCE_SERVICE_HEADER_NAME = "X-Service-Name"


def configure_logging() -> None:
    """Устанавливает настройки логирования."""
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.add_log_level,
            structlog.processors.JSONRenderer(ensure_ascii=False),
        ],
    )
