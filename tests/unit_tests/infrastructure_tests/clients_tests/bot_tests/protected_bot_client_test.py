import pytest
from pytest_mock import MockerFixture

from errors.application import IntegrationError
from infrastructure.clients.bot.protected import ProtectedBotClient


@pytest.mark.asyncio
async def test_fallback_transport(mocker: MockerFixture) -> None:
    """Проверяет обработку падения основного транспорта."""
    http_client = mocker.AsyncMock()
    kafka_client = mocker.AsyncMock()

    http_client.send_link_update.side_effect = IntegrationError(msg="error")

    logger_mock = mocker.patch("infrastructure.clients.bot.protected.logger.warning")

    bot_client = ProtectedBotClient(
        main_client=http_client, fallback_client=kafka_client
    )

    context_mock = mocker.Mock()
    context_mock.trace_id = "test"

    await bot_client.send_link_update(notify_dto=mocker.Mock(), context=context_mock)

    http_client.send_link_update.assert_awaited_once()
    kafka_client.send_link_update.assert_awaited_once()

    logger_mock.assert_called_once_with(
        "Главный клиент отправки уведомлений недоступен, используется fallback",
        error="error",
        trace_id="test",
    )
