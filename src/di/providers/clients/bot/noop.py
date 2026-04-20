from dishka import Provider, Scope, provide

from application.interfaces.clients.bot import IBotClient
from infrastructure.clients.bot.noop import NoopBotClient


class BotNoopClientsProvider(Provider):
    """Провайдер для разрешения зависимостей, связанных с клиентом bot service."""

    @provide(scope=Scope.APP)
    def bot_client(self) -> IBotClient:
        """Создает экземпляр RestBotClient."""
        return NoopBotClient()
