from datetime import UTC, datetime

import pytest
from pytest_mock import AsyncMockType

from application.dto.notification import LinkPollResultDTO
from application.dto.poll import (
    GithubAPIContentDTO,
    GithubCheckUpdateDTO,
    GithubEventDTO,
    GithubEventType,
    PollingRequestDTO,
)
from application.pollers.github import GitHubPoller
from domain.links.github import GitHubLink
from errors.application import IntegrationError, LinkIsIncorrectError


@pytest.mark.asyncio
async def test_poll_many_without_updates(
    github_poller: GitHubPoller,
    mock_github_client: AsyncMockType,
) -> None:
    """Проверяет опрос GitHub-ссылки без новых обновлений."""
    current_time = datetime(2026, 1, 1, tzinfo=UTC)
    link = GitHubLink(url="https://github.com/octocat/Hello-World")
    request = PollingRequestDTO(link=link, last_updated_at=current_time)

    mock_github_client.get.return_value = GithubCheckUpdateDTO(
        link=link,
        last_updated_at=current_time,
    )

    results, errors = await github_poller.poll_many([request])

    assert results == [
        LinkPollResultDTO(
            link=link,
            last_updated_at=current_time,
        )
    ]
    assert errors == {}


@pytest.mark.asyncio
async def test_poll_many_with_updates(
    github_poller: GitHubPoller,
    mock_github_client: AsyncMockType,
) -> None:
    """Проверяет опрос GitHub-ссылки с новыми обновлениями."""
    previous_time = datetime(2026, 1, 1, tzinfo=UTC)
    updated_time = datetime(2026, 1, 2, tzinfo=UTC)
    created_time = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
    event_updated_time = datetime(2026, 1, 1, 13, 0, tzinfo=UTC)

    link = GitHubLink(url="https://github.com/octocat/Hello-World")
    request = PollingRequestDTO(link=link, last_updated_at=previous_time)

    mock_github_client.get.return_value = GithubCheckUpdateDTO(
        link=link,
        last_updated_at=updated_time,
    )
    mock_github_client.get_events.return_value = [
        GithubAPIContentDTO(
            type=GithubEventType.PULL_REQUEST,
            username="octocat",
            created_at=created_time,
            updated_at=event_updated_time,
            preview="Fix bug in notification flow",
            event_name="Fix notification bug",
        )
    ]

    results, errors = await github_poller.poll_many([request])

    assert results == [
        LinkPollResultDTO(
            link=link,
            last_updated_at=updated_time,
            events=(
                GithubEventDTO(
                    type=GithubEventType.PULL_REQUEST,
                    username="octocat",
                    created_at=event_updated_time,
                    preview="Fix bug in notification flow",
                    event_name="Fix notification bug",
                ),
            ),
        )
    ]
    assert errors == {}


@pytest.mark.asyncio
async def test_poll_many_collects_expected_errors(
    github_poller: GitHubPoller,
    mock_github_client: AsyncMockType,
) -> None:
    """Проверяет сбор ожидаемых ошибок при опросе GitHub-ссылок."""
    current_time = datetime(2026, 1, 1, tzinfo=UTC)

    link1 = GitHubLink(url="https://github.com/octocat/Hello-World")
    link2 = GitHubLink(url="https://github.com/octocat/Spoon-Knife")

    request1 = PollingRequestDTO(link=link1, last_updated_at=current_time)
    request2 = PollingRequestDTO(link=link2, last_updated_at=current_time)

    mock_github_client.get.side_effect = [
        LinkIsIncorrectError("incorrect"),
        IntegrationError("integration"),
    ]

    results, errors = await github_poller.poll_many([request1, request2])

    assert results == []
    assert set(errors.keys()) == {link1, link2}


@pytest.mark.asyncio
async def test_poll_many_raises_unexpected_error(
    github_poller: GitHubPoller,
    mock_github_client: AsyncMockType,
) -> None:
    """Проверяет пробрасывание неожидаемой ошибки при опросе GitHub-ссылки."""
    current_time = datetime(2026, 1, 1, tzinfo=UTC)
    link = GitHubLink(url="https://github.com/octocat/Hello-World")
    request = PollingRequestDTO(link=link, last_updated_at=current_time)

    mock_github_client.get.side_effect = RuntimeError("unexpected")

    with pytest.raises(RuntimeError):
        await github_poller.poll_many([request])
