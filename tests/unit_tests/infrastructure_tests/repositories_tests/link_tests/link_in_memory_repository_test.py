from datetime import UTC, datetime, timedelta

import pytest

from application.dto.link import LinkDTO, LinkPollStateDTO, LinkToDeleteDTO
from domain.links.github import GitHubLink
from errors.application import LinkIsAlreadyTrackedError
from infrastructure.repositories.in_memory_storage import (
    chat_to_links,
    link_to_chats,
    links,
    poll_state,
)
from infrastructure.repositories.link.in_memory import LinkInMemoryRepository


@pytest.mark.asyncio
async def test_add(
    link_repository: LinkInMemoryRepository,
    link_to_save: LinkDTO,
    link_poll_state_dto: LinkPollStateDTO,
) -> None:
    """Проверяет успешное сохранение ссылки."""
    await link_repository.add(link_to_save, link_poll_state_dto)

    assert links[link_to_save.link.url] is link_to_save.link
    assert chat_to_links[1] == {link_to_save.link.url}
    assert link_to_chats[link_to_save.link.url] == {1}
    assert link_to_save.link.url in poll_state


@pytest.mark.asyncio
async def test_add_with_link_is_already_tracked_error(
    link_repository: LinkInMemoryRepository,
    link_to_save: LinkDTO,
    link_poll_state_dto: LinkPollStateDTO,
) -> None:
    """Проверяет ошибку при повторном отслеживании ссылки для чата."""
    await link_repository.add(link_to_save, link_poll_state_dto)

    with pytest.raises(LinkIsAlreadyTrackedError) as exc_info:
        await link_repository.add(link_to_save, link_poll_state_dto)

    assert (
        exc_info.value.msg
        == "Ссылка https://github.com/octocat/Hello-World уже отслеживается для чата 1"
    )


@pytest.mark.asyncio
async def test_get_all_by_chat_id(
    link_repository: LinkInMemoryRepository,
    link_to_save: LinkDTO,
    link_poll_state_dto: LinkPollStateDTO,
) -> None:
    """Проверяет получение всех ссылок чата."""
    await link_repository.add(link_to_save, link_poll_state_dto)

    result = await link_repository.get_all_by_chat_id(chat_id=1)

    assert result == [link_to_save]


@pytest.mark.asyncio
async def test_untrack(
    link_repository: LinkInMemoryRepository,
    github_link: GitHubLink,
    link_poll_state_dto: LinkPollStateDTO,
) -> None:
    """Проверяет удаление связи ссылки с одним чатом."""
    await link_repository.add(
        LinkDTO(link=github_link, chat_id=1, tags=[]), link_poll_state_dto
    )
    await link_repository.add(
        LinkDTO(link=github_link, chat_id=2, tags=[]), link_poll_state_dto
    )

    await link_repository.untrack(LinkToDeleteDTO(url=github_link.url, chat_id=1))

    assert chat_to_links[1] == set()
    assert link_to_chats[github_link.url] == {2}
    assert github_link.url in poll_state


@pytest.mark.asyncio
async def test_get_links_to_poll(
    link_repository: LinkInMemoryRepository,
) -> None:
    """Проверяет получение ссылок, готовых к опросу."""
    current_time = datetime(2026, 1, 2, tzinfo=UTC)

    link1 = GitHubLink(url="https://github.com/octocat/Hello-World")
    link2 = GitHubLink(url="https://github.com/octocat/Spoon-Knife")

    link1_poll_state = LinkPollStateDTO(
        link=link1,
        last_updated_at=current_time - timedelta(hours=1),
        last_polled_at=current_time - timedelta(hours=1),
        next_poll_at=current_time - timedelta(minutes=1),
        polls_without_update=0,
    )
    link2_poll_state = LinkPollStateDTO(
        link=link2,
        last_updated_at=current_time - timedelta(hours=1),
        last_polled_at=current_time - timedelta(hours=1),
        next_poll_at=current_time + timedelta(hours=1),
        polls_without_update=0,
    )

    await link_repository.add(
        LinkDTO(link=link1, chat_id=1, tags=[]),
        poll_state=link1_poll_state,
    )
    await link_repository.add(
        LinkDTO(
            link=link2,
            chat_id=1,
            tags=[],
        ),
        poll_state=link2_poll_state,
    )

    result = await link_repository.get_links_to_poll(
        current_time=current_time, batch_size=1
    )

    assert list(result.keys()) == [link1]
    assert result[link1] == link1_poll_state


@pytest.mark.asyncio
async def test_update_poll_states(
    link_repository: LinkInMemoryRepository,
    link_to_save: LinkDTO,
    link_poll_state_dto: LinkPollStateDTO,
) -> None:
    """Проверяет обновление состояния опроса ссылок."""
    current_time = datetime(2026, 1, 2, tzinfo=UTC)
    new_updated_at = datetime(2026, 1, 3, tzinfo=UTC)
    new_next_poll_at = current_time + timedelta(minutes=30)

    await link_repository.add(link_to_save, link_poll_state_dto)

    new_state = LinkPollStateDTO(
        link=link_to_save.link,
        last_updated_at=new_updated_at,
        last_polled_at=current_time,
        next_poll_at=new_next_poll_at,
        polls_without_update=1,
    )
    await link_repository.update_poll_states(
        links=[new_state],
    )

    assert poll_state[link_to_save.link.url] == new_state
    assert poll_state[link_to_save.link.url].last_updated_at == new_updated_at


@pytest.mark.asyncio
async def test_untrack_last_subscription_keeps_link_and_poll_state(
    link_repository: LinkInMemoryRepository,
    link_to_save: LinkDTO,
    link_poll_state_dto: LinkPollStateDTO,
) -> None:
    """Проверяет, что при последней отписке ссылка и poll_state сохраняются."""
    await link_repository.add(link_to_save, link_poll_state_dto)

    result = await link_repository.untrack(
        LinkToDeleteDTO(url=link_to_save.link.url, chat_id=link_to_save.chat_id)
    )

    assert result == link_to_save
    assert link_to_save.link.url in links
    assert link_to_save.link.url in poll_state
