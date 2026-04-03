from collections.abc import AsyncGenerator

import asyncpg
from dishka import Provider, Scope, provide

from application.factories.link import LinkFactory
from application.interfaces.repositories.chat import IChatRepository
from application.interfaces.repositories.link import ILinkRepository
from application.interfaces.repositories.notification_outbox import (
    INotificationOutboxRepository,
)
from application.interfaces.repositories.tag import ITagRepository
from application.interfaces.uow import IUnitOfWork
from config import DatabaseConfig, PollingConfig
from infrastructure.repositories.chat.sql import ChatSQLRepository
from infrastructure.repositories.link.sql import LinkSQLRepository
from infrastructure.repositories.notification_outbox.sql import (
    NotificationOutboxSQLRepository,
)
from infrastructure.repositories.tag.sql import TagSQLRepository
from infrastructure.uows.sql import SQLUnitOfWork


class RepositoriesProvider(Provider):
    """Провайдер для разрешения зависимостей, связанных с репозиториями."""

    @provide(scope=Scope.APP)
    async def connection_pool(
        self, config: DatabaseConfig
    ) -> AsyncGenerator[asyncpg.Pool]:
        """Фабрика для создания пула соединений с базой данных."""
        pool = await asyncpg.create_pool(dsn=config.asyncpg_url)

        try:
            yield pool
        finally:
            await pool.close()

    @provide(scope=Scope.REQUEST)
    async def connection(
        self, pool: asyncpg.Pool
    ) -> AsyncGenerator[asyncpg.Connection, None]:
        """Фабрика для получения соединения из пула."""
        async with pool.acquire() as connection:
            yield connection

    @provide(scope=Scope.REQUEST)
    def uow(self, connection: asyncpg.Connection) -> IUnitOfWork:
        """Фабрика для создания экземпляра SQLUnitOfWork."""
        return SQLUnitOfWork(connection=connection)

    @provide(scope=Scope.REQUEST)
    def chat_sql_repository(
        self,
        connection: asyncpg.Connection,
    ) -> IChatRepository:
        """Фабрика для создания экземпляра ChatSQLRepository.

        Returns
            IChatRepository: экземпляр ChatSQLRepository.

        """
        return ChatSQLRepository(connection=connection)

    @provide(scope=Scope.REQUEST)
    def link_sql_repository(
        self,
        connection: asyncpg.Connection,
        config: PollingConfig,
        link_factory: LinkFactory,
    ) -> ILinkRepository:
        """Фабрика для создания экземпляра LinkSQLRepository.

        Returns
            ILinkRepository: экземпляр LinkSQLRepository.

        """
        return LinkSQLRepository(
            connection=connection,
            link_factory=link_factory,
            lease_time=config.lease_time,
        )

    @provide(scope=Scope.REQUEST)
    def tag_sql_repository(
        self,
        connection: asyncpg.Connection,
    ) -> ITagRepository:
        """Фабрика для создания экземпляра TagSQLRepository.

        Returns
            ITagRepository: экземпляр TagSQLRepository.

        """
        return TagSQLRepository(
            connection=connection,
        )

    @provide(scope=Scope.REQUEST)
    def notification_outbox_sql_repository(
        self,
        connection: asyncpg.Connection,
    ) -> INotificationOutboxRepository:
        """Фабрика для создания экземпляра NotificationOutboxSQLRepository.

        Returns
            INotificationOutboxRepository: экземпляр NotificationOutboxSQLRepository.

        """
        return NotificationOutboxSQLRepository(
            connection=connection,
        )
