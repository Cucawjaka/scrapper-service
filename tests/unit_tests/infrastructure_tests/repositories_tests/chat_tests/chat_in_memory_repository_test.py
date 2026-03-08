import uuid

import pytest
from pytest_mock import MockerFixture

from errors.application import (
    ChatDoesNotExistError,
    ChatIsAlreadyRegisterError,
    LinkDoesNotExistError,
)
from infrastructure.repositories.chat.in_memory import ChatInMemoryRepository
from infrastructure.repositories.in_memory_storage import (
    chat_to_links,
    chats,
    link_to_chats,
)


@pytest.mark.asyncio
async def test_add(
    mocker: MockerFixture,
    chat_repository: ChatInMemoryRepository,
) -> None:
    """Проверяет успешное сохранение чата."""
    mocker.patch(
        "infrastructure.repositories.chat.in_memory.uuid.uuid4",
        return_value=uuid.UUID("12345678-9012-3456-7890-123456789012"),
    )

    chat = await chat_repository.add(chat_id=1)

    assert chat.id == "12345678-9012-3456-7890-123456789012"
    assert chat.chat_id == 1


@pytest.mark.asyncio
async def test_add_with_chat_is_already_register_error(
    chat_repository: ChatInMemoryRepository,
) -> None:
    """Проверяет ошибку при повторной регистрации чата."""
    await chat_repository.add(chat_id=1)

    with pytest.raises(ChatIsAlreadyRegisterError) as exc_info:
        await chat_repository.add(chat_id=1)

    assert exc_info.value.msg == "Чат с id 1 уже существует"


@pytest.mark.asyncio
async def test_delete(chat_repository: ChatInMemoryRepository) -> None:
    """Проверяет успешное удаление чата и связей с ссылками."""
    await chat_repository.add(chat_id=1)

    chat_to_links[1] = {"https://github.com/octocat/Hello-World"}
    link_to_chats["https://github.com/octocat/Hello-World"] = {1, 2}

    await chat_repository.delete(chat_id=1)

    assert 1 not in chats
    assert 1 not in chat_to_links
    assert link_to_chats["https://github.com/octocat/Hello-World"] == {2}


@pytest.mark.asyncio
async def test_delete_with_chat_does_not_exist_error(
    chat_repository: ChatInMemoryRepository,
) -> None:
    """Проверяет ошибку при удалении несуществующего чата."""
    with pytest.raises(ChatDoesNotExistError) as exc_info:
        await chat_repository.delete(chat_id=1)

    assert exc_info.value.msg == "Чат с id 1 не существует"


@pytest.mark.asyncio
async def test_is_exists(chat_repository: ChatInMemoryRepository) -> None:
    """Проверяет существование чата."""
    await chat_repository.add(chat_id=1)

    assert await chat_repository.is_exists(chat_id=1)
    assert not await chat_repository.is_exists(chat_id=2)


@pytest.mark.asyncio
async def test_get_all_by_link(chat_repository: ChatInMemoryRepository) -> None:
    """Проверяет получение всех чатов, связанных со ссылкой."""
    await chat_repository.add(chat_id=1)
    await chat_repository.add(chat_id=2)

    link_to_chats["https://github.com/octocat/Hello-World"] = {1, 2}

    result = await chat_repository.get_all_by_link(
        "https://github.com/octocat/Hello-World"
    )

    assert set(result) == {1, 2}


@pytest.mark.asyncio
async def test_get_all_by_link_with_link_does_not_exist_error(
    chat_repository: ChatInMemoryRepository,
) -> None:
    """Проверяет ошибку при получении чатов несуществующей ссылки."""
    with pytest.raises(LinkDoesNotExistError) as exc_info:
        await chat_repository.get_all_by_link("https://github.com/octocat/Hello-World")

    assert (
        exc_info.value.msg
        == "Ссылка https://github.com/octocat/Hello-World не существует"
    )
