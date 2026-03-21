from application.dto.notification import LinkPollResultDTO
from application.interfaces.clients.github_client import IGitHubClient
from application.interfaces.clients.stackoverflow_client import IStackoverflowClient
from domain.links.abstract import AbstractLink
from domain.links.github import GitHubLink
from domain.links.stackoverflow import StackoverflowLink


class PollingService:
    """Сервис для опроса апи для получения обновления ссылок."""

    def __init__(
        self,
        github_client: IGitHubClient,
        stackoverflow_client: IStackoverflowClient,
    ) -> None:
        self._github_client = github_client
        self._stackoverflow_client = stackoverflow_client

    async def check_link(self, link: AbstractLink) -> None:
        """Опрашивает апи для получения информации о последнем обновлении ссылки.

        Args:
            link (AbstractLink): ссылка для опроса

        Raises:
            LinkIsIncorrectError: при некорректной ссылке
            LinkIsNotSupportedError: при неподдерживаемой ссылке
            IntegrationError: при ошибках интеграции

        """
        if isinstance(link, GitHubLink):
            await self._github_client.get(link)
        elif isinstance(link, StackoverflowLink):
            await self._stackoverflow_client.get(link)

    async def fetch_updates(
        self, links: list[AbstractLink]
    ) -> tuple[list[LinkPollResultDTO], dict[AbstractLink, BaseException]]:
        """Опрашивает апи для получения информации о последнем обновлении ссылки.

        Args:
            links (list[AbstractLink]): массив ссылок для опроса

        Returns:
            tuple[list[LinkPollResultDTO], dict[AbstractLink, BaseException]]: кортеж
                из списка уведомлений и словаря ошибок

        """
        github_links = [link for link in links if isinstance(link, GitHubLink)]
        stackoverflow_links = [
            link for link in links if isinstance(link, StackoverflowLink)
        ]

        github_links_results, github_errors = await self._github_client.get_many(
            github_links
        )
        (
            stackoverflow_links_results,
            stackoverflow_errors,
        ) = await self._stackoverflow_client.get_many(stackoverflow_links)

        errors: dict[AbstractLink, BaseException] = {}
        errors.update(github_errors)
        errors.update(stackoverflow_errors)

        return github_links_results + stackoverflow_links_results, errors
