from typing import Protocol

from infrastructure.schemas.schemas import (
    AddLinkRequest,
    LinkResponse,
    ListLinksResponse,
    RemoveLinkRequest,
)


class IListLinksHandler(Protocol):
    """Интерфейс для обработчика получения списка ссылок."""

    async def handle(self, chat_id: int) -> ListLinksResponse:
        """Обрабатывает запрос GET /list.

        Args:
            chat_id (int): ID чата в телеграм

        Returns:
            LinkResponse: модель ответа API

        """
        ...


class ITrackLinkHandler(Protocol):
    """Интерфейс для обработчика отслеживания ссылки."""

    async def handle(self, chat_id: int, body: AddLinkRequest) -> LinkResponse:
        """Обрабатывает запрос POST /links.

        Args:
            chat_id (int): id чата в телеграм, от которого поступил запрос на
                отслеживание ссылки
            body (AddLinkRequest): тело запроса

        Returns:
            LinkResponse: модель ответа API

        """
        ...


class IUntrackLinkHandler(Protocol):
    """Интерфейс для обработчика удаления ссылки."""

    async def handle(self, chat_id: int, body: RemoveLinkRequest) -> LinkResponse:
        """Обрабатывает запрос DELETE /links.

        Args:
            chat_id (int): id чата в телеграм, от которого поступил запрос на
                удаление ссылки
            body (RemoveLinkRequest): тело запроса

        Returns:
            LinkResponse: модель ответа API

        """
        ...
