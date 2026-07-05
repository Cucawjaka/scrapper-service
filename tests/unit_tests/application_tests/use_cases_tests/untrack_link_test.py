import pytest
from pytest_mock import AsyncMockType, MockerFixture

from application.dto.link import LinkToDeleteDTO
from application.use_cases.untrack_link import UntrackLinkUseCase
from errors.application import IntegrationError, LinkDoesNotExistError, NotFoundError

link_to_delete = LinkToDeleteDTO(
    url="https://github.com/octocat/Hello-World", chat_id=1
)


@pytest.mark.asyncio
async def test_execute(
    mocker: MockerFixture,
    untrack_link_use_case: UntrackLinkUseCase,
    mock_chat_repository: AsyncMockType,
    mock_link_repository: AsyncMockType,
) -> None:
    """Проверяет успешное удаление ссылки из отслеживания."""
    logger_info_mock = mocker.patch("application.use_cases.untrack_link.logger.info")

    mock_chat_repository.ensure_exists.return_value = True
    await untrack_link_use_case.execute(link_delete_dto=link_to_delete)

    mock_chat_repository.ensure_exists.assert_awaited_once_with(chat_id=1)
    mock_link_repository.untrack.assert_awaited_once_with(link_to_delete)
    logger_info_mock.assert_called_once_with(
        "Ссылка успешно удалена из отслеживания",
        link=link_to_delete.url,
    )


@pytest.mark.asyncio
async def test_execute_with_chat_does_not_exist_error(
    untrack_link_use_case: UntrackLinkUseCase,
    mock_chat_repository: AsyncMockType,
    mock_link_repository: AsyncMockType,
) -> None:
    """Проверяет NotFoundError для несуществующего чата."""
    mock_chat_repository.ensure_exists.return_value = False

    with pytest.raises(NotFoundError) as exc_info:
        await untrack_link_use_case.execute(link_delete_dto=link_to_delete)

    assert exc_info.value.msg == "Чат с id 1 не существует"
    mock_link_repository.untrack.assert_not_awaited()


@pytest.mark.asyncio
async def test_execute_with_link_does_not_exist_error(
    untrack_link_use_case: UntrackLinkUseCase,
    mock_chat_repository: AsyncMockType,
    mock_link_repository: AsyncMockType,
) -> None:
    """Проверяет преобразование LinkDoesNotExistError в NotFoundError."""
    mock_chat_repository.ensure_exists.return_value = True
    mock_link_repository.untrack.side_effect = LinkDoesNotExistError("error")

    with pytest.raises(NotFoundError) as exc_info:
        await untrack_link_use_case.execute(link_delete_dto=link_to_delete)

    assert (
        exc_info.value.msg
        == "Ссылка https://github.com/octocat/Hello-World не отслеживается"
    )


@pytest.mark.asyncio
async def test_execute_with_integration_error(
    untrack_link_use_case: UntrackLinkUseCase,
    mock_chat_repository: AsyncMockType,
    mock_link_repository: AsyncMockType,
) -> None:
    """Проверяет проброс IntegrationError из link_repository."""
    mock_chat_repository.ensure_exists.return_value = True
    mock_link_repository.untrack.side_effect = IntegrationError("error")

    with pytest.raises(IntegrationError) as exc_info:
        await untrack_link_use_case.execute(link_delete_dto=link_to_delete)

    assert exc_info.value.msg == "error"
