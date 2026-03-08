import pytest
from pytest_mock import MockerFixture, MockType

from application.factories.link import LinkFactory


@pytest.fixture
def mock_use_case(mocker: MockerFixture) -> MockType:
    """Создает мок use cases с методом execute()."""
    use_case = mocker.Mock()
    use_case.execute = mocker.AsyncMock()
    return use_case


@pytest.fixture
def mock_link_factory(mocker: MockerFixture) -> MockType:
    """Создает мок LinkFactory."""
    factory = mocker.Mock(spec=LinkFactory)
    factory.create = mocker.Mock()
    return factory
