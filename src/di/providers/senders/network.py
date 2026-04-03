from dishka import Provider, Scope, provide

from application.interfaces.bot_sender import IBotSender
from application.interfaces.clients.bot import IBotClient
from application.senders.network import NetworkBotSender


class NetworkBotSenderProvider(Provider):
    """Провайдер для получения класса для отправки уведомлений в бот."""

    @provide(scope=Scope.APP)
    def bot_sender(self, bot_client: IBotClient) -> IBotSender:
        """Фабрика для создания экземпляра HTTPBotSender."""
        return NetworkBotSender(bot_client=bot_client)
