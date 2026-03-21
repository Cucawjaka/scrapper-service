import asyncio
from types import TracebackType
from typing import Self


class InMemoryUnitOfWork:
    """Реализация паттерна UnitOfWork для in_memory бд."""

    def __init__(self, lock: asyncio.Lock) -> None:
        self._lock = lock

    async def __aenter__(self) -> Self:
        await self._lock.acquire()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self._lock.release()
