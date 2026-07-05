import httpx
import pytest
from pytest_mock import AsyncMockType, MockerFixture

from application.dto.notification import NotifyEventDTO
from application.dto.request_context import RequestContextDTO
from errors.application import IntegrationError
from infrastructure.clients.bot.rest import RestBotClient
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
    mocker: MockerFixture,
    mock_httpx_client: AsyncMockType,
    rest_bot_client: RestBotClient,
    context: RequestContextDTO,
) -> None:
    """Проверяет успешную отправку обновления в bot service."""
    response = mocker.Mock()
    response.status_code = 200
    mock_httpx_client.post.return_value = response

    await rest_bot_client.send_link_update(notify_dto=notify_dto, context=context)

    mock_httpx_client.post.assert_awaited_once_with(
        "updates",
        headers={TRACE_HEADER_NAME: context.trace_id},
        json={
            "id": notify_dto.link_id,
            "url": notify_dto.url,
            "description": notify_dto.description,
            "tgChatIds": notify_dto.tg_chat_ids,
        },
    )


@pytest.mark.asyncio
async def test_send_link_update_with_400_error(
    mocker: MockerFixture,
    mock_httpx_client: AsyncMockType,
    rest_bot_client: RestBotClient,
    context: RequestContextDTO,
) -> None:
    """Проверяет обработку 400 ответа от bot service."""
    response = mocker.Mock()
    response.status_code = 400
    response.json.return_value = {"description": "bad request"}
    mock_httpx_client.post.return_value = response

    with pytest.raises(IntegrationError):
        await rest_bot_client.send_link_update(notify_dto=notify_dto, context=context)


@pytest.mark.asyncio
async def test_send_link_update_with_unexpected_status_code(
    mocker: MockerFixture,
    mock_httpx_client: AsyncMockType,
    rest_bot_client: RestBotClient,
    context: RequestContextDTO,
) -> None:
    """Проверяет обработку непредвиденного status code."""
    response = mocker.Mock()
    response.status_code = 500
    response.json.return_value = {}
    mock_httpx_client.post.return_value = response

    with pytest.raises(IntegrationError) as exc_info:
        await rest_bot_client.send_link_update(notify_dto=notify_dto, context=context)

    assert exc_info.value.msg == "Непредвиденный статус код 500"


@pytest.mark.asyncio
async def test_send_link_update_with_request_error(
    mock_httpx_client: AsyncMockType,
    rest_bot_client: RestBotClient,
    context: RequestContextDTO,
) -> None:
    """Проверяет обработку ошибок запроса."""
    mock_httpx_client.post.side_effect = httpx.RequestError("error")

    with pytest.raises(IntegrationError):
        await rest_bot_client.send_link_update(notify_dto=notify_dto, context=context)
