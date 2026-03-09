import uuid
from typing import ClassVar

from application.dto.chat import ChatDTO
from errors.application import (
    ChatDoesNotExistError,
    ChatIsAlreadyRegisterError,
    LinkDoesNotExistError,
)
from infrastructure.repositories.in_memory_storage import (
    chat_and_link_to_tags,
    chat_to_links,
    chats,
    link_to_chats,
)


class ChatInMemoryRepository:
    """In-memory репозиторий для работы с чатами."""

    _chats: ClassVar[dict[int, ChatDTO]] = chats
    _link_to_chats: ClassVar[dict[str, set[int]]] = link_to_chats
    _chat_to_links: ClassVar[dict[int, set[str]]] = chat_to_links
    _chat_and_link_to_tags: dict[tuple[int, str], set[str]] = chat_and_link_to_tags

    async def add(self, chat_id: int) -> ChatDTO:
        """Сохраняет чат.

        Метод асинхронный для соответствия интерфейсу IChatRepository

        Args:
            chat_id (int): id чата в телеграм

        Raises:
            ChatIsAlreadyRegisterError: при попытке повторной записи информации о чате

        """
        if chat_id in self._chats:
            msg = f"Чат с id {chat_id} уже существует"
            raise ChatIsAlreadyRegisterError(msg=msg)

        storage_id = uuid.uuid4()

        chat = ChatDTO(id=str(storage_id), chat_id=chat_id)
        self._chats[chat_id] = chat

        return chat

    async def delete(self, chat_id: int) -> None:
        """Удаляет чат.

        Метод асинхронный для соответствия интерфейсу IChatRepository

        Args:
            chat_id (int): id чата в телеграм

        Raises:
            ChatDoesNotExistError: при попытке удаления несуществующего чата

        """
        try:
            self._chats.pop(chat_id)
        except KeyError:
            msg = f"Чат с id {chat_id} не существует"
            raise ChatDoesNotExistError(msg=msg) from None
        self._chat_to_links.pop(chat_id, None)
        for link_url in self._link_to_chats:
            self._chat_and_link_to_tags.pop((chat_id, link_url), None)
            self._link_to_chats[link_url].discard(chat_id)

    async def is_exists(self, chat_id: int) -> bool:
        """Проверяет, существует ли чат.

        Метод асинхронный для соответствия интерфейсу IChatRepository

        Args:
            chat_id (int): id чата в телеграм

        """
        return chat_id in self._chats

    async def get_all_by_link(self, link_url: str) -> list[int]:
        """Получает все чаты, связанные с указанной ссылкой.

        Метод асинхронный для соответствия интерфейсу IChatRepository

        Args:
            link_url (str): URL ссылки

        Returns:
            list[ChatDTO]: список чатов, связанных с ссылкой

        Raises:
            LinkDoesNotExistError: при попытке получения чатов по несуществующей ссылке

        """
        if not self._link_to_chats.get(link_url):
            msg = f"Ссылка {link_url} не существует"
            raise LinkDoesNotExistError(msg=msg)

        chat_ids = self._link_to_chats.get(link_url, set())
        return [self._chats[chat_id].chat_id for chat_id in chat_ids]
