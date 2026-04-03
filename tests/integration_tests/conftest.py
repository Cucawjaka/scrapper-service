import asyncio
from collections.abc import AsyncGenerator, Generator

import httpx
import pytest
import pytest_asyncio
from pytest_httpserver import HTTPServer

from infrastructure.clients.api.github import GitHubAPIClient
from infrastructure.clients.api.stackoverflow import StackoverflowAPIClient

TEST_SERVER_HOST = "127.0.0.1"
TEST_SERVER_PORT = 18080


@pytest.fixture
def semaphore() -> asyncio.Semaphore:
    """Возвращает семафор для ограничения количества одновременных запросов к API."""
    return asyncio.Semaphore(10)


@pytest.fixture
def mock_api_server() -> Generator[HTTPServer, None, None]:
    """Возвращает мок-сервер для имитации API github.com и stackoverflow.com."""
    server = HTTPServer(host=TEST_SERVER_HOST, port=TEST_SERVER_PORT)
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
        timeout=5.0,
    ) as client:
        yield client


@pytest_asyncio.fixture
async def stackoverflow_httpx_client(
    mock_api_server: HTTPServer,
) -> AsyncGenerator[httpx.AsyncClient, None]:
    """Возвращает HTTP-клиент для взаимодействия с мок-сервером stackoverflow.com."""
    async with httpx.AsyncClient(
        base_url=mock_api_server.url_for("/stackoverflow"),
        timeout=5.0,
    ) as client:
        yield client


@pytest.fixture
def github_api_client(
    github_httpx_client: httpx.AsyncClient,
    semaphore: asyncio.Semaphore,
) -> GitHubAPIClient:
    """Возвращает экземпляр GitHubAPIClient для тестов."""
    return GitHubAPIClient(
        client=github_httpx_client,
        semaphore=semaphore,
    )


@pytest.fixture
def stackoverflow_api_client(
    stackoverflow_httpx_client: httpx.AsyncClient,
    semaphore: asyncio.Semaphore,
) -> StackoverflowAPIClient:
    """Возвращает экземпляр StackoverflowAPIClient для тестов."""
    return StackoverflowAPIClient(
        client=stackoverflow_httpx_client,
        semaphore=semaphore,
    )
