from datetime import datetime

import httpx
import pytest
from pytest_mock import AsyncMockType, MockerFixture

from domain.links.github import GitHubLink
from errors.application import (
    IntegrationError,
    LinkIsIncorrectError,
    LinkIsNotSupportedError,
)
from infrastructure.clients.api.github import LAST_UPDATED_FIELD_NAME, GitHubAPIClient

link = GitHubLink(url="https://github.com/octocat/Hello-World", tags=[], filters=[])


@pytest.mark.asyncio
async def test_get(
    mocker: MockerFixture,
    mock_httpx_client: AsyncMockType,
    github_client: GitHubAPIClient,
) -> None:
    """Проверяет успешное получение информации по GitHub ссылке."""
    response = mocker.Mock()
    response.status_code = 200
    response.json.return_value = {LAST_UPDATED_FIELD_NAME: "2026-01-01T10:00:00Z"}
    mock_httpx_client.get.return_value = response

    result = await github_client.get(link)

    assert result.link == link
    assert result.last_updated_at == datetime.fromisoformat("2026-01-01T10:00:00+00:00")
    mock_httpx_client.get.assert_awaited_once_with(link.get_api_path())


@pytest.mark.asyncio
async def test_get_with_link_is_not_supported_error(
    mocker: MockerFixture,
    mock_httpx_client: AsyncMockType,
    github_client: GitHubAPIClient,
) -> None:
    """Проверяет ошибку неподдерживаемой ссылки."""
    response = mocker.Mock()
    response.status_code = 200
    response.json.return_value = {}
    mock_httpx_client.get.return_value = response

    with pytest.raises(LinkIsNotSupportedError) as exc_info:
        await github_client.get(link)

    assert exc_info.value.msg == f"Ссылка {link.url} не поддерживается"


@pytest.mark.asyncio
async def test_get_with_link_is_incorrect_error(
    mocker: MockerFixture,
    mock_httpx_client: AsyncMockType,
    github_client: GitHubAPIClient,
) -> None:
    """Проверяет ошибку некорректной ссылки."""
    response = mocker.Mock()
    response.status_code = 404
    response.json.return_value = {}
    mock_httpx_client.get.return_value = response

    with pytest.raises(LinkIsIncorrectError) as exc_info:
        await github_client.get(link)

    assert exc_info.value.msg == f"Ссылка {link.url} не существует"


@pytest.mark.asyncio
@pytest.mark.parametrize("status_code", [403, 500])
async def test_get_with_integration_error(
    mocker: MockerFixture,
    mock_httpx_client: AsyncMockType,
    github_client: GitHubAPIClient,
    status_code: int,
) -> None:
    """Проверяет ошибку интеграции при неуспешных статус кодах."""
    response = mocker.Mock()
    response.status_code = status_code
    response.json.return_value = {}
    mock_httpx_client.get.return_value = response

    with pytest.raises(IntegrationError):
        await github_client.get(link)


@pytest.mark.asyncio
async def test_get_with_request_error(
    mock_httpx_client: AsyncMockType,
    github_client: GitHubAPIClient,
) -> None:
    """Проверяет обработку ошибки запроса к GitHub API."""
    mock_httpx_client.get.side_effect = httpx.RequestError("error")

    with pytest.raises(IntegrationError):
        await github_client.get(link)


@pytest.mark.asyncio
async def test_get_many(
    mocker: MockerFixture,
    github_client: GitHubAPIClient,
) -> None:
    """Проверяет получение результатов и ошибок для нескольких ссылок."""
    link2 = GitHubLink(
        url="https://github.com/octocat/Spoon-Knife", tags=[], filters=[]
    )
    success_result = mocker.Mock(link=link)

    get_mock = mocker.patch.object(github_client, "get")
    get_mock.side_effect = [success_result, IntegrationError("error")]

    results, errors = await github_client.get_many([link, link2])

    assert results == [success_result]
    assert link2.url in errors
    assert isinstance(errors[link2.url], IntegrationError)
