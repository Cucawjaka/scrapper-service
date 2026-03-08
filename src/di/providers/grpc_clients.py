import asyncio
from collections.abc import AsyncGenerator
from typing import NewType

import grpc
import httpx
from dishka import Provider, Scope, provide

import infrastructure.grpc.protos.bot_service.bot_service_pb2_grpc as pb2_grpc
from application.interfaces.clients.bot import IBotClient
from config import HTTPClientsConfig
from infrastructure.clients.api.github import (
    GITHUB_API_URL,
    GITHUB_PARALLEL_REQUESTS_LIMIT,
    GitHubAPIClient,
)
from infrastructure.clients.api.stackoverflow import (
    STACKOVERFLOW_API_URL,
    STACKOVERFLOW_PARALLEL_REQUESTS_LIMIT,
    StackoverflowAPIClient,
)
from infrastructure.clients.bot.grpc import GRPCBotClient

GitHubSemaphore = NewType("GitHubSemaphore", asyncio.Semaphore)
StackOverflowSemaphore = NewType("StackOverflowSemaphore", asyncio.Semaphore)

BotHttpxClient = NewType("BotHttpxClient", httpx.AsyncClient)
GitHubHttpxClient = NewType("GitHubHttpxClient", httpx.AsyncClient)
StackOverflowHttpxClient = NewType("StackOverflowHttpxClient", httpx.AsyncClient)


class GRPCClientsProvider(Provider):
    """Провайдер для разрешения зависимостей, связанных с клиентами."""

    @provide(scope=Scope.APP)
    def github_semaphore(self) -> GitHubSemaphore:
        """Создает семафор для ограничения количества одновременных запросов к апи."""
        semaphore = asyncio.Semaphore(GITHUB_PARALLEL_REQUESTS_LIMIT)
        return GitHubSemaphore(semaphore)

    @provide(scope=Scope.APP)
    def stackoverflow_semaphore(self) -> StackOverflowSemaphore:
        """Создает семафор для ограничения количества одновременных запросов к апи."""
        semaphore = asyncio.Semaphore(STACKOVERFLOW_PARALLEL_REQUESTS_LIMIT)
        return StackOverflowSemaphore(semaphore)

    @provide(scope=Scope.APP)
    async def grc_bot_client(
        self, config: HTTPClientsConfig
    ) -> AsyncGenerator[pb2_grpc.BotServiceStub, None]:
        """Создает grpc клиента для работы с bot service."""
        channel = grpc.aio.insecure_channel(config.bot_grpc_endpoint)
        stub = pb2_grpc.BotServiceStub(channel)

        try:
            yield stub
        finally:
            await channel.close()

    @provide(scope=Scope.APP)
    async def github_httpx(
        self, rest_client_config: HTTPClientsConfig
    ) -> AsyncGenerator[GitHubHttpxClient, None]:
        """Создает httpx клиента для работы с github api."""
        client = httpx.AsyncClient(base_url=GITHUB_API_URL)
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
        self, rest_client_config: HTTPClientsConfig
    ) -> AsyncGenerator[StackOverflowHttpxClient, None]:
        """Создает httpx клиента для работы со stackoverflow api."""
        client = httpx.AsyncClient(base_url=STACKOVERFLOW_API_URL)
        client.params = {"site": "stackoverflow"}
        client.headers = {
            "Authorization": f"Bearer {rest_client_config.stackoverflow_token}"
        }
        try:
            yield StackOverflowHttpxClient(client)
        finally:
            await client.aclose()

    @provide(scope=Scope.APP)
    def bot_client(self, bot_httpx: pb2_grpc.BotServiceStub) -> IBotClient:
        """Создает экземпляр RestBotClient."""
        return GRPCBotClient(client=bot_httpx)

    @provide(scope=Scope.APP)
    def github_api_client(
        self,
        github_httpx: GitHubHttpxClient,
        github_semaphore: GitHubSemaphore,
    ) -> GitHubAPIClient:
        """Создает экземпляр GitHubAPIClient."""
        return GitHubAPIClient(client=github_httpx, semaphore=github_semaphore)

    @provide(scope=Scope.APP)
    def stackoverflow_api_client(
        self,
        stackoverflow_httpx: StackOverflowHttpxClient,
        stackoverflow_semaphore: StackOverflowSemaphore,
    ) -> StackoverflowAPIClient:
        """Создает экземпляр StackoverflowAPIClient."""
        return StackoverflowAPIClient(
            client=stackoverflow_httpx, semaphore=stackoverflow_semaphore
        )
