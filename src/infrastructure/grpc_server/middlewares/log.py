from collections.abc import Awaitable, Callable
from time import monotonic
from typing import cast
from uuid import uuid4

import grpc
import structlog
from google.protobuf.message import Message
from structlog.contextvars import bind_contextvars, clear_contextvars

from logger_config import TRACE_HEADER_NAME

logger = structlog.getLogger(__name__)


class LoggingAioInterceptor(grpc.aio.ServerInterceptor):
    """Middleware для логирования входящих запросов."""

    async def intercept_service(
        self,
        continuation: Callable[
            [grpc.HandlerCallDetails], Awaitable[grpc.RpcMethodHandler]
        ],
        handler_call_details: grpc.HandlerCallDetails,
    ) -> grpc.RpcMethodHandler:
        """Функция для логирования входящих запросов.

            Также измеряет время обработки сообщения и логирует его после отправки
                ответа.

        Args:
            handler_call_details (HandlerCallDetails): информация о входящем запросе
            continuation (Callable[[HandlerCallDetails], Awaitable[RpcMethodHandler]]):
                обработчик события

        Returns:
            RpcMethodHandler: результат выполнения хэндлера

        """
        handler = await continuation(handler_call_details)

        if handler is None:
            return cast(grpc.RpcMethodHandler, None)

        if handler.unary_unary is None:
            return handler

        unary_handler = cast(
            Callable[[Message, grpc.aio.ServicerContext], Awaitable[Message]],
            handler.unary_unary,
        )

        async def wrapper(
            request: Message, context: grpc.aio.ServicerContext
        ) -> Message:
            """Создает контекст для логирования и измеряет время обработки."""
            metadata = context.invocation_metadata()

            trace_id: str | None = None
            if metadata is not None:
                for key, value in metadata:
                    if key == TRACE_HEADER_NAME.lower():
                        trace_id = value
                        break
            if not trace_id:
                trace_id = str(uuid4())

            clear_contextvars()
            bind_contextvars(service_name="scrapper-service", trace_id=trace_id)

            start_time = monotonic()

            context.set_trailing_metadata(((TRACE_HEADER_NAME.lower(), trace_id),))

            result = await unary_handler(request, context)

            duration_ms = int((monotonic() - start_time) * 1000)
            logger.info("Ответ отправлен", duration=duration_ms)

            return result

        return grpc.unary_unary_rpc_method_handler(
            wrapper,
            request_deserializer=handler.request_deserializer,
            response_serializer=handler.response_serializer,
        )
