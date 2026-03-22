import pytest
from pytest_mock import AsyncMockType, MockerFixture

from application.use_cases.list_links import ListLinksUseCase
from errors.application import ChatDoesNotExistError, IntegrationError


@pytest.mark.asyncio
async def test_execute(
    mocker: MockerFixture,
    list_links_use_case: ListLinksUseCase,
    mock_chat_repository: AsyncMockType,
    mock_link_repository: AsyncMockType,
) -> None:
    """Проверяет успешное получение списка ссылок."""
    logger_info_mock = mocker.patch("application.use_cases.list_links.logger.info")
    links = [mocker.Mock(url="https://example.com")]

    mock_chat_repository.ensure_exists.return_value = True
    mock_link_repository.get_all_by_chat_id.return_value = links

    result = await list_links_use_case.execute(chat_id=1)

    assert result == links
    mock_chat_repository.ensure_exists.assert_awaited_once_with(chat_id=1)
    mock_link_repository.get_all_by_chat_id.assert_awaited_once_with(1)
    logger_info_mock.assert_called_once_with("Список ссылок получен", chat_id=1)


@pytest.mark.asyncio
async def test_execute_with_chat_does_not_exist_error(
    list_links_use_case: ListLinksUseCase,
    mock_chat_repository: AsyncMockType,
    mock_link_repository: AsyncMockType,
) -> None:
    """Проверяет ошибку при запросе ссылок несуществующего чата."""
    mock_chat_repository.ensure_exists.return_value = False

    with pytest.raises(ChatDoesNotExistError) as exc_info:
        await list_links_use_case.execute(chat_id=1)

    assert exc_info.value.msg == "Чат с id 1 не существует"
    mock_link_repository.get_all_by_chat_id.assert_not_awaited()


@pytest.mark.asyncio
async def test_execute_with_integration_error(
    list_links_use_case: ListLinksUseCase,
    mock_chat_repository: AsyncMockType,
) -> None:
    """Проверяет проброс IntegrationError из репозитория."""
    mock_chat_repository.ensure_exists.side_effect = IntegrationError("error")

    with pytest.raises(IntegrationError) as exc_info:
        await list_links_use_case.execute(chat_id=1)

    assert exc_info.value.msg == "error"
