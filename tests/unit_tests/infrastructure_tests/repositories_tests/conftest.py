from datetime import UTC, datetime

import pytest

from application.dto.link import LinkPollStateDTO, LinkToSaveDTO
from domain.links.github import GitHubLink
from infrastructure.repositories.chat.in_memory import ChatInMemoryRepository
from infrastructure.repositories.in_memory_storage import (
    chat_to_links,
    chats,
    link_to_chats,
    links,
    poll_state,
)
from infrastructure.repositories.link.in_memory import LinkInMemoryRepository


@pytest.fixture(autouse=True)
def clear_in_memory_storage() -> None:
    """Очищает in-memory хранилище перед каждым тестом."""
    chats.clear()
    links.clear()
    chat_to_links.clear()
    link_to_chats.clear()
    poll_state.clear()


@pytest.fixture
def chat_repository() -> ChatInMemoryRepository:
    """Создает экземпляр ChatInMemoryRepository."""
    return ChatInMemoryRepository()


@pytest.fixture
def link_repository() -> LinkInMemoryRepository:
    """Создает экземпляр LinkInMemoryRepository."""
    return LinkInMemoryRepository()


@pytest.fixture
def github_link() -> GitHubLink:
    """Создает экземпляр GitHubLink для тестов."""
    return GitHubLink(
        url="https://github.com/octocat/Hello-World", tags=["work"], filters=[]
    )


@pytest.fixture
def link_to_save(github_link: GitHubLink) -> LinkToSaveDTO:
    """Создает LinkToSaveDTO для тестов."""
    return LinkToSaveDTO(
        link=github_link,
        chat_id=1,
        poll_state=LinkPollStateDTO.default_poll_state(
            current_time=datetime(2026, 1, 1, tzinfo=UTC)
        ),
    )
