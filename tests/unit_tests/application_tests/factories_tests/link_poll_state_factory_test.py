from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest

from application.dto.link import LinkPollStateDTO
from application.factories.poll_state_factory import LinkPollStateFactory
from config import PollingConfig
from domain.links.github import GitHubLink

link = GitHubLink(url="github.com", id_=UUID("12345678-1234-5678-1234-567812345678"))


@pytest.fixture
def link_poll_state_factory() -> LinkPollStateFactory:
    """Создает фабрику состояний опроса ссылок."""
    config = PollingConfig(
        batch_size=10,
        lease_time=timedelta(seconds=600),
        base_poll_interval=timedelta(seconds=600),
    )
    return LinkPollStateFactory(config=config)


def test_default_poll_state(link_poll_state_factory: LinkPollStateFactory) -> None:
    """Проверяет генерацию значения состояния опроса по умолчанию."""
    current_time = datetime(2026, 1, 1, tzinfo=UTC)

    result = link_poll_state_factory.default_poll_state(link, current_time=current_time)

    assert result.last_updated_at == current_time
    assert result.last_polled_at == current_time
    assert result.next_poll_at == current_time + timedelta(seconds=600)
    assert result.polls_without_update == 0


def test_next_state_with_update(link_poll_state_factory: LinkPollStateFactory) -> None:
    """Проверяет расчет следующего состояния при новом обновлении."""
    previous_state = LinkPollStateDTO(
        link,
        last_updated_at=datetime(2026, 1, 1, tzinfo=UTC),
        last_polled_at=datetime(2026, 1, 2, tzinfo=UTC),
        next_poll_at=datetime(2026, 1, 3, tzinfo=UTC),
        polls_without_update=2,
    )
    current_time = datetime(2026, 1, 4, tzinfo=UTC)
    last_updated_at = datetime(2026, 1, 5, tzinfo=UTC)

    result = link_poll_state_factory.next_success_state(
        link=link,
        current_time=current_time,
        previous_state=previous_state,
        last_updated_at=last_updated_at,
    )

    assert result.last_updated_at == last_updated_at
    assert result.last_polled_at == current_time
    assert result.next_poll_at == current_time + timedelta(seconds=600)
    assert result.polls_without_update == 0


def test_next_state_without_update_with_max_interval(
    link_poll_state_factory: LinkPollStateFactory,
) -> None:
    """Проверяет next_state без обновления и с ограничением интервала."""
    previous_state = LinkPollStateDTO(
        link=link,
        last_updated_at=datetime(2026, 1, 1, tzinfo=UTC),
        last_polled_at=datetime(2026, 1, 2, tzinfo=UTC),
        next_poll_at=datetime(2026, 1, 3, tzinfo=UTC),
        polls_without_update=20,
    )
    current_time = datetime(2026, 1, 4, tzinfo=UTC)

    result = link_poll_state_factory.next_success_state(
        link=link,
        current_time=current_time,
        previous_state=previous_state,
        last_updated_at=previous_state.last_updated_at,
    )

    assert result.last_updated_at == previous_state.last_updated_at
    assert result.last_polled_at == current_time
    assert result.next_poll_at == current_time + timedelta(seconds=3600)
    assert result.polls_without_update == previous_state.polls_without_update + 1


def test_next_state_without_update_with_linear_interval(
    link_poll_state_factory: LinkPollStateFactory,
) -> None:
    """Проверяет увеличение интервала опроса без обновлений."""
    previous_state = LinkPollStateDTO(
        link=link,
        last_updated_at=datetime(2026, 1, 1, tzinfo=UTC),
        last_polled_at=datetime(2026, 1, 2, tzinfo=UTC),
        next_poll_at=datetime(2026, 1, 3, tzinfo=UTC),
        polls_without_update=2,
    )
    current_time = datetime(2026, 1, 4, tzinfo=UTC)

    result = link_poll_state_factory.next_success_state(
        link=link,
        current_time=current_time,
        previous_state=previous_state,
        last_updated_at=previous_state.last_updated_at,
    )

    assert result.next_poll_at == current_time + timedelta(seconds=1800)
    assert result.polls_without_update == previous_state.polls_without_update + 1
