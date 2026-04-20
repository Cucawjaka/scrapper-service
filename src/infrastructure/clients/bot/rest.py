import httpx

from application.dto.notification import NotifyEventDTO
from application.dto.request_context import RequestContextDTO
from errors.application import IntegrationError
from logger_config import TRACE_HEADER_NAME


class RestBotClient:
    """Клиент для работы с сайтом bot service."""

    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def send_link_update(
        self, notify_dto: NotifyEventDTO, context: RequestContextDTO
    ) -> None:
        """Отправляет информацию о получении уведомления по ссылке.

        Args:
            notify_dto (LinkUpdatedDTO): DTO с информацией об обновлении ссылки
            context (RequestContextDTO): DTO с контекстом запроса

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        try:
            response = await self._client.post(
                "updates",
                headers={
                    TRACE_HEADER_NAME: context.trace_id,
                },
                json={
                    "id": notify_dto.link_id,
                    "url": notify_dto.url,
                    "description": notify_dto.description,
                    "tgChatIds": notify_dto.tg_chat_ids,
                },
            )
        except httpx.RequestError as e:
            msg = f"Ошибка при отправке запроса к API Bot service: {e}"
            raise IntegrationError(msg) from e

        match response.status_code:
            case 200:
                return
            case 400:
                error_description: str = response.json().get("description", "")
                msg = (
                    "Некорректные параметры запроса к API "
                    f"Bot service: {error_description}"
                )
                raise IntegrationError(msg)
            case _:
                msg = f"Непредвиденный статус код {response.status_code}"
                raise IntegrationError(msg)
