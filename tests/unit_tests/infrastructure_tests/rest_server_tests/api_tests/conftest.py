import pytest
from pytest_mock import MockerFixture, MockType


@pytest.fixture
def mock_handler(mocker: MockerFixture) -> MockType:
    """Создает мок handler с методом handle()."""
    handler = mocker.Mock()
    handler.handle = mocker.AsyncMock()
    return handler


@pytest.fixture
def mock_use_case(mocker: MockerFixture) -> MockType:
    """Создает мок use cases с методом execute()."""
    use_case = mocker.Mock()
    use_case.execute = mocker.AsyncMock()
    return use_case
