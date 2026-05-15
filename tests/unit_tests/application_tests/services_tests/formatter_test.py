from datetime import UTC, datetime
from uuid import UUID

import pytest
from pytest_mock import MockerFixture

from application.dto.notification import LinkPollResultDTO
from application.dto.poll import (
    GithubEventDTO,
    GithubEventType,
    StackoverflowEventDTO,
    StackoverflowEventType,
)
from application.services.formatter import FormatterService
from domain.links.abstract import AbstractLink
from domain.links.github import GitHubLink
from domain.links.stackoverflow import StackoverflowLink
from errors.application import LinkIsNotSupportedError


@pytest.fixture
def unsupported_link(mocker: MockerFixture) -> AbstractLink:
    """Создает мок неподдерживаемой ссылки."""
    link = mocker.Mock(spec=AbstractLink)
    link.id = UUID("00000000-0000-0000-0000-000000000001")
    link.url = "https://example.com"
    return link


def test_format_github_with_events(formatter_service: FormatterService) -> None:
    """Проверяет форматирование GitHub-ссылки с событиями."""
    created_at = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
    link = GitHubLink(url="https://github.com/octocat/Hello-World")

    dto = LinkPollResultDTO(
        link=link,
        last_updated_at=created_at,
        events=(
            GithubEventDTO(
                type=GithubEventType.PULL_REQUEST,
                username="octocat",
                created_at=created_at,
                preview="Fix bug in notification flow",
                event_name="Fix notification bug",
            ),
            GithubEventDTO(
                type=GithubEventType.ISSUE,
                username="octocat",
                created_at=created_at,
                preview="Application crashes on startup",
                event_name="Startup crash",
            ),
        ),
    )

    result = formatter_service.format(dto)

    assert result == (
        "Обновление по ссылке https://github.com/octocat/Hello-World!\n"
        "Автор: octocat\n"
        "События:\n"
        f"- pull_request создано в {created_at}\n"
        " Название pull_request: Fix notification bug\n"
        "  Предпросмотр: Fix bug in notification flow\n"
        f"- issue создано в {created_at}\n"
        " Название issue: Startup crash\n"
        "  Предпросмотр: Application crashes on startup"
    )


def test_format_stackoverflow_with_events(
    formatter_service: FormatterService,
) -> None:
    """Проверяет форматирование StackOverflow-ссылки с событиями."""
    created_at = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
    link = StackoverflowLink(url="https://stackoverflow.com/questions/1/example")

    dto = LinkPollResultDTO(
        link=link,
        last_updated_at=created_at,
        events=(
            StackoverflowEventDTO(
                type=StackoverflowEventType.ANSWER,
                username="alice",
                created_at=created_at,
                preview="You should use asyncio.gather here",
                topic="How to send notifications?",
            ),
            StackoverflowEventDTO(
                type=StackoverflowEventType.COMMENT,
                username="alice",
                created_at=created_at,
                preview="Try using a separate worker",
                topic="How to send notifications?",
            ),
        ),
    )

    result = formatter_service.format(dto)

    assert result == (
        "Обновление по ссылке https://stackoverflow.com/questions/1/example!\n"
        "Автор: alice\n"
        "Тема вопроса: How to send notifications?\n"
        "События:\n"
        f"- answer создано в {created_at}\n"
        "  Предпросмотр: You should use asyncio.gather here\n"
        f"- comment создано в {created_at}\n"
        "  Предпросмотр: Try using a separate worker"
    )


def test_format_github_without_events(formatter_service: FormatterService) -> None:
    """Проверяет форматирование GitHub-ссылки без событий."""
    created_at = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
    link = GitHubLink(url="https://github.com/octocat/Hello-World")

    dto = LinkPollResultDTO(
        link=link,
        last_updated_at=created_at,
        events=(),
    )

    result = formatter_service.format(dto)

    assert result == f"Обновление по ссылке {link.url}"


def test_format_stackoverflow_without_events(
    formatter_service: FormatterService,
) -> None:
    """Проверяет форматирование StackOverflow-ссылки без событий."""
    created_at = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
    link = StackoverflowLink(url="https://stackoverflow.com/questions/1/example")

    dto = LinkPollResultDTO(
        link=link,
        last_updated_at=created_at,
        events=(),
    )

    result = formatter_service.format(dto)

    assert result == f"Обновление по ссылке {link.url}"


def test_format_unsupported_link_raises(
    formatter_service: FormatterService,
    unsupported_link: AbstractLink,
) -> None:
    """Проверяет ошибку при форматировании неподдерживаемого типа ссылки."""
    created_at = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)

    dto = LinkPollResultDTO(
        link=unsupported_link,
        last_updated_at=created_at,
        events=(),
    )

    with pytest.raises(LinkIsNotSupportedError):
        formatter_service.format(dto)
