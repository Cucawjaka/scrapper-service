from datetime import UTC, datetime

import pytest
from pytest_mock import AsyncMockType, MockerFixture

from application.dto.notification import LinkPollResultDTO
from application.services.polling import PollingService
from domain.links.github import GitHubLink
from domain.links.stackoverflow import StackoverflowLink

github_link = GitHubLink(url="https://github.com/octocat/Hello-World")
stackoverflow_link = StackoverflowLink(
    url="https://stackoverflow.com/questions/1/example"
)


@pytest.mark.asyncio
async def test_check_link_with_github_link(
    polling_service: PollingService,
    mock_github_client: AsyncMockType,
    mock_stackoverflow_client: AsyncMockType,
) -> None:
    """Проверяет вызов github клиента для GitHubLink."""
    await polling_service.check_link(github_link)

    mock_github_client.get.assert_awaited_once_with(github_link)
    mock_stackoverflow_client.get.assert_not_awaited()


@pytest.mark.asyncio
async def test_check_link_with_stackoverflow_link(
    polling_service: PollingService,
    mock_github_client: AsyncMockType,
    mock_stackoverflow_client: AsyncMockType,
) -> None:
    """Проверяет вызов stackoverflow клиента для StackoverflowLink."""
    await polling_service.check_link(stackoverflow_link)

    mock_stackoverflow_client.get.assert_awaited_once_with(stackoverflow_link)
    mock_github_client.get.assert_not_awaited()


@pytest.mark.asyncio
async def test_check_link_with_unsupported_link(
    mocker: MockerFixture,
    polling_service: PollingService,
    mock_github_client: AsyncMockType,
    mock_stackoverflow_client: AsyncMockType,
) -> None:
    """Проверяет отсутствие вызовов API-клиентов для неподдерживаемого типа."""
    await polling_service.check_link(mocker.Mock())

    mock_github_client.get.assert_not_awaited()
    mock_stackoverflow_client.get.assert_not_awaited()


@pytest.mark.asyncio
async def test_fetch_updates(
    polling_service: PollingService,
    mock_github_client: AsyncMockType,
    mock_stackoverflow_client: AsyncMockType,
) -> None:
    """Проверяет объединение результатов и ошибок по разным типам ссылок."""
    current_time = datetime(2026, 1, 1, tzinfo=UTC)

    github_result = LinkPollResultDTO(link=github_link, last_updated_at=current_time)
    so_result = LinkPollResultDTO(link=stackoverflow_link, last_updated_at=current_time)

    mock_github_client.get_many.return_value = (
        [github_result],
        {github_link.url: RuntimeError("github error")},
    )
    mock_stackoverflow_client.get_many.return_value = (
        [so_result],
        {stackoverflow_link.url: RuntimeError("stackoverflow error")},
    )

    results, errors = await polling_service.fetch_updates(
        [github_link, stackoverflow_link]
    )

    assert results == [github_result, so_result]
    assert set(errors.keys()) == {github_link.url, stackoverflow_link.url}

    mock_github_client.get_many.assert_awaited_once_with([github_link])
    mock_stackoverflow_client.get_many.assert_awaited_once_with([stackoverflow_link])
