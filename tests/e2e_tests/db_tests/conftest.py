from collections.abc import AsyncGenerator, Generator
from datetime import timedelta
from pathlib import Path
from typing import TYPE_CHECKING

import asyncpg
import pytest
import pytest_asyncio
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from testcontainers.core.container import DockerContainer, LogMessageWaitStrategy
from testcontainers.core.image import DockerImage
from testcontainers.core.network import Network
from testcontainers.postgres import PostgresContainer

from application.factories.link import LinkFactory
from application.interfaces.repositories.chat import IChatRepository
from application.interfaces.repositories.notification_outbox import (
    INotificationOutboxRepository,
)
from config import DatabaseConfig
from infrastructure.repositories.chat.orm import ChatORMRepository
from infrastructure.repositories.chat.sql import ChatSQLRepository
from infrastructure.repositories.link.orm import LinkORMRepository
from infrastructure.repositories.link.sql import LinkSQLRepository
from infrastructure.repositories.notification_outbox.orm import (
    NotificationOutboxORMRepository,
)
from infrastructure.repositories.notification_outbox.sql import (
    NotificationOutboxSQLRepository,
)
from infrastructure.repositories.tag.orm import TagORMRepository
from infrastructure.repositories.tag.sql import TagSQLRepository

if TYPE_CHECKING:
    from asyncpg.transaction import Transaction

ROOT_PATH = Path(__file__).resolve().parents[3]


@pytest.fixture(scope="session")
def network() -> Generator[Network, None, None]:
    """Создает сеть для контейнеров."""
    with Network() as network:
        yield network


@pytest.fixture(scope="session")
def config(network: Network) -> Generator[DatabaseConfig, None, None]:
    """Запускает контейнер c базой данных."""
    container = (
        PostgresContainer(
            image="postgres:18.3-alpine",
            driver="asyncpg",
            username="test",
            password="test",  # noqa: S106
            dbname="test",
        )
        .with_network(network=network)
        .with_network_aliases("test")
        .waiting_for(
            LogMessageWaitStrategy("database system is ready to accept connections")
        )
    )

    container.start()

    try:
        host = container.get_container_host_ip()
        port = container.get_exposed_port(5432)
        yield DatabaseConfig(
            db_host=host,
            db_port=port,
            db_name="test",
            db_user="test",
            db_password=SecretStr("test"),
        )

    finally:
        container.stop()


@pytest.fixture(scope="session")
def migrations_image() -> Generator[DockerImage, None, None]:
    """Собирает образ контейнера для миграций."""
    with DockerImage(path=ROOT_PATH, dockerfile_path="Dockerfile.migrations") as image:
        yield image


@pytest.fixture(scope="session")
def apply_migrations(
    config: DatabaseConfig, migrations_image: DockerImage, network: Network
) -> Generator[None, None, None]:
    """Применяет миграции к базе данных."""
    container = (
        DockerContainer(image=str(migrations_image))
        .with_network(network=network)
        .with_env("DB_HOST", "test")
        .with_env("DB_PORT", "5432")
        .with_env("DB_NAME", config.db_name)
        .with_env("DB_USER", config.db_user)
        .with_env("DB_PASSWORD", config.db_password.get_secret_value())
    )

    container.start()

    try:
        result = container.get_wrapped_container().wait(timeout=60)
        if result["StatusCode"] != 0:
            msg = "Ошибка применения миграций"
            raise RuntimeError(msg)
        yield
    finally:
        container.stop()


@pytest.fixture
def link_factory() -> LinkFactory:
    """Фабрика для создания экземпляра LinkFactory."""
    return LinkFactory()


@pytest_asyncio.fixture
async def engine(
    config: DatabaseConfig,
    apply_migrations: None,  # noqa: ARG001
) -> AsyncGenerator[AsyncEngine, None]:
    """Фабрика для создания экземпляра AsyncEngine."""
    engine = create_async_engine(config.sqlalchemy_url, echo=False)
    try:
        yield engine
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def session(
    engine: AsyncEngine,
) -> AsyncGenerator[AsyncSession, None]:
    """Фабрика для создания экземпляра AsyncSession."""
    async with engine.connect() as connection:
        transaction = await connection.begin()
        session = AsyncSession(bind=connection, expire_on_commit=False)

        try:
            yield session
        finally:
            if transaction.is_active:
                await transaction.rollback()
            await session.close()


@pytest.fixture
def chat_orm_repository(session: AsyncSession) -> ChatORMRepository:
    """Создает orm репозиторий для работы с тегами."""
    return ChatORMRepository(session=session)


@pytest.fixture
def link_orm_repository(
    session: AsyncSession, link_factory: LinkFactory
) -> LinkORMRepository:
    """Создает orm репозиторий для работы с тегами."""
    return LinkORMRepository(
        session=session, link_factory=link_factory, lease_time=timedelta(minutes=5)
    )


@pytest.fixture
def tag_orm_repository(session: AsyncSession) -> TagORMRepository:
    """Создает orm репозиторий для работы с тегами."""
    return TagORMRepository(
        session=session,
    )


@pytest_asyncio.fixture
async def connection(
    config: DatabaseConfig,
) -> AsyncGenerator[asyncpg.Connection, None]:
    """Фабрика для получения соединения из пула."""
    connection: asyncpg.Connection = await asyncpg.connect(dsn=config.asyncpg_url)
    transaciton: Transaction = connection.transaction()
    await transaciton.start()

    try:
        yield connection  # type: ignore  # noqa: PGH003
    finally:
        await transaciton.rollback()
        await connection.close()


@pytest.fixture
def chat_sql_repository(connection: asyncpg.Connection) -> ChatSQLRepository:
    """Создает sql репозиторий для работы с тегами."""
    return ChatSQLRepository(connection=connection)


@pytest.fixture
def link_sql_repository(
    connection: asyncpg.Connection, link_factory: LinkFactory
) -> LinkSQLRepository:
    """Создает sql репозиторий для работы с тегами."""
    return LinkSQLRepository(
        connection=connection,
        link_factory=link_factory,
        lease_time=timedelta(minutes=5),
    )


@pytest.fixture
def tag_sql_repository(connection: asyncpg.Connection) -> TagSQLRepository:
    """Создает sql репозиторий для работы с тегами."""
    return TagSQLRepository(
        connection=connection,
    )


@pytest.fixture
def notification_outbox_orm_repository(
    session: AsyncSession,
) -> NotificationOutboxORMRepository:
    """Создает orm репозиторий для работы с outbox уведомлений."""
    return NotificationOutboxORMRepository(session=session)


@pytest.fixture
def notification_outbox_sql_repository(
    connection: asyncpg.Connection,
) -> NotificationOutboxSQLRepository:
    """Создает sql репозиторий для работы с outbox уведомлений."""
    return NotificationOutboxSQLRepository(connection=connection)


@pytest.fixture
def access_type(request: pytest.FixtureRequest) -> str:
    """Возвращает тип доступа к базе данных для тестов."""
    return request.param


@pytest.fixture
def chat_repository(
    access_type: str,
    chat_orm_repository: ChatORMRepository,
    chat_sql_repository: ChatSQLRepository,
) -> IChatRepository:
    """Фабрика репозиториев для работы с чатами."""
    if access_type == "orm":
        return chat_orm_repository
    return chat_sql_repository


@pytest.fixture
def link_repository(
    access_type: str,
    link_orm_repository: LinkORMRepository,
    link_sql_repository: LinkSQLRepository,
) -> LinkORMRepository | LinkSQLRepository:
    """Фабрика репозиториев для работы со ссылками."""
    if access_type == "orm":
        return link_orm_repository
    return link_sql_repository


@pytest.fixture
def tag_repository(
    access_type: str,
    tag_orm_repository: TagORMRepository,
    tag_sql_repository: TagSQLRepository,
) -> TagORMRepository | TagSQLRepository:
    """Фабрика репозиториев для работы с тегами."""
    if access_type == "orm":
        return tag_orm_repository
    return tag_sql_repository


@pytest.fixture
def notification_outbox_repository(
    access_type: str,
    notification_outbox_orm_repository: NotificationOutboxORMRepository,
    notification_outbox_sql_repository: NotificationOutboxSQLRepository,
) -> INotificationOutboxRepository:
    """Фабрика репозиториев для работы с outbox уведомлений."""
    if access_type == "orm":
        return notification_outbox_orm_repository
    return notification_outbox_sql_repository
