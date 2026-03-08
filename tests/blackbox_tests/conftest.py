from collections.abc import Generator
from datetime import UTC, datetime

import pytest
from dishka import Provider, Scope
from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from application.dto.notification import LinkPollResultDTO
from di.container import create_container
from infrastructure.clients.api.github import GitHubAPIClient
from infrastructure.clients.api.stackoverflow import StackoverflowAPIClient
from infrastructure.clients.bot.rest import RestBotClient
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

    github_client_mock = mocker.AsyncMock(spec=GitHubAPIClient)
    github_client_mock.get.side_effect = lambda link: LinkPollResultDTO(
        link=link,
        last_updated_at=datetime.now(tz=UTC),
    )

    stackoverflow_client_mock = mocker.AsyncMock(spec=StackoverflowAPIClient)
    bot_client_mock = mocker.AsyncMock(spec=RestBotClient)

    provider.provide(lambda: github_client_mock, provides=GitHubAPIClient)
    provider.provide(lambda: stackoverflow_client_mock, provides=StackoverflowAPIClient)
    provider.provide(lambda: bot_client_mock, provides=RestBotClient)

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

    container = create_container(extra_providers=(test_clients_provider,))
    polling_runner = mocker.AsyncMock()
    app = create_app(polling_runner, container, test_mode=True)

    with TestClient(app) as test_client:
        yield test_client
