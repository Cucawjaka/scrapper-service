from typing import Literal

import pytest

from di.container import _get_repository_provider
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
