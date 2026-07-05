import asyncio
import contextlib

import structlog
from dishka import AsyncContainer

from application.interfaces.repositories.link import ILinkRepository
from infrastructure.metrics.metrics import LINKS_ON_TRACK_COUNT

logger = structlog.get_logger(__name__)


class TrackedLinksMetricsRunner:
    """Фоновый процесс, собирающий метрики из бд."""

    def __init__(self, *, interval_seconds: int = 5) -> None:
        self._interval_seconds = interval_seconds
        self._task: asyncio.Task[None] | None = None
        self._stop_event = asyncio.Event()

    def start(self, container: AsyncContainer) -> None:
        """Запускает фоновую задачу, если она ещё не запущена."""
        if self._task is not None and not self._task.done():
            return

        self._stop_event.clear()
        self._task = asyncio.create_task(
            self._run(container), name="tracked-links-metrics-runner"
        )

    async def stop(self) -> None:
        """Останавливает отправку сообщений и дожидается завершения фоновой задачи."""
        if self._task is None:
            return

        self._stop_event.set()
        self._task.cancel()

        with contextlib.suppress(asyncio.CancelledError):
            await self._task

        self._task = None

    async def _run(self, container: AsyncContainer) -> None:
        while not self._stop_event.is_set():
            try:
                async with container() as request_container:
                    repo = await request_container.get(ILinkRepository)
                    tracked_links_count_dto = await repo.get_tracked_links_count()

                    LINKS_ON_TRACK_COUNT.labels(tracked_source="github").set(
                        tracked_links_count_dto.github
                    )
                    LINKS_ON_TRACK_COUNT.labels(tracked_source="stackoverflow").set(
                        tracked_links_count_dto.stackoverflow
                    )
            except Exception as e:
                logger.exception("Ошибка в процессе  обновления метрик", error=str(e))

            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(
                    self._stop_event.wait(), timeout=self._interval_seconds
                )
