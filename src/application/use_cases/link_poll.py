from datetime import datetime

import structlog

from application.dto.request_context import RequestContextDTO
from application.interfaces.repositories.link import ILinkRepository
from application.services.notification import NotificationService
from application.services.polling import PollingService

logger = structlog.getLogger(__name__)


class LinkPollUseCase:
    """Опрашивает ссылки и отправляет результаты опроса в bot service."""

    def __init__(
        self,
        batch_size: int,
        link_repository: ILinkRepository,
        polling_service: PollingService,
        notification_service: NotificationService,
    ) -> None:
        self._batch_size = batch_size
        self._link_repository = link_repository
        self._polling_service = polling_service
        self._notification_service = notification_service

    async def execute(self, current_time: datetime, context: RequestContextDTO) -> None:
        """Опрашивает все необходимые ссылки.

        Args:
            current_time (datetime): текущее время
            context (RequestContextDTO): DTO с контекстом запроса

        """
        while links_to_poll := await self._link_repository.get_links_to_poll(
            current_time=current_time, batch_size=self._batch_size
        ):
            polled_links, errors = await self._polling_service.fetch_updates(
                links_to_poll
            )
            logger.warning(
                "Ошибки при опросе ссылок",
                trace_id=context.trace_id,
                batch_size=len(links_to_poll),
                errors_count=len(errors),
            )

            updated_links = await self._link_repository.update_poll_states(
                polled_links, current_time
            )
            await self._link_repository.update_faiiled_poll_states(errors, current_time)

            await self._notification_service.notify_bot_service(
                links=updated_links, context=context
            )
