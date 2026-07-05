from datetime import datetime

import structlog

from application.dto.link import LinkPollStateDTO
from application.dto.notification import LinkPollResultDTO
from application.dto.poll import PollingRequestDTO
from application.dto.request_context import RequestContextDTO
from application.factories.poll_state_factory import LinkPollStateFactory
from application.interfaces.repositories.link import ILinkRepository
from application.interfaces.repositories.notification_outbox import (
    INotificationOutboxRepository,
)
from application.interfaces.uow import IUnitOfWork
from application.services.notification_builder import NotificationBuilderService
from application.services.polling import PollingService
from domain.links.abstract import AbstractLink

logger = structlog.getLogger(__name__)


class LinkPollUseCase:
    """Опрашивает ссылки и отправляет результаты опроса в bot service."""

    def __init__(
        self,
        batch_size: int,
        link_repository: ILinkRepository,
        notification_outbox_repository: INotificationOutboxRepository,
        polling_service: PollingService,
        notification_builder_service: NotificationBuilderService,
        uow: IUnitOfWork,
        link_poll_state_factory: LinkPollStateFactory,
    ) -> None:
        self._batch_size = batch_size
        self._link_repository = link_repository
        self._notification_outbox_repository = notification_outbox_repository
        self._polling_service = polling_service
        self._notification_builder_service = notification_builder_service
        self._uow = uow
        self._link_poll_state_factory = link_poll_state_factory

    async def execute(self, current_time: datetime, context: RequestContextDTO) -> None:
        """Опрашивает все необходимые ссылки.

        Args:
            current_time (datetime): текущее время
            context (RequestContextDTO): DTO с контекстом запроса

        """
        while True:
            async with self._uow:
                previous_states = await self._link_repository.get_links_to_poll(
                    current_time=current_time,
                    batch_size=self._batch_size,
                )

            if not previous_states:
                break

            polled_links, errors = await self._polling_service.fetch_updates(
                [
                    PollingRequestDTO(
                        link=state.link, last_updated_at=state.last_updated_at
                    )
                    for state in previous_states.values()
                ]
            )

            if errors:
                logger.warning(
                    "Ошибки при опросе ссылок",
                    trace_id=context.trace_id,
                    batch_size=len(previous_states),
                    errors_count=len(errors),
                )
            for link, error in errors.items():
                logger.warning(
                    "Ошибка при опросе ссылок",
                    trace_id=context.trace_id,
                    link=link.url,
                    error=str(error),
                )

            new_poll_states, links_to_notify = self._build_new_states_and_notifications(
                previous_states=previous_states,
                polled_links=polled_links,
                errors=errors,
                current_time=current_time,
            )

            async with self._uow:
                notifications = await self._notification_builder_service.build(
                    links=links_to_notify,
                )
                await self._notification_outbox_repository.add(notifications)
                await self._link_repository.update_poll_states(new_poll_states)

    def _build_new_states_and_notifications(
        self,
        previous_states: dict[AbstractLink, LinkPollStateDTO],
        polled_links: list[LinkPollResultDTO],
        errors: dict[AbstractLink, BaseException],
        current_time: datetime,
    ) -> tuple[list[LinkPollStateDTO], list[LinkPollResultDTO]]:
        """Возвращает новые состояния опроса и список ссылок для уведомления."""
        new_poll_states: list[LinkPollStateDTO] = []
        links_to_notify: list[LinkPollResultDTO] = []

        for polled_link in polled_links:
            previous_state = previous_states[polled_link.link]

            new_poll_states.append(
                self._link_poll_state_factory.next_success_state(
                    link=polled_link.link,
                    current_time=current_time,
                    previous_state=previous_state,
                    last_updated_at=polled_link.last_updated_at,
                )
            )

            if polled_link.last_updated_at > previous_state.last_updated_at:
                links_to_notify.append(polled_link)

        for link in errors:
            previous_state = previous_states[link]

            new_poll_states.append(
                self._link_poll_state_factory.next_error_state(
                    link=link,
                    current_time=current_time,
                    previous_state=previous_state,
                )
            )

        return new_poll_states, links_to_notify
