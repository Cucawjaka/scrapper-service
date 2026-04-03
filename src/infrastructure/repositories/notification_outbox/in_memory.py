from collections.abc import Iterator
from typing import ClassVar

from application.dto.notification import LinkNotifyDTO
from application.dto.notification_outbox import NotificationOutboxDTO
from infrastructure.repositories.in_memory_storage import (
    outbox_message_id_seq,
    outbox_messages,
)


class NotificationOutboxInMemoryRepository:
    """In-memory репозиторий для работы с паттерном outbox для уведомлений."""

    _outbox_messages: ClassVar[dict[int, NotificationOutboxDTO]] = outbox_messages
    _outbox_message_id_seq: ClassVar[Iterator[int]] = outbox_message_id_seq

    async def add(self, payloads: list[LinkNotifyDTO]) -> None:
        """Сохраняет новые записи в outbox.

        Метод асинхронный для соответствия интерфейсу репозитория.

        Args:
            payloads (list[LinkNotifyDTO]): payload уведомлений

        """
        if not payloads:
            return

        for payload in payloads:
            outbox_id = next(self._outbox_message_id_seq)

            self._outbox_messages[outbox_id] = NotificationOutboxDTO(
                id=outbox_id,
                payload=payload.to_dict(),
                is_processed=False,
            )

    async def get_notifications_to_send(
        self,
        batch_size: int = 200,
    ) -> list[NotificationOutboxDTO]:
        """Получает список уведомлений, готовых к отправке.

        Метод асинхронный для соответствия интерфейсу репозитория.

        Args:
            batch_size (int): размер батча

        Returns:
            list[NotificationOutboxDTO]: список необработанных записей

        """
        notifications = [
            message
            for _, message in sorted(
                self._outbox_messages.items(), key=lambda item: item[0]
            )
            if not message.is_processed
        ]

        return notifications[:batch_size]

    async def mark_as_processed(self, outbox_ids: list[int]) -> None:
        """Помечает записи как обработанные.

        Метод асинхронный для соответствия интерфейсу репозитория.

        Args:
            outbox_ids (list[int]): id записей

        """
        for outbox_id in outbox_ids:
            message = self._outbox_messages.get(outbox_id)
            if message is None:
                continue

            self._outbox_messages[outbox_id] = NotificationOutboxDTO(
                id=message.id,
                payload=message.payload,
                is_processed=True,
            )
