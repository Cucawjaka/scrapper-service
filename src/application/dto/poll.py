from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum, auto
from typing import Generic, TypeVar

from domain.links.abstract import AbstractLink
from domain.links.github import GitHubLink
from domain.links.stackoverflow import StackoverflowLink

TLink = TypeVar("TLink", bound=AbstractLink)
TCheckUpdateDTO = TypeVar("TCheckUpdateDTO")


class GithubEventType(StrEnum):
    """Типы событий, которые могут быть связаны с ссылкой."""

    PULL_REQUEST = auto()
    ISSUE = auto()


class StackoverflowEventType(StrEnum):
    """Типы событий, которые могут быть связаны с ссылкой."""

    COMMENT = auto()
    ANSWER = auto()


@dataclass(frozen=True, slots=True)
class GithubAPIContentDTO:
    """Хранит данные о событии, связанном с ссылкой на github."""

    type: GithubEventType
    username: str
    created_at: datetime
    updated_at: datetime
    preview: str
    event_name: str


@dataclass(frozen=True, slots=True)
class GithubEventDTO:
    """Хранит данные о событии, связанном с ссылкой на github."""

    type: GithubEventType
    username: str
    created_at: datetime
    preview: str
    event_name: str


@dataclass(frozen=True, slots=True)
class StackoverflowAPIContentDTO:
    """DTO для информации со StackOverflow."""

    type: StackoverflowEventType
    username: str
    created_at: datetime
    preview: str


@dataclass(frozen=True, slots=True)
class StackoverflowEventDTO:
    """Хранит данные о событии, связанном с ссылкой на stackoverflow."""

    type: StackoverflowEventType
    username: str
    created_at: datetime
    preview: str
    topic: str


EventDTO = StackoverflowEventDTO | GithubEventDTO


@dataclass(frozen=True, slots=True)
class PollingRequestDTO(Generic[TLink]):
    """DTO для запроса на опрос ссылок."""

    link: TLink
    last_updated_at: datetime


@dataclass(frozen=True, slots=True)
class PollingResultDTO(Generic[TCheckUpdateDTO]):
    """DTO для ответа на запрос опроса ссылок."""

    check_update_dto: TCheckUpdateDTO
    prev_last_updated_at: datetime


@dataclass(frozen=True, slots=True)
class GithubCheckUpdateDTO:
    """DTO для проверки наличия обновлений по ссылке на github."""

    link: GitHubLink
    last_updated_at: datetime


@dataclass(frozen=True, slots=True)
class StackoverflowCheckUpdateDTO:
    """DTO для проверки наличия обновлений по ссылке на stackoverflow."""

    link: StackoverflowLink
    title: str
    last_updated_at: datetime
