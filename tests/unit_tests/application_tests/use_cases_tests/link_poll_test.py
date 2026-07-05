from datetime import UTC, datetime

import pytest
from pytest_mock import AsyncMockType, MockerFixture, MockType

from application.dto.link import LinkPollStateDTO
from application.dto.notification import LinkNotifyDTO, LinkPollResultDTO
from application.dto.poll import PollingRequestDTO
from application.dto.request_context import RequestContextDTO
from application.use_cases.link_poll import LinkPollUseCase
from domain.links.github import GitHubLink


@pytest.mark.asyncio
async def test_execute(  # noqa: PLR0913
    mocker: MockerFixture,
    link_poll_use_case: LinkPollUseCase,
    mock_link_repository: AsyncMockType,
    mock_polling_service: AsyncMockType,
    mock_notification_builder_service: AsyncMockType,
    mock_notification_outbox_repository: AsyncMockType,
    link_poll_state_factory: MockType,
    context: RequestContextDTO,
) -> None:
    """Проверяет успешный цикл опроса ссылок."""
    current_time = datetime(2026, 1, 1, tzinfo=UTC)
    link = GitHubLink(url="https://github.com/octocat/Hello-World")

    logger_warning_mock = mocker.patch("application.use_cases.link_poll.logger.warning")

    poll_result = LinkPollResultDTO(link=link, last_updated_at=current_time)

    previous_state = LinkPollStateDTO(
        link=link,
        last_updated_at=current_time,
        last_polled_at=current_time,
        next_poll_at=current_time,
        polls_without_update=0,
    )

    next_state = LinkPollStateDTO(
        link=link,
        last_updated_at=current_time,
        last_polled_at=current_time,
        next_poll_at=current_time,
        polls_without_update=1,
    )

    notifications = [
        LinkNotifyDTO(
            link_id=str(link.id),
            url=link.url,
            tg_chat_ids=[1],
            description="message",
            author="test",
        )
    ]

    mock_link_repository.get_links_to_poll.side_effect = [
        {link: previous_state},
        {},
    ]
    mock_polling_service.fetch_updates.return_value = (
        [poll_result],
        {link: RuntimeError("error")},
    )
    link_poll_state_factory.next_success_state.return_value = next_state
    link_poll_state_factory.next_error_state.return_value = next_state
    mock_notification_builder_service.build.return_value = notifications

    await link_poll_use_case.execute(current_time=current_time, context=context)

    mock_link_repository.get_links_to_poll.assert_any_await(
        current_time=current_time,
        batch_size=10,
    )
    mock_polling_service.fetch_updates.assert_awaited_once_with(
        [
            PollingRequestDTO(
                link=link,
                last_updated_at=current_time,
            )
        ]
    )
    mock_link_repository.update_poll_states.assert_awaited_once()

    mock_notification_builder_service.build.assert_awaited_once_with(links=[])
    mock_notification_outbox_repository.add.assert_awaited_once_with(notifications)

    mock_link_repository.update_poll_states.assert_awaited_once_with(
        [next_state, next_state]
    )
    logger_warning_mock.assert_any_call(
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
    mock_notification_builder_service: AsyncMockType,
    mock_notification_outbox_repository: AsyncMockType,
    context: RequestContextDTO,
) -> None:
    """Проверяет завершение без обработки при отсутствии ссылок."""
    current_time = datetime(2026, 1, 1, tzinfo=UTC)
    mock_link_repository.get_links_to_poll.return_value = {}

    await link_poll_use_case.execute(current_time=current_time, context=context)

    mock_polling_service.fetch_updates.assert_not_awaited()
    mock_link_repository.update_poll_states.assert_not_awaited()
    mock_notification_builder_service.build.assert_not_awaited()
    mock_notification_outbox_repository.add.assert_not_awaited()
