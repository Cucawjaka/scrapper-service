from collections.abc import Iterable
from typing import Protocol

from application.dto.chat import ChatDTO


class IChatRepository(Protocol):
    """Интерфейс репозитория для работы с чатами."""

    async def add(self, chat_id: int) -> ChatDTO:
        """СОхраняет чат.

        Args:
            chat_id (int): id чата в телеграм

        Raises:
            ChatIsAlreadyRegisterError: при попытке повторной записи информации о чате
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        ...

    async def delete(self, chat_id: int) -> None:
        """Удаляет чат.

        Args:
            chat_id (int): id чата в телеграм

        Raises:
            ChatDoesNotExistError: при попытке удаления несуществующего чата
            IntegrationError: при ошибках интеграции с внешними сервисами

        """

    async def ensure_exists(self, chat_id: int) -> bool:
        """Проверяет существование чата в текущей транзакции.

        Если чат есть гарантирует его существование в текущей транзакции.

        Args:
            chat_id (int): id чата в телеграм

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        ...

    async def get_all_by_links(self, link_urls: Iterable[str]) -> dict[str, list[int]]:
        """Получает все чаты, связанные с указанными ссылками.

        Args:
            link_urls (list[str]): список URL ссылкок

        Returns:
            dict[str, list[int]]: словарь из списка чатов, связанных с ссылками

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        ...
