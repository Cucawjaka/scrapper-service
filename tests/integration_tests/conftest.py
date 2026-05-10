import asyncio
from collections.abc import AsyncGenerator, Generator
from contextlib import nullcontext

import httpx
import pytest
import pytest_asyncio
from aiomisc import CircuitBreaker
from pytest_httpserver import HTTPServer
from pytest_mock import MockerFixture, MockType

from infrastructure.clients.api.github import GitHubAPIClient
from infrastructure.clients.api.protected_http_client import ProtectedHTTPClient
from infrastructure.clients.api.stackoverflow import StackoverflowAPIClient

TEST_SERVER_HOST = "127.0.0.1"


@pytest.fixture
def semaphore() -> asyncio.Semaphore:
    """Возвращает семафор для ограничения количества одновременных запросов к API."""
    return asyncio.Semaphore(10)


@pytest.fixture
def mock_api_server() -> Generator[HTTPServer, None, None]:
    """Возвращает мок-сервер для имитации API github.com и stackoverflow.com."""
    server = HTTPServer(host=TEST_SERVER_HOST, port=0)
    server.start()
    server.no_handler_status_code = 404

    try:
        yield server
    finally:
        server.clear()
        server.stop()


@pytest_asyncio.fixture
async def github_httpx_client(
    mock_api_server: HTTPServer,
) -> AsyncGenerator[httpx.AsyncClient, None]:
    """Возвращает HTTP-клиент для взаимодействия с мок-сервером github.com."""
    async with httpx.AsyncClient(
        base_url=mock_api_server.url_for("/github"),
        timeout=0.3,
    ) as client:
        yield client


@pytest_asyncio.fixture
async def stackoverflow_httpx_client(
    mock_api_server: HTTPServer,
) -> AsyncGenerator[httpx.AsyncClient, None]:
    """Возвращает HTTP-клиент для взаимодействия с мок-сервером stackoverflow.com."""
    async with httpx.AsyncClient(
        base_url=mock_api_server.url_for("/stackoverflow"),
        timeout=0.3,
    ) as client:
        yield client


@pytest.fixture
def polling_config(mocker: MockerFixture) -> MockType:
    """Создает экземпляр PollingConfig."""
    config = mocker.Mock()

    config.retryable_status_codes = frozenset({500})
    config.wait_strategy = "CONSTANT"
    config.wait_interval = 1
    config.max_interval = 1
    config.external_api_retry_attempts = 1

    return config


@pytest.fixture
def circuit_breaker_mock(mocker: MockerFixture) -> MockType:
    """Создает mock CircuitBreaker."""
    circuit_breaker = mocker.Mock(spec=CircuitBreaker)
    circuit_breaker.context.return_value = nullcontext()
    return circuit_breaker


@pytest.fixture
def github_retryable_client(
    github_httpx_client: httpx.AsyncClient,
    polling_config: MockType,
    semaphore: asyncio.Semaphore,
    circuit_breaker_mock: MockType,
) -> ProtectedHTTPClient:
    """Создает клиент для выполнения http запросов с retry."""
    return ProtectedHTTPClient(
        client=github_httpx_client,
        config=polling_config,
        circuit_breaker=circuit_breaker_mock,
        semaphore=semaphore,
    )


@pytest.fixture
def stackoverflow_retryable_client(
    stackoverflow_httpx_client: httpx.AsyncClient,
    polling_config: MockType,
    semaphore: asyncio.Semaphore,
    circuit_breaker_mock: MockType,
) -> ProtectedHTTPClient:
    """Создает клиент для выполнения http запросов с retry."""
    return ProtectedHTTPClient(
        client=stackoverflow_httpx_client,
        config=polling_config,
        circuit_breaker=circuit_breaker_mock,
        semaphore=semaphore,
    )


@pytest.fixture
def github_api_client(
    github_retryable_client: ProtectedHTTPClient,
) -> GitHubAPIClient:
    """Возвращает экземпляр GitHubAPIClient для тестов."""
    return GitHubAPIClient(client=github_retryable_client)


@pytest.fixture
def stackoverflow_api_client(
    stackoverflow_retryable_client: ProtectedHTTPClient,
) -> StackoverflowAPIClient:
    """Возвращает экземпляр StackoverflowAPIClient для тестов."""
    return StackoverflowAPIClient(client=stackoverflow_retryable_client)
