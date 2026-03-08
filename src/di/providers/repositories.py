from dishka import Provider, Scope, provide

from application.interfaces.repositories.chat import IChatRepository
from application.interfaces.repositories.link import ILinkRepository
from infrastructure.repositories.chat.in_memory import ChatInMemoryRepository
from infrastructure.repositories.link.in_memory import LinkInMemoryRepository


class RepositoriesProvider(Provider):
    """Провайдер для разрешения зависимостей, связанных с репозиториями."""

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
