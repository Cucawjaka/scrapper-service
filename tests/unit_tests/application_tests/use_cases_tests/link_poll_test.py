from datetime import UTC, datetime

import pytest
from pytest_mock import AsyncMockType, MockerFixture

from application.dto.notification import LinkPollResultDTO
from application.dto.request_context import RequestContextDTO
from application.use_cases.link_poll import BATCH_SIZE, LinkPollUseCase
from domain.links.github import GitHubLink


@pytest.mark.asyncio
async def test_execute(
    mocker: MockerFixture,
    link_poll_use_case: LinkPollUseCase,
    mock_link_repository: AsyncMockType,
    mock_polling_service: AsyncMockType,
    mock_notification_service: AsyncMockType,
    context: RequestContextDTO,
) -> None:
    """Проверяет успешный цикл опроса ссылок."""
    current_time = datetime(2026, 1, 1, tzinfo=UTC)
    link = GitHubLink(url="https://github.com/octocat/Hello-World", tags=[], filters=[])

    links_to_poll = [link]
    poll_result = LinkPollResultDTO(link=link, last_updated_at=current_time)

    logger_warning_mock = mocker.patch("application.use_cases.link_poll.logger.warning")

    mock_link_repository.get_links_to_poll.side_effect = [links_to_poll, []]
    mock_polling_service.fetch_updates.return_value = (
        [poll_result],
        {link.url: RuntimeError("error")},
    )
    mock_link_repository.update_poll_states.return_value = [poll_result]

    await link_poll_use_case.execute(current_time=current_time, context=context)

    mock_link_repository.get_links_to_poll.assert_any_await(
        current_time=current_time,
        batch_size=BATCH_SIZE,
    )
    mock_polling_service.fetch_updates.assert_awaited_once_with(links_to_poll)
    mock_link_repository.update_poll_states.assert_awaited_once_with(
        [poll_result],
        current_time,
    )
    mock_link_repository.update_faiiled_poll_states.assert_awaited_once_with(
        {link.url: mocker.ANY},
        current_time,
    )
    mock_notification_service.notify_bot_service.assert_awaited_once_with(
        links=[poll_result],
        context=context,
    )
    logger_warning_mock.assert_called_once_with(
        "Ошибки при опросе ссылок",
        trace_id=context.trace_id,
        batch_size=1,
        errors_count=1,
    )


@pytest.mark.asyncio
async def test_execute_without_links(
    link_poll_use_case: LinkPollUseCase,
    mock_link_repository: AsyncMockType,
    mock_polling_service: AsyncMockType,
    mock_notification_service: AsyncMockType,
    context: RequestContextDTO,
) -> None:
    """Проверяет завершение без обработки при отсутствии ссылок."""
    current_time = datetime(2026, 1, 1, tzinfo=UTC)
    mock_link_repository.get_links_to_poll.return_value = []

    await link_poll_use_case.execute(current_time=current_time, context=context)

    mock_polling_service.fetch_updates.assert_not_awaited()
    mock_link_repository.update_poll_states.assert_not_awaited()
    mock_link_repository.update_faiiled_poll_states.assert_not_awaited()
    mock_notification_service.notify_bot_service.assert_not_awaited()
