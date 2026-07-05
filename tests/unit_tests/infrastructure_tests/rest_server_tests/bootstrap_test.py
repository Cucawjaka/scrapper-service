from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import pytest
from dishka import AsyncContainer
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from infrastructure.rest_server.bootstrap import create_app, create_lifespan


@pytest.mark.asyncio
async def test_create_lifespan_in_test_mode(mocker: MockerFixture) -> None:
    """Проверяет работу lifespan в тестовом режиме."""
    container = mocker.Mock()
    container.close = mocker.AsyncMock()

    polling_supervisor = mocker.Mock()
    notify_runner = mocker.Mock()
    polling_supervisor.start = mocker.Mock()
    polling_supervisor.stop = mocker.AsyncMock()

    app_config = mocker.Mock()
    app_config.test_mode = True
    app_config.grpc_server_mode = False
    app_config.limiter_mode = False

    rest_server_config = mocker.Mock()
    rest_server_config.rest_server_host = "0.0.0.0"  # noqa: S104
    rest_server_config.metrics_port = 8011

    lifespan = create_lifespan(
        container=container,
        polling_supervisor=polling_supervisor,
        tracked_links_metrics_runner=mocker.Mock(),
        pushgateway_metrics_runner=mocker.Mock(),
        notify_runner=notify_runner,
        app_config=app_config,
        rest_server_config=rest_server_config,
    )

    @asynccontextmanager
    async def run() -> AsyncGenerator[None, None]:
        async with lifespan(FastAPI()):
            yield

    async with run():
        pass

    polling_supervisor.start.assert_not_called()
    polling_supervisor.stop.assert_not_awaited()
    container.close.assert_awaited_once()


def test_lifespan(mocker: MockerFixture) -> None:
    """Проверяет корректную работу lifespan событий."""
    container = mocker.Mock(spec=AsyncContainer)

    grpc_config = mocker.Mock()
    grpc_config.grpc_server_endpoint = "127.0.0.1:50051"
    container.get = mocker.AsyncMock(return_value=grpc_config)

    polling_supervisor = mocker.Mock()

    notify_runner = mocker.Mock()
    notify_runner.stop = mocker.AsyncMock()

    grpc_server = mocker.AsyncMock()

    mocker.patch(
        "infrastructure.rest_server.bootstrap.create_server",
        return_value=grpc_server,
    )

    app_config = mocker.Mock()
    app_config.test_mode = False
    app_config.grpc_server_mode = True
    app_config.limiter_mode = False

    rest_server_config = mocker.Mock()

    app = create_app(
        polling_supervisor=polling_supervisor,
        notify_runner=notify_runner,
        tracked_links_metrics_runner=mocker.Mock(),
        pushgateway_metrics_runner=mocker.Mock(),
        container=container,
        app_config=app_config,
        rest_server_config=rest_server_config,
    )

    with TestClient(app):
        polling_supervisor.start.assert_called_once()
        notify_runner.start.assert_called_once_with(container=container)
        grpc_server.start.assert_awaited_once()

    polling_supervisor.stop.assert_called_once()
    notify_runner.stop.assert_awaited_once()
    grpc_server.stop.assert_awaited_once()
    container.close.assert_awaited_once()


def test_lifespan_with_errors(mocker: MockerFixture) -> None:
    """Проверяет обработку ошибок в lifespan."""
    container = mocker.Mock(spec=AsyncContainer)

    grpc_config = mocker.Mock()
    grpc_config.grpc_server_endpoint = "127.0.0.1:50051"
    container.get = mocker.AsyncMock(return_value=grpc_config)

    polling_supervisor = mocker.Mock()

    notify_runner = mocker.Mock()
    notify_runner.stop.side_effect = RuntimeError("test")

    grpc_server = mocker.AsyncMock()

    mocker.patch(
        "infrastructure.rest_server.bootstrap.create_server",
        return_value=grpc_server,
    )

    polling_supervisor.stop.side_effect = RuntimeError("test")
    container.close.side_effect = RuntimeError("test")
    grpc_server.stop.side_effect = RuntimeError("test")

    app_config = mocker.Mock()
    app_config.test_mode = False
    app_config.grpc_server_mode = True
    app_config.limiter_mode = False

    rest_server_config = mocker.Mock()

    app = create_app(
        polling_supervisor,
        notify_runner,
        tracked_links_metrics_runner=mocker.Mock(),
        pushgateway_metrics_runner=mocker.Mock(),
        container=container,
        app_config=app_config,
        rest_server_config=rest_server_config,
    )

    with TestClient(app) as _:
        polling_supervisor.start.assert_called_once()

    polling_supervisor.stop.assert_called_once()
    container.close.assert_awaited_once()


def test_create_app(mocker: MockerFixture) -> None:
    """Проверяет сборку FastAPI приложения."""
    polling_supervisor = mocker.Mock()
    notify_runner = mocker.Mock()
    container = mocker.Mock()
    app_mock = mocker.Mock()

    create_lifespan_mock = mocker.patch(
        "infrastructure.rest_server.bootstrap.create_lifespan",
        return_value="lifespan",
    )
    setup_dishka_mock = mocker.patch(
        "infrastructure.rest_server.bootstrap.setup_dishka"
    )

    mocker.patch("infrastructure.rest_server.bootstrap.FastAPI", return_value=app_mock)

    app_config = mocker.Mock()
    app_config.test_mode = False
    app_config.grpc_server_mode = False
    app_config.limiter_mode = False

    rest_server_config = mocker.Mock()
    rest_server_config.rest_server_host = "0.0.0.0"  # noqa: S104
    rest_server_config.metrics_port = 8011

    tracked_links_metrics_runner_mock = mocker.Mock()
    pushgateway_metrics_runner_mock = mocker.Mock()
    create_app(
        polling_supervisor=polling_supervisor,
        notify_runner=notify_runner,
        tracked_links_metrics_runner=tracked_links_metrics_runner_mock,
        pushgateway_metrics_runner=pushgateway_metrics_runner_mock,
        container=container,
        app_config=app_config,
        rest_server_config=rest_server_config,
    )

    create_lifespan_mock.assert_called_once_with(
        container=container,
        polling_supervisor=polling_supervisor,
        tracked_links_metrics_runner=tracked_links_metrics_runner_mock,
        pushgateway_metrics_runner=pushgateway_metrics_runner_mock,
        notify_runner=notify_runner,
        app_config=app_config,
        rest_server_config=rest_server_config,
    )
    setup_dishka_mock.assert_called_once_with(container=container, app=app_mock)

    app_mock.middleware.assert_called_once_with("http")
    assert app_mock.include_router.call_count == 2  # noqa: PLR2004
    assert app_mock.exception_handler.call_count == 9  # noqa: PLR2004
