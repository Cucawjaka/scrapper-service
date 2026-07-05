import pytest
from pytest_mock import AsyncMockType, MockerFixture

from application.interfaces.clients.github_client import IGitHubClient
from application.interfaces.clients.stackoverflow_client import IStackoverflowClient
from application.pollers.github import GitHubPoller
from application.pollers.stackoverflow import StackoverflowPoller


@pytest.fixture
def mock_github_client(mocker: MockerFixture) -> AsyncMockType:
    """Создает мок интерфейса IGitHubClient."""
    return mocker.AsyncMock(spec=IGitHubClient)


@pytest.fixture
def mock_stackoverflow_client(mocker: MockerFixture) -> AsyncMockType:
    """Создает мок интерфейса IStackoverflowClient."""
    return mocker.AsyncMock(spec=IStackoverflowClient)


@pytest.fixture
def github_poller(mock_github_client: AsyncMockType) -> GitHubPoller:
    """Создает экземпляр GitHubPoller."""
    return GitHubPoller(client=mock_github_client)


@pytest.fixture
def stackoverflow_poller(
    mock_stackoverflow_client: AsyncMockType,
) -> StackoverflowPoller:
    """Создает экземпляр StackoverflowPoller."""
    return StackoverflowPoller(client=mock_stackoverflow_client)
