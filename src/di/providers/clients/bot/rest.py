from collections.abc import AsyncGenerator
from typing import Annotated, NewType

import httpx
from dishka import BaseScope, Component, FromComponent, Provider, Scope, provide
from dishka.entities.marker import BaseMarker

from application.interfaces.clients.bot import IBotClient
from config import HTTPClientsConfig
from infrastructure.clients.bot.rest import RestBotClient

BotHttpxClient = NewType("BotHttpxClient", httpx.AsyncClient)


class RestBotClientsProvider(Provider):
    """Провайдер для разрешения зависимостей, связанных с клиентом bot service."""

    def __init__(
        self,
        scope: BaseScope | None = None,
        component: Component | None = None,
        when: BaseMarker | None = None,
    ) -> None:
        super().__init__(scope, component, when)

    @provide(scope=Scope.APP)
    async def bot_httpx(
        self,
        rest_client_config: Annotated[HTTPClientsConfig, FromComponent()],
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
