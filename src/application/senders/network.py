from typing import cast

from application.dto.notification import LinkNotifyDTO
from application.dto.request_context import RequestContextDTO
from application.interfaces.clients.bot import IBotClient


class NetworkBotSender:
    """Класс для отправки сообщений в bot service."""

    def __init__(self, bot_client: IBotClient) -> None:
        self._bot_client = bot_client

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
        notify_dto = LinkNotifyDTO(
            link_id=cast(str, payload["link_id"]),
            url=cast(str, payload["url"]),
            tg_chat_ids=cast(list[int], payload["tg_chat_ids"]),
            description=cast(str, payload["description"]),
        )
        await self._bot_client.send_link_update(notify_dto, context)
