import grpc
import structlog
from dishka.integrations.grpcio import FromDishka, inject
from google.protobuf.empty_pb2 import Empty
from pydantic import HttpUrl, TypeAdapter, ValidationError

import infrastructure.grpc.protos.scrapper_service.scrapper_service_pb2 as pb2
import infrastructure.grpc.protos.scrapper_service.scrapper_service_pb2_grpc as pb2_grpc
from application.dto.link import LinkToDeleteDTO, LinkToSaveDTO
from application.factories.link import LinkFactory
from application.use_cases.chat_delete import ChatDeleteUseCase
from application.use_cases.chat_register import ChatRegisterUseCase
from application.use_cases.list_links import ListLinksUseCase
from application.use_cases.track_link import TrackLinkUseCase
from application.use_cases.untrack_link import UntrackLinkUseCase
from errors.application import (
    ChatDoesNotExistError,
    ChatIsAlreadyRegisterError,
    LinkIsAlreadyTrackedError,
    LinkIsIncorrectError,
    LinkIsNotSupportedError,
    NotFoundError,
)
from infrastructure.enums.api_error_codes import ApiErrorCode
from infrastructure.schemas.schemas import ApiErrorResponse

logger = structlog.getLogger(__name__)

url_adapter = TypeAdapter(HttpUrl)


def validation_exception_handler(
    exc: ValidationError,
) -> ApiErrorResponse:
    """Хэндлер для возврата ошибки при неккореткных параметрах запроса.

    Args:
        exc (RequestValidationError): экземпляр класса ошибки

    """
    logger.exception("Некорректные параметры запроса", error=str(exc))

    return ApiErrorResponse(
        description="Некорректные параметры запроса",
        code=ApiErrorCode.VALIDATION_ERROR.value,
        exception_name=exc.__class__.__name__,
        exception_message=str(exc.errors()),
        stacktrace=[],
    )


def chat_does_not_exist_exception_handler(
    exc: ChatDoesNotExistError,
) -> ApiErrorResponse:
    """Хэндлер для возврата ошибки при попытке взаимодействия с несуществующим чатом.

    Args:
        exc (ChatDoesNotExistError): экземпляр класса ошибки

    Returns:
        JSONResponse: json ответ

    """
    logger.exception("Чат не существует", error=exc.msg)

    return ApiErrorResponse(
        description="Чат не существует",
        code=ApiErrorCode.CHAT_DOES_NOT_EXIST.value,
        exception_name=exc.__class__.__name__,
        exception_message=exc.msg,
        stacktrace=[],
    )


class ScrapperServiceServicer(pb2_grpc.ScrapperServiceServicer):
    """Реализация grpc сервера."""

    @inject
    async def RegisterChat(  # noqa: N802
        self,
        request: pb2.ChatInfo,
        context: grpc.aio.ServicerContext,
        use_case: FromDishka[ChatRegisterUseCase],
    ) -> Empty:
        """Для регестрирации чата."""
        return await self._register_chat(
            request=request, context=context, use_case=use_case
        )

    async def _register_chat(
        self,
        request: pb2.ChatInfo,
        context: grpc.aio.ServicerContext,
        use_case: ChatRegisterUseCase,
    ) -> Empty:
        logger.info("Получен запрос на регистрацию чата", chat_id=request.chat_id)

        try:
            await use_case.execute(chat_id=request.chat_id)

            return Empty()

        except ChatIsAlreadyRegisterError as exc:
            logger.exception("Чат уже существует", error=exc.msg)

            error = ApiErrorResponse(
                description="Чат уже существует",
                code=ApiErrorCode.CHAT_ALREADY_REGISTERED.value,
                exception_name=exc.__class__.__name__,
                exception_message=exc.msg,
                stacktrace=[],
            )

            await context.abort(
                grpc.StatusCode.ALREADY_EXISTS,
                details=error.model_dump_json(),
            )
        except Exception as exc:
            logger.exception("Внутренняя ошибка grpc", error=str(exc))
            await context.abort(grpc.StatusCode.INTERNAL, "internal server error")

    @inject
    async def DeleteChat(  # noqa: N802
        self,
        request: pb2.ChatInfo,
        context: grpc.aio.ServicerContext,
        use_case: FromDishka[ChatDeleteUseCase],
    ) -> Empty:
        """Для удаления чата."""
        return await self._delete_chat(
            request=request, context=context, use_case=use_case
        )

    async def _delete_chat(
        self,
        request: pb2.ChatInfo,
        context: grpc.aio.ServicerContext,
        use_case: ChatDeleteUseCase,
    ) -> Empty:
        """Для удаления чата."""
        logger.info("Получен запрос на удаление чата", chat_id=request.chat_id)

        try:
            await use_case.execute(request.chat_id)
            return Empty()

        except ChatDoesNotExistError as exc:
            error = chat_does_not_exist_exception_handler(exc)

            await context.abort(
                grpc.StatusCode.NOT_FOUND,
                details=error.model_dump_json(),
            )

        except Exception as exc:
            logger.exception("Внутренняя ошибка grpc", error=str(exc))
            await context.abort(grpc.StatusCode.INTERNAL, "internal server error")

    @inject
    async def GetTrackedLinks(  # noqa: N802
        self,
        request: pb2.ChatInfo,
        context: grpc.aio.ServicerContext,
        use_case: FromDishka[ListLinksUseCase],
    ) -> pb2.ListLinksResponse:
        """Для получения всех отслеживаемых ссылок."""
        return await self._get_tracked_links(
            request=request, context=context, use_case=use_case
        )

    async def _get_tracked_links(
        self,
        request: pb2.ChatInfo,
        context: grpc.aio.ServicerContext,
        use_case: FromDishka[ListLinksUseCase],
    ) -> pb2.ListLinksResponse:
        """Для получения всех отслеживаемых ссылок."""
        logger.info(
            "Запрос на получения списка ссылок получен", chat_id=request.chat_id
        )

        try:
            links = await use_case.execute(chat_id=request.chat_id)
            return pb2.ListLinksResponse(
                links=[
                    pb2.LinkResponse(
                        id=link.id,
                        url=link.url,
                        tags=link.tags,
                        filters=link.filters,
                    )
                    for link in links
                ],
                size=len(links),
            )

        except ChatDoesNotExistError as exc:
            error = chat_does_not_exist_exception_handler(exc)

            await context.abort(
                grpc.StatusCode.NOT_FOUND,
                details=error.model_dump_json(),
            )

        except Exception as exc:
            logger.exception("Внутренняя ошибка grpc", error=str(exc))
            await context.abort(grpc.StatusCode.INTERNAL, "internal server error")

    @inject
    async def TrackLink(  # noqa: N802s
        self,
        request: pb2.AddLinkRequest,
        context: grpc.aio.ServicerContext,
        use_case: FromDishka[TrackLinkUseCase],
        link_factory: FromDishka[LinkFactory],
    ) -> pb2.LinkResponse:
        """Для добавления отслеживания ссылки."""
        return await self._track_link(
            request=request,
            context=context,
            use_case=use_case,
            link_factory=link_factory,
        )

    async def _track_link(
        self,
        request: pb2.AddLinkRequest,
        context: grpc.aio.ServicerContext,
        use_case: TrackLinkUseCase,
        link_factory: LinkFactory,
    ) -> pb2.LinkResponse:
        """Для добавления отслеживания ссылки."""
        logger.info(
            "Получен запрос на отслеживание ссылки",
            chat_id=request.chat_id,
            link=request.link,
        )

        try:
            url_adapter.validate_python(request.link)
            link = LinkToSaveDTO(
                link=link_factory.create(
                    str_link=str(request.link),
                    tags=list(request.tags),
                    filters=list(request.filters),
                ),
                chat_id=request.chat_id,
            )

            await use_case.execute(link=link)

            return pb2.LinkResponse(
                id=link.link.id,
                url=request.link,
                tags=request.tags,
                filters=request.filters,
            )
        except ValidationError as exc:
            error = validation_exception_handler(exc=exc)
            await context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                details=error.model_dump_json(),
            )

        except LinkIsNotSupportedError as exc:
            logger.exception(
                "Попытка отслеживания неподдерживаемой ссылки", error=exc.msg
            )

            error = ApiErrorResponse(
                description="Ссылка не поддерживается",
                code=ApiErrorCode.LINK_NOT_SUPPORTED.value,
                exception_name=exc.__class__.__name__,
                exception_message=exc.msg,
                stacktrace=[],
            )
            await context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                details=error.model_dump_json(),
            )

        except ChatDoesNotExistError as exc:
            error = chat_does_not_exist_exception_handler(exc)
            await context.abort(
                grpc.StatusCode.NOT_FOUND,
                details=error.model_dump_json(),
            )

        except LinkIsAlreadyTrackedError as exc:
            logger.exception("Ссылка уже отслеживается", error=exc.msg)

            error = ApiErrorResponse(
                description="Ссылка уже отслеживается",
                code=ApiErrorCode.LINK_ALREADY_TRACKED.value,
                exception_name=exc.__class__.__name__,
                exception_message=exc.msg,
                stacktrace=[],
            )
            await context.abort(
                grpc.StatusCode.ALREADY_EXISTS,
                details=error.model_dump_json(),
            )

        except LinkIsIncorrectError as exc:
            logger.exception("Попытка отслеживания некорректной ссылки", error=exc.msg)

            error = ApiErrorResponse(
                description="Ссылка не существует или некорректна",
                code=ApiErrorCode.LINK_INCORRECT.value,
                exception_name=exc.__class__.__name__,
                exception_message=exc.msg,
                stacktrace=[],
            )
            await context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                details=error.model_dump_json(),
            )

        except Exception as exc:
            logger.exception("Внутренняя ошибка grpc", error=str(exc))
            await context.abort(grpc.StatusCode.INTERNAL, "internal server error")

    @inject
    async def UntrackLink(  # noqa: N802
        self,
        request: pb2.RemoveLinkRequest,
        context: grpc.aio.ServicerContext,
        use_case: FromDishka[UntrackLinkUseCase],
    ) -> pb2.LinkResponse:
        """Для прекращения отслеживания ссылки."""
        return await self._untrack_link(
            request=request, context=context, use_case=use_case
        )

    async def _untrack_link(
        self,
        request: pb2.RemoveLinkRequest,
        context: grpc.aio.ServicerContext,
        use_case: UntrackLinkUseCase,
    ) -> pb2.LinkResponse:
        """Для прекращения отслеживания ссылки."""
        logger.info(
            "Получен запрос на удаление ссылки",
            chat_id=request.chat_id,
            link=request.link,
        )

        try:
            url_adapter.validate_python(request.link)
            deleted_link = await use_case.execute(
                link_delete_dto=LinkToDeleteDTO(
                    url=request.link, chat_id=request.chat_id
                )
            )

            return pb2.LinkResponse(
                id=deleted_link.id,
                url=request.link,
                tags=deleted_link.tags,
                filters=deleted_link.filters,
            )

        except ValidationError as exc:
            error = validation_exception_handler(exc=exc)

            await context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                details=error.model_dump_json(),
            )

        except NotFoundError as exc:
            logger.exception("Чат не существует или ссылка не найдена", error=exc.msg)

            error = ApiErrorResponse(
                description="Чат не существует или ссылка не найдена",
                code=ApiErrorCode.NOT_FOUND.value,
                exception_name=exc.__class__.__name__,
                exception_message=exc.msg,
                stacktrace=[],
            )
            await context.abort(
                grpc.StatusCode.NOT_FOUND,
                details=error.model_dump_json(),
            )

        except Exception as exc:
            logger.exception("Внутренняя ошибка grpc", error=str(exc))
            await context.abort(grpc.StatusCode.INTERNAL, "internal server error")
