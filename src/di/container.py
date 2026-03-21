from collections.abc import Sequence

from dishka import AsyncContainer, Provider, make_async_container
from dishka.integrations.fastapi import FastapiProvider

from config import AppConfig
from di.providers.config import ConfigProvider
from di.providers.factories import FactoriesProvider
from di.providers.grpc_clients import GRPCClientsProvider
from di.providers.repositories.in_memory import (
    RepositoriesProvider as InMemoryRepositoriesProvider,
)
from di.providers.repositories.orm import (
    RepositoriesProvider as ORMRepositoriesProvider,
)
from di.providers.repositories.sql import (
    RepositoriesProvider as SQLRepositoriesProvider,
)
from di.providers.rest_clients import RestClientsProvider
from di.providers.rest_noop_clients import RestNoopClientsProvider
from di.providers.services import ServicesProvider
from di.providers.use_cases import UseCasesProvider


def _get_repository_provider(access_type: str) -> Provider:
    if access_type == "SQL":
        return SQLRepositoriesProvider()
    if access_type == "ORM":
        return ORMRepositoriesProvider()
    return InMemoryRepositoriesProvider()


def create_container(  # noqa: PLR0913
    app_config: AppConfig,
    *,
    factories_provider: Provider | None = None,
    config_provider: Provider | None = None,
    repositories_provider: Provider | None = None,
    clients_provider: Provider | None = None,
    services_provider: Provider | None = None,
    use_cases_provider: Provider | None = None,
    extra_providers: Sequence[Provider] = (),
) -> AsyncContainer:
    """Создает IoC контейнер."""
    if app_config.test_mode:
        clients_provider = RestNoopClientsProvider()
    elif app_config.grpc_client_mode:
        clients_provider = GRPCClientsProvider()

    repositories_provider = repositories_provider or _get_repository_provider(
        app_config.access_type
    )

    return make_async_container(
        factories_provider or FactoriesProvider(),
        config_provider or ConfigProvider(),
        repositories_provider or InMemoryRepositoriesProvider(),
        clients_provider or RestClientsProvider(),
        services_provider or ServicesProvider(),
        use_cases_provider or UseCasesProvider(),
        FastapiProvider(),
        *extra_providers,
    )
