from datetime import UTC, datetime

import pytest
from pytest_mock import AsyncMockType, MockerFixture, MockType

from application.dto.link import LinkDTO, LinkPollStateDTO
from application.use_cases.track_link import TrackLinkUseCase
from domain.links.github import GitHubLink
from errors.application import (
    ChatDoesNotExistError,
    IntegrationError,
    LinkIsAlreadyTrackedError,
    LinkIsIncorrectError,
    LinkIsNotSupportedError,
)

link = LinkDTO(
    link=GitHubLink(url="https://github.com/octocat/Hello-World"),
    chat_id=1,
    tags=["work"],
)

current_time = datetime(2026, 1, 1, tzinfo=UTC)
poll_state = LinkPollStateDTO(
    link=link.link,
    last_updated_at=current_time,
    last_polled_at=current_time,
    next_poll_at=current_time,
)


@pytest.mark.asyncio
async def test_execute(
    mocker: MockerFixture,
    track_link_use_case: TrackLinkUseCase,
    mock_chat_repository: AsyncMockType,
    mock_link_validation_service: AsyncMockType,
    mock_tag_repository: AsyncMockType,
    mock_link_repository: AsyncMockType,
    link_poll_state_factory: MockType,
) -> None:
    """Проверяет успешное добавление ссылки в отслеживание."""
    logger_info_mock = mocker.patch("application.use_cases.track_link.logger.info")
    mock_chat_repository.ensure_exists.return_value = True

    link_poll_state_factory.default_poll_state.return_value = poll_state

    await track_link_use_case.execute(link=link)

    mock_link_validation_service.check_link.assert_awaited_once_with(link.link)
    link_poll_state_factory.default_poll_state.assert_called_once_with(link=link.link)
    mock_chat_repository.ensure_exists.assert_awaited_once_with(chat_id=1)
    mock_tag_repository.add_many.assert_awaited_once_with(tags=link.tags)
    mock_link_repository.add.assert_awaited_once_with(link=link, poll_state=poll_state)
    logger_info_mock.assert_called_once_with(
        "Ссылка успешно добавлена в отслеживание",
        link=link.link,
    )


@pytest.mark.asyncio
async def test_execute_with_chat_does_not_exist_error(
    track_link_use_case: TrackLinkUseCase,
    mock_chat_repository: AsyncMockType,
) -> None:
    """Проверяет ошибку при добавлении ссылки для несуществующего чата."""
    mock_chat_repository.ensure_exists.return_value = False

    with pytest.raises(ChatDoesNotExistError) as exc_info:
        await track_link_use_case.execute(link=link)

    assert exc_info.value.msg == "Чат с id 1 не существует"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "error",
    [
        LinkIsIncorrectError("error"),
        IntegrationError("error"),
        LinkIsNotSupportedError("error"),
    ],
)
async def test_execute_link_validation_errors_propagation(
    track_link_use_case: TrackLinkUseCase,
    mock_chat_repository: AsyncMockType,
    mock_link_validation_service: AsyncMockType,
    error: Exception,
) -> None:
    """Проверяет пробрасывание ошибок из polling_service."""
    mock_chat_repository.ensure_exists.return_value = True
    mock_link_validation_service.check_link.side_effect = error

    with pytest.raises(type(error)):
        await track_link_use_case.execute(link=link)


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
    mock_link_repository: AsyncMockType,
    link_poll_state_factory: MockType,
    error: Exception,
) -> None:
    """Проверяет пробрасывание ошибок из link_repository.add."""
    mock_chat_repository.ensure_exists.return_value = True
    mock_link_repository.add.side_effect = error

    link_poll_state_factory.default_poll_state.return_value = poll_state
    mock_link_repository.add.side_effect = error

    with pytest.raises(type(error)):
        await track_link_use_case.execute(link=link)
