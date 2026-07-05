import pytest
from pytest_mock import AsyncMockType, MockerFixture

from application.interfaces.poller import IPoller
from application.interfaces.repositories.chat import IChatRepository
from application.services.formatter import FormatterService
from application.services.notification_builder import NotificationBuilderService
from application.services.polling import PollingService


@pytest.fixture
def mock_github_poller(mocker: MockerFixture) -> AsyncMockType:
    """Создает мок поллера GitHubAPIClient."""
    return mocker.AsyncMock(spec=IPoller)


@pytest.fixture
def mock_stackoverflow_poller(mocker: MockerFixture) -> AsyncMockType:
    """Создает мок поллера StackoverflowAPIClient."""
    return mocker.AsyncMock(spec=IPoller)


@pytest.fixture
def polling_service(
    mock_github_poller: AsyncMockType,
    mock_stackoverflow_poller: AsyncMockType,
) -> PollingService:
    """Создает экземпляр PollingService."""
    return PollingService(
        github_poller=mock_github_poller,
        stackoverflow_poller=mock_stackoverflow_poller,
    )


@pytest.fixture
def mock_chat_repository(mocker: MockerFixture) -> AsyncMockType:
    """Создает мок интерфейса IChatRepository."""
    return mocker.AsyncMock(spec=IChatRepository)


@pytest.fixture
def formatter_service() -> FormatterService:
    """Создает экземпляр FormatterService."""
    return FormatterService()


@pytest.fixture
def mock_formatter_service(mocker: MockerFixture) -> AsyncMockType:
    """Создает мок экземпляра FormatterService."""
    return mocker.Mock(spec=FormatterService)


@pytest.fixture
def notification_builder_service(
    mock_chat_repository: AsyncMockType,
    mock_formatter_service: AsyncMockType,
) -> NotificationBuilderService:
    """Создает экземпляр NotificationService."""
    return NotificationBuilderService(
        chat_repository=mock_chat_repository,
        formatter_service=mock_formatter_service,
    )
