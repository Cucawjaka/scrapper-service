from application.dto.notification import NotifyEventDTO
from application.dto.request_context import RequestContextDTO


class NoopBotClient:
    """Клиент для работы с сайтом bot service."""

    async def send_link_update(
        self,
        notify_dto: NotifyEventDTO,  # noqa: ARG002
        context: RequestContextDTO,  # noqa: ARG002
    ) -> None:
        """Отправляет информацию о получении уведомления по ссылке.

        Args:
            notify_dto (NotifyEventDTO): DTO с информацией об обновлении ссылки
            context (RequestContextDTO): DTO с контекстом запроса

        Raises:
            IntegrationError: при ошибках интеграции с внешними сервисами

        """
        return
