from dishka import Provider, Scope, provide

from application.interfaces.clients.github_client import IGitHubClient
from application.interfaces.clients.stackoverflow_client import IStackoverflowClient
from application.interfaces.poller import IPoller
from application.interfaces.repositories.chat import IChatRepository
from application.services.formatter import FormatterService
from application.services.link_validation import LinkValidationService
from application.services.notification_builder import NotificationBuilderService
from application.services.polling import PollingService
from domain.links.github import GitHubLink
from domain.links.stackoverflow import StackoverflowLink


class ServicesProvider(Provider):
    """Провайдер для разрешения зависимостей, связанных с сервисами."""

    @provide(scope=Scope.REQUEST)
    def polling_service(
        self,
        github_poller: IPoller[GitHubLink],
        stackoverflow_poller: IPoller[StackoverflowLink],
    ) -> PollingService:
        """Фабрика для создания экземпляра PollingService."""
        return PollingService(
            github_poller=github_poller, stackoverflow_poller=stackoverflow_poller
        )

    @provide(scope=Scope.REQUEST)
    def notification_builder_service(
        self,
        chat_repository: IChatRepository,
        formatter_service: FormatterService,
    ) -> NotificationBuilderService:
        """Фабрика для создания экземпляра NotificationBuilderService."""
        return NotificationBuilderService(
            chat_repository=chat_repository,
            formatter_service=formatter_service,
        )

    @provide(scope=Scope.REQUEST)
    def link_validation_service(
        self, github_client: IGitHubClient, stackoverflow_client: IStackoverflowClient
    ) -> LinkValidationService:
        """Фабрика для создания экземпляра LinkValidationService."""
        return LinkValidationService(
            github_client=github_client, stackoverflow_client=stackoverflow_client
        )

    @provide(scope=Scope.APP)
    def formatter_service(self) -> FormatterService:
        """Фабрика для создания экземпляра FormatterService."""
        return FormatterService()
