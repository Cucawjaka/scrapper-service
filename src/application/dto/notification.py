from dataclasses import dataclass, field
from datetime import datetime
from typing import TypedDict

from application.dto.poll import EventDTO
from domain.links.abstract import AbstractLink


@dataclass(frozen=True, slots=True)
class LinkPollResultDTO:
    """DTO для хранения информации о результатах запроса по ссылке."""

    link: AbstractLink
    last_updated_at: datetime
    events: tuple[EventDTO, ...] = field(default_factory=tuple)


@dataclass(frozen=True, slots=True)
class LinkNotifyDTO:
    """DTO для хранения информации об обновленной ссылке."""

    link_id: str
    url: str
    tg_chat_ids: list[int]
    author: str
    description: str = field(default="Получено обновление по ссылке")

    def to_dict(self) -> dict[str, str | list[int]]:
        """Преобразует DTO в словарь.

        Returns
            dict[str, str | list[int]]: словарь с данными DTO

        """
        return {
            "link_id": self.link_id,
            "url": self.url,
            "tg_chat_ids": self.tg_chat_ids,
            "description": self.description,
            "author": self.author,
        }


class NotifyEventPayload(TypedDict):
    """Класс для описания типов полей в сообщении."""

    event_id: int
    id: str
    url: str
    description: str
    author: str
    tgChatIds: list[int]
    trace_id: str


@dataclass(frozen=True, slots=True)
class NotifyEventDTO:
    """DTO для хранения информации о событии обновления ссылки."""

    event_id: int
    link_id: str
    url: str
    author: str
    tg_chat_ids: list[int]
    description: str = field(default="Получено обновление по ссылке")
