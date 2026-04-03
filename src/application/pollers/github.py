import asyncio

from application.dto.notification import LinkPollResultDTO
from application.dto.poll import (
    GithubCheckUpdateDTO,
    GithubEventDTO,
    PollingRequestDTO,
    PollingResultDTO,
)
from application.interfaces.clients.github_client import IGitHubClient
from domain.links.abstract import AbstractLink
from domain.links.github import GitHubLink
from errors.application import (
    IntegrationError,
    LinkIsIncorrectError,
    LinkIsNotSupportedError,
)


class GitHubPoller:
    """Класс для проверки состояния GitHub-ссылок."""

    def __init__(self, client: IGitHubClient) -> None:
        self._client = client

    async def _check_update(
        self, link: PollingRequestDTO[GitHubLink]
    ) -> PollingResultDTO[GithubCheckUpdateDTO]:
        result = await self._client.get(link.link)

        return PollingResultDTO(
            check_update_dto=result,
            prev_last_updated_at=link.last_updated_at,
        )

    async def _poll_one(self, link: PollingRequestDTO[GitHubLink]) -> LinkPollResultDTO:
        result = await self._check_update(link)

        if result.check_update_dto.last_updated_at == result.prev_last_updated_at:
            return LinkPollResultDTO(
                link=result.check_update_dto.link,
                last_updated_at=result.check_update_dto.last_updated_at,
            )

        events_content = await self._client.get_events(
            result.check_update_dto.link,
            fromdate=result.prev_last_updated_at,
        )

        events: tuple[GithubEventDTO, ...] = tuple(
            GithubEventDTO(
                type=event.type,
                username=event.username,
                created_at=max(event.created_at, event.updated_at),
                preview=event.preview,
                event_name=event.event_name,
            )
            for event in events_content
        )

        return LinkPollResultDTO(
            link=result.check_update_dto.link,
            last_updated_at=result.check_update_dto.last_updated_at,
            events=events,
        )

    async def poll_many(
        self, links: list[PollingRequestDTO[GitHubLink]]
    ) -> tuple[list[LinkPollResultDTO], dict[AbstractLink, Exception]]:
        """Возвращает уведомления, связанные с несколькими ссылками.

        Args:
            links (list[PollingRequestDTO[GitHubLink]]): список запросов на опрос
                GitHub-ссылок.

        Returns:
            tuple[list[LinkPollResultDTO], dict[AbstractLink, BaseException]]: кортеж
                из списка уведомлений и словаря ошибок

        """
        tasks = await asyncio.gather(
            *(self._poll_one(link) for link in links), return_exceptions=True
        )

        expected_errors = (
            IntegrationError,
            LinkIsIncorrectError,
            LinkIsNotSupportedError,
        )

        results: list[LinkPollResultDTO] = []
        errors: dict[AbstractLink, Exception] = {}

        for link, result in zip(links, tasks, strict=True):
            if isinstance(result, expected_errors):
                errors[link.link] = result
            elif isinstance(result, BaseException):
                raise result
            else:
                results.append(result)

        return results, errors
