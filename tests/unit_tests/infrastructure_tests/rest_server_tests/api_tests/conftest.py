import pytest
from pytest_mock import MockerFixture, MockType


@pytest.fixture
def mock_handler(mocker: MockerFixture) -> MockType:
    """Создает мок handler с методом handle()."""
    handler = mocker.Mock()
    handler.handle = mocker.AsyncMock()
    return handler
