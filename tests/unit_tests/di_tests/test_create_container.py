from typing import Literal

import pytest

from di.container import _get_bot_client_provider, _get_repository_provider
from di.providers.clients.bot.grpc import GRPCClientsProvider
from di.providers.clients.bot.kafka import KafkaClientsProvider
from di.providers.clients.bot.noop import BotNoopClientsProvider
from di.providers.clients.bot.rest import RestBotClientsProvider
from di.providers.repositories.orm import (
    RepositoriesProvider as ORMRepositoriesProvider,
)
from di.providers.repositories.sql import (
    RepositoriesProvider as SQLRepositoriesProvider,
)


@pytest.mark.parametrize(
    ("access_type", "expected_type"),
    [("SQL", SQLRepositoriesProvider), ("ORM", ORMRepositoriesProvider)],
)
def test__get_repository_provider(
    access_type: Literal["SQL", "ORM"], expected_type: type
) -> None:
    """Проверяет учитывание конфигурации при создании контейнера."""
    provider = _get_repository_provider(access_type)

    assert isinstance(provider, expected_type)


@pytest.mark.parametrize(
    ("test_mode", "bot_access_type", "expected_type"),
    [
        (True, "REST", BotNoopClientsProvider),
        (False, "GRPC", GRPCClientsProvider),
        (False, "REST", RestBotClientsProvider),
        (False, "MESSAGE_QUEUE", KafkaClientsProvider),
        (False, "", KafkaClientsProvider),
    ],
)
def test__get_bot_client_provider(
    test_mode: bool, bot_access_type: str, expected_type: type
) -> None:
    """Проверяет учитывание конфигурации при создании контейнера."""
    provider = _get_bot_client_provider(
        test_mode=test_mode, bot_access_type=bot_access_type
    )

    assert isinstance(provider, expected_type)
