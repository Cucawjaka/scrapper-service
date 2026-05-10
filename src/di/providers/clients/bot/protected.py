from typing import Annotated

from dishka import FromComponent, Provider, Scope, provide

from application.interfaces.clients.bot import IBotClient
from infrastructure.clients.bot.protected import ProtectedBotClient

MAIN_BOT_COMPONENT = "main_bot"
FALLBACK_BOT_COMPONENT = "fallback_bot"


class ProtectedBotClientsProvider(Provider):
    """Провайдер клиента bot service с fallback логикой."""

    @provide(scope=Scope.APP)
    def bot_client(
        self,
        main_client: Annotated[IBotClient, FromComponent(MAIN_BOT_COMPONENT)],
        fallback_client: Annotated[IBotClient, FromComponent(FALLBACK_BOT_COMPONENT)],
    ) -> IBotClient:
        """Создает экземпляр ProtectedBotClient."""
        return ProtectedBotClient(
            main_client=main_client,
            fallback_client=fallback_client,
        )
