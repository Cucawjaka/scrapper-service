from datetime import UTC, datetime

from application.dto.link import LinkPollStateDTO
from config import PollingConfig
from domain.links.abstract import AbstractLink


class LinkPollStateFactory:
    """Фабрика для создания и расчета состояния опроса ссылки."""

    def __init__(self, config: PollingConfig) -> None:
        self._config = config

    def default_poll_state(
        self,
        link: AbstractLink,
        current_time: datetime | None = None,
    ) -> LinkPollStateDTO:
        """Фабрика для создания значений по умолчанию."""
        current_time = current_time or datetime.now(tz=UTC)
        return LinkPollStateDTO(
            link=link,
            last_updated_at=current_time,
            last_polled_at=current_time,
            next_poll_at=current_time + self._config.base_poll_interval,
            polls_without_update=0,
        )

    def next_success_state(
        self,
        link: AbstractLink,
        current_time: datetime,
        previous_state: LinkPollStateDTO,
        last_updated_at: datetime,
    ) -> LinkPollStateDTO:
        """Рассчитывает новое состояние после успешного опроса."""
        if last_updated_at > previous_state.last_updated_at:
            return LinkPollStateDTO(
                link=link,
                last_updated_at=last_updated_at,
                last_polled_at=current_time,
                next_poll_at=current_time + self._config.base_poll_interval,
                polls_without_update=0,
            )

        return LinkPollStateDTO(
            link=link,
            last_updated_at=previous_state.last_updated_at,
            last_polled_at=current_time,
            next_poll_at=current_time
            + min(
                (previous_state.polls_without_update + 1)
                * self._config.base_poll_interval,
                self._config.max_poll_interval,
            ),
            polls_without_update=previous_state.polls_without_update + 1,
        )

    def next_error_state(
        self,
        link: AbstractLink,
        current_time: datetime,
        previous_state: LinkPollStateDTO,
    ) -> LinkPollStateDTO:
        """Рассчитывает состояние после неуспешного опроса."""
        return LinkPollStateDTO(
            link=link,
            last_updated_at=previous_state.last_updated_at,
            last_polled_at=previous_state.last_polled_at,
            next_poll_at=current_time + self._config.base_poll_interval,
            polls_without_update=previous_state.polls_without_update,
        )
