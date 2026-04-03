from application.interfaces.clients.github_client import IGitHubClient
from application.interfaces.clients.stackoverflow_client import IStackoverflowClient
from domain.links.abstract import AbstractLink
from domain.links.github import GitHubLink
from domain.links.stackoverflow import StackoverflowLink


class LinkValidationService:
    """Класс для проверки ссылок."""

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
            link (AbstractLink): ссылка для проверки

        Raises:
            LinkIsIncorrectError: при некорректной ссылке
            LinkIsNotSupportedError: при неподдерживаемой ссылке
            IntegrationError: при ошибках интеграции

        """
        if isinstance(link, GitHubLink):
            await self._github_client.get(link)
        elif isinstance(link, StackoverflowLink):
            await self._stackoverflow_client.get(link)
