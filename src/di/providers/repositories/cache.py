from collections.abc import AsyncGenerator

from dishka import Provider, Scope, provide
from glide import (
    GlideClusterClient,
    GlideClusterClientConfiguration,
    NodeAddress,
    ServerCredentials,
)

from config import CacheConfig
from infrastructure.repositories.cache.link import ListLinksResponseValkeyRepository


class CacheRepositoriesProvider(Provider):
    """Провайдер для разрешения зависимостей, связанных с репозиториями кэша."""

    @provide(scope=Scope.APP)
    def node_addresses(self, cache_config: CacheConfig) -> list[NodeAddress]:
        """Регистрирует список адресов узлов кэша в контейнере зависимостей."""
        return [NodeAddress(host, port) for host, port in cache_config.node_addresses]

    @provide(scope=Scope.APP)
    def glide_cluster_config(
        self, cache_config: CacheConfig, node_addresses: list[NodeAddress]
    ) -> GlideClusterClientConfiguration:
        """Возвращает конфигурацию для подключения к GlideCluster."""
        return GlideClusterClientConfiguration(
            addresses=node_addresses,
            credentials=ServerCredentials(
                password=cache_config.valkey_password.get_secret_value()
            ),
            request_timeout=cache_config.valkey_request_timeout_ms,
        )

    @provide(scope=Scope.APP)
    async def glide_cluster_client(
        self, glide_cluster_config: GlideClusterClientConfiguration
    ) -> AsyncGenerator[GlideClusterClient, None]:
        """Создает экземпляр GlideClusterClient."""
        client = await GlideClusterClient.create(glide_cluster_config)

        try:
            yield client
        finally:
            await client.close()

    @provide(scope=Scope.APP)
    def list_link_response_valkey_repository(
        self,
        glide_cluster_client: GlideClusterClient,
        cache_config: CacheConfig,
    ) -> ListLinksResponseValkeyRepository:
        """Создает экземпляр ListLinksResponseValkeyRepository."""
        return ListLinksResponseValkeyRepository(
            client=glide_cluster_client,
            ttl_seconds=cache_config.valkey_list_links_ttl_seconds,
        )
