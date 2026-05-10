import structlog
from fastapi import Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from errors.application import (
    ChatDoesNotExistError,
    ChatIsAlreadyRegisterError,
    LinkIsAlreadyTrackedError,
    LinkIsIncorrectError,
    LinkIsNotSupportedError,
    NotFoundError,
)
from errors.infrastructure import ChatIdMissingError
from infrastructure.enums.api_error_codes import ApiErrorCode
from infrastructure.schemas.schemas import ApiErrorResponse

logger = structlog.getLogger(__name__)


async def chat_is_missing_error_handler(
    request: Request,  # noqa: ARG001
    exc: ChatIdMissingError,
) -> JSONResponse:
    """Хэндлер для возврата ошибки при отсутствии chat_id в параметрах или пути запроса.

    Args:
        request (Request): экземпляр класса запроса
        exc (ChatIdMissingError): экземпляр класса ошибки

    Returns:
        JSONResponse: json ответ

    """
    logger.exception("Отсутствует chat_id в запросе", error=str(exc))

    error = ApiErrorResponse(
        description="Некорректные параметры запроса",
        code=ApiErrorCode.CHAT_IS_MISSING.value,
        exception_name=exc.__class__.__name__,
        exception_message=str(exc.msg),
        stacktrace=[],
    )

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST, content=error.model_dump(by_alias=True)
    )


async def validation_exception_handler(
    request: Request,  # noqa: ARG001
    exc: RequestValidationError,
) -> JSONResponse:
    """Хэндлер для возврата ошибки при неккореткных параметрах запроса.

    Args:
        request (Request): экземпляр класса запроса
        exc (RequestValidationError): экземпляр класса ошибки

    Returns:
        JSONResponse: json ответ

    """
    logger.exception("Некорректные параметры запроса", error=str(exc))

    error = ApiErrorResponse(
        description="Некорректные параметры запроса",
        code=ApiErrorCode.VALIDATION_ERROR.value,
        exception_name=exc.__class__.__name__,
        exception_message=str(exc.errors()),
        stacktrace=[],
    )

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST, content=error.model_dump(by_alias=True)
    )


async def chat_is_already_register_exception_handler(
    request: Request,  # noqa: ARG001
    exc: ChatIsAlreadyRegisterError,
) -> JSONResponse:
    """Хэндлер для возврата ошибки при попытке регистрации существующего чата.

    Args:
        request (Request): экземпляр класса запроса
        exc (ChatIsAlreadyRegisterError): экземпляр класса ошибки

    Returns:
        JSONResponse: json ответ

    """
    logger.exception("Чат уже существует", error=exc.msg)

    error = ApiErrorResponse(
        description="Чат уже существует",
        code=ApiErrorCode.CHAT_ALREADY_REGISTERED.value,
        exception_name=exc.__class__.__name__,
        exception_message=exc.msg,
        stacktrace=[],
    )

    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT, content=error.model_dump(by_alias=True)
    )


async def chat_does_not_exist_exception_handler(
    request: Request,  # noqa: ARG001
    exc: ChatDoesNotExistError,
) -> JSONResponse:
    """Хэндлер для возврата ошибки при попытке взаимодействия с несуществующим чатом.

    Args:
        request (Request): экземпляр класса запроса
        exc (ChatDoesNotExistError): экземпляр класса ошибки

    Returns:
        JSONResponse: json ответ

    """
    logger.exception("Чат не существует", error=exc.msg)

    error = ApiErrorResponse(
        description="Чат не существует",
        code=ApiErrorCode.CHAT_DOES_NOT_EXIST.value,
        exception_name=exc.__class__.__name__,
        exception_message=exc.msg,
        stacktrace=[],
    )

    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND, content=error.model_dump(by_alias=True)
    )


async def link_is_already_tracked_exception_handler(
    request: Request,  # noqa: ARG001
    exc: LinkIsAlreadyTrackedError,
) -> JSONResponse:
    """Хэндлер для возврата ошибки при попытке отслеживания уже существующей ссылки.

    Args:
        request (Request): экземпляр класса запроса
        exc (LinkIsAlreadyTrackedError): экземпляр класса ошибки

    Returns:
        JSONResponse: json ответ

    """
    logger.exception("Ссылка уже отслеживается", error=exc.msg)

    error = ApiErrorResponse(
        description="Ссылка уже отслеживается",
        code=ApiErrorCode.LINK_ALREADY_TRACKED.value,
        exception_name=exc.__class__.__name__,
        exception_message=exc.msg,
        stacktrace=[],
    )

    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT, content=error.model_dump(by_alias=True)
    )


async def not_found_exception_handler(
    request: Request,  # noqa: ARG001
    exc: NotFoundError,
) -> JSONResponse:
    """Хэндлер для возврата ошибки при попытке отслеживания уже существующей ссылки.

    Args:
        request (Request): экземпляр класса запроса
        exc (NotFoundError): экземпляр класса ошибки

    Returns:
        JSONResponse: json ответ

    """
    logger.exception("Чат не существует или ссылка не найдена", error=exc.msg)

    error = ApiErrorResponse(
        description="Чат не существует или ссылка не найдена",
        code=ApiErrorCode.NOT_FOUND.value,
        exception_name=exc.__class__.__name__,
        exception_message=exc.msg,
        stacktrace=[],
    )

    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND, content=error.model_dump(by_alias=True)
    )


async def link_is_not_supported_exception_handler(
    request: Request,  # noqa: ARG001
    exc: LinkIsNotSupportedError,
) -> JSONResponse:
    """Хэндлер для возврата ошибки при попытке отслеживания неподдерживаемой ссылки.

    Args:
        request (Request): экземпляр класса запроса
        exc (LinkIsNotSupportedError): экземпляр класса ошибки

    Returns:
        JSONResponse: json ответ

    """
    logger.exception("Попытка отслеживания неподдерживаемой ссылки", error=exc.msg)

    error = ApiErrorResponse(
        description="Ссылка не поддерживается",
        code=ApiErrorCode.LINK_NOT_SUPPORTED.value,
        exception_name=exc.__class__.__name__,
        exception_message=exc.msg,
        stacktrace=[],
    )

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST, content=error.model_dump(by_alias=True)
    )


async def link_is_incorrect_exception_handler(
    request: Request,  # noqa: ARG001
    exc: LinkIsIncorrectError,
) -> JSONResponse:
    """Хэндлер для возврата ошибки при попытке отслеживания некорректной ссылки.

    Args:
        request (Request): экземпляр класса запроса
        exc (LinkIsIncorrectError): экземпляр класса ошибки

    Returns:
        JSONResponse: json ответ

    """
    logger.exception("Попытка отслеживания некорректной ссылки", error=exc.msg)

    error = ApiErrorResponse(
        description="Ссылка не существует или некорректна",
        code=ApiErrorCode.LINK_INCORRECT.value,
        exception_name=exc.__class__.__name__,
        exception_message=exc.msg,
        stacktrace=[],
    )

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST, content=error.model_dump(by_alias=True)
    )
