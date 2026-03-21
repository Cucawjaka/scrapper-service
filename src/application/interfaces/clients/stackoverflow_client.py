from typing import Protocol

from application.dto.notification import LinkPollResultDTO
from domain.links.abstract import AbstractLink
from domain.links.stackoverflow import StackoverflowLink


class IStackoverflowClient(Protocol):
    """Клиент для работы с сайтом stackoverflow.com."""

    async def get(self, link: StackoverflowLink) -> LinkPollResultDTO:
        """Возвращает все уведомления, связанные с ссылкой.

        Args:
            link (StackoverflowLink): класс представляющий ссылку
            semaphore (asyncio.Semaphore): семафор для ограничения количества
                параллельных запросов

        Returns:
            LinkPollResultDTO: DTO ответа апи

        Raises:
            LinkIsIncorrectError: при некорректной ссылке
            LinkIsNotSupportedError: при неподдерживаемой ссылке
            IntegrationError: при ошибках интеграции

        """
        ...

    async def get_many(
        self, links: list[StackoverflowLink]
    ) -> tuple[list[LinkPollResultDTO], dict[AbstractLink, BaseException]]:
        """Возвращает уведомления, связанные с несколькими ссылками.

        Args:
            links (list[StackoverflowLink]): список ссылок

        Returns:
            tuple[list[LinkPollResultDTO], dict[AbstractLink, BaseException]]: кортеж
                из списка уведомлений и словаря ошибок

        """
        ...
