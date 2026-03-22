from datetime import UTC, datetime

import pytest

from application.dto.link import LinkDTO, LinkPollStateDTO
from domain.links.github import GitHubLink
from infrastructure.repositories.chat.in_memory import ChatInMemoryRepository
from infrastructure.repositories.in_memory_storage import (
    chat_and_link_to_tags,
    chat_to_links,
    chats,
    link_to_chats,
    links,
    poll_state,
    registered_tags,
)
from infrastructure.repositories.link.in_memory import LinkInMemoryRepository
from infrastructure.repositories.tag.in_memory import TagInMemoryRepository


@pytest.fixture(autouse=True)
def clear_in_memory_storage() -> None:
    """Очищает in-memory хранилище перед каждым тестом."""
    chats.clear()
    links.clear()
    chat_to_links.clear()
    link_to_chats.clear()
    poll_state.clear()
    chat_and_link_to_tags.clear()
    registered_tags.clear()


@pytest.fixture
def chat_repository() -> ChatInMemoryRepository:
    """Создает экземпляр ChatInMemoryRepository."""
    return ChatInMemoryRepository()


@pytest.fixture
def link_repository() -> LinkInMemoryRepository:
    """Создает экземпляр LinkInMemoryRepository."""
    return LinkInMemoryRepository()


@pytest.fixture
def tag_repository() -> TagInMemoryRepository:
    """Создает экземпляр TagInMemoryRepository."""
    return TagInMemoryRepository()


@pytest.fixture
def github_link() -> GitHubLink:
    """Создает экземпляр GitHubLink для тестов."""
    return GitHubLink(url="https://github.com/octocat/Hello-World")


@pytest.fixture
def link_to_save(github_link: GitHubLink) -> LinkDTO:
    """Создает LinkDTO для тестов."""
    return LinkDTO(
        link=github_link,
        chat_id=1,
        tags=[],
    )


@pytest.fixture
def link_poll_state_dto(github_link: GitHubLink) -> LinkPollStateDTO:
    """Создает LinkPollStateDTO для тестов."""
    return LinkPollStateDTO(
        link=github_link,
        last_updated_at=datetime(2026, 1, 1, tzinfo=UTC),
        last_polled_at=datetime(2026, 1, 1, tzinfo=UTC),
        next_poll_at=datetime(2026, 1, 1, tzinfo=UTC),
        polls_without_update=0,
    )
