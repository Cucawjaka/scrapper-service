from dishka import Provider, Scope, provide

from application.interfaces.clients.bot import IBotClient
from application.interfaces.clients.github_client import IGitHubClient
from application.interfaces.clients.stackoverflow_client import IStackoverflowClient
from infrastructure.clients.api.github_noop import GitHubNoopClient
from infrastructure.clients.api.stackoverflow_noop import StackoverflowNoopClient
from infrastructure.clients.bot.noop import NoopBotClient


class RestNoopClientsProvider(Provider):
    """Провайдер для разрешения зависимостей, связанных с клиентами."""

    @provide(scope=Scope.APP)
    def bot_client(self) -> IBotClient:
        """Создает экземпляр RestBotClient."""
        return NoopBotClient()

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
