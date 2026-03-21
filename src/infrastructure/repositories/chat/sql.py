import uuid

import asyncpg

from application.dto.chat import ChatDTO
from errors.application import (
    ChatDoesNotExistError,
    ChatIsAlreadyRegisterError,
    IntegrationError,
)


class ChatSQLRepository:
    """Репозиторий для работы с чатами."""

    def __init__(self, connection: asyncpg.Connection) -> None:
        self._connection = connection

    async def add(self, chat_id: int) -> ChatDTO:
        """Сохраняет чат.

        Args:
            chat_id (int): id чата в телеграм

        Raises:
            ChatIsAlreadyRegisterError: при попытке повторной записи информации о чате
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        storage_id = uuid.uuid4()

        try:
            async with self._connection.transaction():
                await self._connection.execute(
                    """
                        INSERT INTO chats(id, chat_id)
                        VALUES ($1, $2)
                    """,
                    storage_id,
                    chat_id,
                )
            return ChatDTO(id=str(storage_id), chat_id=chat_id)
        except asyncpg.UniqueViolationError as e:
            msg = f"Чат с id {chat_id} уже существует"
            raise ChatIsAlreadyRegisterError(msg=msg) from e
        except asyncpg.PostgresError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e

    async def delete(self, chat_id: int) -> None:
        """Удаляет чат.

        Args:
            chat_id (int): id чата в телеграм

        Raises:
            ChatDoesNotExistError: при попытке удаления несуществующего чата
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        try:
            async with self._connection.transaction():
                status = await self._connection.execute(
                    "DELETE FROM chats WHERE chat_id = $1", chat_id
                )
            if status == "DELETE 0":
                msg = f"Чат с id {chat_id} не существует"
                raise ChatDoesNotExistError(msg=msg)
        except asyncpg.PostgresError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e

    async def ensure_exists(self, chat_id: int) -> bool:
        """Проверяет существование чата в текущей транзакции.

        Если чат есть гарантирует его существование в текущей транзакции.

        Args:
            chat_id (int): id чата в телеграм

        Returns:
            bool: True, если чат существует, иначе False

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        try:
            row: asyncpg.Record | None = await self._connection.fetchrow(
                "SELECT 1 FROM chats WHERE chat_id = $1 FOR UPDATE", chat_id
            )
        except asyncpg.PostgresError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e
        else:
            return row is not None

    async def get_all_by_link(self, link_url: str) -> list[int]:
        """Получает все чаты, связанные с указанной ссылкой.

        Args:
            link_url (str): URL ссылки

        Returns:
            list[int]: список чатов, связанных с ссылкой

        Raises:
            LinkDoesNotExistError: при попытке получения чатов по несуществующей ссылке

        """
        try:
            rows: list[asyncpg.Record] = await self._connection.fetch(
                """
                    SELECT chat_id
                    FROM subscriptions
                    WHERE link_url = $1
                """,
                link_url,
            )
            return [row["chat_id"] for row in rows]
        except asyncpg.PostgresError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e
