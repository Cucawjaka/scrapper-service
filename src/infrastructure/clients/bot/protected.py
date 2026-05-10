import structlog

from application.dto.notification import NotifyEventDTO
from application.dto.request_context import RequestContextDTO
from application.interfaces.clients.bot import IBotClient
from errors.application import IntegrationError

logger = structlog.get_logger(__name__)


class ProtectedBotClient:
    """Клиент для отправки сообщений в bot service с fallback механизмом."""

    def __init__(self, main_client: IBotClient, fallback_client: IBotClient) -> None:
        self._main_client = main_client
        self._fallback_client = fallback_client

    async def send_link_update(
        self, notify_dto: NotifyEventDTO, context: RequestContextDTO
    ) -> None:
        """Отправляет информацию о получении уведомления по ссылке.

        Args:
            notify_dto (NotifyEventDTO): DTO с информацией об обновлении ссылки
            context (RequestContextDTO): DTO с контекстом запроса

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        try:
            await self._main_client.send_link_update(
                notify_dto=notify_dto, context=context
            )
        except IntegrationError as e:
            logger.warning(
                "Главный клиент отправки уведомлений недоступен, используется fallback",
                error=e.msg,
                trace_id=context.trace_id,
            )
            await self._fallback_client.send_link_update(
                notify_dto=notify_dto, context=context
            )
