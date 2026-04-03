import asyncio
import contextlib
import uuid

import structlog
from dishka import AsyncContainer

from application.dto.request_context import RequestContextDTO
from application.use_cases.notify_bot import NotifyBotUseCase

logger = structlog.get_logger(__name__)


class NotifyRunner:
    """Фоновый процесс, который отправляет сообщения об обновлениях в бот."""

    def __init__(self, *, interval_seconds: int = 5) -> None:
        self._interval_seconds = interval_seconds
        self._task: asyncio.Task[None] | None = None
        self._stop_event = asyncio.Event()

    def start(self, container: AsyncContainer) -> None:
        """Запускает фоновую задачу, если она ещё не запущена."""
        if self._task is not None and not self._task.done():
            return

        self._stop_event.clear()
        self._task = asyncio.create_task(self._run(container), name="notify-runner")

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
            context = RequestContextDTO(trace_id=str(uuid.uuid4()))

            try:
                async with container() as request_container:
                    use_case = await request_container.get(NotifyBotUseCase)
                    await use_case.execute(context=context)
            except Exception as e:
                logger.exception("Ошибка в процессе отправки уведомлений", error=str(e))

            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(
                    self._stop_event.wait(), timeout=self._interval_seconds
                )
