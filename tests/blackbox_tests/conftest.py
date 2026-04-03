from collections.abc import Generator
from datetime import UTC, datetime

import pytest
from dishka import Provider, Scope
from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from application.dto.notification import LinkPollResultDTO
from application.interfaces.clients.bot import IBotClient
from application.interfaces.clients.github_client import IGitHubClient
from application.interfaces.clients.stackoverflow_client import IStackoverflowClient
from config import AppConfig
from di.container import create_container
from infrastructure.repositories.in_memory_storage import (
    chat_to_links,
    chats,
    link_to_chats,
    links,
    poll_state,
)
from infrastructure.rest_server.bootstrap import create_app


@pytest.fixture
def test_clients_provider(mocker: MockerFixture) -> Provider:
    """Создает провайдер с замокаными http клиентами."""
    provider = Provider(scope=Scope.APP)

    github_client_mock = mocker.AsyncMock(spec=IGitHubClient)
    github_client_mock.get.side_effect = lambda link: LinkPollResultDTO(
        link=link,
        last_updated_at=datetime.now(tz=UTC),
    )

    stackoverflow_client_mock = mocker.AsyncMock(spec=IStackoverflowClient)
    bot_client_mock = mocker.AsyncMock(spec=IBotClient)

    provider.provide(lambda: github_client_mock, provides=IGitHubClient)
    provider.provide(lambda: stackoverflow_client_mock, provides=IStackoverflowClient)
    provider.provide(lambda: bot_client_mock, provides=IBotClient)

    return provider


@pytest.fixture
def client(
    mocker: MockerFixture,
    test_clients_provider: Provider,
) -> Generator[TestClient, None, None]:
    """Создает клиент для тестирования FastAPI приложения."""
    chats.clear()
    links.clear()
    chat_to_links.clear()
    link_to_chats.clear()
    poll_state.clear()

    app_config = AppConfig(db_access_type="IN_MEMORY", bot_access_type="NETWORK")

    container = create_container(
        app_config=app_config, clients_provider=test_clients_provider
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
