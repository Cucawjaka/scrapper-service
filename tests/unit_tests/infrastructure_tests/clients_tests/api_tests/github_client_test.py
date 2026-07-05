from datetime import datetime

import pytest
from pytest_mock import AsyncMockType, MockerFixture

from application.dto.poll import GithubAPIContentDTO, GithubEventType
from domain.links.github import GitHubLink
from errors.application import (
    IntegrationError,
    LinkIsIncorrectError,
    LinkIsNotSupportedError,
)
from errors.infrastructure import RetryableHTTPError
from infrastructure.clients.api.github import (
    CREATED_AT_FIELD_NAME,
    LAST_UPDATED_FIELD_NAME,
    GitHubAPIClient,
)

link = GitHubLink(url="https://github.com/octocat/Hello-World")


@pytest.mark.asyncio
async def test_get(
    mocker: MockerFixture,
    mock_protected_client: AsyncMockType,
    github_client: GitHubAPIClient,
) -> None:
    """Проверяет успешное получение информации по GitHub ссылке."""
    response = mocker.Mock()
    response.status_code = 200
    response.json.return_value = {LAST_UPDATED_FIELD_NAME: "2026-01-01T10:00:00Z"}
    mock_protected_client.send_request.return_value = response

    result = await github_client.get(link)

    assert result.link == link
    assert result.last_updated_at == datetime.fromisoformat("2026-01-01T10:00:00+00:00")
    mock_protected_client.send_request.assert_awaited_once_with(
        method="GET", path=link.get_api_path()
    )


@pytest.mark.asyncio
async def test_get_with_link_is_not_supported_error(
    mocker: MockerFixture,
    mock_protected_client: AsyncMockType,
    github_client: GitHubAPIClient,
) -> None:
    """Проверяет ошибку неподдерживаемой ссылки."""
    response = mocker.Mock()
    response.status_code = 200
    response.json.return_value = {}
    mock_protected_client.send_request.return_value = response

    with pytest.raises(LinkIsNotSupportedError) as exc_info:
        await github_client.get(link)

    assert exc_info.value.msg == f"Ссылка {link.url} не поддерживается"


@pytest.mark.asyncio
async def test_get_with_link_is_incorrect_error(
    mocker: MockerFixture,
    mock_protected_client: AsyncMockType,
    github_client: GitHubAPIClient,
) -> None:
    """Проверяет ошибку некорректной ссылки."""
    response = mocker.Mock()
    response.status_code = 404
    response.json.return_value = {}
    mock_protected_client.send_request.return_value = response

    with pytest.raises(LinkIsIncorrectError) as exc_info:
        await github_client.get(link)

    assert exc_info.value.msg == f"Ссылка {link.url} не существует"


@pytest.mark.asyncio
@pytest.mark.parametrize("status_code", [403, 500])
async def test_get_with_integration_error(
    mocker: MockerFixture,
    mock_protected_client: AsyncMockType,
    github_client: GitHubAPIClient,
    status_code: int,
) -> None:
    """Проверяет ошибку интеграции при неуспешных статус кодах."""
    response = mocker.Mock()
    response.status_code = status_code
    response.json.return_value = {}
    mock_protected_client.send_request.return_value = response

    with pytest.raises(IntegrationError):
        await github_client.get(link)


@pytest.mark.asyncio
async def test_get_with_request_error(
    mock_protected_client: AsyncMockType,
    github_client: GitHubAPIClient,
) -> None:
    """Проверяет обработку ошибки запроса к GitHub API."""
    mock_protected_client.send_request.side_effect = RetryableHTTPError("error")

    with pytest.raises(IntegrationError):
        await github_client.get(link)


@pytest.mark.asyncio
async def test_get_events(
    mocker: MockerFixture,
    mock_protected_client: AsyncMockType,
    github_client: GitHubAPIClient,
) -> None:
    """Проверяет успешное получение событий по GitHub ссылке."""
    fromdate = datetime.fromisoformat("2026-01-01T10:00:00+00:00")

    response = mocker.Mock()
    response.status_code = 200
    response.json.return_value = [
        {
            "user": {"login": "octocat"},
            CREATED_AT_FIELD_NAME: "2026-01-01T11:00:00Z",
            LAST_UPDATED_FIELD_NAME: "2026-01-01T12:00:00Z",
            "body": "Fix bug in notification flow",
            "title": "Fix notification bug",
            "pull_request": {},
        },
        {
            "user": {"login": "hubot"},
            CREATED_AT_FIELD_NAME: "2026-01-01T13:00:00Z",
            LAST_UPDATED_FIELD_NAME: "2026-01-01T14:00:00Z",
            "body": "Application crashes on startup",
            "title": "Startup crash",
        },
    ]
    mock_protected_client.send_request.return_value = response

    result = await github_client.get_events(link, fromdate=fromdate)

    assert result == (
        GithubAPIContentDTO(
            type=GithubEventType.PULL_REQUEST,
            username="octocat",
            created_at=datetime.fromisoformat("2026-01-01T11:00:00+00:00"),
            updated_at=datetime.fromisoformat("2026-01-01T12:00:00+00:00"),
            preview="Fix bug in notification flow",
            event_name="Fix notification bug",
        ),
        GithubAPIContentDTO(
            type=GithubEventType.ISSUE,
            username="hubot",
            created_at=datetime.fromisoformat("2026-01-01T13:00:00+00:00"),
            updated_at=datetime.fromisoformat("2026-01-01T14:00:00+00:00"),
            preview="Application crashes on startup",
            event_name="Startup crash",
        ),
    )
