from typing import TypeGuard

from application.dto.notification import LinkPollResultDTO
from application.dto.poll import PollingRequestDTO
from application.interfaces.poller import IPoller
from domain.links.abstract import AbstractLink
from domain.links.github import GitHubLink
from domain.links.stackoverflow import StackoverflowLink


class PollingService:
    """Сервис для опроса апи для получения обновления ссылок."""

    def __init__(
        self,
        github_poller: IPoller[GitHubLink],
        stackoverflow_poller: IPoller[StackoverflowLink],
    ) -> None:
        self._github_poller = github_poller
        self._stackoverflow_poller = stackoverflow_poller

    def _is_github_request(
        self,
        request: PollingRequestDTO[AbstractLink],
    ) -> TypeGuard[PollingRequestDTO[GitHubLink]]:
        return isinstance(request.link, GitHubLink)

    def _is_stackoverflow_request(
        self,
        request: PollingRequestDTO[AbstractLink],
    ) -> TypeGuard[PollingRequestDTO[StackoverflowLink]]:
        return isinstance(request.link, StackoverflowLink)

    async def fetch_updates(
        self, links: list[PollingRequestDTO[AbstractLink]]
    ) -> tuple[list[LinkPollResultDTO], dict[AbstractLink, BaseException]]:
        """Опрашивает апи для получения информации о последнем обновлении ссылки.

        Args:
            links (list[PollingRequestDTO[AbstractLink]]): запросы на опрос ссылок.

        Returns:
            tuple[list[LinkPollResultDTO], dict[AbstractLink, BaseException]]: кортеж
                из списка уведомлений и словаря ошибок

        """
        github_links: list[PollingRequestDTO[GitHubLink]] = [
            link for link in links if self._is_github_request(link)
        ]
        stackoverflow_links: list[PollingRequestDTO[StackoverflowLink]] = [
            link for link in links if self._is_stackoverflow_request(link)
        ]

        github_links_results, github_errors = await self._github_poller.poll_many(
            github_links
        )
        (
            stackoverflow_links_results,
            stackoverflow_errors,
        ) = await self._stackoverflow_poller.poll_many(stackoverflow_links)

        errors: dict[AbstractLink, BaseException] = {}
        errors.update(github_errors)
        errors.update(stackoverflow_errors)

        return github_links_results + stackoverflow_links_results, errors
