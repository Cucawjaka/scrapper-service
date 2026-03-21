import uuid
from typing import Any, cast

from sqlalchemy import CursorResult, delete, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from application.dto.chat import ChatDTO
from errors.application import (
    ChatDoesNotExistError,
    ChatIsAlreadyRegisterError,
    IntegrationError,
)
from infrastructure.db.models.chats import ChatModel
from infrastructure.db.models.subscriptions import SubscriptionModel


class ChatORMRepository:
    """Репозиторий для работы с чатами."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, chat_id: int) -> ChatDTO:
        """Сохраняет чат.

        Args:
            chat_id (int): id чата в телеграм

        Raises:
            ChatIsAlreadyRegisterError: при попытке повторной записи информации о чате
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        storage_id = uuid.uuid4()
        chat = ChatModel(id=storage_id, chat_id=chat_id)

        try:
            self._session.add(chat)
            await self._session.flush()

            return ChatDTO(id=str(storage_id), chat_id=chat_id)
        except IntegrityError as e:
            sqlstate = getattr(e.orig, "sqlstate", None) or getattr(
                e.orig, "pgcode", None
            )

            if sqlstate == "23505":
                msg = f"Чат с id {chat_id} уже существует"
                raise ChatIsAlreadyRegisterError(msg=msg) from e

            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e
        except SQLAlchemyError as e:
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
            stmt = delete(ChatModel).where(ChatModel.chat_id == chat_id)
            result = cast(CursorResult[Any], await self._session.execute(stmt))
            if result.rowcount == 0:
                msg = f"Чат с id {chat_id} не существует"
                raise ChatDoesNotExistError(msg=msg)
        except SQLAlchemyError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e

    async def ensure_exists(self, chat_id: int) -> bool:
        """Проверяет существование чата в текущей транзакции.

        Если чат есть гарантирует его существование в текущей транзакции.

        Args:
            chat_id (int): id чата в телеграм

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        try:
            stmt = (
                select(ChatModel).where(ChatModel.chat_id == chat_id).with_for_update()
            )
            result = await self._session.execute(stmt)
            chat = result.scalar_one_or_none()
        except SQLAlchemyError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e
        else:
            return chat is not None

    async def get_all_by_link(self, link_url: str) -> list[int]:
        """Получает все чаты, связанные с указанной ссылкой.

        Args:
            link_url (str): URL ссылки

        Returns:
            list[int]: список чатов, связанных с ссылкой

        Raises:
            LinkDoesNotExistError: при попытке получения чатов по несуществующей ссылке
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        try:
            stmt = (
                select(SubscriptionModel)
                .where(SubscriptionModel.link_url == link_url)
                .with_only_columns(SubscriptionModel.chat_id)
            )
            result = await self._session.execute(stmt)
            return list(result.scalars().all())
        except SQLAlchemyError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e
