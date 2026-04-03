from dishka import Provider, Scope, provide

from application.interfaces.clients.github_client import IGitHubClient
from application.interfaces.clients.stackoverflow_client import IStackoverflowClient
from application.interfaces.poller import IPoller
from application.pollers.github import GitHubPoller
from application.pollers.stackoverflow import StackoverflowPoller
from domain.links.github import GitHubLink
from domain.links.stackoverflow import StackoverflowLink


class PollersProvider(Provider):
    """Провайдер для получения поллеров для опроса апи."""

    @provide(scope=Scope.APP)
    def github_poller(self, github_client: IGitHubClient) -> IPoller[GitHubLink]:
        """Фабрика для создания экземпляра PollingService."""
        return GitHubPoller(client=github_client)

    @provide(scope=Scope.APP)
    def stackoverflow_poller(
        self, stackoverflow_client: IStackoverflowClient
    ) -> IPoller[StackoverflowLink]:
        """Фабрика для создания экземпляра PollingService."""
        return StackoverflowPoller(client=stackoverflow_client)
