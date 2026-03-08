from datetime import UTC, datetime

import pytest
from pytest_mock import AsyncMockType, MockerFixture

from application.dto.notification import LinkNotifyDTO, LinkPollResultDTO
from application.dto.request_context import RequestContextDTO
from application.services.notification import NotificationService
from domain.links.github import GitHubLink
from errors.application import LinkDoesNotExistError


@pytest.mark.asyncio
async def test_notify_bot_service(
    mock_chat_repository: AsyncMockType,
    mock_bot_client: AsyncMockType,
    notification_service: NotificationService,
    context: RequestContextDTO,
) -> None:
    """Проверяет отправку уведомлений в bot service и сбор ошибок."""
    current_time = datetime(2026, 1, 1, tzinfo=UTC)

    link1 = GitHubLink(
        url="https://github.com/octocat/Hello-World", tags=[], filters=[]
    )
    link2 = GitHubLink(
        url="https://github.com/octocat/Spoon-Knife", tags=[], filters=[]
    )

    links = [
        LinkPollResultDTO(link=link1, last_updated_at=current_time),
        LinkPollResultDTO(link=link2, last_updated_at=current_time),
    ]

    mock_chat_repository.get_all_by_link.side_effect = [[1, 2], [3]]
    mock_bot_client.send_link_update.side_effect = [None, RuntimeError("error")]

    errors = await notification_service.notify_bot_service(links=links, context=context)

    assert link2.url in errors
    assert isinstance(errors[link2.url], RuntimeError)

    mock_chat_repository.get_all_by_link.assert_any_await(link1.url)
    mock_chat_repository.get_all_by_link.assert_any_await(link2.url)

    mock_bot_client.send_link_update.assert_any_await(
        notify_dto=LinkNotifyDTO(link_id=link1.id, url=link1.url, tg_chat_ids=[1, 2]),
        context=context,
    )
    mock_bot_client.send_link_update.assert_any_await(
        notify_dto=LinkNotifyDTO(link_id=link2.id, url=link2.url, tg_chat_ids=[3]),
        context=context,
    )


@pytest.mark.asyncio
async def test_notify_bot_service_with_link_does_not_exist_error(
    mocker: MockerFixture,
    mock_chat_repository: AsyncMockType,
    mock_bot_client: AsyncMockType,
    notification_service: NotificationService,
    context: RequestContextDTO,
) -> None:
    """Проверяет обработку LinkDoesNotExistError при получении чатов."""
    current_time = datetime(2026, 1, 1, tzinfo=UTC)

    link1 = GitHubLink(
        url="https://github.com/octocat/Hello-World", tags=[], filters=[]
    )
    link2 = GitHubLink(
        url="https://github.com/octocat/Spoon-Knife", tags=[], filters=[]
    )

    links = [
        LinkPollResultDTO(link=link1, last_updated_at=current_time),
        LinkPollResultDTO(link=link2, last_updated_at=current_time),
    ]

    logger_exception_mock = mocker.patch(
        "application.services.notification.logger.exception"
    )

    mock_chat_repository.get_all_by_link.side_effect = [
        [1],
        LinkDoesNotExistError("error"),
    ]

    errors = await notification_service.notify_bot_service(links=links, context=context)

    assert errors == {}

    mock_bot_client.send_link_update.assert_awaited_once_with(
        notify_dto=LinkNotifyDTO(link_id=link1.id, url=link1.url, tg_chat_ids=[1]),
        context=context,
    )
    logger_exception_mock.assert_called_once()
