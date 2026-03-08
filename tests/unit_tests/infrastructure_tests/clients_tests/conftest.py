import asyncio

import httpx
import pytest
from pytest_mock import AsyncMockType, MockerFixture

import infrastructure.grpc.protos.bot_service.bot_service_pb2_grpc as pb2_grpc
from application.dto.request_context import RequestContextDTO
from infrastructure.clients.api.github import GitHubAPIClient
from infrastructure.clients.api.stackoverflow import StackoverflowAPIClient
from infrastructure.clients.bot.grpc import GRPCBotClient
from infrastructure.clients.bot.rest import RestBotClient


@pytest.fixture
def mock_httpx_client(mocker: MockerFixture) -> AsyncMockType:
    """Создает мок http клиента."""
    return mocker.AsyncMock(spec=httpx.AsyncClient)


@pytest.fixture
def github_client(mock_httpx_client: AsyncMockType) -> GitHubAPIClient:
    """Создает экземпляр GitHubAPIClient."""
    return GitHubAPIClient(client=mock_httpx_client, semaphore=asyncio.Semaphore(1))


@pytest.fixture
def stackoverflow_client(mock_httpx_client: AsyncMockType) -> StackoverflowAPIClient:
    """Создает экземпляр StackoverflowAPIClient."""
    return StackoverflowAPIClient(
        client=mock_httpx_client,
        semaphore=asyncio.Semaphore(1),
    )


@pytest.fixture
def rest_bot_client(mock_httpx_client: AsyncMockType) -> RestBotClient:
    """Создает экземпляр RestBotClient."""
    return RestBotClient(client=mock_httpx_client)


@pytest.fixture
def mock_bot_grpc_client(mocker: MockerFixture) -> AsyncMockType:
    """Создает мок grpc клиента BotServiceStub."""
    client = mocker.Mock(spec=pb2_grpc.BotServiceStub)
    client.ProcessUpdate = mocker.AsyncMock()
    return client


@pytest.fixture
def grpc_bot_client(mock_bot_grpc_client: AsyncMockType) -> GRPCBotClient:
    """Создает экземпляр grpc BotClient."""
    return GRPCBotClient(client=mock_bot_grpc_client)


@pytest.fixture
def context() -> RequestContextDTO:
    """Создает экземпляр RequestContextDTO для тестов."""
    return RequestContextDTO(trace_id="test")
