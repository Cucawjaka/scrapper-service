import pytest
from pytest_mock import AsyncMockType, MockerFixture, MockType

from application.dto.request_context import RequestContextDTO
from application.factories.poll_state_factory import LinkPollStateFactory
from application.interfaces.repositories.chat import IChatRepository
from application.interfaces.repositories.link import ILinkRepository
from application.interfaces.repositories.tag import ITagRepository
from application.interfaces.uow import IUnitOfWork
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
def mock_tag_repository(mocker: MockerFixture) -> AsyncMockType:
    """Создает мок интерфейса ITagRepository."""
    return mocker.AsyncMock(spec=ITagRepository)


@pytest.fixture
def mock_polling_service(mocker: MockerFixture) -> AsyncMockType:
    """Создает мок сервиса PollingService."""
    return mocker.AsyncMock(spec=PollingService)


@pytest.fixture
def mock_notification_service(mocker: MockerFixture) -> AsyncMockType:
    """Создает мок сервиса NotificationService."""
    return mocker.AsyncMock(spec=NotificationService)


@pytest.fixture
def mock_uow(mocker: MockerFixture) -> AsyncMockType:
    """Создает мок интерфейса IUnitOfWork."""
    uow = mocker.AsyncMock(spec=IUnitOfWork)

    uow.__aenter__.return_value = uow
    uow.__aexit__.return_value = None

    return uow


@pytest.fixture
def link_poll_state_factory(mocker: MockerFixture) -> MockType:
    """Создает фабрику состояний опроса ссылок с конфигурацией для тестов."""
    factory = mocker.Mock(spec=LinkPollStateFactory)
    factory.default_poll_state.return_value = None
    factory.next_state.return_value = None

    return factory


@pytest.fixture
def chat_register_use_case(
    mock_chat_repository: AsyncMockType, mock_uow: AsyncMockType
) -> ChatRegisterUseCase:
    """Создает экземпляр ChatRegisterUseCase."""
    return ChatRegisterUseCase(chat_repository=mock_chat_repository, uow=mock_uow)


@pytest.fixture
def chat_delete_use_case(
    mock_chat_repository: AsyncMockType, mock_uow: AsyncMockType
) -> ChatDeleteUseCase:
    """Создает экземпляр ChatDeleteUseCase."""
    return ChatDeleteUseCase(chat_repository=mock_chat_repository, uow=mock_uow)


@pytest.fixture
def list_links_use_case(
    mock_link_repository: AsyncMockType,
    mock_chat_repository: AsyncMockType,
    mock_uow: AsyncMockType,
) -> ListLinksUseCase:
    """Создает экземпляр ListLinksUseCase."""
    return ListLinksUseCase(
        link_repository=mock_link_repository,
        chat_repository=mock_chat_repository,
        uow=mock_uow,
    )


@pytest.fixture
def track_link_use_case(
    mock_link_repository: AsyncMockType,
    mock_chat_repository: AsyncMockType,
    mock_tag_repository: AsyncMockType,
    mock_polling_service: AsyncMockType,
    mock_uow: AsyncMockType,
    link_poll_state_factory: MockType,
) -> TrackLinkUseCase:
    """Создает экземпляр TrackLinkUseCase."""
    return TrackLinkUseCase(
        link_repository=mock_link_repository,
        chat_repository=mock_chat_repository,
        polling_service=mock_polling_service,
        uow=mock_uow,
        link_poll_state_factory=link_poll_state_factory,
        tag_repository=mock_tag_repository,
    )


@pytest.fixture
def untrack_link_use_case(
    mock_link_repository: AsyncMockType,
    mock_chat_repository: AsyncMockType,
    mock_uow: AsyncMockType,
) -> UntrackLinkUseCase:
    """Создает экземпляр UntrackLinkUseCase."""
    return UntrackLinkUseCase(
        link_repository=mock_link_repository,
        chat_repository=mock_chat_repository,
        uow=mock_uow,
    )


@pytest.fixture
def link_poll_use_case(
    mock_link_repository: AsyncMockType,
    mock_polling_service: AsyncMockType,
    mock_notification_service: AsyncMockType,
    mock_uow: AsyncMockType,
    link_poll_state_factory: MockType,
) -> LinkPollUseCase:
    """Создает экземпляр LinkPollUseCase."""
    return LinkPollUseCase(
        batch_size=10,
        link_repository=mock_link_repository,
        polling_service=mock_polling_service,
        notification_service=mock_notification_service,
        uow=mock_uow,
        link_poll_state_factory=link_poll_state_factory,
    )


@pytest.fixture
def context() -> RequestContextDTO:
    """Создает экземпляр RequestContextDTO для тестов."""
    return RequestContextDTO(trace_id="test")
