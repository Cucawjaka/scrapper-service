import time
from datetime import UTC, datetime
from typing import Any

import pytest
from pytest_httpserver import HTTPServer
from werkzeug import Request, Response

from application.dto.poll import GithubAPIContentDTO, GithubEventType
from domain.links.github import GitHubLink
from errors.application import ApplicationError, IntegrationError, LinkIsIncorrectError
from errors.infrastructure import RetryableHTTPError
from infrastructure.clients.api.github import (
    CREATED_AT_FIELD_NAME,
    LAST_UPDATED_FIELD_NAME,
    GitHubAPIClient,
)
from infrastructure.clients.api.protected_http_client import ProtectedHTTPClient


def _slow_response_handler(request: Request) -> Response:  # noqa: ARG001
    time.sleep(0.5)
    return Response("OK", status=200)


@pytest.fixture
def link() -> GitHubLink:
    """Возвращает тестовую ссылку для github.com."""
    return GitHubLink(url="https://github.com/octocat/Hello-World")


@pytest.mark.asyncio
async def test_get(
    mock_api_server: HTTPServer, github_api_client: GitHubAPIClient, link: GitHubLink
) -> None:
    """Проверяет работу метода get с помошью мок-сервера."""
    mock_api_server.expect_request(
        f"/github/{link.get_api_path()}",
        method="GET",
    ).respond_with_json(
        {LAST_UPDATED_FIELD_NAME: "2026-01-01T10:00:00Z"},
        status=200,
    )

    result = await github_api_client.get(link)

    assert result.link == link
    assert result.last_updated_at == datetime.fromisoformat("2026-01-01T10:00:00+00:00")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("response_json", "expected_type"),
    [
        (
            [
                {
                    "user": {"login": "octocat"},
                    CREATED_AT_FIELD_NAME: "2026-01-01T11:00:00Z",
                    LAST_UPDATED_FIELD_NAME: "2026-01-01T12:00:00Z",
                    "body": "Issue body",
                    "title": "Issue title",
                }
            ],
            GithubEventType.ISSUE,
        ),
        (
            [
                {
                    "user": {"login": "octocat"},
                    CREATED_AT_FIELD_NAME: "2026-01-01T11:00:00Z",
                    LAST_UPDATED_FIELD_NAME: "2026-01-01T12:00:00Z",
                    "body": "Pull request body",
                    "title": "Pull request title",
                    "pull_request": {},
                }
            ],
            GithubEventType.PULL_REQUEST,
        ),
    ],
)
async def test_get_events(
    mock_api_server: HTTPServer,
    github_api_client: GitHubAPIClient,
    link: GitHubLink,
    response_json: list[dict[str, Any]],
    expected_type: GithubEventType,
) -> None:
    """Проверяет получение issue и pr событий."""
    fromdate = datetime(2026, 1, 1, 10, 0, tzinfo=UTC)

    mock_api_server.expect_request(
        f"/github/{link.get_issues_path()}",
        method="GET",
    ).respond_with_json(
        response_json,
        status=200,
    )

    result = await github_api_client.get_events(link, fromdate=fromdate)

    assert result == (
        GithubAPIContentDTO(
            type=expected_type,
            username="octocat",
            created_at=datetime.fromisoformat("2026-01-01T11:00:00+00:00"),
            updated_at=datetime.fromisoformat("2026-01-01T12:00:00+00:00"),
            preview=response_json[0]["body"],
            event_name=response_json[0]["title"],
        ),
    )


@pytest.mark.asyncio
async def test_with_500_status_code(
    mock_api_server: HTTPServer, github_api_client: GitHubAPIClient, link: GitHubLink
) -> None:
    """Проверяет обработку недоступности сервера."""
    mock_api_server.expect_request(
        f"/github/{link.get_api_path()}",
        method="GET",
    ).respond_with_data(
        "Internal Server Error",
        status=500,
        content_type="text/plain",
    )

    with pytest.raises(IntegrationError):
        await github_api_client.get(link)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status_code", "expected_exception", "expected_msg"),
    [
        (403, IntegrationError, "Forbidden error"),
        (
            404,
            LinkIsIncorrectError,
            (
                f"Ссылка {GitHubLink(url='https://github.com/octocat/Hello-World').url}"
                " не существует"
            ),
        ),
    ],
)
async def test_with_4xx_status_code(
    mock_api_server: HTTPServer,
    github_api_client: GitHubAPIClient,
    link: GitHubLink,
    status_code: int,
    expected_exception: type[ApplicationError],
    expected_msg: str,
) -> None:
    """Проверяет обработку ошибок клиента."""
    mock_api_server.expect_request(
        f"/github/{link.get_api_path()}",
        method="GET",
    ).respond_with_data(
        "error",
        status=status_code,
        content_type="text/plain",
    )

    with pytest.raises(expected_exception) as exc_info:
        await github_api_client.get(link)

    assert exc_info.value.msg == expected_msg


@pytest.mark.asyncio
async def test_get_events_with_preview_truncation(
    mock_api_server: HTTPServer,
    github_api_client: GitHubAPIClient,
    link: GitHubLink,
) -> None:
    """Проверяет обрезание preview до 200 символов."""
    fromdate = datetime(2026, 1, 1, 10, 0, tzinfo=UTC)
    long_preview = "a" * 250

    mock_api_server.expect_request(
        f"/github/{link.get_issues_path()}",
        method="GET",
    ).respond_with_json(
        [
            {
                "user": {"login": "octocat"},
                CREATED_AT_FIELD_NAME: "2026-01-01T11:00:00Z",
                LAST_UPDATED_FIELD_NAME: "2026-01-01T12:00:00Z",
                "body": long_preview,
                "title": "Long preview issue",
            }
        ],
        status=200,
    )

    result = await github_api_client.get_events(link, fromdate=fromdate)

    assert len(result[0].preview) == 200  # noqa: PLR2004


@pytest.mark.asyncio
async def test_timeout(
    mock_api_server: HTTPServer, github_retryable_client: ProtectedHTTPClient
) -> None:
    """Проверяет ошибку при превышении времени ошидания."""
    mock_api_server.expect_request("/github/slow").respond_with_handler(
        _slow_response_handler
    )

    started_at = time.monotonic()

    with pytest.raises(RetryableHTTPError, match="Превышено время ожидания"):
        await github_retryable_client.send_request(
            method="GET",
            path="/slow",
        )

    elapsed = time.monotonic() - started_at

    assert elapsed < 0.5  # noqa: PLR2004
