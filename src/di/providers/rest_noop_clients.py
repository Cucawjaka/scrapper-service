import asyncio
from collections.abc import AsyncGenerator
from typing import NewType

import httpx
from dishka import Provider, Scope, provide

from application.interfaces.clients.bot import IBotClient
from application.interfaces.clients.github_client import IGitHubClient
from application.interfaces.clients.stackoverflow_client import IStackoverflowClient
from config import HTTPClientsConfig
from infrastructure.clients.api.github_noop import GitHubNoopClient
from infrastructure.clients.api.stackoverflow_noop import StackoverflowNoopClient
from infrastructure.clients.bot.rest import RestBotClient

GitHubSemaphore = NewType("GitHubSemaphore", asyncio.Semaphore)
StackOverflowSemaphore = NewType("StackOverflowSemaphore", asyncio.Semaphore)

BotHttpxClient = NewType("BotHttpxClient", httpx.AsyncClient)
GitHubHttpxClient = NewType("GitHubHttpxClient", httpx.AsyncClient)
StackOverflowHttpxClient = NewType("StackOverflowHttpxClient", httpx.AsyncClient)


class RestNoopClientsProvider(Provider):
    """Провайдер для разрешения зависимостей, связанных с клиентами."""

    @provide(scope=Scope.APP)
    async def bot_httpx(
        self, rest_client_config: HTTPClientsConfig
    ) -> AsyncGenerator[BotHttpxClient, None]:
        """Создает httpx клиента для работы с bot service."""
        client = httpx.AsyncClient(base_url=rest_client_config.bot_rest_base_url)
        try:
            yield BotHttpxClient(client)
        finally:
            await client.aclose()

    @provide(scope=Scope.APP)
    def bot_client(self, bot_httpx: BotHttpxClient) -> IBotClient:
        """Создает экземпляр RestBotClient."""
        return RestBotClient(client=bot_httpx)

    @provide(scope=Scope.APP)
    def github_api_client(
        self,
    ) -> IGitHubClient:
        """Создает экземпляр GitHubAPIClient."""
        return GitHubNoopClient()

    @provide(scope=Scope.APP)
    def stackoverflow_api_client(
        self,
    ) -> IStackoverflowClient:
        """Создает экземпляр StackoverflowAPIClient."""
        return StackoverflowNoopClient()
