import asyncio
import contextlib
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

import structlog
from dishka import AsyncContainer
from dishka.integrations.fastapi import setup_dishka
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from prometheusrock import PrometheusMiddleware  # type: ignore[import-untyped]
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from config import AppConfig, GRPCServerConfig, RestServerConfig
from errors.application import (
    ChatDoesNotExistError,
    ChatIsAlreadyRegisterError,
    LinkIsAlreadyTrackedError,
    LinkIsIncorrectError,
    LinkIsNotSupportedError,
    NotFoundError,
)
from errors.infrastructure import ChatIdMissingError
from infrastructure.grpc_server.bootstrap import create_server
from infrastructure.metrics.http_server import start_metrics_server
from infrastructure.polling_supervisor import PollingSupervisor
from infrastructure.rest_server.api.chat_router import router as chat_router
from infrastructure.rest_server.api.link_router import router as link_router
from infrastructure.rest_server.exception_handlers import (
    chat_does_not_exist_exception_handler,
    chat_is_already_register_exception_handler,
    chat_is_missing_error_handler,
    link_is_already_tracked_exception_handler,
    link_is_incorrect_exception_handler,
    link_is_not_supported_exception_handler,
    not_found_exception_handler,
    validation_exception_handler,
)
from infrastructure.rest_server.limiter.limiter import limiter, setup_rate_limits
from infrastructure.rest_server.middlewares.log import log_middleware
from infrastructure.runners.notify import NotifyRunner
from infrastructure.runners.pushgateway_metrics import PushgatewayMetricsRunner
from infrastructure.runners.tracked_links_metrics import TrackedLinksMetricsRunner

if TYPE_CHECKING:
    from threading import Thread
    from wsgiref.simple_server import WSGIServer

    from grpc.aio import Server

logger = structlog.get_logger(__name__)


def create_lifespan(  # noqa: C901, PLR0915
    container: AsyncContainer,
    polling_supervisor: PollingSupervisor,
    notify_runner: NotifyRunner,
    tracked_links_metrics_runner: TrackedLinksMetricsRunner,
    pushgateway_metrics_runner: PushgatewayMetricsRunner,
    app_config: AppConfig,
    rest_server_config: RestServerConfig,
) -> Callable[[FastAPI], contextlib.AbstractAsyncContextManager[None]]:
    """Создает lifespan для FastAPI приложения.

    Args:
        container (AsyncContainer): IoC контейнер
        polling_supervisor (PollingSupervisor): диспетчер поллинга ссылок
        notify_runner (NotifyRunner): диспетчер отправки уведомлений
        tracked_links_metrics_runner (TrackedLinksMetricsRunner): собирает метрики с бд
        pushgateway_metrics_runner (PushgatewayMetricsRunner): отправляет метрики
            в pushgateway
        app_config (AppConfig): класс с конфигурацией приложения
        rest_server_config (RestServerConfig): конфигурация веб сервера

    Returns:
        Callable[[FastAPI], contextlib.AbstractAsyncContextManager[None]]:
        настроенный lifespan для FastAPI приложения

    """

    @asynccontextmanager
    async def lifespan(  # noqa: C901, PLR0912, PLR0915
        app: FastAPI,  # noqa: ARG001
    ) -> AsyncGenerator[None, None]:
        grpc_server: Server | None = None

        metrics_server: WSGIServer | None = None
        metrics_thread: Thread | None = None

        try:
            tracked_links_metrics_runner.start(container=container)

            if app_config.monitoring_model == "PUSH":
                pushgateway_metrics_runner.start()
            elif app_config.monitoring_model == "PULL":
                metrics_server, metrics_thread = start_metrics_server(
                    port=rest_server_config.metrics_port,
                    host=rest_server_config.rest_server_host,
                )

            if not app_config.test_mode:
                polling_supervisor.start()
                notify_runner.start(container=container)

            if app_config.grpc_server_mode:
                grpc_config = await container.get(GRPCServerConfig)
                grpc_server = create_server(
                    container=container, grpc_endpoint=grpc_config.grpc_server_endpoint
                )

                await grpc_server.start()
                logger.info(
                    "gRPC сервер запущен", endpoint=grpc_config.grpc_server_endpoint
                )

            yield
        finally:
            if metrics_server is not None:
                try:
                    await asyncio.to_thread(metrics_server.shutdown)
                    metrics_server.server_close()

                    if metrics_thread is not None:
                        metrics_thread.join(timeout=5)
                except Exception:
                    logger.exception("Ошибка при остановки metrics server")

            if app_config.monitoring_model == "PUSH":
                try:
                    await pushgateway_metrics_runner.stop()
                except Exception:
                    logger.exception("Ошибка при остановке pushgateway_metrics_runner")

            try:
                await pushgateway_metrics_runner.stop()
            except Exception:
                logger.exception("Ошибка при остановке pushgateway_metrics_runner")

            if not app_config.test_mode:
                try:
                    await notify_runner.stop()
                except Exception:
                    logger.exception("Ошибка при остановке notify_runner")

                try:
                    await asyncio.to_thread(polling_supervisor.stop)
                except Exception:
                    logger.exception("Ошибка при остановке polling_supervisor")

            if app_config.grpc_server_mode and grpc_server is not None:
                try:
                    await grpc_server.stop(None)
                    logger.info("gRPC сервер остановлен")
                except Exception:
                    logger.exception("Ошибка при остановке gRPC сервера")

            try:
                await container.close()
            except Exception:
                logger.exception("Ошибка при закрытии IoC контейнера")

    return lifespan


def create_app(
    polling_supervisor: PollingSupervisor,
    notify_runner: NotifyRunner,
    tracked_links_metrics_runner: TrackedLinksMetricsRunner,
    pushgateway_metrics_runner: PushgatewayMetricsRunner,
    container: AsyncContainer,
    app_config: AppConfig,
    rest_server_config: RestServerConfig,
) -> FastAPI:
    """Создает FastAPI приложение с настроенным lifespan.

    Args:
        container (AsyncContainer): IoC контейнер
        polling_supervisor (PollingSupervisor): диспетчер поллинга ссылок
        notify_runner (NotifyRunner): диспетчер отправки уведомлений
        tracked_links_metrics_runner (TrackedLinksMetricsRunner): собирает метрики с бд
        pushgateway_metrics_runner (PushgatewayMetricsRunner): отправляет метрики
            в pushgateway
        app_config (AppConfig): класс с конфигурацией приложения
        rest_server_config (RestServerConfig): класс с конфигурацией веб сервера

    Returns:
        FastAPI: FastAPI приложение

    """
    app = FastAPI(
        lifespan=create_lifespan(
            container=container,
            polling_supervisor=polling_supervisor,
            notify_runner=notify_runner,
            tracked_links_metrics_runner=tracked_links_metrics_runner,
            pushgateway_metrics_runner=pushgateway_metrics_runner,
            app_config=app_config,
            rest_server_config=rest_server_config,
        ),
        docs_url="/docs",
        title="Scrapper Service",
    )

    setup_dishka(container=container, app=app)

    app.middleware("http")(log_middleware)
    app.add_middleware(
        PrometheusMiddleware,
        app_name="scrapper-service",
        remove_labels=["headers"],
    )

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
    app.exception_handler(ChatIdMissingError)(chat_is_missing_error_handler)
    app.exception_handler(RateLimitExceeded)(_rate_limit_exceeded_handler)

    setup_rate_limits(config=rest_server_config)
    limiter.enabled = app_config.limiter_mode
    app.state.limiter = limiter

    return app
