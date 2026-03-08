from datetime import UTC, datetime, timedelta

from application.dto.link import LinkPollStateDTO


def test_default_poll_state() -> None:
    """Проверяет генерацию значения состояния опроса по умолчанию."""
    current_time = datetime(2026, 1, 1, tzinfo=UTC)

    result = LinkPollStateDTO.default_poll_state(current_time=current_time)

    assert result.last_updated_at == current_time
    assert result.last_polled_at == current_time
    assert result.next_poll_at == current_time + timedelta(seconds=600)
    assert result.polls_without_update == 0


def test_next_state_with_update() -> None:
    """Проверяет расчет следующего состояния при новом обновлении."""
    previous_state = LinkPollStateDTO(
        last_updated_at=datetime(2026, 1, 1, tzinfo=UTC),
        last_polled_at=datetime(2026, 1, 2, tzinfo=UTC),
        next_poll_at=datetime(2026, 1, 3, tzinfo=UTC),
        polls_without_update=2,
    )
    current_time = datetime(2026, 1, 4, tzinfo=UTC)
    last_updated_at = datetime(2026, 1, 5, tzinfo=UTC)

    result = LinkPollStateDTO.next_state(
        current_time=current_time,
        previous_state=previous_state,
        last_updated_at=last_updated_at,
    )

    assert result.last_updated_at == last_updated_at
    assert result.last_polled_at == current_time
    assert result.next_poll_at == current_time + timedelta(seconds=600)
    assert result.polls_without_update == 0


def test_next_state_without_update_with_max_interval() -> None:
    """Проверяет next_state без обновления и с ограничением интервала."""
    previous_state = LinkPollStateDTO(
        last_updated_at=datetime(2026, 1, 1, tzinfo=UTC),
        last_polled_at=datetime(2026, 1, 2, tzinfo=UTC),
        next_poll_at=datetime(2026, 1, 3, tzinfo=UTC),
        polls_without_update=20,
    )
    current_time = datetime(2026, 1, 4, tzinfo=UTC)

    result = LinkPollStateDTO.next_state(
        current_time=current_time,
        previous_state=previous_state,
        last_updated_at=previous_state.last_updated_at,
    )

    assert result.last_updated_at == previous_state.last_updated_at
    assert result.last_polled_at == current_time
    assert result.next_poll_at == current_time + timedelta(seconds=3600)
    assert result.polls_without_update == previous_state.polls_without_update + 1


def test_next_state_without_update_with_linear_interval() -> None:
    """Проверяет увеличение интервала опроса без обновлений."""
    previous_state = LinkPollStateDTO(
        last_updated_at=datetime(2026, 1, 1, tzinfo=UTC),
        last_polled_at=datetime(2026, 1, 2, tzinfo=UTC),
        next_poll_at=datetime(2026, 1, 3, tzinfo=UTC),
        polls_without_update=2,
    )
    current_time = datetime(2026, 1, 4, tzinfo=UTC)

    result = LinkPollStateDTO.next_state(
        current_time=current_time,
        previous_state=previous_state,
        last_updated_at=previous_state.last_updated_at,
    )

    assert result.next_poll_at == current_time + timedelta(seconds=1200)
    assert result.polls_without_update == previous_state.polls_without_update + 1
