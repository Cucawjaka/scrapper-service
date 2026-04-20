from collections.abc import AsyncGenerator

import grpc
from dishka import Provider, Scope, provide

import infrastructure.grpc.protos.bot_service.bot_service_pb2_grpc as pb2_grpc
from application.interfaces.clients.bot import IBotClient
from config import HTTPClientsConfig
from infrastructure.clients.bot.grpc import GRPCBotClient


class GRPCClientsProvider(Provider):
    """Провайдер для разрешения зависимостей, связанных с grpc клиентом bot service."""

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
    def bot_client(self, bot_httpx: pb2_grpc.BotServiceStub) -> IBotClient:
        """Создает экземпляр GRPCBotClient."""
        return GRPCBotClient(client=bot_httpx)
