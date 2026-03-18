from dishka import Provider, Scope, provide

from application.interfaces.repositories.chat import IChatRepository
from application.interfaces.repositories.link import ILinkRepository
from application.services.notification import NotificationService
from application.services.polling import PollingService
from application.use_cases.chat_delete import ChatDeleteUseCase
from application.use_cases.chat_register import ChatRegisterUseCase
from application.use_cases.link_poll import LinkPollUseCase
from application.use_cases.list_links import ListLinksUseCase
from application.use_cases.track_link import TrackLinkUseCase
from application.use_cases.untrack_link import UntrackLinkUseCase
from config import PollingConfig


class UseCasesProvider(Provider):
    """Провайдер для разрешения зависимостей, связанных с use cases."""

    @provide(scope=Scope.REQUEST)
    def link_untrack_use_case(
        self, link_repository: ILinkRepository, chat_repository: IChatRepository
    ) -> UntrackLinkUseCase:
        """Фабрика для создания экземпляра UntrackLinkUseCase.

        Args:
            link_repository (ILinkRepository): репозиторий для работы со ссылками.
            chat_repository (ICahtRepository): репозиторий для работы с чатами.

        Returns:
            UntrackLinkUseCase: экземпляр UntrackLinkUseCase.

        """
        return UntrackLinkUseCase(
            link_repository=link_repository, chat_repository=chat_repository
        )

    @provide(scope=Scope.REQUEST)
    def list_link_use_case(
        self, link_repository: ILinkRepository, chat_repository: IChatRepository
    ) -> ListLinksUseCase:
        """Фабрика для создания экземпляра ListLinksUseCase.

        Args:
            link_repository (ILinkRepository): репозиторий для работы со ссылками.
            chat_repository (ICahtRepository): репозиторий для работы с чатами.


        Returns:
            ListLinksUseCase: экземпляр ListLinksUseCase.

        """
        return ListLinksUseCase(
            link_repository=link_repository, chat_repository=chat_repository
        )

    @provide(scope=Scope.REQUEST)
    def track_link_use_case(
        self,
        link_repository: ILinkRepository,
        chat_repository: IChatRepository,
        polling_service: PollingService,
    ) -> TrackLinkUseCase:
        """Фабрика для создания экземпляра TrackLinkUseCase.

        Args:
            link_repository (ILinkRepository): репозиторий для работы со ссылками.
            chat_repository (ICahtRepository): репозиторий для работы с чатами.
            polling_service (PollingService): сервис для работы с апи для отслеживания
                ссылок

        Returns:
            TrackLinkUseCase: экземпляр TrackLinkUseCase.

        """
        return TrackLinkUseCase(
            link_repository=link_repository,
            chat_repository=chat_repository,
            polling_service=polling_service,
        )

    @provide(scope=Scope.REQUEST)
    def chat_delete_use_case(
        self, chat_repository: IChatRepository
    ) -> ChatDeleteUseCase:
        """Фабрика для создания экземпляра ChatDeleteUseCase.

        Args:
            chat_repository (IChatRepository): репозиторий для работы с чатами.

        Returns:
            ChatDeleteUseCase: экземпляр ChatDeleteUseCase.

        """
        return ChatDeleteUseCase(chat_repository=chat_repository)

    @provide(scope=Scope.REQUEST)
    def chat_register_use_case(
        self, chat_repository: IChatRepository
    ) -> ChatRegisterUseCase:
        """Фабрика для создания экземпляра ChatRegisterUseCase.

        Args:
            chat_repository (ICahtRepository): репозиторий для работы с чатами.

        Returns:
            ChatRegisterUseCase: экземпляр ChatRegisterUseCase.

        """
        return ChatRegisterUseCase(chat_repository=chat_repository)

    @provide(scope=Scope.REQUEST)
    def link_poll_use_case(
        self,
        config: PollingConfig,
        link_repository: ILinkRepository,
        polling_service: PollingService,
        notification_service: NotificationService,
    ) -> LinkPollUseCase:
        """Фабрика для создания экземпляра LinkPollUseCase."""
        return LinkPollUseCase(
            batch_size=config.batch_size,
            link_repository=link_repository,
            polling_service=polling_service,
            notification_service=notification_service,
        )
