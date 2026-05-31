from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from di.container import create_container
from di.providers.clients.api.noop import ApiNoopClientsProvider
from di.providers.clients.bot.noop import BotNoopClientsProvider
from infrastructure.repositories.in_memory_storage import (
    chat_to_links,
    chats,
    link_to_chats,
    links,
    poll_state,
)
from infrastructure.rest_server.bootstrap import create_app


@pytest.fixture
def client(mocker: MockerFixture) -> Generator[TestClient, None, None]:
    """Создает клиент для тестирования FastAPI приложения."""
    chats.clear()
    links.clear()
    chat_to_links.clear()
    link_to_chats.clear()
    poll_state.clear()

    app_config = mocker.Mock()
    app_config.test_mode = True
    app_config.grpc_server_mode = False
    app_config.limiter_mode = False
    app_config.db_access_type = "IN_MEMORY"
    app_config.bot_access_type = "REST"
    app_config.cache_mode = False

    container = create_container(
        app_config=app_config,
        external_api_clients_provider=ApiNoopClientsProvider(),
        bot_client_provider=BotNoopClientsProvider(),
    )
    polling_supervisor = mocker.AsyncMock()
    notify_runner = mocker.AsyncMock()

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

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def client_with_limiter(mocker: MockerFixture) -> Generator[TestClient, None, None]:
    """Создает клиент для тестирования FastAPI приложения."""
    chats.clear()
    links.clear()
    chat_to_links.clear()
    link_to_chats.clear()
    poll_state.clear()

    app_config = mocker.Mock()
    app_config.test_mode = True
    app_config.grpc_server_mode = False
    app_config.limiter_mode = True
    app_config.db_access_type = "IN_MEMORY"
    app_config.bot_access_type = "REST"
    app_config.cache_mode = False

    container = create_container(
        app_config=app_config,
        external_api_clients_provider=ApiNoopClientsProvider(),
        bot_client_provider=BotNoopClientsProvider(),
    )
    polling_supervisor = mocker.AsyncMock()
    notify_runner = mocker.AsyncMock()

    rest_server_config = mocker.Mock()

    rest_server_config.chat_router_rate_limit = "2/minute"
    rest_server_config.link_router_rate_limit = "2/minute"
    rest_server_config.global_service_limit = "100/minute"

    app = create_app(
        polling_supervisor=polling_supervisor,
        notify_runner=notify_runner,
        tracked_links_metrics_runner=mocker.Mock(),
        pushgateway_metrics_runner=mocker.Mock(),
        container=container,
        app_config=app_config,
        rest_server_config=rest_server_config,
    )

    with TestClient(app) as test_client:
        yield test_client
