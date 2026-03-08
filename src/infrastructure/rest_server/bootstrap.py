import contextlib
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager

import structlog
from dishka import AsyncContainer
from dishka.integrations.fastapi import setup_dishka
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from application.use_cases.link_poll import LinkPollUseCase
from config import GRPCServerCongig
from errors.application import (
    ChatDoesNotExistError,
    ChatIsAlreadyRegisterError,
    LinkIsAlreadyTrackedError,
    LinkIsIncorrectError,
    LinkIsNotSupportedError,
    NotFoundError,
)
from infrastructure.grpc_server.bootstrap import create_server
from infrastructure.poller_runner import PollerRunner
from infrastructure.rest_server.api.chat_router import router as chat_router
from infrastructure.rest_server.api.link_router import router as link_router
from infrastructure.rest_server.exception_handlers import (
    chat_does_not_exist_exception_handler,
    chat_is_already_register_exception_handler,
    link_is_already_tracked_exception_handler,
    link_is_incorrect_exception_handler,
    link_is_not_supported_exception_handler,
    not_found_exception_handler,
    validation_exception_handler,
)
from infrastructure.rest_server.middlewares.log import log_middleware

logger = structlog.get_logger(__name__)


def create_lifespan(
    container: AsyncContainer,
    polling_runner: PollerRunner,
    *,
    test_mode: bool = False,
    grpc_mode: bool = False,
) -> Callable[[FastAPI], contextlib.AbstractAsyncContextManager[None]]:
    """Создает lifespan для FastAPI приложения.

    Args:
        container (AsyncContainer): IoC контейнер
        polling_runner (PollerRunner): диспетчер поллинга ссылок
        test_mode (bool): флаг тестового режима
        grpc_mode (bool): флаг gRPC режима

    Returns:
        Callable[[FastAPI], contextlib.AbstractAsyncContextManager[None]]:
        настроенный lifespan для FastAPI приложения

    """

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:  # noqa: ARG001
        if not test_mode:
            async with container() as request_container:
                use_case = await request_container.get(LinkPollUseCase)
                polling_runner.start(use_case)

        if grpc_mode:
            grpc_config = await container.get(GRPCServerCongig)
            grpc_server = create_server(
                container=container, grpc_endpoint=grpc_config.grpc_server_endpoint
            )

            await grpc_server.start()
            logger.info(
                "gRPC сервер запущен", endpoint=grpc_config.grpc_server_endpoint
            )

        try:
            yield
        finally:
            if not test_mode:
                await polling_runner.stop()

            if grpc_mode:
                await grpc_server.stop(None)
                logger.info("gRPC сервер остановлен")

            await container.close()

    return lifespan


def create_app(
    polling_runner: PollerRunner,
    container: AsyncContainer,
    *,
    test_mode: bool = False,
    grpc_mode: bool = False,
) -> FastAPI:
    """Создает FastAPI приложение с настроенным lifespan.

    Args:
        container (AsyncContainer): IoC контейнер
        polling_runner (PollerRunner): диспетчер поллинга ссылок
        test_mode (bool): флаг тестового режима
        grpc_mode (bool): флаг gRPC режима

    Returns:
        FastAPI: FastAPI приложение

    """
    app = FastAPI(
        lifespan=create_lifespan(
            container, polling_runner, test_mode=test_mode, grpc_mode=grpc_mode
        ),
        docs_url="/docs",
        title="Scrapper Service",
    )

    setup_dishka(container=container, app=app)

    app.middleware("http")(log_middleware)

    app.include_router(chat_router)
    app.include_router(link_router)

    app.exception_handler(RequestValidationError)(validation_exception_handler)
    app.exception_handler(ChatIsAlreadyRegisterError)(
        chat_is_already_register_exception_handler
    )
    app.exception_handler(ChatDoesNotExistError)(chat_does_not_exist_exception_handler)
    app.exception_handler(LinkIsAlreadyTrackedError)(
        link_is_already_tracked_exception_handler
    )
    app.exception_handler(NotFoundError)(not_found_exception_handler)
    app.exception_handler(LinkIsNotSupportedError)(
        link_is_not_supported_exception_handler
    )
    app.exception_handler(LinkIsIncorrectError)(link_is_incorrect_exception_handler)

    return app
