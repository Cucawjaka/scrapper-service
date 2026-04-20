from dishka import Provider, Scope, provide

from application.factories.poll_state_factory import LinkPollStateFactory
from application.interfaces.clients.bot import IBotClient
from application.interfaces.repositories.chat import IChatRepository
from application.interfaces.repositories.link import ILinkRepository
from application.interfaces.repositories.notification_outbox import (
    INotificationOutboxRepository,
)
from application.interfaces.repositories.tag import ITagRepository
from application.interfaces.uow import IUnitOfWork
from application.services.link_validation import LinkValidationService
from application.services.notification_builder import NotificationBuilderService
from application.services.polling import PollingService
from application.use_cases.chat_delete import ChatDeleteUseCase
from application.use_cases.chat_register import ChatRegisterUseCase
from application.use_cases.link_poll import LinkPollUseCase
from application.use_cases.list_links import ListLinksUseCase
from application.use_cases.notify_bot import NotifyBotUseCase
from application.use_cases.track_link import TrackLinkUseCase
from application.use_cases.untrack_link import UntrackLinkUseCase
from config import NotifyBotConfig, PollingConfig


class UseCasesProvider(Provider):
    """Провайдер для разрешения зависимостей, связанных с use cases."""

    @provide(scope=Scope.REQUEST)
    def link_untrack_use_case(
        self,
        link_repository: ILinkRepository,
        chat_repository: IChatRepository,
        uow: IUnitOfWork,
    ) -> UntrackLinkUseCase:
        """Фабрика для создания экземпляра UntrackLinkUseCase.

        Args:
            link_repository (ILinkRepository): репозиторий для работы со ссылками.
            chat_repository (ICahtRepository): репозиторий для работы с чатами.
            uow (IUnitOfWork): реализация паттерна UnitOfWork.

        Returns:
            UntrackLinkUseCase: экземпляр UntrackLinkUseCase.

        """
        return UntrackLinkUseCase(
            link_repository=link_repository, chat_repository=chat_repository, uow=uow
        )

    @provide(scope=Scope.REQUEST)
    def list_link_use_case(
        self,
        link_repository: ILinkRepository,
        chat_repository: IChatRepository,
        uow: IUnitOfWork,
    ) -> ListLinksUseCase:
        """Фабрика для создания экземпляра ListLinksUseCase.

        Args:
            link_repository (ILinkRepository): репозиторий для работы со ссылками.
            chat_repository (ICahtRepository): репозиторий для работы с чатами.
            uow (IUnitOfWork): реализация паттерна UnitOfWork.

        Returns:
            ListLinksUseCase: экземпляр ListLinksUseCase.

        """
        return ListLinksUseCase(
            link_repository=link_repository, chat_repository=chat_repository, uow=uow
        )

    @provide(scope=Scope.REQUEST)
    def track_link_use_case(
        self,
        link_validation_service: LinkValidationService,
        link_repository: ILinkRepository,
        chat_repository: IChatRepository,
        tag_repository: ITagRepository,
        uow: IUnitOfWork,
        poll_state_factory: LinkPollStateFactory,
    ) -> TrackLinkUseCase:
        """Фабрика для создания экземпляра TrackLinkUseCase."""
        return TrackLinkUseCase(
            link_validation_service=link_validation_service,
            link_repository=link_repository,
            chat_repository=chat_repository,
            tag_repository=tag_repository,
            uow=uow,
            link_poll_state_factory=poll_state_factory,
        )

    @provide(scope=Scope.REQUEST)
    def chat_delete_use_case(
        self, chat_repository: IChatRepository, uow: IUnitOfWork
    ) -> ChatDeleteUseCase:
        """Фабрика для создания экземпляра ChatDeleteUseCase.

        Args:
            chat_repository (IChatRepository): репозиторий для работы с чатами.
            uow (IUnitOfWork): реализация паттерна UnitOfWork.

        Returns:
            ChatDeleteUseCase: экземпляр ChatDeleteUseCase.

        """
        return ChatDeleteUseCase(chat_repository=chat_repository, uow=uow)

    @provide(scope=Scope.REQUEST)
    def chat_register_use_case(
        self, chat_repository: IChatRepository, uow: IUnitOfWork
    ) -> ChatRegisterUseCase:
        """Фабрика для создания экземпляра ChatRegisterUseCase.

        Args:
            chat_repository (ICahtRepository): репозиторий для работы с чатами.
            uow (IUnitOfWork): реализация паттерна UnitOfWork.

        Returns:
            ChatRegisterUseCase: экземпляр ChatRegisterUseCase.

        """
        return ChatRegisterUseCase(chat_repository=chat_repository, uow=uow)

    @provide(scope=Scope.REQUEST)
    def link_poll_use_case(
        self,
        config: PollingConfig,
        link_repository: ILinkRepository,
        notification_outbox_repository: INotificationOutboxRepository,
        polling_service: PollingService,
        notification_builder_service: NotificationBuilderService,
        uow: IUnitOfWork,
        poll_state_factory: LinkPollStateFactory,
    ) -> LinkPollUseCase:
        """Фабрика для создания экземпляра LinkPollUseCase."""
        return LinkPollUseCase(
            batch_size=config.batch_size,
            link_repository=link_repository,
            notification_outbox_repository=notification_outbox_repository,
            polling_service=polling_service,
            notification_builder_service=notification_builder_service,
            uow=uow,
            link_poll_state_factory=poll_state_factory,
        )

    @provide(scope=Scope.REQUEST)
    def notify_bot_use_case(
        self,
        config: NotifyBotConfig,
        bot_client: IBotClient,
        notification_outbox_repository: INotificationOutboxRepository,
        uow: IUnitOfWork,
    ) -> NotifyBotUseCase:
        """Фабрика для создания экземпляра NotifyBotUseCase."""
        return NotifyBotUseCase(
            batch_size=config.notify_bot_batch_size,
            uow=uow,
            bot_client=bot_client,
            notification_outbox_repository=notification_outbox_repository,
        )
