from datetime import UTC, datetime
from typing import TYPE_CHECKING

import pytest
from pytest_mock import AsyncMockType

from application.dto.notification import LinkPollResultDTO
from application.dto.poll import PollingRequestDTO
from application.services.polling import PollingService
from domain.links.github import GitHubLink
from domain.links.stackoverflow import StackoverflowLink

if TYPE_CHECKING:
    from domain.links.abstract import AbstractLink

github_link = GitHubLink(url="https://github.com/octocat/Hello-World")
stackoverflow_link = StackoverflowLink(
    url="https://stackoverflow.com/questions/1/example"
)


@pytest.mark.asyncio
async def test_fetch_updates(
    polling_service: PollingService,
    mock_github_poller: AsyncMockType,
    mock_stackoverflow_poller: AsyncMockType,
) -> None:
    """Проверяет объединение результатов и ошибок по разным типам ссылок."""
    current_time = datetime(2026, 1, 1, tzinfo=UTC)

    github_result = LinkPollResultDTO(link=github_link, last_updated_at=current_time)
    so_result = LinkPollResultDTO(link=stackoverflow_link, last_updated_at=current_time)

    github_request: PollingRequestDTO[AbstractLink] = PollingRequestDTO(
        link=github_link,
        last_updated_at=current_time,
    )
    stackoverflow_request: PollingRequestDTO[AbstractLink] = PollingRequestDTO(
        link=stackoverflow_link,
        last_updated_at=current_time,
    )

    mock_github_poller.poll_many.return_value = (
        [github_result],
        {github_link: RuntimeError("github error")},
    )
    mock_stackoverflow_poller.poll_many.return_value = (
        [so_result],
        {stackoverflow_link: RuntimeError("stackoverflow error")},
    )

    results, errors = await polling_service.fetch_updates(
        [github_request, stackoverflow_request]
    )

    assert results == [github_result, so_result]
    assert set(errors.keys()) == {github_link, stackoverflow_link}
