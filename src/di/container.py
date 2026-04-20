from collections.abc import Sequence

from dishka import AsyncContainer, Provider, make_async_container
from dishka.integrations.fastapi import FastapiProvider

from config import AppConfig
from di.providers.clients.api.noop import ApiNoopClientsProvider
from di.providers.clients.api.rest import RestApiClientsProvider
from di.providers.clients.bot.grpc import GRPCClientsProvider
from di.providers.clients.bot.kafka import KafkaClientsProvider
from di.providers.clients.bot.noop import BotNoopClientsProvider
from di.providers.clients.bot.rest import RestBotClientsProvider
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
from di.providers.services import ServicesProvider
from di.providers.use_cases import UseCasesProvider


def _get_repository_provider(access_type: str) -> Provider:
    if access_type == "SQL":
        return SQLRepositoriesProvider()
    if access_type == "ORM":
        return ORMRepositoriesProvider()
    return InMemoryRepositoriesProvider()


def _get_bot_client_provider(*, test_mode: bool, bot_access_type: str) -> Provider:
    if test_mode:
        return BotNoopClientsProvider()
    match bot_access_type:
        case "GRPC":
            return GRPCClientsProvider()
        case "REST":
            return RestBotClientsProvider()
        case _:
            return KafkaClientsProvider()


def create_container(  # noqa: PLR0913
    app_config: AppConfig,
    *,
    external_api_clients_provider: Provider | None = None,
    bot_client_provider: Provider | None = None,
    repositories_provider: Provider | None = None,
    config_provider: Provider | None = None,
    factories_provider: Provider | None = None,
    pollers_provider: Provider | None = None,
    services_provider: Provider | None = None,
    use_cases_provider: Provider | None = None,
    extra_providers: Sequence[Provider] = (),
) -> AsyncContainer:
    """Создает IoC контейнер."""
    if external_api_clients_provider is None:
        if app_config.test_mode:
            external_api_clients_provider = ApiNoopClientsProvider()
        else:
            external_api_clients_provider = RestApiClientsProvider()

    return make_async_container(
        external_api_clients_provider or RestApiClientsProvider(),
        bot_client_provider
        or _get_bot_client_provider(
            test_mode=app_config.test_mode, bot_access_type=app_config.bot_access_type
        ),
        repositories_provider or _get_repository_provider(app_config.db_access_type),
        config_provider or ConfigProvider(),
        factories_provider or FactoriesProvider(),
        pollers_provider or PollersProvider(),
        services_provider or ServicesProvider(),
        use_cases_provider or UseCasesProvider(),
        FastapiProvider(),
        *extra_providers,
    )
