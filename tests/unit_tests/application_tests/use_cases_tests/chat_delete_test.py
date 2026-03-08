import pytest
from pytest_mock import AsyncMockType, MockerFixture

from application.use_cases.chat_delete import ChatDeleteUseCase
from errors.application import ChatDoesNotExistError, IntegrationError


@pytest.mark.asyncio
async def test_execute(
    mocker: MockerFixture,
    chat_delete_use_case: ChatDeleteUseCase,
    mock_chat_repository: AsyncMockType,
) -> None:
    """Проверяет успешное удаление чата."""
    logger_info_mock = mocker.patch("application.use_cases.chat_delete.logger.info")

    await chat_delete_use_case.execute(chat_id=1)

    mock_chat_repository.delete.assert_awaited_once_with(1)
    logger_info_mock.assert_called_once_with("Чат успешно удален", chat_id=1)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "error",
    [
        ChatDoesNotExistError("error"),
        IntegrationError("error"),
    ],
)
async def test_execute_error_propagation(
    chat_delete_use_case: ChatDeleteUseCase,
    mock_chat_repository: AsyncMockType,
    error: Exception,
) -> None:
    """Проверяет пробрасывание ошибок из репозитория."""
    mock_chat_repository.delete.side_effect = error

    with pytest.raises(type(error)):
        await chat_delete_use_case.execute(chat_id=1)
