import pytest

from application.dto.notification import LinkNotifyDTO
from application.dto.notification_outbox import NotificationOutboxDTO
from infrastructure.repositories.in_memory_storage import outbox_messages
from infrastructure.repositories.notification_outbox.in_memory import (
    NotificationOutboxInMemoryRepository,
)


@pytest.mark.asyncio
async def test_add(
    notification_outbox_repository: NotificationOutboxInMemoryRepository,
) -> None:
    """Проверяет успешное сохранение уведомлений в outbox."""
    payloads = [
        LinkNotifyDTO(
            link_id="1",
            url="https://github.com/octocat/Hello-World",
            tg_chat_ids=[1, 2],
            description="message 1",
            author="test1",
        ),
        LinkNotifyDTO(
            link_id="2",
            url="https://github.com/octocat/Spoon-Knife",
            tg_chat_ids=[3],
            description="message 2",
            author="test2",
        ),
    ]

    await notification_outbox_repository.add(payloads)

    assert outbox_messages[1] == NotificationOutboxDTO(
        id=1,
        payload={
            "link_id": "1",
            "url": "https://github.com/octocat/Hello-World",
            "tg_chat_ids": [1, 2],
            "description": "message 1",
            "author": "test1",
        },
        is_processed=False,
    )
    assert outbox_messages[2] == NotificationOutboxDTO(
        id=2,
        payload={
            "link_id": "2",
            "url": "https://github.com/octocat/Spoon-Knife",
            "tg_chat_ids": [3],
            "description": "message 2",
            "author": "test2",
        },
        is_processed=False,
    )


@pytest.mark.asyncio
async def test_get_notifications_to_send(
    notification_outbox_repository: NotificationOutboxInMemoryRepository,
) -> None:
    """Проверяет получение необработанных уведомлений."""
    payloads = [
        LinkNotifyDTO(
            link_id="1",
            url="https://github.com/octocat/Hello-World",
            tg_chat_ids=[1],
            description="message 1",
            author="test1",
        ),
        LinkNotifyDTO(
            link_id="2",
            url="https://github.com/octocat/Spoon-Knife",
            tg_chat_ids=[2],
            description="message 2",
            author="test2",
        ),
    ]

    await notification_outbox_repository.add(payloads)

    result = await notification_outbox_repository.get_notifications_to_send()

    assert result == [
        NotificationOutboxDTO(
            id=1,
            payload={
                "link_id": "1",
                "url": "https://github.com/octocat/Hello-World",
                "tg_chat_ids": [1],
                "description": "message 1",
                "author": "test1",
            },
            is_processed=False,
        ),
        NotificationOutboxDTO(
            id=2,
            payload={
                "link_id": "2",
                "url": "https://github.com/octocat/Spoon-Knife",
                "tg_chat_ids": [2],
                "description": "message 2",
                "author": "test2",
            },
            is_processed=False,
        ),
    ]


@pytest.mark.asyncio
async def test_mark_as_processed(
    notification_outbox_repository: NotificationOutboxInMemoryRepository,
) -> None:
    """Проверяет пометку уведомлений как обработанных."""
    payloads = [
        LinkNotifyDTO(
            link_id="1",
            url="https://github.com/octocat/Hello-World",
            tg_chat_ids=[1],
            description="message 1",
            author="test1",
        ),
        LinkNotifyDTO(
            link_id="2",
            url="https://github.com/octocat/Spoon-Knife",
            tg_chat_ids=[2],
            description="message 2",
            author="test2",
        ),
    ]

    await notification_outbox_repository.add(payloads)
    await notification_outbox_repository.mark_as_processed([1])

    assert outbox_messages[1] == NotificationOutboxDTO(
        id=1,
        payload={
            "link_id": "1",
            "url": "https://github.com/octocat/Hello-World",
            "tg_chat_ids": [1],
            "description": "message 1",
            "author": "test1",
        },
        is_processed=True,
    )
    assert outbox_messages[2] == NotificationOutboxDTO(
        id=2,
        payload={
            "link_id": "2",
            "url": "https://github.com/octocat/Spoon-Knife",
            "tg_chat_ids": [2],
            "description": "message 2",
            "author": "test2",
        },
        is_processed=False,
    )
