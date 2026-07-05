from types import TracebackType
from typing import Protocol, Self


class IUnitOfWork(Protocol):
    """Интерфейс паттерна UnitOfWork."""

    async def __aenter__(self) -> Self: ...

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...
