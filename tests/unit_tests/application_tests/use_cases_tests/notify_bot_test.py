from typing import Any

import pytest
from pytest_mock import AsyncMockType, MockerFixture

from application.dto.notification_outbox import NotificationOutboxDTO
from application.dto.request_context import RequestContextDTO
from application.use_cases.notify_bot import NotifyBotUseCase


@pytest.mark.asyncio
async def test_execute_without_notifications(
    mocker: MockerFixture,
    notify_bot_use_case: NotifyBotUseCase,
    mock_notification_outbox_repository: AsyncMockType,
    context: RequestContextDTO,
) -> None:
    """Проверяет завершение без отправки при отсутствии сообщений."""
    logger_info_mock = mocker.patch("application.use_cases.notify_bot.logger.info")

    mock_notification_outbox_repository.get_notifications_to_send.return_value = []

    await notify_bot_use_case.execute(context=context)

    logger_info_mock.assert_called_once_with(
        "Нет сообщений для отправки в bot service",
        trace_id=context.trace_id,
    )


@pytest.mark.asyncio
async def test_execute(
    mocker: MockerFixture,
    notify_bot_use_case: NotifyBotUseCase,
    mock_notification_outbox_repository: AsyncMockType,
    mock_bot_client: AsyncMockType,
    context: RequestContextDTO,
) -> None:
    """Проверяет отправку сообщений и обработку ошибок."""
    logger_info_mock = mocker.patch("application.use_cases.notify_bot.logger.info")
    logger_warning_mock = mocker.patch(
        "application.use_cases.notify_bot.logger.warning"
    )
    logger_exception_mock = mocker.patch(
        "application.use_cases.notify_bot.logger.exception"
    )

    payload1: dict[str, Any] = {
        "link_id": "1",
        "url": "https://github.com/octocat/Hello-World",
        "tg_chat_ids": [1, 2],
        "description": "message 1",
        "author": "test1",
    }
    payload2: dict[str, Any] = {
        "link_id": "2",
        "url": "https://github.com/octocat/Spoon-Knife",
        "tg_chat_ids": [3],
        "description": "message 2",
        "author": "test2",
    }

    notifications = [
        NotificationOutboxDTO(
            id=1,
            payload=payload1,
            is_processed=False,
        ),
        NotificationOutboxDTO(
            id=2,
            payload=payload2,
            is_processed=False,
        ),
    ]

    mock_notification_outbox_repository.get_notifications_to_send.return_value = (
        notifications
    )
    mock_bot_client.send_link_update.side_effect = [None, RuntimeError("send error")]

    await notify_bot_use_case.execute(context=context)

    mock_notification_outbox_repository.mark_as_processed.assert_awaited_once_with([1])

    logger_exception_mock.assert_called_once_with(
        "Ошибка при отправке сообщения в bot service",
        trace_id=context.trace_id,
        outbox_id=2,
        payload=payload2,
        error="send error",
    )
    logger_warning_mock.assert_called_once_with(
        "Ошибки при отправке сообщений в bot service",
        trace_id=context.trace_id,
        batch_size=10,
        sent_count=1,
        errors_count=1,
    )
    logger_info_mock.assert_any_call(
        "Сообщения успешно отправлены в bot service",
        trace_id=context.trace_id,
        sent_count=1,
    )
