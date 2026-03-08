from datetime import UTC, datetime

import httpx
import pytest
from pytest_mock import AsyncMockType, MockerFixture

from domain.links.stackoverflow import StackoverflowLink
from errors.application import IntegrationError, LinkIsNotSupportedError
from infrastructure.clients.api.stackoverflow import (
    ITEMS_FIELD_NAME,
    LAST_UPDATED_FIELD_NAME,
    StackoverflowAPIClient,
)

link = StackoverflowLink(
    url="https://stackoverflow.com/questions/12345/question-title",
    tags=[],
    filters=[],
)


@pytest.mark.asyncio
async def test_get(
    mocker: MockerFixture,
    mock_httpx_client: AsyncMockType,
    stackoverflow_client: StackoverflowAPIClient,
) -> None:
    """Проверяет успешное получение информации по Stack Overflow ссылке."""
    response = mocker.Mock()
    response.status_code = 200
    response.json.return_value = {
        ITEMS_FIELD_NAME: [{LAST_UPDATED_FIELD_NAME: 1735725600}]
    }
    mock_httpx_client.get.return_value = response

    result = await stackoverflow_client.get(link)

    assert result.link == link
    assert result.last_updated_at == datetime.fromtimestamp(1735725600, UTC)
    mock_httpx_client.get.assert_awaited_once_with(link.get_api_path())


@pytest.mark.asyncio
async def test_get_with_link_is_not_supported_error(
    mocker: MockerFixture,
    mock_httpx_client: AsyncMockType,
    stackoverflow_client: StackoverflowAPIClient,
) -> None:
    """Проверяет ошибку неподдерживаемой ссылки."""
    response = mocker.Mock()
    response.status_code = 200
    response.json.return_value = {}
    mock_httpx_client.get.return_value = response

    with pytest.raises(LinkIsNotSupportedError) as exc_info:
        await stackoverflow_client.get(link)

    assert exc_info.value.msg == f"Ссылка {link.url} не поддерживается"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status_code", "expected_msg"),
    [
        (400, "Bad parameter"),
        (401, "Access token required"),
        (402, "Invalid access token"),
        (403, "Access denied"),
        (404, "No method"),
        (405, "Key required"),
        (406, "Access token compromised"),
        (407, "Write failed"),
        (409, "Duplicate request"),
        (500, "Internal error"),
        (502, "Throttle Error"),
        (503, "Temporarily unavailable"),
        (777, "Непредвиденный статус код 777"),
    ],
)
async def test_get_with_integration_error(
    mocker: MockerFixture,
    mock_httpx_client: AsyncMockType,
    stackoverflow_client: StackoverflowAPIClient,
    status_code: int,
    expected_msg: str,
) -> None:
    """Проверяет ошибку интеграции при неуспешных статус кодах."""
    response = mocker.Mock()
    response.status_code = status_code
    response.json.return_value = {}
    mock_httpx_client.get.return_value = response

    with pytest.raises(IntegrationError) as exc_info:
        await stackoverflow_client.get(link)

    assert exc_info.value.msg == expected_msg


@pytest.mark.asyncio
async def test_get_with_request_error(
    mock_httpx_client: AsyncMockType,
    stackoverflow_client: StackoverflowAPIClient,
) -> None:
    """Проверяет обработку ошибки запроса к Stack Overflow API."""
    mock_httpx_client.get.side_effect = httpx.RequestError("error")

    with pytest.raises(IntegrationError):
        await stackoverflow_client.get(link)


@pytest.mark.asyncio
async def test_get_many(
    mocker: MockerFixture,
    stackoverflow_client: StackoverflowAPIClient,
) -> None:
    """Проверяет получение результатов и ошибок для нескольких ссылок."""
    link2 = StackoverflowLink(
        url="https://stackoverflow.com/questions/67890/example",
        tags=[],
        filters=[],
    )
    success_result = mocker.Mock(link=link)

    get_mock = mocker.patch.object(stackoverflow_client, "get")
    get_mock.side_effect = [success_result, IntegrationError("error")]

    results, errors = await stackoverflow_client.get_many([link, link2])

    assert results == [success_result]
    assert link2.url in errors
    assert isinstance(errors[link2.url], IntegrationError)
