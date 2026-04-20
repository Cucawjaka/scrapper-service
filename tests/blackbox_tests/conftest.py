from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from config import AppConfig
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

    app_config = AppConfig(db_access_type="IN_MEMORY", bot_access_type="REST")

    container = create_container(
        app_config=app_config,
        external_api_clients_provider=ApiNoopClientsProvider(),
        bot_client_provider=BotNoopClientsProvider(),
    )
    polling_supervisor = mocker.AsyncMock()
    notify_runner = mocker.AsyncMock()
    app = create_app(
        polling_supervisor=polling_supervisor,
        notify_runner=notify_runner,
        container=container,
        test_mode=True,
    )

    with TestClient(app) as test_client:
        yield test_client
