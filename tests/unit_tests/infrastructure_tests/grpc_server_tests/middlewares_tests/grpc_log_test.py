import uuid

import grpc
import pytest
from google.protobuf.message import Message
from pytest_mock import MockerFixture

from infrastructure.grpc_server.middlewares.log import LoggingAioInterceptor
from logger_config import TRACE_HEADER_NAME


@pytest.mark.asyncio
async def test_intercept_service_with_none_handler(
    mocker: MockerFixture,
) -> None:
    """Проверяет возврат None, если continuation вернул None."""
    interceptor = LoggingAioInterceptor()
    continuation = mocker.AsyncMock(return_value=None)
    handler_call_details = mocker.Mock(spec=grpc.HandlerCallDetails)

    result = await interceptor.intercept_service(continuation, handler_call_details)

    assert result is None


@pytest.mark.asyncio
async def test_intercept_service_with_non_unary_handler(
    mocker: MockerFixture,
) -> None:
    """Проверяет возврат исходного handler, если unary_unary отсутствует."""
    interceptor = LoggingAioInterceptor()
    handler = mocker.Mock()
    handler.unary_unary = None

    continuation = mocker.AsyncMock(return_value=handler)
    handler_call_details = mocker.Mock(spec=grpc.HandlerCallDetails)

    result = await interceptor.intercept_service(continuation, handler_call_details)

    assert result is handler


@pytest.mark.asyncio
async def test_intercept_service_with_trace_id_in_metadata(
    mocker: MockerFixture,
) -> None:
    """Проверяет логирование запроса, если trace_id есть в metadata."""
    interceptor = LoggingAioInterceptor()
    request = mocker.Mock(spec=Message)
    context = mocker.Mock(spec=grpc.aio.ServicerContext)
    context.invocation_metadata.return_value = (
        (TRACE_HEADER_NAME.lower(), "trace-id-1"),
    )

    unary_handler = mocker.AsyncMock()
    handler = mocker.Mock()
    handler.unary_unary = unary_handler
    handler.request_deserializer = "deserializer"
    handler.response_serializer = "serializer"

    continuation = mocker.AsyncMock(return_value=handler)
    handler_call_details = mocker.Mock(spec=grpc.HandlerCallDetails)

    clear_contextvars_mock = mocker.patch(
        "infrastructure.grpc_server.middlewares.log.clear_contextvars"
    )
    bind_contextvars_mock = mocker.patch(
        "infrastructure.grpc_server.middlewares.log.bind_contextvars"
    )
    mocker.patch(
        "infrastructure.grpc_server.middlewares.log.monotonic",
        side_effect=[10.0, 10.25],
    )
    logger_info_mock = mocker.patch(
        "infrastructure.grpc_server.middlewares.log.logger.info"
    )
    handler_builder_mock = mocker.patch(
        "infrastructure.grpc_server.middlewares.log.grpc.unary_unary_rpc_method_handler",
    )

    await interceptor.intercept_service(continuation, handler_call_details)

    wrapper = handler_builder_mock.call_args.args[0]
    await wrapper(request, context)

    clear_contextvars_mock.assert_called_once()
    bind_contextvars_mock.assert_called_once_with(
        service_name="scrapper-service",
        trace_id="trace-id-1",
    )
    context.set_trailing_metadata.assert_called_once_with(
        ((TRACE_HEADER_NAME.lower(), "trace-id-1"),)
    )
    unary_handler.assert_awaited_once_with(request, context)
    logger_info_mock.assert_called_once_with("Ответ отправлен", duration=250)
    handler_builder_mock.assert_called_once_with(
        wrapper,
        request_deserializer="deserializer",
        response_serializer="serializer",
    )


@pytest.mark.asyncio
async def test_intercept_service_without_trace_id_in_metadata(
    mocker: MockerFixture,
) -> None:
    """Проверяет генерацию trace_id, если metadata не содержит его."""
    interceptor = LoggingAioInterceptor()
    request = mocker.Mock(spec=Message)
    context = mocker.Mock(spec=grpc.aio.ServicerContext)
    context.invocation_metadata.return_value = None

    unary_handler = mocker.AsyncMock(return_value="ok")
    handler = mocker.Mock()
    handler.unary_unary = unary_handler
    handler.request_deserializer = "deserializer"
    handler.response_serializer = "serializer"

    continuation = mocker.AsyncMock(return_value=handler)
    handler_call_details = mocker.Mock(spec=grpc.HandlerCallDetails)

    generated_trace_id = str(uuid.UUID("12345678-1234-5678-1234-567812345678"))

    mocker.patch(
        "infrastructure.grpc_server.middlewares.log.uuid4",
        return_value=generated_trace_id,
    )
    bind_contextvars_mock = mocker.patch(
        "infrastructure.grpc_server.middlewares.log.bind_contextvars"
    )
    handler_builder_mock = mocker.patch(
        "infrastructure.grpc_server.middlewares.log.grpc.unary_unary_rpc_method_handler",
        return_value="wrapped-handler",
    )

    await interceptor.intercept_service(continuation, handler_call_details)

    wrapper = handler_builder_mock.call_args.args[0]
    await wrapper(request, context)

    bind_contextvars_mock.assert_called_once_with(
        service_name="scrapper-service",
        trace_id=generated_trace_id,
    )
    context.set_trailing_metadata.assert_called_once_with(
        ((TRACE_HEADER_NAME.lower(), generated_trace_id),)
    )
