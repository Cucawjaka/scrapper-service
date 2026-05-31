import asyncio
import contextlib

import structlog
from prometheus_client import CollectorRegistry, multiprocess, push_to_gateway

from config import MetricsConfig

logger = structlog.get_logger(__name__)


class PushgatewayMetricsRunner:
    """Фоновый процесс, отправляющий метрики в pushgateway."""

    def __init__(self, metrics_config: MetricsConfig) -> None:
        self._gateway_url = metrics_config.pushgateway_url
        self._job = metrics_config.job

        self._interval_seconds = metrics_config.push_metrics_interval_s
        self._task: asyncio.Task[None] | None = None
        self._stop_event = asyncio.Event()

    def start(self) -> None:
        """Запускает фоновую задачу, если она ещё не запущена."""
        if self._task is not None and not self._task.done():
            return

        self._stop_event.clear()
        self._task = asyncio.create_task(self._run(), name="pushgateway-runner")

    async def stop(self) -> None:
        """Останавливает отправку сообщений и дожидается завершения фоновой задачи."""
        if self._task is None:
            return

        self._stop_event.set()
        self._task.cancel()

        with contextlib.suppress(asyncio.CancelledError):
            await self._task

        self._task = None

    async def _run(self) -> None:
        while not self._stop_event.is_set():
            try:
                await self._push_once()
            except Exception as e:
                logger.exception(
                    "Ошибка при отправке метрик в Pushgateway", error=str(e)
                )

            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(
                    self._stop_event.wait(), timeout=self._interval_seconds
                )

    async def _push_once(self) -> None:
        registry = CollectorRegistry()
        multiprocess.MultiProcessCollector(registry)

        await asyncio.to_thread(
            push_to_gateway,
            self._gateway_url,
            job=self._job,
            registry=registry,
        )
