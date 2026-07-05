import pytest
from pytest_mock import AsyncMockType, MockerFixture

from infrastructure.rest_server.api.chat_router import delete_chat, register_chat


@pytest.mark.asyncio
async def test_register_chat(
    mocker: MockerFixture,
    mock_use_case: AsyncMockType,
) -> None:
    """Проверяет обработку запроса на регистрацию чата."""
    logger_info_mock = mocker.patch(
        "infrastructure.rest_server.api.chat_router.logger.info"
    )

    result = await register_chat.__wrapped__(
        use_case=mock_use_case,
        id=1,
        request=mocker.Mock(),
        response=mocker.Mock(),
    )

    assert result is None
    mock_use_case.execute.assert_awaited_once_with(chat_id=1)
    logger_info_mock.assert_called_once_with(
        "Получен запрос на регистрацию чата",
        chat_id=1,
    )


@pytest.mark.asyncio
async def test_delete_chat(
    mocker: MockerFixture,
    mock_use_case: AsyncMockType,
) -> None:
    """Проверяет обработку запроса на удаление чата."""
    logger_info_mock = mocker.patch(
        "infrastructure.rest_server.api.chat_router.logger.info"
    )

    result = await delete_chat.__wrapped__(
        use_case=mock_use_case, id=1, request=mocker.Mock(), response=mocker.Mock()
    )

    assert result is None
    mock_use_case.execute.assert_awaited_once_with(1)
    logger_info_mock.assert_called_once_with(
        "Получен запрос на удаление чата",
        chat_id=1,
    )
