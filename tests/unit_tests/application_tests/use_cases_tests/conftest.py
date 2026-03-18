import pytest
from pytest_mock import AsyncMockType, MockerFixture

from application.dto.request_context import RequestContextDTO
from application.interfaces.repositories.chat import IChatRepository
from application.interfaces.repositories.link import ILinkRepository
from application.services.notification import NotificationService
from application.services.polling import PollingService
from application.use_cases.chat_delete import ChatDeleteUseCase
from application.use_cases.chat_register import ChatRegisterUseCase
from application.use_cases.link_poll import LinkPollUseCase
from application.use_cases.list_links import ListLinksUseCase
from application.use_cases.track_link import TrackLinkUseCase
from application.use_cases.untrack_link import UntrackLinkUseCase


@pytest.fixture
def mock_link_repository(mocker: MockerFixture) -> AsyncMockType:
    """Создает мок интерфейса ILinkRepository."""
    return mocker.AsyncMock(spec=ILinkRepository)


@pytest.fixture
def mock_chat_repository(mocker: MockerFixture) -> AsyncMockType:
    """Создает мок интерфейса IChatRepository."""
    return mocker.AsyncMock(spec=IChatRepository)


@pytest.fixture
def mock_polling_service(mocker: MockerFixture) -> AsyncMockType:
    """Создает мок сервиса PollingService."""
    return mocker.AsyncMock(spec=PollingService)


@pytest.fixture
def mock_notification_service(mocker: MockerFixture) -> AsyncMockType:
    """Создает мок сервиса NotificationService."""
    return mocker.AsyncMock(spec=NotificationService)


@pytest.fixture
def chat_register_use_case(
    mock_chat_repository: AsyncMockType,
) -> ChatRegisterUseCase:
    """Создает экземпляр ChatRegisterUseCase."""
    return ChatRegisterUseCase(chat_repository=mock_chat_repository)


@pytest.fixture
def chat_delete_use_case(
    mock_chat_repository: AsyncMockType,
) -> ChatDeleteUseCase:
    """Создает экземпляр ChatDeleteUseCase."""
    return ChatDeleteUseCase(chat_repository=mock_chat_repository)


@pytest.fixture
def list_links_use_case(
    mock_link_repository: AsyncMockType,
    mock_chat_repository: AsyncMockType,
) -> ListLinksUseCase:
    """Создает экземпляр ListLinksUseCase."""
    return ListLinksUseCase(
        link_repository=mock_link_repository,
        chat_repository=mock_chat_repository,
    )


@pytest.fixture
def track_link_use_case(
    mock_link_repository: AsyncMockType,
    mock_chat_repository: AsyncMockType,
    mock_polling_service: AsyncMockType,
) -> TrackLinkUseCase:
    """Создает экземпляр TrackLinkUseCase."""
    return TrackLinkUseCase(
        link_repository=mock_link_repository,
        chat_repository=mock_chat_repository,
        polling_service=mock_polling_service,
    )


@pytest.fixture
def untrack_link_use_case(
    mock_link_repository: AsyncMockType,
    mock_chat_repository: AsyncMockType,
) -> UntrackLinkUseCase:
    """Создает экземпляр UntrackLinkUseCase."""
    return UntrackLinkUseCase(
        link_repository=mock_link_repository,
        chat_repository=mock_chat_repository,
    )


@pytest.fixture
def link_poll_use_case(
    mock_link_repository: AsyncMockType,
    mock_polling_service: AsyncMockType,
    mock_notification_service: AsyncMockType,
) -> LinkPollUseCase:
    """Создает экземпляр LinkPollUseCase."""
    return LinkPollUseCase(
        batch_size=10,
        link_repository=mock_link_repository,
        polling_service=mock_polling_service,
        notification_service=mock_notification_service,
    )


@pytest.fixture
def context() -> RequestContextDTO:
    """Создает экземпляр RequestContextDTO для тестов."""
    return RequestContextDTO(trace_id="test")
