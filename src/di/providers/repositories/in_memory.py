import asyncio

from dishka import Provider, Scope, provide

from application.interfaces.repositories.chat import IChatRepository
from application.interfaces.repositories.link import ILinkRepository
from application.interfaces.repositories.notification_outbox import (
    INotificationOutboxRepository,
)
from application.interfaces.repositories.tag import ITagRepository
from application.interfaces.uow import IUnitOfWork
from infrastructure.repositories.chat.in_memory import ChatInMemoryRepository
from infrastructure.repositories.link.in_memory import LinkInMemoryRepository
from infrastructure.repositories.notification_outbox.in_memory import (
    NotificationOutboxInMemoryRepository,
)
from infrastructure.repositories.tag.in_memory import TagInMemoryRepository
from infrastructure.uows.in_memory import InMemoryUnitOfWork


class RepositoriesProvider(Provider):
    """Провайдер для разрешения зависимостей, связанных с репозиториями."""

    @provide(scope=Scope.APP)
    def lock(self) -> asyncio.Lock:
        """Фабрика для создания экземпляра asyncio.Lock."""
        return asyncio.Lock()

    @provide(scope=Scope.REQUEST)
    def uow(self, lock: asyncio.Lock) -> IUnitOfWork:
        """Фабрика для создания экземпляра InMemoryUnitOfWork."""
        return InMemoryUnitOfWork(lock)

    @provide(scope=Scope.REQUEST)
    def chat_in_memory_repository(self) -> IChatRepository:
        """Фабрика для создания экземпляра ChatInMemoryRepository.

        Returns
            ILinkRepository: экземпляр ChatInMemoryRepository.

        """
        return ChatInMemoryRepository()

    @provide(scope=Scope.REQUEST)
    def link_in_memory_repository(self) -> ILinkRepository:
        """Фабрика для создания экземпляра LinkInMemoryRepository.

        Returns
            IChatRepository: экземпляр LinkInMemoryRepository.

        """
        return LinkInMemoryRepository()

    @provide(scope=Scope.REQUEST)
    def tag_in_memory_repository(self) -> ITagRepository:
        """Фабрика для создания экземпляра TagInMemoryRepository.

        Returns
            IChatRepository: экземпляр TagInMemoryRepository.

        """
        return TagInMemoryRepository()

    @provide(scope=Scope.REQUEST)
    def notification_outbox_orm_repository(
        self,
    ) -> INotificationOutboxRepository:
        """Фабрика для создания экземпляра NotificationOutboxInMemoryRepository.

        Returns
            INotificationOutboxRepository: экземпляр
                NotificationOutboxInMemoryRepository.

        """
        return NotificationOutboxInMemoryRepository()
