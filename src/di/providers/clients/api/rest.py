import asyncio
from collections.abc import AsyncGenerator
from typing import NewType

import httpx
from aiomisc import CircuitBreaker
from dishka import Provider, Scope, provide

from application.interfaces.clients.github_client import IGitHubClient
from application.interfaces.clients.stackoverflow_client import IStackoverflowClient
from config import (
    BaseApiUrlsConfig,
    CircuitBreakerConfig,
    HTTPClientsConfig,
    PollingConfig,
)
from errors.infrastructure import RetryableHTTPError
from infrastructure.clients.api.github import GitHubAPIClient
from infrastructure.clients.api.protected_http_client import ProtectedHTTPClient
from infrastructure.clients.api.stackoverflow import StackoverflowAPIClient

GitHubSemaphore = NewType("GitHubSemaphore", asyncio.Semaphore)
StackOverflowSemaphore = NewType("StackOverflowSemaphore", asyncio.Semaphore)

GitHubHttpxClient = NewType("GitHubHttpxClient", httpx.AsyncClient)
StackOverflowHttpxClient = NewType("StackOverflowHttpxClient", httpx.AsyncClient)

GitHubProtectedHTTPClient = NewType("GitHubProtectedHTTPClient", ProtectedHTTPClient)
StackOverflowProtectedHTTPClient = NewType(
    "StackOverflowProtectedHTTPClient", ProtectedHTTPClient
)

GitHubCircuitBreaker = NewType("GitHubCircuitBreaker", CircuitBreaker)
StackOverflowCircuitBreaker = NewType("StackOverflowCircuitBreaker", CircuitBreaker)


class RestApiClientsProvider(Provider):
    """Провайдер для разрешения зависимостей, связанных с клиентами внешних апи."""

    @provide(scope=Scope.APP)
    def github_semaphore(self, config: PollingConfig) -> GitHubSemaphore:
        """Создает семафор для ограничения количества одновременных запросов к апи."""
        semaphore = asyncio.Semaphore(config.github_parallel_requests_limit)
        return GitHubSemaphore(semaphore)

    @provide(scope=Scope.APP)
    def stackoverflow_semaphore(self, config: PollingConfig) -> StackOverflowSemaphore:
        """Создает семафор для ограничения количества одновременных запросов к апи."""
        semaphore = asyncio.Semaphore(config.stackoverflow_parallel_requests_limit)
        return StackOverflowSemaphore(semaphore)

    @provide(scope=Scope.APP)
    async def github_httpx(
        self,
        rest_client_config: HTTPClientsConfig,
        base_api_urls_config: BaseApiUrlsConfig,
        polling_config: PollingConfig,
    ) -> AsyncGenerator[GitHubHttpxClient, None]:
        """Создает httpx клиента для работы с github api."""
        client = httpx.AsyncClient(
            base_url=base_api_urls_config.base_github_api_url,
            timeout=polling_config.external_api_timeout_seconds,
        )
        client.headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {rest_client_config.github_token}",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        try:
            yield GitHubHttpxClient(client)
        finally:
            await client.aclose()

    @provide(scope=Scope.APP)
    async def stackoverflow_httpx(
        self,
        rest_client_config: HTTPClientsConfig,
        base_api_urls_config: BaseApiUrlsConfig,
        polling_config: PollingConfig,
    ) -> AsyncGenerator[StackOverflowHttpxClient, None]:
        """Создает httpx клиента для работы со stackoverflow api."""
        client = httpx.AsyncClient(
            base_url=base_api_urls_config.base_stackoverflow_api_url,
            timeout=polling_config.external_api_timeout_seconds,
        )
        client.params = {"site": "stackoverflow"}
        client.headers = {
            "Authorization": f"Bearer {rest_client_config.stackoverflow_token}"
        }
        try:
            yield StackOverflowHttpxClient(client)
        finally:
            await client.aclose()

    @provide(scope=Scope.APP)
    def github_circuit_breaker(
        self, config: CircuitBreakerConfig
    ) -> GitHubCircuitBreaker:
        """Возвращает экземлпяр circuit breaker для запросов к API github.com."""
        return GitHubCircuitBreaker(
            CircuitBreaker(
                error_ratio=config.failure_rate_threshold / 100,
                response_time=config.sliding_window_size_seconds,
                exceptions=[RetryableHTTPError],
                broken_time=config.wait_duration_in_open_state,
                recovery_time=config.wait_duration_in_half_open_state,
                passing_time=config.sliding_window_size_seconds,
            )
        )

    @provide(scope=Scope.APP)
    def stackoverflow_circuit_breaker(
        self, config: CircuitBreakerConfig
    ) -> StackOverflowCircuitBreaker:
        """Возвращает экземлпяр circuit breaker для запросов к API stackoverflow.com."""
        return StackOverflowCircuitBreaker(
            CircuitBreaker(
                error_ratio=config.failure_rate_threshold / 100,
                response_time=config.sliding_window_size_seconds,
                exceptions=[RetryableHTTPError],
                broken_time=config.wait_duration_in_open_state,
                recovery_time=config.wait_duration_in_half_open_state,
                passing_time=config.sliding_window_size_seconds,
            )
        )

    @provide(scope=Scope.APP)
    def github_protected_client(
        self,
        polling_config: PollingConfig,
        github_httpx: GitHubHttpxClient,
        github_semaphore: GitHubSemaphore,
        github_circuit_breaker: GitHubCircuitBreaker,
    ) -> GitHubProtectedHTTPClient:
        """Создает клиент для выполнения http запросов с retry."""
        return GitHubProtectedHTTPClient(
            ProtectedHTTPClient(
                client=github_httpx,
                config=polling_config,
                semaphore=github_semaphore,
                circuit_breaker=github_circuit_breaker,
            )
        )

    @provide(scope=Scope.APP)
    def stackoverflow_protected_client(
        self,
        polling_config: PollingConfig,
        stackoverflow_httpx: StackOverflowHttpxClient,
        stackoverflow_semaphore: StackOverflowSemaphore,
        stackoverflow_circuit_breaker: StackOverflowCircuitBreaker,
    ) -> StackOverflowProtectedHTTPClient:
        """Создает клиент для выполнения http запросов с retry."""
        return StackOverflowProtectedHTTPClient(
            ProtectedHTTPClient(
                client=stackoverflow_httpx,
                config=polling_config,
                semaphore=stackoverflow_semaphore,
                circuit_breaker=stackoverflow_circuit_breaker,
            )
        )

    @provide(scope=Scope.APP)
    def github_api_client(
        self, github_protected_client: GitHubProtectedHTTPClient
    ) -> IGitHubClient:
        """Создает экземпляр GitHubAPIClient."""
        return GitHubAPIClient(client=github_protected_client)

    @provide(scope=Scope.APP)
    def stackoverflow_api_client(
        self, stackoverflow_protected_client: StackOverflowProtectedHTTPClient
    ) -> IStackoverflowClient:
        """Создает экземпляр StackoverflowAPIClient."""
        return StackoverflowAPIClient(client=stackoverflow_protected_client)
