from datetime import UTC, datetime

import pytest
from pytest_mock import AsyncMockType, MockType

from application.dto.notification import LinkNotifyDTO, LinkPollResultDTO
from application.services.notification_builder import NotificationBuilderService
from domain.links.github import GitHubLink


@pytest.mark.asyncio
async def test_build(
    mock_chat_repository: AsyncMockType,
    mock_formatter_service: MockType,
    notification_builder_service: NotificationBuilderService,
) -> None:
    """Проверяет отправку уведомлений в bot service и сбор ошибок."""
    current_time = datetime(2026, 1, 1, tzinfo=UTC)

    link1 = GitHubLink(url="https://github.com/octocat/Hello-World")
    link2 = GitHubLink(url="https://github.com/octocat/Spoon-Knife")

    links = [
        LinkPollResultDTO(link=link1, last_updated_at=current_time),
        LinkPollResultDTO(link=link2, last_updated_at=current_time),
    ]

    mock_chat_repository.get_all_by_links.return_value = {
        link1.url: [1, 2],
        link2.url: [3],
    }
    mock_formatter_service.format.return_value = "Получено обновление по ссылке"

    notifications = await notification_builder_service.build(links=links)

    assert notifications == [
        LinkNotifyDTO(
            link_id=str(link1.id),
            url=link1.url,
            tg_chat_ids=[1, 2],
            description="Получено обновление по ссылке",
        ),
        LinkNotifyDTO(
            link_id=str(link2.id),
            url=link2.url,
            tg_chat_ids=[3],
            description="Получено обновление по ссылке",
        ),
    ]
