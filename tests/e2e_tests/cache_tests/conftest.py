from collections.abc import AsyncGenerator, Generator
from typing import cast

import pytest
import pytest_asyncio
from dishka import Provider, Scope, provide
from fastapi.testclient import TestClient
from glide import (
    GlideClient,
    GlideClientConfiguration,
    GlideClusterClient,
    NodeAddress,
    ServerCredentials,
)
from pydantic import SecretStr
from pytest_mock import MockerFixture, MockType
from testcontainers.core.container import DockerContainer, LogMessageWaitStrategy

from application.use_cases.list_links import ListLinksUseCase
from config import AppConfig, CacheConfig
from di.container import create_container
from infrastructure.repositories.cache.link import ListLinksResponseValkeyRepository
from infrastructure.repositories.in_memory_storage import (
    chat_to_links,
    chats,
    link_to_chats,
    links,
    poll_state,
)
from infrastructure.rest_server.bootstrap import create_app


class StandaloneCacheRepoProvider(Provider):
    """Провайдер для подключения к одиночному инстансу valkey."""

    @provide(scope=Scope.APP, override=True)
    async def glide_cluster_client(
        self,
        cache_config: CacheConfig,
    ) -> AsyncGenerator[GlideClusterClient, None]:
        """Подменяет cluster-клиент обычным GlideClient для тестов."""
        node_addresses = [
            NodeAddress(host, port) for host, port in cache_config.node_addresses
        ]

        client_config = GlideClientConfiguration(
            addresses=node_addresses,
            credentials=ServerCredentials(
                password=cache_config.valkey_password.get_secret_value(),
            ),
            request_timeout=cache_config.valkey_request_timeout_ms,
        )

        client = await GlideClient.create(client_config)

        try:
            yield cast(GlideClusterClient, client)
        finally:
            await client.close()

    @provide(scope=Scope.APP)
    def list_link_response_valkey_repository(
        self,
        glide_cluster_client: GlideClusterClient,
        cache_config: CacheConfig,
    ) -> ListLinksResponseValkeyRepository:
        """Создает тестовый cache repository на standalone GlideClient."""
        return ListLinksResponseValkeyRepository(
            client=glide_cluster_client,
            ttl_seconds=cache_config.valkey_list_links_ttl_seconds,
        )


@pytest.fixture(scope="session")
def config() -> Generator[CacheConfig, None, None]:
    """Запускает контейнер с valkey."""
    container = (
        DockerContainer("docker.io/bitnami/valkey:latest")
        .with_exposed_ports(6379)
        .with_env("VALKEY_PASSWORD", "test")
        .waiting_for(LogMessageWaitStrategy("Ready to accept connections"))
    )

    container.start()

    try:
        host = container.get_container_host_ip()
        port = container.get_exposed_port(6379)
        yield CacheConfig(
            valkey_cluster_nodes=f"{host}:{port}",
            valkey_password=SecretStr("test"),
            valkey_request_timeout_ms=500,
            valkey_list_links_ttl_seconds=1,
        )
    finally:
        container.stop()


@pytest.fixture
def node_addresses(config: CacheConfig) -> list[NodeAddress]:
    """Получает список адресов узлов кэша."""
    return [NodeAddress(host, port) for host, port in config.node_addresses]


@pytest.fixture
def glide_config(
    config: CacheConfig, node_addresses: list[NodeAddress]
) -> GlideClientConfiguration:
    """Возвращает конфигурацию для подключения к GlideCluster."""
    return GlideClientConfiguration(
        addresses=node_addresses,
        credentials=ServerCredentials(
            password=config.valkey_password.get_secret_value()
        ),
        request_timeout=config.valkey_request_timeout_ms,
    )


@pytest_asyncio.fixture
async def glide_client(
    glide_config: GlideClientConfiguration,
) -> AsyncGenerator[GlideClient, None]:
    """Создает экземпляр GlideClient."""
    client = await GlideClient.create(glide_config)

    try:
        yield client
    finally:
        await client.close()


@pytest.fixture
def list_link_repository(
    glide_client: GlideClient,
    config: CacheConfig,
) -> ListLinksResponseValkeyRepository:
    """Создает экземпляр ListLinksResponseValkeyRepository."""
    return ListLinksResponseValkeyRepository(
        client=glide_client,
        ttl_seconds=config.valkey_list_links_ttl_seconds,
    )


@pytest_asyncio.fixture(autouse=True)
async def clean_valkey_cache(glide_client: GlideClient) -> AsyncGenerator[None, None]:
    """Очищает кэш после каждого теста."""
    yield
    await glide_client.flushall()


@pytest.fixture
def client(
    mocker: MockerFixture, monkeypatch: pytest.MonkeyPatch, config: CacheConfig
) -> Generator[TestClient, None, None]:
    """Создает клиент для тестирования FastAPI приложения."""
    monkeypatch.setenv("VALKEY_PASSWORD", config.valkey_password.get_secret_value())
    monkeypatch.setenv("VALKEY_CLUSTER_NODES", config.valkey_cluster_nodes)
    monkeypatch.setenv(
        "VALKEY_REQUEST_TIMEOUT_MS", str(config.valkey_request_timeout_ms)
    )
    monkeypatch.setenv("VALKEY_LIST_LINKS_TTL_SECONDS", "3")

    chats.clear()
    links.clear()
    chat_to_links.clear()
    link_to_chats.clear()
    poll_state.clear()

    app_config = AppConfig(
        db_access_type="IN_MEMORY",
        bot_access_type="REST",
        test_mode=True,
        grpc_server_mode=False,
        cache_mode=True,
        limiter_mode=False,
    )
    rest_server_config = mocker.Mock()

    container = create_container(
        app_config=app_config,
        cache_repositories_provider=StandaloneCacheRepoProvider(),
    )
    polling_supervisor = mocker.AsyncMock()
    notify_runner = mocker.AsyncMock()
    tracked_links_metrics_runner_mock = mocker.Mock()
    pushgateway_metrics_runner_mock = mocker.Mock()
    app = create_app(
        polling_supervisor=polling_supervisor,
        notify_runner=notify_runner,
        tracked_links_metrics_runner=tracked_links_metrics_runner_mock,
        pushgateway_metrics_runner=pushgateway_metrics_runner_mock,
        container=container,
        app_config=app_config,
        rest_server_config=rest_server_config,
    )

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def list_links_use_case_execute_spy(mocker: MockerFixture) -> MockType:
    """Создает мок для отслеживания вызовов ListLinksUseCase."""
    return mocker.spy(ListLinksUseCase, "execute")
