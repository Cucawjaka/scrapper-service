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
        ...
