from collections.abc import Sequence

from dishka import AsyncContainer, Provider, make_async_container
from dishka.integrations.fastapi import FastapiProvider

from di.providers.config import ConfigProvider
from di.providers.factories import FactoriesProvider
from di.providers.repositories import RepositoriesProvider
from di.providers.rest_clients import RestClientsProvider
from di.providers.services import ServicesProvider
from di.providers.use_cases import UseCasesProvider


def create_container(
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
    return make_async_container(
        factories_provider or FactoriesProvider(),
        config_provider or ConfigProvider(),
        repositories_provider or RepositoriesProvider(),
        clients_provider or RestClientsProvider(),
        services_provider or ServicesProvider(),
        use_cases_provider or UseCasesProvider(),
        FastapiProvider(),
        *extra_providers,
    )
