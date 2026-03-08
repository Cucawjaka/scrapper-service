import asyncio
import contextlib
import uuid
from datetime import UTC, datetime

import structlog

from application.dto.request_context import RequestContextDTO
from application.use_cases.link_poll import LinkPollUseCase

logger = structlog.get_logger(__name__)


class PollerRunner:
    """Фоновый процесс, который периодически запускает опрос ссылок."""

    def __init__(self, *, interval_seconds: int = 60) -> None:
        self._interval_seconds = interval_seconds
        self._task: asyncio.Task[None] | None = None
        self._stop_event = asyncio.Event()

    def start(self, use_case: LinkPollUseCase) -> None:
        """Запускает фоновый polling, если он ещё не запущен."""
        if self._task is not None and not self._task.done():
            return

        self._stop_event.clear()
        self._task = asyncio.create_task(self._run(use_case), name="poller-runner")

    async def stop(self) -> None:
        """Останавливает polling и дожидается завершения фоновой задачи."""
        if self._task is None:
            return

        self._stop_event.set()
        self._task.cancel()

        with contextlib.suppress(asyncio.CancelledError):
            await self._task

        self._task = None

    async def _run(self, use_case: LinkPollUseCase) -> None:
        while not self._stop_event.is_set():
            now = datetime.now(tz=UTC)
            context = RequestContextDTO(trace_id=str(uuid.uuid4()))

            try:
                await use_case.execute(current_time=now, context=context)
            except Exception as e:
                logger.exception("Ошибка в процессе опроса ссылок", error=str(e))

            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(
                    self._stop_event.wait(), timeout=self._interval_seconds
                )
