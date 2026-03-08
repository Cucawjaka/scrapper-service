from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import pytest
from dishka import AsyncContainer
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from infrastructure.poller_runner import PollerRunner
from infrastructure.rest_server.bootstrap import create_app, create_lifespan


@pytest.mark.asyncio
async def test_create_lifespan_in_test_mode(mocker: MockerFixture) -> None:
    """Проверяет работу lifespan в тестовом режиме."""
    container = mocker.Mock()
    container.close = mocker.AsyncMock()

    polling_runner = mocker.Mock()
    polling_runner.start = mocker.Mock()
    polling_runner.stop = mocker.AsyncMock()

    lifespan = create_lifespan(
        container=container,
        polling_runner=polling_runner,
        test_mode=True,
        grpc_mode=False,
    )

    @asynccontextmanager
    async def run() -> AsyncGenerator[None, None]:
        async with lifespan(FastAPI()):
            yield

    async with run():
        pass

    polling_runner.start.assert_not_called()
    polling_runner.stop.assert_not_awaited()
    container.close.assert_awaited_once()


def test_lifespan(mocker: MockerFixture) -> None:
    """Проверяет корректную работу lifespan сообытий."""
    container = mocker.Mock(spec=AsyncContainer)
    polling_runner = mocker.AsyncMock(PollerRunner)

    request_container = mocker.AsyncMock()

    container_cm = mocker.AsyncMock()
    container_cm.__aenter__.return_value = request_container
    container_cm.__aexit__.return_value = None

    container.return_value = container_cm

    app = create_app(polling_runner, container)

    with TestClient(app) as _:
        polling_runner.start.assert_called_once()

    polling_runner.stop.assert_awaited_once()
    container.close.assert_awaited_once()


def test_create_app(mocker: MockerFixture) -> None:
    """Проверяет сборку FastAPI приложения."""
    polling_runner = mocker.Mock()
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

    create_app(polling_runner=polling_runner, container=container)

    create_lifespan_mock.assert_called_once_with(
        container,
        polling_runner,
        test_mode=False,
        grpc_mode=False,
    )
    setup_dishka_mock.assert_called_once_with(container=container, app=app_mock)

    app_mock.middleware.assert_called_once_with("http")
    assert app_mock.include_router.call_count == 2  # noqa: PLR2004
    assert app_mock.exception_handler.call_count == 7  # noqa: PLR2004
