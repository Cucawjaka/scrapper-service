from dishka import Provider, Scope, provide

from application.interfaces.clients.bot import IBotClient
from application.interfaces.clients.github_client import IGitHubClient
from application.interfaces.clients.stackoverflow_client import IStackoverflowClient
from application.interfaces.repositories.chat import IChatRepository
from application.services.notification import NotificationService
from application.services.polling import PollingService


class ServicesProvider(Provider):
    """Провайдер для разрешения зависимостей, связанных с сервисами."""

    @provide(scope=Scope.REQUEST)
    def polling_service(
        self,
        github_client: IGitHubClient,
        stackoverflow_client: IStackoverflowClient,
    ) -> PollingService:
        """Фабрика для создания экземпляра PollingService."""
        return PollingService(
            github_client=github_client, stackoverflow_client=stackoverflow_client
        )

    @provide(scope=Scope.REQUEST)
    def notification_service(
        self, chat_repository: IChatRepository, bot_client: IBotClient
    ) -> NotificationService:
        """Фабрика для создания экземпляра NotificationService."""
        return NotificationService(
            chat_repository=chat_repository, bot_client=bot_client
        )
