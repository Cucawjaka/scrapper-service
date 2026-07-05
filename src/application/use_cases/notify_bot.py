import asyncio
from typing import TYPE_CHECKING, Any, cast

import structlog

from application.dto.notification import NotifyEventDTO
from application.dto.request_context import RequestContextDTO
from application.interfaces.clients.bot import IBotClient
from application.interfaces.repositories.notification_outbox import (
    INotificationOutboxRepository,
)
from application.interfaces.uow import IUnitOfWork

if TYPE_CHECKING:
    from collections.abc import Coroutine

logger = structlog.getLogger(__name__)


class NotifyBotUseCase:
    """Use case для отправки сообщений в bot service из outbox таблицы."""

    def __init__(
        self,
        batch_size: int,
        notification_outbox_repository: INotificationOutboxRepository,
        bot_client: IBotClient,
        uow: IUnitOfWork,
    ) -> None:
        self._batch_size = batch_size
        self._notification_outbox_repository = notification_outbox_repository
        self._bot_client = bot_client
        self._uow = uow

    async def execute(self, context: RequestContextDTO) -> None:
        """Отправляет сообщения об обновленияхв bot service."""
        async with self._uow:
            notifications = (
                await self._notification_outbox_repository.get_notifications_to_send(
                    batch_size=self._batch_size
                )
            )

        if not notifications:
            logger.info(
                "Нет сообщений для отправки в bot service",
                trace_id=context.trace_id,
            )
            return

        tasks: list[Coroutine[Any, Any, None]] = [
            self._bot_client.send_link_update(
                notify_dto=NotifyEventDTO(
                    event_id=notification.id,
                    link_id=cast(str, notification.payload["link_id"]),
                    url=cast(str, notification.payload["url"]),
                    tg_chat_ids=cast(list[int], notification.payload["tg_chat_ids"]),
                    description=cast(str, notification.payload["description"]),
                    author=cast(str, notification.payload.get("author") or ""),
                ),
                context=context,
            )
            for notification in notifications
        ]

        results: list[BaseException | None] = await asyncio.gather(
            *tasks, return_exceptions=True
        )

        success_ids: list[int] = []
        errors: dict[int, BaseException] = {}

        for notification, result in zip(notifications, results, strict=False):
            if isinstance(result, BaseException):
                errors[notification.id] = result

                logger.exception(
                    "Ошибка при отправке сообщения в bot service",
                    trace_id=context.trace_id,
                    outbox_id=notification.id,
                    payload=notification.payload,
                    error=str(result),
                )
            else:
                success_ids.append(notification.id)

        if success_ids:
            async with self._uow:
                await self._notification_outbox_repository.mark_as_processed(
                    success_ids
                )
            logger.info(
                "Сообщения успешно отправлены в bot service",
                trace_id=context.trace_id,
                sent_count=len(success_ids),
            )

        if errors:
            logger.warning(
                "Ошибки при отправке сообщений в bot service",
                trace_id=context.trace_id,
                batch_size=self._batch_size,
                sent_count=len(success_ids),
                errors_count=len(errors),
            )
