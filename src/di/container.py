from collections.abc import Sequence

from dishka import AsyncContainer, Provider, make_async_container
from dishka.integrations.fastapi import FastapiProvider

from config import AppConfig
from di.providers.clients.grpc import GRPCClientsProvider
from di.providers.clients.rest import RestClientsProvider
from di.providers.clients.rest_noop import RestNoopClientsProvider
from di.providers.config import ConfigProvider
from di.providers.factories import FactoriesProvider
from di.providers.pollers import PollersProvider
from di.providers.repositories.in_memory import (
    RepositoriesProvider as InMemoryRepositoriesProvider,
)
from di.providers.repositories.orm import (
    RepositoriesProvider as ORMRepositoriesProvider,
)
from di.providers.repositories.sql import (
    RepositoriesProvider as SQLRepositoriesProvider,
)
from di.providers.senders.network import NetworkBotSenderProvider
from di.providers.services import ServicesProvider
from di.providers.use_cases import UseCasesProvider


def _get_sender_provider(access_type: str) -> Provider:
    if access_type == "NETWORK":
        return NetworkBotSenderProvider()
    return NetworkBotSenderProvider()


def _get_repository_provider(access_type: str) -> Provider:
    if access_type == "SQL":
        return SQLRepositoriesProvider()
    if access_type == "ORM":
        return ORMRepositoriesProvider()
    return InMemoryRepositoriesProvider()


def create_container(  # noqa: PLR0913
    app_config: AppConfig,
    *,
    clients_provider: Provider | None = None,
    repositories_provider: Provider | None = None,
    sender_provider: Provider | None = None,
    config_provider: Provider | None = None,
    factories_provider: Provider | None = None,
    pollers_provider: Provider | None = None,
    services_provider: Provider | None = None,
    use_cases_provider: Provider | None = None,
    extra_providers: Sequence[Provider] = (),
) -> AsyncContainer:
    """Создает IoC контейнер."""
    if app_config.test_mode:
        clients_provider = RestNoopClientsProvider()
    elif app_config.grpc_client_mode:
        clients_provider = GRPCClientsProvider()

    return make_async_container(
        clients_provider or RestClientsProvider(),
        repositories_provider or _get_repository_provider(app_config.db_access_type),
        sender_provider or _get_sender_provider(app_config.bot_access_type),
        config_provider or ConfigProvider(),
        factories_provider or FactoriesProvider(),
        pollers_provider or PollersProvider(),
        services_provider or ServicesProvider(),
        use_cases_provider or UseCasesProvider(),
        FastapiProvider(),
        *extra_providers,
    )
