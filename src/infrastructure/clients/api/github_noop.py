from datetime import UTC, datetime

from application.dto.poll import GithubAPIContentDTO, GithubCheckUpdateDTO
from domain.links.github import GitHubLink


class GitHubNoopClient:
    """Клиент для работы с сайтом github.com не выполняющий операций."""

    async def get(self, link: GitHubLink) -> GithubCheckUpdateDTO:
        """Возвращает все уведомления, связанные с ссылкой."""
        return GithubCheckUpdateDTO(
            link=link,
            last_updated_at=datetime.now(UTC),
        )

    async def get_events(
        self,
        link: GitHubLink,  # noqa: ARG002
        fromdate: datetime,  # noqa: ARG002
    ) -> tuple[GithubAPIContentDTO, ...]:
        """Возвращает все события, которые произошли в репозитории по ссылке.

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
        return ()
