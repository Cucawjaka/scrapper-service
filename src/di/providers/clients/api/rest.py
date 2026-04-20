import asyncio
from collections.abc import AsyncGenerator
from typing import NewType

import httpx
from dishka import Provider, Scope, provide

from application.interfaces.clients.github_client import IGitHubClient
from application.interfaces.clients.stackoverflow_client import IStackoverflowClient
from config import BaseApiUrlsConfig, HTTPClientsConfig, PollingConfig
from infrastructure.clients.api.github import GitHubAPIClient
from infrastructure.clients.api.stackoverflow import StackoverflowAPIClient

GitHubSemaphore = NewType("GitHubSemaphore", asyncio.Semaphore)
StackOverflowSemaphore = NewType("StackOverflowSemaphore", asyncio.Semaphore)

GitHubHttpxClient = NewType("GitHubHttpxClient", httpx.AsyncClient)
StackOverflowHttpxClient = NewType("StackOverflowHttpxClient", httpx.AsyncClient)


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
    ) -> AsyncGenerator[GitHubHttpxClient, None]:
        """Создает httpx клиента для работы с github api."""
        client = httpx.AsyncClient(base_url=base_api_urls_config.base_github_api_url)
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
    ) -> AsyncGenerator[StackOverflowHttpxClient, None]:
        """Создает httpx клиента для работы со stackoverflow api."""
        client = httpx.AsyncClient(
            base_url=base_api_urls_config.base_stackoverflow_api_url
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
    def github_api_client(
        self,
        github_httpx: GitHubHttpxClient,
        github_semaphore: GitHubSemaphore,
    ) -> IGitHubClient:
        """Создает экземпляр GitHubAPIClient."""
        return GitHubAPIClient(client=github_httpx, semaphore=github_semaphore)

    @provide(scope=Scope.APP)
    def stackoverflow_api_client(
        self,
        stackoverflow_httpx: StackOverflowHttpxClient,
        stackoverflow_semaphore: StackOverflowSemaphore,
    ) -> IStackoverflowClient:
        """Создает экземпляр StackoverflowAPIClient."""
        return StackoverflowAPIClient(
            client=stackoverflow_httpx, semaphore=stackoverflow_semaphore
        )
