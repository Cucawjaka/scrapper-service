from typing import Protocol

from application.dto.request_context import RequestContextDTO


class IBotSender(Protocol):
    """Интерфейс для отправки сообщений в bot service."""

    async def send_message(
        self, payload: dict[str, str | list[int]], context: RequestContextDTO
    ) -> None:
        """Отправляет сообщение в bot service.

        Args:
            payload (dict[str, str | list[int]]): cловарь с данными для отправки
            context (RequestContextDTO): DTO с контекстом запроса

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
