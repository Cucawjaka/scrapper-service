from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from domain.links.abstract import AbstractLink

BASE_POLL_INTERVAL = timedelta(seconds=600)
MAX_POLL_INTERVAL = timedelta(seconds=3600)


@dataclass(frozen=True, slots=True)
class LinkPollStateDTO:
    """DTO для состояния опроса ссылки."""

    last_updated_at: datetime
    last_polled_at: datetime
    next_poll_at: datetime
    polls_without_update: int = 0

    @classmethod
    def default_poll_state(
        cls, current_time: datetime | None = None
    ) -> "LinkPollStateDTO":
        """Фабрика для создания значений по умолчанию."""
        current_time = current_time or datetime.now(tz=UTC)
        return LinkPollStateDTO(
            last_updated_at=current_time,
            last_polled_at=current_time,
            next_poll_at=current_time + BASE_POLL_INTERVAL,
            polls_without_update=0,
        )

    @classmethod
    def next_state(
        cls,
        current_time: datetime,
        previous_state: "LinkPollStateDTO",
        last_updated_at: datetime,
    ) -> "LinkPollStateDTO":
        """Рассчитывает новые параметры опроса, на основе предыдущих."""
        if last_updated_at > previous_state.last_updated_at:
            return cls(
                last_updated_at=last_updated_at,
                last_polled_at=current_time,
                next_poll_at=current_time + BASE_POLL_INTERVAL,
                polls_without_update=0,
            )
        return cls(
            last_updated_at=previous_state.last_updated_at,
            last_polled_at=current_time,
            next_poll_at=current_time
            + min(
                previous_state.polls_without_update * BASE_POLL_INTERVAL,
                MAX_POLL_INTERVAL,
            ),
            polls_without_update=previous_state.polls_without_update + 1,
        )


@dataclass(frozen=True, slots=True)
class LinkDTO:
    """DTO для сохранения ссылки."""

    link: AbstractLink
    tags: list[str]
    chat_id: int
    filters: list[str] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class LinkToDeleteDTO:
    """DTO для удаления ссылки."""

    url: str
    chat_id: int
