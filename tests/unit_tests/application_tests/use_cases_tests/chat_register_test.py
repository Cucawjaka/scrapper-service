import pytest
from pytest_mock import AsyncMockType, MockerFixture

from application.use_cases.chat_register import ChatRegisterUseCase
from errors.application import ChatIsAlreadyRegisterError, IntegrationError


@pytest.mark.asyncio
async def test_execute(
    mocker: MockerFixture,
    chat_register_use_case: ChatRegisterUseCase,
    mock_chat_repository: AsyncMockType,
) -> None:
    """Проверяет успешную регистрацию чата."""
    logger_info_mock = mocker.patch("application.use_cases.chat_register.logger.info")

    await chat_register_use_case.execute(chat_id=1)

    mock_chat_repository.add.assert_awaited_once_with(1)
    logger_info_mock.assert_called_once_with("Чат успешно зарегистрирован", chat_id=1)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "error",
    [
        ChatIsAlreadyRegisterError("error"),
        IntegrationError("error"),
    ],
)
async def test_execute_error_propagation(
    chat_register_use_case: ChatRegisterUseCase,
    mock_chat_repository: AsyncMockType,
    error: Exception,
) -> None:
    """Проверяет пробрасывание ошибок из репозитория."""
    mock_chat_repository.add.side_effect = error

    with pytest.raises(type(error)):
        await chat_register_use_case.execute(chat_id=1)
