from fastapi import APIRouter
from fastapi.responses import PlainTextResponse
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    generate_latest,
    multiprocess,
)

router = APIRouter()


@router.get("/metrics")
async def metrics() -> PlainTextResponse:
    """Отдает метрики приложения."""
    registry = CollectorRegistry(support_collectors_without_names=True)
    multiprocess.MultiProcessCollector(registry=registry)

    return PlainTextResponse(
        content=generate_latest(registry=registry), media_type=CONTENT_TYPE_LATEST
    )
