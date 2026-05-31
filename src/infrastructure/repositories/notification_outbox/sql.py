import json

import asyncpg

from application.dto.notification import LinkNotifyDTO
from application.dto.notification_outbox import NotificationOutboxDTO
from errors.application import IntegrationError
from infrastructure.metrics.metrics import observe_request_duration


class NotificationOutboxSQLRepository:
    """Репозиторий для работы с паттерном outbox для уведомлений."""

    def __init__(self, connection: asyncpg.Connection) -> None:
        self._connection = connection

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

        try:
            await self._connection.executemany(
                """
                    INSERT INTO notifications_outbox(payload, is_processed)
                    VALUES ($1::jsonb, FALSE)
                """,
                [(json.dumps(payload.to_dict()),) for payload in payloads],
            )
        except asyncpg.PostgresError as e:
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
            rows: list[asyncpg.Record] = await self._connection.fetch(
                """
                    SELECT
                        id,
                        payload,
                        is_processed
                    FROM notifications_outbox
                    WHERE is_processed = FALSE
                    ORDER BY id
                    LIMIT $1
                """,
                batch_size,
            )

            return [
                NotificationOutboxDTO(
                    id=row["id"],
                    payload=json.loads(row["payload"]),
                    is_processed=row["is_processed"],
                )
                for row in rows
            ]
        except asyncpg.PostgresError as e:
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
            await self._connection.execute(
                """
                    UPDATE notifications_outbox
                    SET is_processed = TRUE
                    WHERE id = ANY($1::int[])
                """,
                outbox_ids,
            )
        except asyncpg.PostgresError as e:
            msg = f"Ошибка при работе с базой данных {e}"
            raise IntegrationError(msg=msg) from e
