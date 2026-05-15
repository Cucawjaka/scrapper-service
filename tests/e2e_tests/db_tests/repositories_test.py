from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from application.dto.link import LinkDTO, LinkPollStateDTO, LinkToDeleteDTO
from application.dto.notification import LinkNotifyDTO
from application.dto.notification_outbox import NotificationOutboxDTO
from application.factories.poll_state_factory import LinkPollStateFactory
from application.interfaces.repositories.chat import IChatRepository
from application.interfaces.repositories.link import ILinkRepository
from application.interfaces.repositories.notification_outbox import (
    INotificationOutboxRepository,
)
from application.interfaces.repositories.tag import ITagRepository
from config import PollingConfig
from domain.links.github import GitHubLink
from errors.application import (
    ChatDoesNotExistError,
    ChatIsAlreadyRegisterError,
    LinkDoesNotExistError,
    LinkIsAlreadyTrackedError,
)

chat_id = 1
tags = ["tag1", "tag2", "tag3"]
link = GitHubLink(
    id_=UUID("12345678-9012-3456-7890-123456789012"),
    url="https://github.com/octocat/Hello-World",
)
link_dto = LinkDTO(
    link=link,
    tags=tags,
    chat_id=chat_id,
)


@pytest.fixture
def payloads() -> list[LinkNotifyDTO]:
    """Создает список payload для тестов."""
    payload1 = LinkNotifyDTO(
        link_id="1",
        url="https://github.com/octocat/Hello-World",
        tg_chat_ids=[1, 2],
        description="message 1",
        author="test1",
    )

    payload2 = LinkNotifyDTO(
        link_id="2",
        url="https://github.com/octocat/Spoon-Knife",
        tg_chat_ids=[3],
        description="message 2",
        author="test2",
    )
    return [payload1, payload2]


@pytest.fixture
def link_poll_state_factory() -> LinkPollStateFactory:
    """Создает фабрику состояний опроса ссылок с конфигурацией для тестов."""
    config = PollingConfig(batch_size=10, lease_time=timedelta(minutes=5))
    return LinkPollStateFactory(config=config)


@pytest.mark.db_test
@pytest.mark.parametrize("access_type", ["orm", "sql"], indirect=True)
@pytest.mark.asyncio
async def test_add(
    chat_repository: IChatRepository,
) -> None:
    """Проверяет сохранение чата в бд."""
    await chat_repository.add(chat_id=1)

    assert await chat_repository.ensure_exists(1)


@pytest.mark.db_test
@pytest.mark.parametrize("access_type", ["orm", "sql"], indirect=True)
@pytest.mark.asyncio
async def test_add_with_error(
    chat_repository: IChatRepository,
) -> None:
    """Проверяет ошибку при повторном сохранении чата в бд."""
    await chat_repository.add(chat_id=1)
    with pytest.raises(ChatIsAlreadyRegisterError):
        await chat_repository.add(chat_id=1)


@pytest.mark.db_test
@pytest.mark.parametrize("access_type", ["orm", "sql"], indirect=True)
@pytest.mark.asyncio
async def test_delete(
    chat_repository: IChatRepository,
) -> None:
    """Проверяет сохранение чата в бд."""
    await chat_repository.add(chat_id=1)
    await chat_repository.delete(chat_id=1)

    assert not await chat_repository.ensure_exists(1)


@pytest.mark.db_test
@pytest.mark.parametrize("access_type", ["orm", "sql"], indirect=True)
@pytest.mark.asyncio
async def test_delete_with_error(
    chat_repository: IChatRepository,
) -> None:
    """Проверяет ошибку при попытке удаления несуществующего чата."""
    with pytest.raises(ChatDoesNotExistError):
        await chat_repository.delete(chat_id=1)


@pytest.mark.db_test
@pytest.mark.parametrize("access_type", ["orm", "sql"], indirect=True)
@pytest.mark.asyncio
async def test_get_all_by_links(
    chat_repository: IChatRepository,
    link_repository: ILinkRepository,
    tag_repository: ITagRepository,
    link_poll_state_factory: LinkPollStateFactory,
) -> None:
    """Проверяет поиск чатов по url ссылки."""
    poll_state = link_poll_state_factory.default_poll_state(link=link)

    await chat_repository.add(chat_id=chat_id)
    await tag_repository.add_many(tags=tags)
    await link_repository.add(link=link_dto, poll_state=poll_state)

    assert await chat_repository.get_all_by_links(link_urls=[link.url]) == {
        link.url: [chat_id]
    }


@pytest.mark.db_test
@pytest.mark.parametrize("access_type", ["orm", "sql"], indirect=True)
@pytest.mark.asyncio
async def test_delete_and_update_tag(
    chat_repository: IChatRepository,
    link_repository: ILinkRepository,
    tag_repository: ITagRepository,
    link_poll_state_factory: LinkPollStateFactory,
) -> None:
    """Проверяет корректное добавление и поиск подписки."""
    poll_state = link_poll_state_factory.default_poll_state(link=link)
    await chat_repository.add(chat_id=chat_id)
    await tag_repository.add_many(tags=tags)
    await link_repository.add(link=link_dto, poll_state=poll_state)

    await tag_repository.delete("tag3")
    await tag_repository.update("tag1", "tag4")

    tags_from_db = await tag_repository.get_by_chat_id_and_link_url(
        chat_id=chat_id,
        link_url=link.url,
    )
    assert sorted(tags_from_db) == ["tag2", "tag4"]


@pytest.mark.db_test
@pytest.mark.parametrize("access_type", ["orm", "sql"], indirect=True)
@pytest.mark.asyncio
async def test_add_subscription(
    chat_repository: IChatRepository,
    link_repository: ILinkRepository,
    tag_repository: ITagRepository,
    link_poll_state_factory: LinkPollStateFactory,
) -> None:
    """Проверяет корректное добавление и поиск подписки и тегов."""
    poll_state = link_poll_state_factory.default_poll_state(link=link)
    await chat_repository.add(chat_id=chat_id)
    await tag_repository.add_many(tags=tags)

    await link_repository.add(link=link_dto, poll_state=poll_state)

    links_from_db = await link_repository.get_all_by_chat_id(chat_id)
    assert len(links_from_db) == 1
    assert links_from_db[0].chat_id == link_dto.chat_id
    assert links_from_db[0].link.url == link_dto.link.url
    assert links_from_db[0].link.id == link_dto.link.id
    assert sorted(links_from_db[0].tags) == sorted(link_dto.tags)


@pytest.mark.db_test
@pytest.mark.parametrize("access_type", ["orm", "sql"], indirect=True)
@pytest.mark.asyncio
async def test_add_subscription_with_error(
    chat_repository: IChatRepository,
    link_repository: ILinkRepository,
    tag_repository: ITagRepository,
    link_poll_state_factory: LinkPollStateFactory,
) -> None:
    """Проверяет возникновение ошибки при повторном добавлении подписки."""
    poll_state = link_poll_state_factory.default_poll_state(link=link)
    await chat_repository.add(chat_id=chat_id)
    await tag_repository.add_many(tags=tags)

    await link_repository.add(link=link_dto, poll_state=poll_state)
    with pytest.raises(LinkIsAlreadyTrackedError):
        await link_repository.add(link=link_dto, poll_state=poll_state)


@pytest.mark.db_test
@pytest.mark.parametrize("access_type", ["orm", "sql"], indirect=True)
@pytest.mark.asyncio
async def test_untrack(
    chat_repository: IChatRepository,
    link_repository: ILinkRepository,
    tag_repository: ITagRepository,
    link_poll_state_factory: LinkPollStateFactory,
) -> None:
    """Проверяет корректное удаление подписки."""
    poll_state = link_poll_state_factory.default_poll_state(link=link)
    await chat_repository.add(chat_id=chat_id)
    await tag_repository.add_many(tags=tags)
    await link_repository.add(link=link_dto, poll_state=poll_state)

    link_to_delete = LinkToDeleteDTO(chat_id=chat_id, url=link.url)

    await link_repository.untrack(link=link_to_delete)

    assert await link_repository.get_all_by_chat_id(1) == []


@pytest.mark.db_test
@pytest.mark.parametrize("access_type", ["orm", "sql"], indirect=True)
@pytest.mark.asyncio
async def test_untrack_with_error(
    link_repository: ILinkRepository,
) -> None:
    """Проверяет ошибку при попытке удаления несуществующей подписки."""
    link_to_delete = LinkToDeleteDTO(chat_id=chat_id, url=link.url)

    with pytest.raises(LinkDoesNotExistError):
        await link_repository.untrack(link=link_to_delete)


@pytest.mark.db_test
@pytest.mark.parametrize("access_type", ["orm", "sql"], indirect=True)
@pytest.mark.asyncio
async def test_update_poll_states(
    chat_repository: IChatRepository,
    link_repository: ILinkRepository,
    tag_repository: ITagRepository,
    link_poll_state_factory: LinkPollStateFactory,
) -> None:
    """Проверяет корректное обновление состояний опроса ссылок и их получение."""
    base_time = datetime.now(tz=UTC)
    links = [
        GitHubLink(
            id_=UUID("11111111-1111-1111-1111-111111111111"),
            url="https://github.com/test/repo-1",
        ),
        GitHubLink(
            id_=UUID("22222222-2222-2222-2222-222222222222"),
            url="https://github.com/test/repo-2",
        ),
        GitHubLink(
            id_=UUID("33333333-3333-3333-3333-333333333333"),
            url="https://github.com/test/repo-3",
        ),
    ]

    await chat_repository.add(chat_id=chat_id)
    await tag_repository.add_many(tags=tags)

    for link_ in links:
        await link_repository.add(
            link=LinkDTO(link=link_, tags=tags, chat_id=chat_id),
            poll_state=link_poll_state_factory.default_poll_state(
                link=link_, current_time=base_time - timedelta(hours=2)
            ),
        )

    updated_poll_states = [
        LinkPollStateDTO(
            link=links[0],
            last_updated_at=base_time - timedelta(minutes=30),
            last_polled_at=base_time - timedelta(minutes=10),
            next_poll_at=base_time - timedelta(minutes=2),
            polls_without_update=1,
        ),
        LinkPollStateDTO(
            link=links[1],
            last_updated_at=base_time - timedelta(minutes=20),
            last_polled_at=base_time - timedelta(minutes=8),
            next_poll_at=base_time - timedelta(minutes=1),
            polls_without_update=2,
        ),
        LinkPollStateDTO(
            link=links[2],
            last_updated_at=base_time - timedelta(minutes=10),
            last_polled_at=base_time - timedelta(minutes=5),
            next_poll_at=base_time,
            polls_without_update=3,
        ),
    ]

    await link_repository.update_poll_states(updated_poll_states)

    links_to_poll = await link_repository.get_links_to_poll(
        current_time=base_time, batch_size=10
    )
    actual_states_by_url = {link_.url: state for link_, state in links_to_poll.items()}

    assert len(actual_states_by_url) == 3  # noqa: PLR2004
    for expected_state in updated_poll_states:
        actual_state = actual_states_by_url[expected_state.link.url]
        assert actual_state.last_updated_at == expected_state.last_updated_at
        assert actual_state.last_polled_at == expected_state.last_polled_at
        assert actual_state.next_poll_at == expected_state.next_poll_at
        assert actual_state.polls_without_update == expected_state.polls_without_update


@pytest.mark.db_test
@pytest.mark.parametrize("access_type", ["orm", "sql"], indirect=True)
@pytest.mark.asyncio
async def test_get_links_to_poll(
    chat_repository: IChatRepository,
    link_repository: ILinkRepository,
    tag_repository: ITagRepository,
) -> None:
    """Проверяет получение ссылок для опроса с учетом batch_size и lease."""
    base_time = datetime.now(tz=UTC)
    links = [
        GitHubLink(
            id_=UUID("11111111-1111-1111-1111-111111111111"),
            url="https://github.com/test/repo-1",
        ),
        GitHubLink(
            id_=UUID("22222222-2222-2222-2222-222222222222"),
            url="https://github.com/test/repo-2",
        ),
        GitHubLink(
            id_=UUID("33333333-3333-3333-3333-333333333333"),
            url="https://github.com/test/repo-3",
        ),
    ]

    poll_states = [
        LinkPollStateDTO(
            link=links[0],
            last_updated_at=base_time - timedelta(hours=2),
            last_polled_at=base_time - timedelta(hours=1),
            next_poll_at=base_time - timedelta(minutes=3),
            polls_without_update=0,
        ),
        LinkPollStateDTO(
            link=links[1],
            last_updated_at=base_time - timedelta(hours=2),
            last_polled_at=base_time - timedelta(hours=1),
            next_poll_at=base_time - timedelta(minutes=2),
            polls_without_update=1,
        ),
        LinkPollStateDTO(
            link=links[2],
            last_updated_at=base_time - timedelta(hours=2),
            last_polled_at=base_time - timedelta(hours=1),
            next_poll_at=base_time + timedelta(hours=5),
            polls_without_update=2,
        ),
    ]

    await chat_repository.add(chat_id=chat_id)
    await tag_repository.add_many(tags=tags)

    for link_, state in zip(links, poll_states, strict=False):
        await link_repository.add(
            link=LinkDTO(link=link_, tags=tags, chat_id=chat_id),
            poll_state=state,
        )

    first_batch = await link_repository.get_links_to_poll(
        current_time=base_time, batch_size=2
    )
    first_batch_urls = {link_.url for link_ in first_batch}

    assert first_batch_urls == {links[0].url, links[1].url}

    second_batch = await link_repository.get_links_to_poll(
        current_time=base_time, batch_size=3
    )
    assert second_batch == {}


@pytest.mark.db_test
@pytest.mark.asyncio
async def test_schema_after_migrations(
    session: AsyncSession,
) -> None:
    """Проверяет наличие основных таблиц после применения миграций."""
    result = await session.execute(
        text(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
              AND table_type = 'BASE TABLE'
            """
        )
    )
    existing_tables = {row[0] for row in result.fetchall()}
    expected_tables = {"chats", "links", "subscriptions", "tags", "link_tags"}
    assert expected_tables <= existing_tables


@pytest.mark.db_test
@pytest.mark.parametrize("access_type", ["orm", "sql"], indirect=True)
@pytest.mark.asyncio
async def test_add_notifications(
    notification_outbox_repository: INotificationOutboxRepository,
    payloads: list[LinkNotifyDTO],
) -> None:
    """Проверяет сохранение уведомлений в outbox."""
    await notification_outbox_repository.add(payloads)

    result = await notification_outbox_repository.get_notifications_to_send()

    assert result[0].payload == payloads[0].to_dict()
    assert result[0].is_processed is False
    assert result[1].payload == payloads[1].to_dict()
    assert result[1].is_processed is False


@pytest.mark.db_test
@pytest.mark.parametrize("access_type", ["orm", "sql"], indirect=True)
@pytest.mark.asyncio
async def test_get_notifications_to_send(
    notification_outbox_repository: INotificationOutboxRepository,
    payloads: list[LinkNotifyDTO],
) -> None:
    """Проверяет получение батча необработанных уведомлений."""
    payload3 = LinkNotifyDTO(
        link_id="3",
        url="https://github.com/octocat/test-repo",
        tg_chat_ids=[4],
        description="message 3",
        author="test3",
    )
    payloads.append(payload3)

    await notification_outbox_repository.add(payloads)

    result = await notification_outbox_repository.get_notifications_to_send(
        batch_size=2
    )

    assert result[0].payload == payloads[0].to_dict()
    assert result[0].is_processed is False
    assert result[1].payload == payloads[1].to_dict()
    assert result[1].is_processed is False


@pytest.mark.db_test
@pytest.mark.parametrize("access_type", ["orm", "sql"], indirect=True)
@pytest.mark.asyncio
async def test_mark_as_processed(
    notification_outbox_repository: INotificationOutboxRepository,
    payloads: list[LinkNotifyDTO],
) -> None:
    """Проверяет пометку уведомлений как обработанных."""
    await notification_outbox_repository.add(payloads)

    created = await notification_outbox_repository.get_notifications_to_send()
    id1 = created[0].id
    id2 = created[1].id

    await notification_outbox_repository.mark_as_processed([id1])

    result = await notification_outbox_repository.get_notifications_to_send()

    assert result == [
        NotificationOutboxDTO(
            id=id2,
            payload=payloads[1].to_dict(),
            is_processed=False,
        )
    ]
