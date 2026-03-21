from types import TracebackType
from typing import TYPE_CHECKING, Self

from asyncpg import Connection

from errors.infrastructure import TransactionAlreadyStartedError

if TYPE_CHECKING:
    from asyncpg.transaction import Transaction


class SQLUnitOfWork:
    """Реализация паттерна UnitOfWork для подключения к бд через asyncpg."""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection
        self._transaction: Transaction | None = None

    async def __aenter__(self) -> Self:
        if self._transaction is not None:
            msg = "Транзакция уже начата."
            raise TransactionAlreadyStartedError(msg)
        self._transaction = self._connection.transaction()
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
