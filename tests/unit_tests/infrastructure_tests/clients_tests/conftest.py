import asyncio
from contextlib import nullcontext

import httpx
import pytest
from aiomisc import CircuitBreaker
from pytest_mock import AsyncMockType, MockerFixture, MockType

import infrastructure.grpc.protos.bot_service.bot_service_pb2_grpc as pb2_grpc
from application.dto.request_context import RequestContextDTO
from errors.infrastructure import RetryableHTTPError
from infrastructure.clients.api.github import GitHubAPIClient
from infrastructure.clients.api.protected_http_client import ProtectedHTTPClient
from infrastructure.clients.api.stackoverflow import StackoverflowAPIClient
from infrastructure.clients.bot.grpc import GRPCBotClient
from infrastructure.clients.bot.rest import RestBotClient


@pytest.fixture
def mock_httpx_client(mocker: MockerFixture) -> AsyncMockType:
    """Создает мок http клиента."""
    return mocker.AsyncMock(spec=httpx.AsyncClient)


@pytest.fixture
def mock_protected_client(mocker: MockerFixture) -> AsyncMockType:
    """Создает мок ProtectedHTTPClient клиента."""
    return mocker.AsyncMock(spec=ProtectedHTTPClient)


@pytest.fixture
def mock_circuit_breaker(mocker: MockerFixture) -> MockType:
    """Создает mock CircuitBreaker."""
    circuit_breaker = mocker.Mock(spec=CircuitBreaker)
    circuit_breaker.context.return_value = nullcontext()
    return circuit_breaker


@pytest.fixture
def semaphore() -> asyncio.Semaphore:
    """Возвращает семафор для ограничения количества одновременных запросов к API."""
    return asyncio.Semaphore(10)


@pytest.fixture
def polling_config(mocker: MockerFixture) -> MockType:
    """Создает экземпляр PollingConfig."""
    config = mocker.Mock()

    config.retryable_status_codes = frozenset({500})
    config.wait_strategy = "CONSTANT"
    config.wait_interval = 0.1
    config.max_interval = 1
    config.external_api_retry_attempts = 3

    return config


@pytest.fixture
def protected_client(
    mock_httpx_client: AsyncMockType,
    mock_circuit_breaker: MockType,
    semaphore: asyncio.Semaphore,
    polling_config: MockType,
) -> ProtectedHTTPClient:
    """Создает экземпляр ProtectedHTTPClient клиента."""
    return ProtectedHTTPClient(
        client=mock_httpx_client,
        config=polling_config,
        circuit_breaker=mock_circuit_breaker,
        semaphore=semaphore,
    )


@pytest.fixture
def circuit_breaker() -> CircuitBreaker:
    """Создает экземпляр CircuitBreaker."""
    return CircuitBreaker(
        error_ratio=0.5,
        response_time=1,
        exceptions=[RetryableHTTPError],
        broken_time=0.1,
        recovery_time=0.1,
        passing_time=0.1,
    )


@pytest.fixture
def protected_client_with_circuit_breaker(
    mock_httpx_client: AsyncMockType,
    circuit_breaker: CircuitBreaker,
    semaphore: asyncio.Semaphore,
    polling_config: MockType,
) -> ProtectedHTTPClient:
    """Создает экземпляр ProtectedHTTPClient клиента."""
    polling_config.external_api_retry_attempts = 1
    return ProtectedHTTPClient(
        client=mock_httpx_client,
        config=polling_config,
        circuit_breaker=circuit_breaker,
        semaphore=semaphore,
    )


@pytest.fixture
def github_client(mock_protected_client: AsyncMockType) -> GitHubAPIClient:
    """Создает экземпляр GitHubAPIClient."""
    return GitHubAPIClient(client=mock_protected_client)


@pytest.fixture
def stackoverflow_client(
    mock_protected_client: AsyncMockType,
) -> StackoverflowAPIClient:
    """Создает экземпляр StackoverflowAPIClient."""
    return StackoverflowAPIClient(client=mock_protected_client)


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
