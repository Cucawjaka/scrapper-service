from typing import Protocol

from application.dto.notification import LinkNotifyDTO
from application.dto.notification_outbox import NotificationOutboxDTO


class INotificationOutboxRepository(Protocol):
    """Интерфейс для работы с паттерном outbox для уведомлений."""

    async def add(self, payloads: list[LinkNotifyDTO]) -> None:
        """Сохраняет новую запись в outbox.

        Args:
            payloads (list[LinkNotifyDTO]): список dto с payload уведомления

        Raises:
            IntegrationError: при ошибках интеграции с базой данных

        """

    async def get_notifications_to_send(
        self,
        batch_size: int = 200,
    ) -> list[NotificationOutboxDTO]:
        """Получает список уведомлений, готовых к отправке.

        Args:
            batch_size (int): размер батча

        Raises:
            IntegrationError: при ошибках интеграции с базой данных

        Returns:
            list[NotificationOutboxDTO]: список необработанных записей

        """
        ...

    async def mark_as_processed(self, outbox_ids: list[int]) -> None:
        """Помечает записи как обработанные.

        Args:
            outbox_ids (list[int]): id записей

        Raises:
            IntegrationError: при ошибках интеграции с базой данных

        """
