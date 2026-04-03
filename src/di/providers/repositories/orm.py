from collections.abc import AsyncGenerator

from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from application.factories.link import LinkFactory
from application.interfaces.repositories.chat import IChatRepository
from application.interfaces.repositories.link import ILinkRepository
from application.interfaces.repositories.notification_outbox import (
    INotificationOutboxRepository,
)
from application.interfaces.repositories.tag import ITagRepository
from application.interfaces.uow import IUnitOfWork
from config import DatabaseConfig, PollingConfig
from infrastructure.repositories.chat.orm import ChatORMRepository
from infrastructure.repositories.link.orm import LinkORMRepository
from infrastructure.repositories.notification_outbox.orm import (
    NotificationOutboxORMRepository,
)
from infrastructure.repositories.tag.orm import TagORMRepository
from infrastructure.uows.orm import ORMUnitOfWork


class RepositoriesProvider(Provider):
    """Провайдер для разрешения зависимостей, связанных с репозиториями."""

    @provide(scope=Scope.APP)
    async def engine(self, config: DatabaseConfig) -> AsyncGenerator[AsyncEngine, None]:
        """Фабрика для создания экземпляра AsyncEngine."""
        engine = create_async_engine(config.sqlalchemy_url, echo=False)

        try:
            yield engine
        finally:
            await engine.dispose()

    @provide(scope=Scope.APP)
    def session_maker(self, engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
        """Фабрика для создания экземпляра AsyncSession."""
        return async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

    @provide(scope=Scope.REQUEST)
    async def session(
        self, session_maker: async_sessionmaker[AsyncSession]
    ) -> AsyncGenerator[AsyncSession, None]:
        """Фабрика для создания экземпляра AsyncSession."""
        async with session_maker() as session:
            yield session

    @provide(scope=Scope.REQUEST)
    def uow(self, session: AsyncSession) -> IUnitOfWork:
        """Фабрика для создания экземпляра SQLUnitOfWork."""
        return ORMUnitOfWork(session=session)

    @provide(scope=Scope.REQUEST)
    def chat_orm_repository(self, session: AsyncSession) -> IChatRepository:
        """Фабрика для создания экземпляра ChatORMRepository.

        Returns
            IChatRepository: экземпляр ChatORMRepository.

        """
        return ChatORMRepository(session=session)

    @provide(scope=Scope.REQUEST)
    def link_orm_repository(
        self, session: AsyncSession, config: PollingConfig, link_factory: LinkFactory
    ) -> ILinkRepository:
        """Фабрика для создания экземпляра LinkORMRepository.

        Returns
            ILinkRepository: экземпляр LinkORMRepository.

        """
        return LinkORMRepository(
            session=session, link_factory=link_factory, lease_time=config.lease_time
        )

    @provide(scope=Scope.REQUEST)
    def tag_orm_repository(self, session: AsyncSession) -> ITagRepository:
        """Фабрика для создания экземпляра TagORMRepository.

        Returns
            ITagRepository: экземпляр TagORMRepository.

        """
        return TagORMRepository(
            session=session,
        )

    @provide(scope=Scope.REQUEST)
    def notification_outbox_orm_repository(
        self, session: AsyncSession
    ) -> INotificationOutboxRepository:
        """Фабрика для создания экземпляра NotificationOutboxORMRepository.

        Returns
            INotificationOutboxRepository: экземпляр NotificationOutboxORMRepository.

        """
        return NotificationOutboxORMRepository(
            session=session,
        )
