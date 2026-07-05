from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from domain.links.abstract import AbstractLink


@dataclass(frozen=True, slots=True)
class LinkPollStateDTO:
    """DTO для состояния опроса ссылки."""

    link: AbstractLink
    last_updated_at: datetime
    last_polled_at: datetime
    next_poll_at: datetime
    polls_without_update: int = 0

    def to_dict(self) -> dict[str, Any]:
        """Представляет DTO в виде словаря."""
        return {
            "id": self.link.id,
            "last_updated_at": self.last_updated_at,
            "last_polled_at": self.last_polled_at,
            "next_poll_at": self.next_poll_at,
            "polls_without_update": self.polls_without_update,
            "processing_lease_until": None,
        }


@dataclass(frozen=True, slots=True)
class LinkDTO:
    """DTO для сохранения ссылки."""

    link: AbstractLink
    tags: list[str]
    chat_id: int
    filters: list[str] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class LinkToDeleteDTO:
    """DTO для удаления ссылки."""

    url: str
    chat_id: int


@dataclass(frozen=True, slots=True)
class TrackedLinksCountDTO:
    """DTO для хранения информации о количестве отслеживаемых ссылок."""

    github: int
    stackoverflow: int
