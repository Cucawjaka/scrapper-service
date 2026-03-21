from typing import Protocol

from application.dto.notification import LinkPollResultDTO
from domain.links.abstract import AbstractLink
from domain.links.github import GitHubLink


class IGitHubClient(Protocol):
    """Клиент для работы с сайтом github.com."""

    async def get(self, link: GitHubLink) -> LinkPollResultDTO:
        """Возвращает время уведомления, связанное с ссылкой.

        Args:
            link (GitHubLink): класс представляющий ссылку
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
        self, links: list[GitHubLink]
    ) -> tuple[list[LinkPollResultDTO], dict[AbstractLink, BaseException]]:
        """Возвращает уведомления, связанные с несколькими ссылками.

        Args:
            links (list[GitHubLink]): список ссылок

        Returns:
            tuple[list[LinkPollResultDTO], dict[AbstractLink, BaseException]]: кортеж
                из списка уведомлений и словаря ошибок

        Raises:
            LinkIsIncorrectError: при некорректной ссылке
            LinkIsNotSupportedError: при неподдерживаемой ссылке
            IntegrationError: при ошибках интеграции

        """
        ...
