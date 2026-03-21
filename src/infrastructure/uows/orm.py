from types import TracebackType
from typing import Self

from sqlalchemy.ext.asyncio import AsyncSession, AsyncSessionTransaction

from errors.infrastructure import TransactionAlreadyStartedError


class ORMUnitOfWork:
    """Реализация паттерна UnitOfWork для подключения к бд через sqlalchemy."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._transaction: AsyncSessionTransaction | None = None

    async def __aenter__(self) -> Self:
        if self._transaction is not None:
            msg = "Транзакция уже начата."
            raise TransactionAlreadyStartedError(msg)

        self._transaction = self._session.begin()
        await self._transaction.__aenter__()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if self._transaction is None:
            return

        try:
            await self._transaction.__aexit__(exc_type, exc, tb)
        finally:
            self._transaction = None
