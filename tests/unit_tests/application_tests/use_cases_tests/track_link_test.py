from datetime import UTC, datetime

import pytest
from pytest_mock import AsyncMockType, MockerFixture

from application.dto.link import LinkPollStateDTO, LinkToSaveDTO
from application.use_cases.track_link import TrackLinkUseCase
from domain.links.github import GitHubLink
from errors.application import (
    ChatDoesNotExistError,
    IntegrationError,
    LinkIsAlreadyTrackedError,
    LinkIsIncorrectError,
)

link = LinkToSaveDTO(
    link=GitHubLink(
        url="https://github.com/octocat/Hello-World", tags=["work"], filters=[]
    ),
    chat_id=1,
    poll_state=LinkPollStateDTO.default_poll_state(datetime(2026, 1, 1, tzinfo=UTC)),
)


@pytest.mark.asyncio
async def test_execute(
    mocker: MockerFixture,
    track_link_use_case: TrackLinkUseCase,
    mock_chat_repository: AsyncMockType,
    mock_polling_service: AsyncMockType,
    mock_link_repository: AsyncMockType,
) -> None:
    """Проверяет успешное добавление ссылки в отслеживание."""
    logger_info_mock = mocker.patch("application.use_cases.track_link.logger.info")
    mock_chat_repository.is_exists.return_value = True

    await track_link_use_case.execute(link=link)

    mock_chat_repository.is_exists.assert_awaited_once_with(chat_id=1)
    mock_polling_service.check_link.assert_awaited_once_with(link.link)
    mock_link_repository.add.assert_awaited_once_with(link)
    logger_info_mock.assert_called_once_with(
        "Ссылка успешно добавлена в отслеживание",
        link=link.link,
    )


@pytest.mark.asyncio
async def test_execute_with_chat_does_not_exist_error(
    track_link_use_case: TrackLinkUseCase,
    mock_chat_repository: AsyncMockType,
    mock_polling_service: AsyncMockType,
    mock_link_repository: AsyncMockType,
) -> None:
    """Проверяет ошибку при добавлении ссылки для несуществующего чата."""
    mock_chat_repository.is_exists.return_value = False

    with pytest.raises(ChatDoesNotExistError) as exc_info:
        await track_link_use_case.execute(link=link)

    assert exc_info.value.msg == "Чат с id 1 не существует"
    mock_polling_service.check_link.assert_not_awaited()
    mock_link_repository.add.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "error",
    [
        LinkIsIncorrectError("error"),
        IntegrationError("error"),
    ],
)
async def test_execute_polling_errors_propagation(
    track_link_use_case: TrackLinkUseCase,
    mock_chat_repository: AsyncMockType,
    mock_polling_service: AsyncMockType,
    mock_link_repository: AsyncMockType,
    error: Exception,
) -> None:
    """Проверяет пробрасывание ошибок из polling_service."""
    mock_chat_repository.is_exists.return_value = True
    mock_polling_service.check_link.side_effect = error

    with pytest.raises(type(error)):
        await track_link_use_case.execute(link=link)

    mock_link_repository.add.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "error",
    [
        LinkIsAlreadyTrackedError("error"),
        IntegrationError("error"),
    ],
)
async def test_execute_add_errors_propagation(
    track_link_use_case: TrackLinkUseCase,
    mock_chat_repository: AsyncMockType,
    mock_polling_service: AsyncMockType,
    mock_link_repository: AsyncMockType,
    error: Exception,
) -> None:
    """Проверяет пробрасывание ошибок из link_repository.add."""
    mock_chat_repository.is_exists.return_value = True
    mock_link_repository.add.side_effect = error

    with pytest.raises(type(error)):
        await track_link_use_case.execute(link=link)
    mock_polling_service.check_link.assert_awaited_once_with(link.link)
