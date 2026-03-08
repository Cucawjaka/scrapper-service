import pytest

from domain.links.stackoverflow import StackoverflowLink
from errors.application import LinkIsIncorrectError


@pytest.mark.parametrize(
    ("url", "expected_path"),
    [
        (
            "https://stackoverflow.com/questions/12345/question-title",
            "/posts/12345",
        ),
        (
            "https://stackoverflow.com/a/67890",
            "/posts/67890",
        ),
    ],
)
def test_get_api_path(url: str, expected_path: str) -> None:
    """Проверяет формирование API пути для Stack Overflow ссылки."""
    link = StackoverflowLink(url=url, tags=[], filters=[])

    result = link.get_api_path()

    assert result == expected_path


@pytest.mark.parametrize(
    "url",
    [
        "https://stackoverflow.com/questions/not-number/title",
        "https://stackoverflow.com/users/12345/example",
        "https://stackoverflow.com/questions",
    ],
)
def test_get_api_path_with_invalid_url(url: str) -> None:
    """Проверяет ошибку для некорректной Stack Overflow ссылки."""
    link = StackoverflowLink(url=url, tags=[], filters=[])

    with pytest.raises(LinkIsIncorrectError) as exc_info:
        link.get_api_path()

    assert exc_info.value.msg == "Некорректная ссылка Stack Overflow"
