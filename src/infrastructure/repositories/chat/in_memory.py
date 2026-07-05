import uuid
from collections.abc import Iterable
from typing import ClassVar

from application.dto.chat import ChatDTO
from errors.application import ChatDoesNotExistError, ChatIsAlreadyRegisterError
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

        link_urls = list(self._chat_to_links.pop(chat_id, set()))
        for link_url in link_urls:
            self._link_to_chats.get(link_url, set()).discard(chat_id)

        keys_with_tags = [
            key for key in list(self._chat_and_link_to_tags) if key[0] == chat_id
        ]
        for key in keys_with_tags:
            self._chat_and_link_to_tags.pop(key, None)
            self._link_to_chats.get(key[1], set()).discard(chat_id)

    async def ensure_exists(self, chat_id: int) -> bool:
        """Проверяет, существует ли чат.

        Метод асинхронный для соответствия интерфейсу IChatRepository

        Args:
            chat_id (int): id чата в телеграм

        """
        return chat_id in self._chats

    async def get_all_by_links(self, link_urls: Iterable[str]) -> dict[str, list[int]]:
        """Получает все чаты, связанные с указанными ссылками.

        Args:
            link_urls (list[str]): список URL ссылкок

        Returns:
            dict[str, list[int]]: словарь из списка чатов, связанных с ссылками

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        link_to_chat_ids: dict[str, list[int]] = {}

        for link_url in link_urls:
            link_to_chat_ids[link_url] = list(self._link_to_chats.get(link_url, []))

        return link_to_chat_ids
