from datetime import datetime
from typing import Protocol

from application.dto.poll import GithubAPIContentDTO, GithubCheckUpdateDTO
from domain.links.github import GitHubLink


class IGitHubClient(Protocol):
    """Клиент для работы с сайтом github.com."""

    async def get(self, link: GitHubLink) -> GithubCheckUpdateDTO:
        """Возвращает время уведомления, связанное с ссылкой.

        Args:
            link (GitHubLink): класс представляющий ссылку

        Returns:
            GithubCheckUpdateDTO: DTO с информацией о последнем обновлении ссылки

        Raises:
            LinkIsIncorrectError: при некорректной ссылке
            LinkIsNotSupportedError: при неподдерживаемой ссылке
            IntegrationError: при ошибках интеграции


        """
        ...

    async def get_events(
        self, link: GitHubLink, fromdate: datetime
    ) -> tuple[GithubAPIContentDTO, ...]:
        """Возвращает события, которые произошли в репозитории по ссылке.

        Args:
            link (GitHubLink): ссылка на репозиторий
            fromdate (datetime): дата, с которой нужно получить события

        Returns:
            tuple[GithubAPIContentDTO, ...]: кортеж с событиями

        Raises:
            LinkIsIncorrectError: при некорректной ссылке
            LinkIsNotSupportedError: при неподдерживаемой ссылке
            IntegrationError: при ошибках интеграции

        """
        ...
