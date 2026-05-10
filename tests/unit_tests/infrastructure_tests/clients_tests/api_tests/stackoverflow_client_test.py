from datetime import UTC, datetime

import pytest
from pytest_mock import AsyncMockType, MockerFixture

from application.dto.poll import StackoverflowAPIContentDTO, StackoverflowEventType
from domain.links.stackoverflow import StackoverflowLink
from errors.application import IntegrationError, LinkIsNotSupportedError
from errors.infrastructure import RetryableHTTPError
from infrastructure.clients.api.stackoverflow import (
    ITEMS_FIELD_NAME,
    LAST_UPDATED_FIELD_NAME,
    StackoverflowAPIClient,
)

link = StackoverflowLink(
    url="https://stackoverflow.com/questions/12345/question-title",
)


@pytest.mark.asyncio
async def test_get(
    mocker: MockerFixture,
    mock_protected_client: AsyncMockType,
    stackoverflow_client: StackoverflowAPIClient,
) -> None:
    """Проверяет успешное получение информации по Stack Overflow ссылке."""
    response = mocker.Mock()
    response.status_code = 200
    response.json.return_value = {
        ITEMS_FIELD_NAME: [{LAST_UPDATED_FIELD_NAME: 1735725600}]
    }
    mock_protected_client.send_request.return_value = response

    result = await stackoverflow_client.get(link)

    assert result.link == link
    assert result.last_updated_at == datetime.fromtimestamp(1735725600, UTC)
    mock_protected_client.send_request.assert_awaited_once_with(
        method="GET", path=link.get_api_path()
    )


@pytest.mark.asyncio
async def test_get_with_link_is_not_supported_error(
    mocker: MockerFixture,
    mock_protected_client: AsyncMockType,
    stackoverflow_client: StackoverflowAPIClient,
) -> None:
    """Проверяет ошибку неподдерживаемой ссылки."""
    response = mocker.Mock()
    response.status_code = 200
    response.json.return_value = {}
    mock_protected_client.send_request.return_value = response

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
    mock_protected_client: AsyncMockType,
    stackoverflow_client: StackoverflowAPIClient,
    status_code: int,
    expected_msg: str,
) -> None:
    """Проверяет ошибку интеграции при неуспешных статус кодах."""
    response = mocker.Mock()
    response.status_code = status_code
    response.json.return_value = {}
    mock_protected_client.send_request.return_value = response

    with pytest.raises(IntegrationError) as exc_info:
        await stackoverflow_client.get(link)

    assert exc_info.value.msg == expected_msg


@pytest.mark.asyncio
async def test_get_with_request_error(
    mock_protected_client: AsyncMockType,
    stackoverflow_client: StackoverflowAPIClient,
) -> None:
    """Проверяет обработку ошибки запроса к Stack Overflow API."""
    mock_protected_client.send_request.side_effect = RetryableHTTPError("error")

    with pytest.raises(IntegrationError):
        await stackoverflow_client.get(link)


@pytest.mark.asyncio
async def test_get_comments(
    mocker: MockerFixture,
    mock_protected_client: AsyncMockType,
    stackoverflow_client: StackoverflowAPIClient,
) -> None:
    """Проверяет успешное получение комментариев от Stackoverflow."""
    fromdate = datetime(2026, 1, 1, 10, 0, tzinfo=UTC)
    todate = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)

    response = mocker.Mock()
    response.status_code = 200
    response.json.return_value = {
        ITEMS_FIELD_NAME: [
            {
                "owner": {"display_name": "alice"},
                "creation_date": 1767265200,
                "body": "Use separate outbox worker",
            },
        ]
    }
    mock_protected_client.send_request.return_value = response

    result = await stackoverflow_client.get_comments(
        link,
        fromdate=fromdate,
        todate=todate,
    )

    assert result == (
        StackoverflowAPIContentDTO(
            type=StackoverflowEventType.COMMENT,
            username="alice",
            created_at=datetime.fromtimestamp(1767265200, UTC),
            preview="Use separate outbox worker",
        ),
    )


@pytest.mark.asyncio
async def test_get_answers(
    mocker: MockerFixture,
    mock_protected_client: AsyncMockType,
    stackoverflow_client: StackoverflowAPIClient,
) -> None:
    """Проверяет успешное получение ответов по Stack Overflow ссылке."""
    fromdate = datetime(2026, 1, 1, 10, 0, tzinfo=UTC)
    todate = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)

    response = mocker.Mock()
    response.status_code = 200
    response.json.return_value = {
        ITEMS_FIELD_NAME: [
            {
                "owner": {"display_name": "alice"},
                "creation_date": 1767265200,
                "body": "Use separate outbox worker",
            },
        ]
    }
    mock_protected_client.send_request.return_value = response

    result = await stackoverflow_client.get_answers(
        link,
        fromdate=fromdate,
        todate=todate,
    )

    assert result == (
        StackoverflowAPIContentDTO(
            type=StackoverflowEventType.ANSWER,
            username="alice",
            created_at=datetime.fromtimestamp(1767265200, UTC),
            preview="Use separate outbox worker",
        ),
    )
