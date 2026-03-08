import uuid

import pytest
from fastapi import Request
from pytest_mock import MockerFixture

from infrastructure.rest_server.middlewares.log import log_middleware
from logger_config import TRACE_HEADER_NAME


@pytest.mark.asyncio
async def test_log_middleware_with_trace_id_in_request(
    mocker: MockerFixture,
) -> None:
    """Проверяет выполнение логирования в middleware."""
    result = mocker.Mock(spec=Request)
    result.headers = {}

    call_next = mocker.AsyncMock(return_value=result)
    request = mocker.Mock(spec=Request)

    request.headers = {
        TRACE_HEADER_NAME: str(uuid.UUID("12345678-1234-5678-1234-567812345678"))
    }

    mocker.patch("infrastructure.rest_server.middlewares.log.clear_contextvars")
    bind_contextvars_mock = mocker.patch(
        "infrastructure.rest_server.middlewares.log.bind_contextvars"
    )
    mocker.patch(
        "infrastructure.rest_server.middlewares.log.monotonic",
        side_effect=[10.0, 10.25],
    )
    logger_info_mock = mocker.patch(
        "infrastructure.rest_server.middlewares.log.logger.info"
    )

    result = await log_middleware(request, call_next)

    assert request.state.trace_id == "12345678-1234-5678-1234-567812345678"
    bind_contextvars_mock.assert_called_once_with(
        service_name="scrapper-service",
        trace_id="12345678-1234-5678-1234-567812345678",
    )
    call_next.assert_awaited_once_with(request)
    logger_info_mock.assert_called_once_with(
        "Ответ отправлен",
        duration=250,
    )
    assert result.headers[TRACE_HEADER_NAME] == "12345678-1234-5678-1234-567812345678"


@pytest.mark.asyncio
async def test_log_middleware_without_trace_id_in_request(
    mocker: MockerFixture,
) -> None:
    """Проверяет выполнение логирования, если с запросом не пришел trace_id."""
    result = mocker.Mock(spec=Request)
    result.headers = {}

    call_next = mocker.AsyncMock(return_value=result)
    request = mocker.Mock(spec=Request)

    request.headers = {}

    mock_uuid = str(uuid.UUID("12345678-1234-5678-1234-567812345678"))

    mocker.patch(
        "infrastructure.rest_server.middlewares.log.uuid4",
        return_value=mock_uuid,
    )
    mocker.patch("infrastructure.rest_server.middlewares.log.clear_contextvars")
    bind_contextvars_mock = mocker.patch(
        "infrastructure.rest_server.middlewares.log.bind_contextvars"
    )
    mocker.patch(
        "infrastructure.rest_server.middlewares.log.monotonic",
        side_effect=[10.0, 10.25],
    )
    logger_info_mock = mocker.patch(
        "infrastructure.rest_server.middlewares.log.logger.info"
    )

    result = await log_middleware(request, call_next)

    assert request.state.trace_id == str(mock_uuid)
    bind_contextvars_mock.assert_called_once_with(
        service_name="scrapper-service",
        trace_id=str(mock_uuid),
    )
    call_next.assert_awaited_once_with(request)
    logger_info_mock.assert_called_once_with(
        "Ответ отправлен",
        duration=250,
    )
