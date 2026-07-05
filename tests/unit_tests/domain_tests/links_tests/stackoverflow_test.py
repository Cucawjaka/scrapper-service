import pytest

from domain.links.stackoverflow import StackoverflowLink
from errors.application import LinkIsIncorrectError


def test_get_api_path() -> None:
    """Проверяет формирование API пути для Stack Overflow ссылки."""
    link = StackoverflowLink(
        url="https://stackoverflow.com/questions/12345/question-title"
    )

    result = link.get_api_path()

    assert result == "questions/12345"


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
    link = StackoverflowLink(url=url)

    with pytest.raises(LinkIsIncorrectError) as exc_info:
        link.get_api_path()

    assert exc_info.value.msg == "Некорректная ссылка Stack Overflow"


def test_get_answers_api_path() -> None:
    """Проверяет формирование API пути для ответов Stack Overflow."""
    link = StackoverflowLink(
        url="https://stackoverflow.com/questions/12345/question-title"
    )

    result = link.get_answers_api_path()

    assert result == "questions/12345/answers"


def test_get_comments_api_path() -> None:
    """Проверяет формирование API пути для комментариев Stack Overflow."""
    link = StackoverflowLink(
        url="https://stackoverflow.com/questions/12345/question-title"
    )

    result = link.get_comments_api_path()

    assert result == "questions/12345/comments"
