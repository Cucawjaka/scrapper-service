import grpc
import pytest
from pytest_mock import AsyncMockType, MockerFixture

import infrastructure.grpc.protos.bot_service.bot_service_pb2 as pb2
from application.dto.notification import NotifyEventDTO
from application.dto.request_context import RequestContextDTO
from errors.application import IntegrationError
from infrastructure.clients.bot.grpc import GRPCBotClient
from infrastructure.enums.api_error_codes import ApiErrorCode
from infrastructure.schemas.schemas import ApiErrorResponse
from logger_config import TRACE_HEADER_NAME

notify_dto = NotifyEventDTO(
    event_id=1,
    link_id="1",
    url="https://github.com/octocat/Hello-World",
    tg_chat_ids=[1, 2],
    author="test",
)


@pytest.mark.asyncio
async def test_send_link_update(
    mock_bot_grpc_client: AsyncMockType,
    grpc_bot_client: GRPCBotClient,
    context: RequestContextDTO,
) -> None:
    """Проверяет успешную отправку обновления в bot service по grpc."""
    await grpc_bot_client.send_link_update(notify_dto=notify_dto, context=context)

    mock_bot_grpc_client.ProcessUpdate.assert_awaited_once_with(
        pb2.LinkUpdate(
            id=notify_dto.link_id,
            url=notify_dto.url,
            description=notify_dto.description,
            tg_chat_ids=notify_dto.tg_chat_ids,
        ),
        metadata=((TRACE_HEADER_NAME.lower(), context.trace_id),),
    )


@pytest.mark.asyncio
async def test_send_link_update_with_invalid_argument(
    mocker: MockerFixture,
    mock_bot_grpc_client: AsyncMockType,
    grpc_bot_client: GRPCBotClient,
    context: RequestContextDTO,
) -> None:
    """Проверяет обработку INVALID_ARGUMENT с details."""
    details = ApiErrorResponse(
        description="Некорректный запрос",
        code=ApiErrorCode.VALIDATION_ERROR.value,
        exception_name="ValidationError",
        exception_message="test",
        stacktrace=[],
    ).model_dump_json(by_alias=True)

    mock_bot_grpc_client.ProcessUpdate.side_effect = grpc.aio.AioRpcError(
        grpc.StatusCode.INVALID_ARGUMENT,
        mocker.Mock(),
        mocker.Mock(),
        details,
        None,
    )

    with pytest.raises(IntegrationError):
        await grpc_bot_client.send_link_update(notify_dto=notify_dto, context=context)


@pytest.mark.asyncio
async def test_send_link_update_with_invalid_argument_and_empty_details(
    mocker: MockerFixture,
    mock_bot_grpc_client: AsyncMockType,
    grpc_bot_client: GRPCBotClient,
    context: RequestContextDTO,
) -> None:
    """Проверяет обработку INVALID_ARGUMENT без details."""
    mock_bot_grpc_client.ProcessUpdate.side_effect = grpc.aio.AioRpcError(
        grpc.StatusCode.INVALID_ARGUMENT,
        mocker.Mock(),
        mocker.Mock(),
        None,
        None,
    )

    with pytest.raises(IntegrationError) as exc_info:
        await grpc_bot_client.send_link_update(notify_dto=notify_dto, context=context)

    assert exc_info.value.msg == "Непредвиденная ошибка от Scrapper"


@pytest.mark.asyncio
async def test_send_link_update_with_unexpected_error(
    mocker: MockerFixture,
    mock_bot_grpc_client: AsyncMockType,
    grpc_bot_client: GRPCBotClient,
    context: RequestContextDTO,
) -> None:
    """Проверяет обработку непредвиденной grpc ошибки."""
    mock_bot_grpc_client.ProcessUpdate.side_effect = grpc.aio.AioRpcError(
        grpc.StatusCode.INTERNAL,
        mocker.Mock(),
        mocker.Mock(),
        "error",
        None,
    )

    with pytest.raises(IntegrationError):
        await grpc_bot_client.send_link_update(notify_dto=notify_dto, context=context)
