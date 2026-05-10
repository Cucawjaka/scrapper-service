import grpc

import infrastructure.grpc.protos.bot_service.bot_service_pb2 as pb2
import infrastructure.grpc.protos.bot_service.bot_service_pb2_grpc as pb2_grpc
from application.dto.notification import NotifyEventDTO
from application.dto.request_context import RequestContextDTO
from errors.application import IntegrationError
from infrastructure.schemas.schemas import ApiErrorResponse
from logger_config import TRACE_HEADER_NAME


class GRPCBotClient:
    """Клиент для работы с сайтом bot service."""

    def __init__(self, client: pb2_grpc.BotServiceStub) -> None:
        self._client = client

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
            await self._client.ProcessUpdate(
                pb2.LinkUpdate(
                    id=notify_dto.link_id,
                    url=notify_dto.url,
                    description=notify_dto.description,
                    tg_chat_ids=notify_dto.tg_chat_ids,
                ),
                metadata=((TRACE_HEADER_NAME.lower(), context.trace_id),),
            )
        except grpc.aio.AioRpcError as e:
            match e.code():
                case grpc.StatusCode.INVALID_ARGUMENT:
                    details = e.details()
                    if not details:
                        msg = "Непредвиденная ошибка от Scrapper"
                        raise IntegrationError(msg) from None
                    error = ApiErrorResponse.model_validate_json(details)
                    msg = (
                        "Некорректные параметры запроса к API "
                        f"Bot service: {error.description}"
                    )
                    raise IntegrationError(msg) from None
                case _:
                    msg = f"Ошибка при отправке запроса к API Bot service: {e}"
                    raise IntegrationError(msg) from e
        else:
            return
