import pytest

from application.dto.link import LinkDTO, LinkPollStateDTO
from errors.application import IntegrationError
from infrastructure.repositories.in_memory_storage import (
    chat_and_link_to_tags,
    registered_tags,
)
from infrastructure.repositories.link.in_memory import LinkInMemoryRepository
from infrastructure.repositories.tag.in_memory import TagInMemoryRepository


@pytest.mark.asyncio
async def test_add_many(tag_repository: TagInMemoryRepository) -> None:
    """Проверяет добавление тегов в in-memory реестр."""
    await tag_repository.add_many(["tag1", "tag2", "tag1"])

    assert registered_tags == {"tag1", "tag2"}


@pytest.mark.asyncio
async def test_get_by_chat_id_and_link_url_from_subscription(
    tag_repository: TagInMemoryRepository,
    link_repository: LinkInMemoryRepository,
    link_poll_state_dto: LinkPollStateDTO,
) -> None:
    """Проверяет получение тегов по подписке."""
    link_dto = LinkDTO(
        link=link_poll_state_dto.link,
        chat_id=1,
        tags=["tag1", "tag2"],
    )
    await link_repository.add(link_dto, link_poll_state_dto)

    tags = await tag_repository.get_by_chat_id_and_link_url(
        chat_id=1, link_url=link_dto.link.url
    )

    assert sorted(tags) == ["tag1", "tag2"]


@pytest.mark.asyncio
async def test_get_by_chat_id_and_link_url_from_legacy_mapping(
    tag_repository: TagInMemoryRepository,
) -> None:
    """Проверяет fallback на legacy структуру хранения тегов."""
    key = (1, "https://github.com/octocat/Hello-World")
    chat_and_link_to_tags[key] = {"tag_legacy_1", "tag_legacy_2"}

    tags = await tag_repository.get_by_chat_id_and_link_url(
        chat_id=1, link_url="https://github.com/octocat/Hello-World"
    )

    assert sorted(tags) == ["tag_legacy_1", "tag_legacy_2"]


@pytest.mark.asyncio
async def test_delete(
    tag_repository: TagInMemoryRepository,
    link_repository: LinkInMemoryRepository,
    link_poll_state_dto: LinkPollStateDTO,
) -> None:
    """Проверяет удаление тега из реестра и подписок."""
    await tag_repository.add_many(["tag1", "tag2"])
    link_dto = LinkDTO(
        link=link_poll_state_dto.link,
        chat_id=1,
        tags=["tag1", "tag2"],
    )
    await link_repository.add(link_dto, link_poll_state_dto)

    await tag_repository.delete("tag2")

    assert "tag2" not in registered_tags
    assert all("tag2" not in tags for tags in chat_and_link_to_tags.values())


@pytest.mark.asyncio
async def test_update(
    tag_repository: TagInMemoryRepository,
    link_repository: LinkInMemoryRepository,
    link_poll_state_dto: LinkPollStateDTO,
) -> None:
    """Проверяет переименование тега в реестре и связях подписки."""
    await tag_repository.add_many(["tag1"])
    link_dto = LinkDTO(
        link=link_poll_state_dto.link,
        chat_id=1,
        tags=["tag1"],
    )
    await link_repository.add(link_dto, link_poll_state_dto)

    await tag_repository.update("tag1", "tag_renamed")

    assert "tag1" not in registered_tags
    assert "tag_renamed" in registered_tags


@pytest.mark.asyncio
async def test_update_with_existing_new_tag_error(
    tag_repository: TagInMemoryRepository,
) -> None:
    """Проверяет ошибку при переименовании в уже существующий тег."""
    await tag_repository.add_many(["tag1", "tag2"])

    with pytest.raises(IntegrationError) as exc_info:
        await tag_repository.update("tag1", "tag2")

    assert exc_info.value.msg == "Тег tag2 уже существует"
