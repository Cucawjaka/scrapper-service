import pytest
from pytest_mock import AsyncMockType, MockerFixture

from application.dto.request_context import RequestContextDTO
from application.interfaces.clients.bot import IBotClient
from application.interfaces.repositories.chat import IChatRepository
from application.services.notification import NotificationService
from application.services.polling import PollingService
from infrastructure.clients.api.github import GitHubAPIClient
from infrastructure.clients.api.stackoverflow import StackoverflowAPIClient


@pytest.fixture
def mock_github_client(mocker: MockerFixture) -> AsyncMockType:
    """Создает мок клиента GitHubAPIClient."""
    return mocker.AsyncMock(spec=GitHubAPIClient)


@pytest.fixture
def mock_stackoverflow_client(mocker: MockerFixture) -> AsyncMockType:
    """Создает мок клиента StackoverflowAPIClient."""
    return mocker.AsyncMock(spec=StackoverflowAPIClient)


@pytest.fixture
def polling_service(
    mock_github_client: AsyncMockType,
    mock_stackoverflow_client: AsyncMockType,
) -> PollingService:
    """Создает экземпляр PollingService."""
    return PollingService(
        github_client=mock_github_client,
        stackoverflow_client=mock_stackoverflow_client,
    )


@pytest.fixture
def mock_chat_repository(mocker: MockerFixture) -> AsyncMockType:
    """Создает мок интерфейса IChatRepository."""
    return mocker.AsyncMock(spec=IChatRepository)


@pytest.fixture
def mock_bot_client(mocker: MockerFixture) -> AsyncMockType:
    """Создает мок интерфейса IBotClient."""
    return mocker.AsyncMock(spec=IBotClient)


@pytest.fixture
def notification_service(
    mock_chat_repository: AsyncMockType,
    mock_bot_client: AsyncMockType,
) -> NotificationService:
    """Создает экземпляр NotificationService."""
    return NotificationService(
        chat_repository=mock_chat_repository,
        bot_client=mock_bot_client,
    )


@pytest.fixture
def context() -> RequestContextDTO:
    """Создает экземпляр RequestContextDTO для тестов."""
    return RequestContextDTO(trace_id="test")
