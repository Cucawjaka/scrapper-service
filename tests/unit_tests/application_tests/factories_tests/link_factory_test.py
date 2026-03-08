import pytest

from application.factories.link import LinkFactory
from domain.links.github import GitHubLink
from domain.links.stackoverflow import StackoverflowLink
from errors.application import LinkIsNotSupportedError


@pytest.mark.parametrize(
    ("url", "expected_type"),
    [
        ("https://github.com/octocat/Hello-World", GitHubLink),
        ("https://stackoverflow.com/questions/1/example", StackoverflowLink),
        ("https://www.github.com/octocat/Hello-World", GitHubLink),
    ],
)
def test_create(url: str, expected_type: type[object]) -> None:
    """Проверяет создание доменной модели ссылки по URL."""
    factory = LinkFactory()

    result = factory.create(str_link=url, tags=["work"], filters=["new"])

    assert isinstance(result, expected_type)
    assert result.url == url
    assert result.tags == ["work"]
    assert result.filters == ["new"]


def test_create_with_unsupported_link() -> None:
    """Проверяет вызов ошибки для неподдерживаемой ссылки."""
    factory = LinkFactory()

    with pytest.raises(LinkIsNotSupportedError) as exc_info:
        factory.create(str_link="https://example.com", tags=["work"], filters=["new"])

    assert exc_info.value.msg == "Неподдерживаемый тип ссылки: example.com"
