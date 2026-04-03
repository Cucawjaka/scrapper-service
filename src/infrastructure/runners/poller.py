import asyncio
import contextlib
import uuid
from datetime import UTC, datetime

import structlog
from dishka import AsyncContainer

from application.dto.request_context import RequestContextDTO
from application.use_cases.link_poll import LinkPollUseCase

logger = structlog.get_logger(__name__)


class PollerRunner:
    """Фоновый процесс, который выполняет polling ссылок."""

    def __init__(self, *, interval_seconds: int = 5) -> None:
        self._interval_seconds = interval_seconds
        self._task: asyncio.Task[None] | None = None
        self._stop_event = asyncio.Event()

    def start(self, container: AsyncContainer) -> None:
        """Запускает фоновую задачу, если она ещё не запущена."""
        if self._task is not None and not self._task.done():
            return

        self._stop_event.clear()
        self._task = asyncio.create_task(self._run(container), name="poller-runner")

    async def stop(self) -> None:
        """Останавливает polling и дожидается завершения фоновой задачи."""
        if self._task is None:
            return

        self._stop_event.set()
        self._task.cancel()

        with contextlib.suppress(asyncio.CancelledError):
            await self._task

        self._task = None

    async def _run(self, container: AsyncContainer) -> None:
        while not self._stop_event.is_set():
            context = RequestContextDTO(trace_id=str(uuid.uuid4()))
            current_time = datetime.now(tz=UTC)

            try:
                async with container() as request_container:
                    use_case = await request_container.get(LinkPollUseCase)
                    await use_case.execute(current_time=current_time, context=context)
            except Exception as error:
                logger.exception(
                    "Ошибка в процессе опроса ссылок",
                    error=str(error),
                )

            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(
                    self._stop_event.wait(), timeout=self._interval_seconds
                )
