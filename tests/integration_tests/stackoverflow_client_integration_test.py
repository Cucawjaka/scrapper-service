import time
from datetime import UTC, datetime

import pytest
from pytest_httpserver import HTTPServer
from werkzeug import Request, Response

from application.dto.poll import StackoverflowAPIContentDTO, StackoverflowEventType
from domain.links.stackoverflow import StackoverflowLink
from errors.application import IntegrationError
from errors.infrastructure import RetryableHTTPError
from infrastructure.clients.api.protected_http_client import ProtectedHTTPClient
from infrastructure.clients.api.stackoverflow import (
    FROMDATE_PARAM_NAME,
    ITEMS_FIELD_NAME,
    LAST_UPDATED_FIELD_NAME,
    TODATE_PARAM_NAME,
    StackoverflowAPIClient,
)


def _slow_response_handler(request: Request) -> Response:  # noqa: ARG001
    time.sleep(0.5)
    return Response("OK", status=200)


@pytest.fixture
def link() -> StackoverflowLink:
    """Возвращает тестовую ссылку для stackoverflow.com."""
    return StackoverflowLink(url="https://stackoverflow.com/questions/123456")


@pytest.mark.asyncio
async def test_get(
    mock_api_server: HTTPServer,
    stackoverflow_api_client: StackoverflowAPIClient,
    link: StackoverflowLink,
) -> None:
    """Проверяет успешное получение информации по StackOverflow ссылке."""
    mock_api_server.expect_request(
        f"/stackoverflow/{link.get_api_path()}",
        method="GET",
    ).respond_with_json(
        {
            ITEMS_FIELD_NAME: [
                {
                    "title": "How to test async code?",
                    LAST_UPDATED_FIELD_NAME: 1767261600,
                }
            ]
        },
        status=200,
    )

    result = await stackoverflow_api_client.get(link)

    assert result.link == link
    assert result.title == "How to test async code?"
    assert result.last_updated_at == datetime(2026, 1, 1, 10, 0, tzinfo=UTC)


@pytest.mark.asyncio
async def test_get_comments(
    mock_api_server: HTTPServer,
    stackoverflow_api_client: StackoverflowAPIClient,
    link: StackoverflowLink,
) -> None:
    """Проверяет успешное получение комментариев по StackOverflow ссылке."""
    fromdate = datetime(2026, 1, 1, 10, 0, tzinfo=UTC)
    todate = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)

    mock_api_server.expect_request(
        f"/stackoverflow/{link.get_comments_api_path()}",
        method="GET",
        query_string={
            FROMDATE_PARAM_NAME: str(int(fromdate.timestamp())),
            TODATE_PARAM_NAME: str(int(todate.timestamp())),
            "filter": "!SyjNqbwGU2NWZ260WW",
        },
    ).respond_with_json(
        {
            ITEMS_FIELD_NAME: [
                {
                    "owner": {"display_name": "alice"},
                    "creation_date": 1767263400,
                    "body": "This is a test comment",
                }
            ]
        },
        status=200,
    )

    result = await stackoverflow_api_client.get_comments(
        link,
        fromdate=fromdate,
        todate=todate,
    )

    assert result == (
        StackoverflowAPIContentDTO(
            type=StackoverflowEventType.COMMENT,
            username="alice",
            created_at=datetime(2026, 1, 1, 10, 30, tzinfo=UTC),
            preview="This is a test comment",
        ),
    )


@pytest.mark.asyncio
async def test_get_answers(
    mock_api_server: HTTPServer,
    stackoverflow_api_client: StackoverflowAPIClient,
    link: StackoverflowLink,
) -> None:
    """Проверяет успешное получение ответов по StackOverflow ссылке."""
    fromdate = datetime(2026, 1, 1, 10, 0, tzinfo=UTC)
    todate = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)

    mock_api_server.expect_request(
        f"/stackoverflow/{link.get_answers_api_path()}",
        method="GET",
        query_string={
            FROMDATE_PARAM_NAME: str(int(fromdate.timestamp())),
            TODATE_PARAM_NAME: str(int(todate.timestamp())),
            "filter": "!SyjNqbwGU2NWZ2A*pD",
        },
    ).respond_with_json(
        {
            ITEMS_FIELD_NAME: [
                {
                    "owner": {"display_name": "bob"},
                    "creation_date": 1767265200,
                    "body": "This is a test answer",
                }
            ]
        },
        status=200,
    )

    result = await stackoverflow_api_client.get_answers(
        link,
        fromdate=fromdate,
        todate=todate,
    )

    assert result == (
        StackoverflowAPIContentDTO(
            type=StackoverflowEventType.ANSWER,
            username="bob",
            created_at=datetime(2026, 1, 1, 11, 0, tzinfo=UTC),
            preview="This is a test answer",
        ),
    )


@pytest.mark.asyncio
async def test_with_500_status_code(
    mock_api_server: HTTPServer,
    stackoverflow_api_client: StackoverflowAPIClient,
    link: StackoverflowLink,
) -> None:
    """Проверяет обработку недоступности сервера."""
    mock_api_server.expect_request(
        f"/stackoverflow/{link.get_api_path()}",
        method="GET",
    ).respond_with_data(
        "Internal error",
        status=500,
        content_type="text/plain",
    )

    with pytest.raises(IntegrationError) as exc_info:
        await stackoverflow_api_client.get(link)

    assert exc_info.value.msg == (
        "Превышено количество попыток запросов к API stackoverflow.com"
    )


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
        (502, "Throttle Error"),
        (503, "Temporarily unavailable"),
    ],
)
async def test_with_4xx_status_code(
    mock_api_server: HTTPServer,
    stackoverflow_api_client: StackoverflowAPIClient,
    link: StackoverflowLink,
    status_code: int,
    expected_msg: str,
) -> None:
    """Проверяет обработку клиентских и ожидаемых серверных ошибок StackOverflow API."""
    mock_api_server.expect_request(
        f"/stackoverflow/{link.get_api_path()}",
        method="GET",
    ).respond_with_data(
        "error",
        status=status_code,
        content_type="text/plain",
    )

    with pytest.raises(IntegrationError) as exc_info:
        await stackoverflow_api_client.get(link)

    assert exc_info.value.msg == expected_msg


@pytest.mark.asyncio
async def test_get_comments_with_preview_truncation(
    mock_api_server: HTTPServer,
    stackoverflow_api_client: StackoverflowAPIClient,
    link: StackoverflowLink,
) -> None:
    """Проверяет обрезание preview до 200 символов для комментариев."""
    fromdate = datetime(2026, 1, 1, 10, 0, tzinfo=UTC)
    todate = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
    long_preview = "a" * 250

    mock_api_server.expect_request(
        f"/stackoverflow/{link.get_comments_api_path()}",
        method="GET",
        query_string={
            FROMDATE_PARAM_NAME: str(int(fromdate.timestamp())),
            TODATE_PARAM_NAME: str(int(todate.timestamp())),
            "filter": "!SyjNqbwGU2NWZ260WW",
        },
    ).respond_with_json(
        {
            ITEMS_FIELD_NAME: [
                {
                    "owner": {"display_name": "alice"},
                    "creation_date": 1767263400,
                    "body": long_preview,
                }
            ]
        },
        status=200,
    )

    result = await stackoverflow_api_client.get_comments(
        link,
        fromdate=fromdate,
        todate=todate,
    )

    assert result[0].preview == long_preview[:200]
    assert len(result[0].preview) == 200  # noqa: PLR2004


@pytest.mark.asyncio
async def test_get_answers_with_preview_truncation(
    mock_api_server: HTTPServer,
    stackoverflow_api_client: StackoverflowAPIClient,
    link: StackoverflowLink,
) -> None:
    """Проверяет обрезание preview до 200 символов для ответов."""
    fromdate = datetime(2026, 1, 1, 10, 0, tzinfo=UTC)
    todate = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
    long_preview = "b" * 250

    mock_api_server.expect_request(
        f"/stackoverflow/{link.get_answers_api_path()}",
        method="GET",
        query_string={
            FROMDATE_PARAM_NAME: str(int(fromdate.timestamp())),
            TODATE_PARAM_NAME: str(int(todate.timestamp())),
            "filter": "!SyjNqbwGU2NWZ2A*pD",
        },
    ).respond_with_json(
        {
            ITEMS_FIELD_NAME: [
                {
                    "owner": {"display_name": "bob"},
                    "creation_date": 1767265200,
                    "body": long_preview,
                }
            ]
        },
        status=200,
    )

    result = await stackoverflow_api_client.get_answers(
        link,
        fromdate=fromdate,
        todate=todate,
    )

    assert result[0].preview == long_preview[:200]
    assert len(result[0].preview) == 200  # noqa: PLR2004


@pytest.mark.asyncio
async def test_timeout(
    mock_api_server: HTTPServer, stackoverflow_retryable_client: ProtectedHTTPClient
) -> None:
    """Проверяет ошибку при превышении времени ошидания."""
    mock_api_server.expect_request("/stackoverflow/slow").respond_with_handler(
        _slow_response_handler
    )

    started_at = time.monotonic()

    with pytest.raises(RetryableHTTPError, match="Превышено время ожидания"):
        await stackoverflow_retryable_client.send_request(
            method="GET",
            path="/slow",
        )

    elapsed = time.monotonic() - started_at

    assert elapsed < 0.5  # noqa: PLR2004
