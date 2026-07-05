from sqlalchemy import Select, select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from application.dto.notification import LinkNotifyDTO
from application.dto.notification_outbox import NotificationOutboxDTO
from errors.application import IntegrationError
from infrastructure.db.models.notification_outbox import NotificationOutboxModel
from infrastructure.metrics.metrics import observe_request_duration


class NotificationOutboxORMRepository:
    """Репозиторий для работы с паттерном outbox для уведомлений."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @observe_request_duration(scope="database", scope_type="notifications_outbox.add")
    async def add(self, payloads: list[LinkNotifyDTO]) -> None:
        """Сохраняет новые записи в outbox.

        Args:
            payloads (list[LinkNotifyDTO]): payload уведомлений

        Raises:
            IntegrationError: при ошибках интеграции с базой данных

        """
        if not payloads:
            return

        outbox_messages = [
            NotificationOutboxModel(
                payload=payload.to_dict(),
                is_processed=False,
            )
            for payload in payloads
        ]

        try:
            self._session.add_all(outbox_messages)
            await self._session.flush()

        except SQLAlchemyError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e

    @observe_request_duration(
        scope="database", scope_type="notifications_outbox.get_notifications_to_send"
    )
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
        try:
            stmt: Select[tuple[NotificationOutboxModel]] = (
                select(NotificationOutboxModel)
                .where(NotificationOutboxModel.is_processed.is_(False))
                .order_by(NotificationOutboxModel.id)
                .limit(batch_size)
            )

            result = await self._session.execute(stmt)
            rows = result.scalars().all()

            return [
                NotificationOutboxDTO(
                    id=row.id,
                    payload=row.payload,
                    is_processed=row.is_processed,
                )
                for row in rows
            ]
        except SQLAlchemyError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e

    @observe_request_duration(
        scope="database", scope_type="notifications_outbox.mark_as_processed"
    )
    async def mark_as_processed(self, outbox_ids: list[int]) -> None:
        """Помечает записи как обработанные.

        Args:
            outbox_ids (list[int]): id записей

        Raises:
            IntegrationError: при ошибках интеграции с базой данных

        """
        if not outbox_ids:
            return

        try:
            stmt = (
                update(NotificationOutboxModel)
                .where(NotificationOutboxModel.id.in_(outbox_ids))
                .values(is_processed=True)
            )
            await self._session.execute(stmt)
        except SQLAlchemyError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e
