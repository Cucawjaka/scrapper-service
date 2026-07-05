from datetime import UTC, datetime

import pytest
from pytest_mock import AsyncMockType

from application.dto.notification import LinkPollResultDTO
from application.dto.poll import (
    PollingRequestDTO,
    StackoverflowAPIContentDTO,
    StackoverflowCheckUpdateDTO,
    StackoverflowEventDTO,
    StackoverflowEventType,
)
from application.pollers.stackoverflow import StackoverflowPoller
from domain.links.stackoverflow import StackoverflowLink
from errors.application import IntegrationError, LinkIsIncorrectError


@pytest.mark.asyncio
async def test_poll_many_without_updates(
    stackoverflow_poller: StackoverflowPoller,
    mock_stackoverflow_client: AsyncMockType,
) -> None:
    """Проверяет опрос StackOverflow-ссылки без новых обновлений."""
    current_time = datetime(2026, 1, 1, tzinfo=UTC)
    link = StackoverflowLink(url="https://stackoverflow.com/questions/1/example")
    request = PollingRequestDTO(link=link, last_updated_at=current_time)

    mock_stackoverflow_client.get.return_value = StackoverflowCheckUpdateDTO(
        link=link,
        title="How to send notifications?",
        last_updated_at=current_time,
    )

    results, errors = await stackoverflow_poller.poll_many([request])

    assert results == [
        LinkPollResultDTO(
            link=link,
            last_updated_at=current_time,
        )
    ]
    assert errors == {}


@pytest.mark.asyncio
async def test_poll_many_with_updates(
    stackoverflow_poller: StackoverflowPoller,
    mock_stackoverflow_client: AsyncMockType,
) -> None:
    """Проверяет опрос StackOverflow-ссылки с новыми обновлениями."""
    previous_time = datetime(2026, 1, 1, tzinfo=UTC)
    updated_time = datetime(2026, 1, 2, tzinfo=UTC)
    event_time = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)

    link = StackoverflowLink(url="https://stackoverflow.com/questions/1/example")
    request = PollingRequestDTO(link=link, last_updated_at=previous_time)

    mock_stackoverflow_client.get.return_value = StackoverflowCheckUpdateDTO(
        link=link,
        title="How to send notifications?",
        last_updated_at=updated_time,
    )
    mock_stackoverflow_client.get_comments.return_value = [
        StackoverflowAPIContentDTO(
            type=StackoverflowEventType.COMMENT,
            username="alice",
            created_at=event_time,
            preview="Use separate outbox worker",
        )
    ]
    mock_stackoverflow_client.get_answers.return_value = [
        StackoverflowAPIContentDTO(
            type=StackoverflowEventType.ANSWER,
            username="bob",
            created_at=event_time,
            preview="Try asyncio.gather carefully",
        )
    ]

    results, errors = await stackoverflow_poller.poll_many([request])

    assert results == [
        LinkPollResultDTO(
            link=link,
            last_updated_at=updated_time,
            events=(
                StackoverflowEventDTO(
                    topic="How to send notifications?",
                    type=StackoverflowEventType.COMMENT,
                    username="alice",
                    created_at=event_time,
                    preview="Use separate outbox worker",
                ),
                StackoverflowEventDTO(
                    topic="How to send notifications?",
                    type=StackoverflowEventType.ANSWER,
                    username="bob",
                    created_at=event_time,
                    preview="Try asyncio.gather carefully",
                ),
            ),
        )
    ]
    assert errors == {}


@pytest.mark.asyncio
async def test_poll_many_collects_expected_errors(
    stackoverflow_poller: StackoverflowPoller,
    mock_stackoverflow_client: AsyncMockType,
) -> None:
    """Проверяет сбор ожидаемых ошибок при опросе StackOverflow-ссылок."""
    current_time = datetime(2026, 1, 1, tzinfo=UTC)

    link1 = StackoverflowLink(url="https://stackoverflow.com/questions/1/example")
    link2 = StackoverflowLink(url="https://stackoverflow.com/questions/2/example")

    request1 = PollingRequestDTO(link=link1, last_updated_at=current_time)
    request2 = PollingRequestDTO(link=link2, last_updated_at=current_time)

    mock_stackoverflow_client.get.side_effect = [
        LinkIsIncorrectError("incorrect"),
        IntegrationError("integration"),
    ]

    results, errors = await stackoverflow_poller.poll_many([request1, request2])

    assert results == []
    assert set(errors.keys()) == {link1, link2}


@pytest.mark.asyncio
async def test_poll_many_raises_unexpected_error(
    stackoverflow_poller: StackoverflowPoller,
    mock_stackoverflow_client: AsyncMockType,
) -> None:
    """Проверяет пробрасывание неожидаемой ошибки при опросе StackOverflow-ссылки."""
    current_time = datetime(2026, 1, 1, tzinfo=UTC)
    link = StackoverflowLink(url="https://stackoverflow.com/questions/1/example")
    request = PollingRequestDTO(link=link, last_updated_at=current_time)

    mock_stackoverflow_client.get.side_effect = RuntimeError("unexpected")

    with pytest.raises(RuntimeError):
        await stackoverflow_poller.poll_many([request])
