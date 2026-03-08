from datetime import UTC, datetime

import pytest

from application.dto.link import LinkPollStateDTO, LinkToDeleteDTO, LinkToSaveDTO
from application.dto.notification import LinkPollResultDTO
from domain.links.github import GitHubLink
from errors.application import LinkDoesNotExistError, LinkIsAlreadyTrackedError
from infrastructure.repositories.in_memory_storage import (
    chat_to_links,
    link_to_chats,
    links,
    poll_state,
)
from infrastructure.repositories.link.in_memory import LinkInMemoryRepository


@pytest.mark.asyncio
async def test_add(
    link_repository: LinkInMemoryRepository, link_to_save: LinkToSaveDTO
) -> None:
    """Проверяет успешное сохранение ссылки."""
    await link_repository.add(link_to_save)

    assert links[link_to_save.link.url] is link_to_save.link
    assert chat_to_links[1] == {link_to_save.link.url}
    assert link_to_chats[link_to_save.link.url] == {1}
    assert poll_state[link_to_save.link.url] == link_to_save.poll_state


@pytest.mark.asyncio
async def test_add_with_link_is_already_tracked_error(
    link_repository: LinkInMemoryRepository,
    link_to_save: LinkToSaveDTO,
) -> None:
    """Проверяет ошибку при повторном отслеживании ссылки для чата."""
    await link_repository.add(link_to_save)

    with pytest.raises(LinkIsAlreadyTrackedError) as exc_info:
        await link_repository.add(link_to_save)

    assert (
        exc_info.value.msg
        == "Ссылка https://github.com/octocat/Hello-World уже отслеживается для чата 1"
    )


@pytest.mark.asyncio
async def test_get_all_by_chat_id(
    link_repository: LinkInMemoryRepository,
    link_to_save: LinkToSaveDTO,
) -> None:
    """Проверяет получение всех ссылок чата."""
    await link_repository.add(link_to_save)

    result = await link_repository.get_all_by_chat_id(chat_id=1)

    assert result == [link_to_save.link]


@pytest.mark.asyncio
async def test_untrack_with_not_last_chat(
    link_repository: LinkInMemoryRepository,
    github_link: GitHubLink,
) -> None:
    """Проверяет удаление связи ссылки с одним чатом."""
    current_time = datetime(2026, 1, 1, tzinfo=UTC)

    await link_repository.add(
        LinkToSaveDTO(
            link=github_link,
            chat_id=1,
            poll_state=LinkPollStateDTO.default_poll_state(current_time),
        )
    )
    await link_repository.add(
        LinkToSaveDTO(
            link=github_link,
            chat_id=2,
            poll_state=LinkPollStateDTO.default_poll_state(current_time),
        )
    )

    await link_repository.untrack(LinkToDeleteDTO(url=github_link.url, chat_id=1))

    assert chat_to_links[1] == set()
    assert link_to_chats[github_link.url] == {2}
    assert github_link.url in poll_state


@pytest.mark.asyncio
async def test_untrack_with_last_chat(
    link_repository: LinkInMemoryRepository,
    link_to_save: LinkToSaveDTO,
) -> None:
    """Проверяет удаление ссылки из всех хранилищ при последнем чате."""
    await link_repository.add(link_to_save)

    result = await link_repository.untrack(
        LinkToDeleteDTO(url=link_to_save.link.url, chat_id=1)
    )

    assert result is link_to_save.link
    assert link_to_save.link.url not in links
    assert link_to_save.link.url not in link_to_chats
    assert link_to_save.link.url not in poll_state


@pytest.mark.asyncio
async def test_untrack_with_link_does_not_exist_error(
    link_repository: LinkInMemoryRepository,
) -> None:
    """Проверяет ошибку при удалении неотслеживаемой ссылки."""
    with pytest.raises(LinkDoesNotExistError) as exc_info:
        await link_repository.untrack(
            LinkToDeleteDTO(url="https://github.com/octocat/Hello-World", chat_id=1)
        )

    assert (
        exc_info.value.msg
        == "Ссылка https://github.com/octocat/Hello-World не отслеживается для чата 1"
    )


@pytest.mark.asyncio
async def test_delete(
    link_repository: LinkInMemoryRepository,
    github_link: GitHubLink,
) -> None:
    """Проверяет удаление ссылки для всех чатов."""
    current_time = datetime(2026, 1, 1, tzinfo=UTC)

    await link_repository.add(
        LinkToSaveDTO(
            link=github_link,
            chat_id=1,
            poll_state=LinkPollStateDTO.default_poll_state(current_time),
        )
    )
    await link_repository.add(
        LinkToSaveDTO(
            link=github_link,
            chat_id=2,
            poll_state=LinkPollStateDTO.default_poll_state(current_time),
        )
    )

    await link_repository.delete(github_link)

    assert github_link.url not in links
    assert github_link.url not in link_to_chats
    assert github_link.url not in poll_state
    assert github_link.url not in chat_to_links[1]
    assert github_link.url not in chat_to_links[2]


@pytest.mark.asyncio
async def test_delete_with_link_does_not_exist_error(
    link_repository: LinkInMemoryRepository,
    github_link: GitHubLink,
) -> None:
    """Проверяет ошибку при удалении несуществующей ссылки."""
    with pytest.raises(LinkDoesNotExistError) as exc_info:
        await link_repository.delete(github_link)

    assert (
        exc_info.value.msg
        == "Ссылка https://github.com/octocat/Hello-World не отслеживается"
    )


@pytest.mark.asyncio
async def test_get_links_to_poll(
    link_repository: LinkInMemoryRepository,
) -> None:
    """Проверяет получение ссылок, готовых к опросу."""
    current_time = datetime(2026, 1, 2, tzinfo=UTC)

    link1 = GitHubLink(
        url="https://github.com/octocat/Hello-World", tags=[], filters=[]
    )
    link2 = GitHubLink(
        url="https://github.com/octocat/Spoon-Knife", tags=[], filters=[]
    )

    await link_repository.add(
        LinkToSaveDTO(
            link=link1,
            chat_id=1,
            poll_state=LinkPollStateDTO(
                last_updated_at=current_time,
                last_polled_at=current_time,
                next_poll_at=current_time,
                polls_without_update=0,
            ),
        )
    )
    await link_repository.add(
        LinkToSaveDTO(
            link=link2,
            chat_id=1,
            poll_state=LinkPollStateDTO(
                last_updated_at=current_time,
                last_polled_at=current_time,
                next_poll_at=current_time.replace(day=3),
                polls_without_update=0,
            ),
        )
    )

    result = await link_repository.get_links_to_poll(
        current_time=current_time, batch_size=1
    )

    assert result == [link1]


@pytest.mark.asyncio
async def test_update_poll_states(
    link_repository: LinkInMemoryRepository,
    link_to_save: LinkToSaveDTO,
) -> None:
    """Проверяет обновление состояния опроса ссылок."""
    current_time = datetime(2026, 1, 2, tzinfo=UTC)
    new_updated_at = datetime(2026, 1, 3, tzinfo=UTC)

    await link_repository.add(link_to_save)

    await link_repository.update_poll_states(
        links=[
            LinkPollResultDTO(link=link_to_save.link, last_updated_at=new_updated_at)
        ],
        current_time=current_time,
    )

    assert poll_state[link_to_save.link.url].last_polled_at == current_time
    assert poll_state[link_to_save.link.url].last_updated_at == new_updated_at


@pytest.mark.asyncio
async def test_update_faiiled_poll_states(
    link_repository: LinkInMemoryRepository,
    link_to_save: LinkToSaveDTO,
) -> None:
    """Проверяет обновление состояния опроса для ссылок с ошибками."""
    current_time = datetime(2026, 1, 2, tzinfo=UTC)

    await link_repository.add(link_to_save)
    previous_last_updated = poll_state[link_to_save.link.url].last_updated_at

    await link_repository.update_faiiled_poll_states(
        errors={link_to_save.link.url: RuntimeError("error")},
        current_time=current_time,
    )

    assert poll_state[link_to_save.link.url].last_polled_at == current_time
    assert poll_state[link_to_save.link.url].last_updated_at == previous_last_updated
